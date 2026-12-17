"""Traitements par lots (ELT) : Bronze -> Silver -> Gold.

  python3 -m graphsoc.lots bronze    CSV d'origine deposes tels quels dans HDFS
  python3 -m graphsoc.lots silver    nettoyage PySpark, Parquet partitionne par jour
  python3 -m graphsoc.lots gold      variables temporelles et de graphe, dans l'ordre chronologique
"""
import json
import re
import sys
import time
import zipfile

import numpy as np
import pandas as pd

from graphsoc import bases, config as c
from graphsoc.referentiel import NORMAL, famille

BRUT = c.RACINE / "donnees" / "brut"
LOCAL = c.RACINE / "donnees" / "gold"
RENOMMER = {"flow_duration": "duree_us", "total_length_of_fwd_packet": "octets_aller",
            "total_length_of_bwd_packet": "octets_retour", "total_fwd_packet": "paquets_aller",
            "total_bwd_packets": "paquets_retour", "protocol": "protocole"}
IDENTITE = ["src_ip", "src_port", "dst_ip", "dst_port"]
# colonnes propres a une seule des deux versions de CICFlowMeter, ou qui identifient la ligne
HORS_VARIABLES = {"id", "flow_id", "timestamp", "label", "attempted_category", "fwd_rst_flags",
                  "bwd_rst_flags", "icmp_code", "icmp_type", "total_tcp_flow_time", *IDENTITE}


def nom(col: str) -> str:
    x = re.sub(r"[^a-z0-9]+", "_", col.lower()).strip("_")
    return RENOMMER.get(x, x)


# -------------------------------------------------------------------- Bronze
def bronze() -> None:
    import shutil
    fs = bases.hdfs()

    def deposer(flux, cle, taille):
        dest = f"/graphsoc/bronze/{cle}"
        if not fs.exists(dest):
            with fs.open(dest, "wb", block_size=64 << 20) as sortie:
                shutil.copyfileobj(flux, sortie, 16 << 20)
            assert fs.info(dest)["size"] == taille, f"copie incomplete : {cle}"
            print(cle, f"{taille / 1e6:.0f} Mo", flush=True)

    with zipfile.ZipFile(BRUT / "CICIDS2017_improved.zip") as z:
        for i in z.infolist():
            if i.filename.endswith(".csv"):
                with z.open(i) as f:
                    deposer(f, f"cic_ids2017/{i.filename.rsplit('/', 1)[-1]}", i.file_size)
    u = BRUT / "CICFlowMeter_out.csv"
    if u.exists():
        with open(u, "rb") as f:
            deposer(f, "unsw_nb15/CICFlowMeter_out.csv", u.stat().st_size)


# -------------------------------------------------------------------- Silver
def nettoyer(sp, jeu: str, format_date: str) -> dict:
    from pyspark.sql import functions as F
    from pyspark.sql.types import DoubleType, LongType, StringType, StructField, StructType

    brut = sp.read.option("header", True).csv(f"{c.BRONZE}/{jeu}/*.csv")
    entete = brut.columns
    textes = {"Flow ID", "Src IP", "Dst IP", "Timestamp", "Label"}
    sch = StructType([StructField(x, StringType() if x in textes else DoubleType()) for x in entete])
    df = sp.read.option("header", True).schema(sch).csv(f"{c.BRONZE}/{jeu}/*.csv").toDF(*map(nom, entete))
    rapport = {"lignes_brutes": df.count()}

    variables = [x for x in df.columns if x not in HORS_VARIABLES]
    df = df.withColumn("ts", F.to_timestamp("timestamp", format_date))
    valides = df.where("src_ip IS NOT NULL AND dst_ip IS NOT NULL AND ts IS NOT NULL AND label IS NOT NULL "
                       "AND duree_us >= 0")
    rapport["lignes_invalides"] = rapport["lignes_brutes"] - valides.count()
    infinis = F.greatest(*[(F.isnan(v) | F.col(v).isNull() | (F.abs(F.col(v)) == float("inf"))).cast("int")
                           for v in variables])
    rapport["lignes_avec_valeur_infinie_ou_manquante"] = valides.where(infinis == 1).count()
    for v in variables:      # division par une duree nulle : le debit n'est pas defini, on met 0
        valides = valides.withColumn(v, F.when(F.isnan(v) | F.col(v).isNull()
                                               | (F.abs(F.col(v)) == float("inf")), 0.0).otherwise(F.col(v)))
    cles = [x for x in valides.columns if x not in ("id", "timestamp")]
    sans_doublon = valides.dropDuplicates(cles)

    ts_us = F.unix_micros("ts")
    if jeu == "cic_ids2017":
        fam = F.udf(famille, StringType())
    else:
        fam = F.udf(lambda x: NORMAL if x.lower().startswith("benign") else "ATTAQUE", StringType())
    propre = (sans_doublon.withColumn("ts_us", ts_us)
              .withColumn("fin_s", (F.col("ts_us") + F.col("duree_us")) / 1e6)
              .withColumn("jour", F.to_date("ts"))
              .withColumn("etiquette", F.col("label"))
              .withColumn("tentative", F.col("label").contains("Attempted"))
              .withColumn("famille", fam("label"))
              .withColumn("est_attaque", ((F.col("famille") != NORMAL) & ~F.col("tentative")).cast("long")))
    from pyspark.sql.window import Window
    ordre = Window.partitionBy("jour").orderBy("fin_s", "ts_us", "src_ip", "src_port", "dst_ip", "dst_port")
    entiers = ["src_port", "dst_port", "protocole", "octets_aller", "octets_retour", "paquets_aller",
               "paquets_retour", "duree_us"]
    for x in entiers:
        propre = propre.withColumn(x, F.col(x).cast(LongType()))
    for v in variables:
        if v not in entiers:
            propre = propre.withColumn(v, F.col(v).cast("float"))
    propre = propre.withColumn("seq", F.row_number().over(ordre).cast(LongType()))
    colonnes = ["jour", "seq", "ts_us", "fin_s", *IDENTITE, "etiquette", "famille", "tentative", "est_attaque",
                *variables]
    (propre.select(*colonnes).write.mode("overwrite").partitionBy("jour").parquet(f"{c.SILVER}/{jeu}"))
    fin = sp.read.parquet(f"{c.SILVER}/{jeu}")
    rapport["lignes_propres"] = fin.count()
    rapport["doublons_retires"] = (rapport["lignes_brutes"] - rapport["lignes_invalides"]
                                   - rapport["lignes_propres"])
    rapport["variables_flux"] = variables
    rapport["par_jour_et_etiquette"] = [r.asDict() for r in fin.groupBy(
        F.col("jour").cast("string").alias("jour"), "etiquette", "famille", "tentative").count()
        .orderBy("jour", "etiquette").collect()]
    return rapport


def silver() -> None:
    sp = bases.spark("graphsoc-silver", coeurs=4, memoire="3g")
    sp.sparkContext.setLogLevel("ERROR")
    bilan = {}
    formats = {"cic_ids2017": "yyyy-MM-dd HH:mm:ss[.SSSSSS][.SSSSS][.SSSS][.SSS][.SS][.S]",
               "unsw_nb15": "dd/MM/yyyy hh:mm:ss a"}
    presents = {x.rsplit("/", 1)[1] for x in bases.hdfs().ls("/graphsoc/bronze", detail=False)}
    for jeu, f in formats.items():
        if jeu in presents and (len(sys.argv) < 3 or sys.argv[2] == jeu):
            t = time.time()
            bilan = nettoyer(sp, jeu, f)
            bilan["duree_s"] = round(time.time() - t, 1)
            (c.RESULTATS / f"qualite_{jeu}.json").write_text(
                json.dumps(bilan, indent=1, ensure_ascii=False), encoding="utf-8")
            print(jeu, {k: v for k, v in bilan.items() if not isinstance(v, list)})


# ---------------------------------------------------------------------- Gold
def gold(jeu: str = "cic_ids2017") -> None:
    """Le moteur d'etat parcourt les flux dans l'ordre de leur fin, jour apres jour."""
    import pyarrow as pa
    import pyarrow.parquet as pq

    from graphsoc.detecteur import variables_etat
    from graphsoc.etat_graphe import VARS_G, VARS_T, EtatGraphe
    fs = bases.hdfs()
    fs.makedirs(f"/graphsoc/gold/{jeu}", exist_ok=True)
    jours = sorted(x.split("jour=")[1] for x in fs.ls(f"/graphsoc/silver/{jeu}", detail=False) if "jour=" in x)
    etat, n, t0 = EtatGraphe(), 0, time.time()
    (LOCAL / jeu).mkdir(parents=True, exist_ok=True)
    for j in jours:
        df = pq.read_table(f"/graphsoc/silver/{jeu}/jour={j}", filesystem=fs, partitioning=None).to_pandas()
        df = df.sort_values(["fin_s", "seq"], kind="stable", ignore_index=True)
        t = time.time()
        E = variables_etat(etat, df)
        debit = len(df) / (time.time() - t)
        df = pd.concat([df, pd.DataFrame(E, columns=VARS_T + VARS_G)], axis=1)
        tab = pa.Table.from_pandas(df, preserve_index=False)
        pq.write_table(tab, LOCAL / jeu / f"{j}.parquet")      # copie locale pour l'entrainement
        fs.put_file(str(LOCAL / jeu / f"{j}.parquet"), f"/graphsoc/gold/{jeu}/{j}.parquet")
        n += len(df)
        print(j, len(df), "flux,", round(debit), "flux/s,", int(np.sum(df.est_attaque)), "attaques", flush=True)
    print(n, "flux en", round(time.time() - t0), "s")


if __name__ == "__main__":
    {"bronze": bronze, "silver": silver, "gold": gold}[sys.argv[1]](*(sys.argv[2:] if sys.argv[1] == "gold" else []))
