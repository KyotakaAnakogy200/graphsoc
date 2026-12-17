"""Chaine temps reel : Kafka -> Spark Structured Streaming -> detection -> quatre bases.

Deux requetes tournent en parallele :
  1. archivage : messages bruts deposes tels quels dans HDFS (zone Bronze, principe ELT) ;
  2. detection : variables, regles, modele, puis ecriture dans les bases.
"""
import argparse
import json
import time

import numpy as np
import orjson
import pandas as pd
from pyspark.sql import functions as F

from graphsoc import bases, config as c, stockage
from graphsoc.detecteur import Detecteur
from graphsoc.etat_graphe import VARS_G, VARS_T

MAX_EXPLICATIONS = 5     # explications SHAP calculees au plus par micro-lot
OBLIGATOIRES = {"src_ip", "dst_ip", "fin_s", "ts_us", "seq", "emis_le"}


def decoder(messages: list) -> pd.DataFrame:
    """Messages JSON -> tableau. Un message illisible est ecarte : il reste consultable en zone Bronze."""
    lignes = []
    for m in messages:
        try:
            x = orjson.loads(m)
            if OBLIGATOIRES <= x.keys():
                lignes.append(x)
        except orjson.JSONDecodeError:
            continue
    return pd.DataFrame(lignes)


class Traitement:
    def __init__(self):
        self.r = bases.redis()
        self.det = Detecteur(redis=self.r)
        self.db = bases.mongo()
        self.cass = stockage.Cassandra(bases.cassandra())
        self.graphe = stockage.EcrivainGraphe(bases.neo4j().session())
        self.execution = str(int(time.time()))
        # mise en route : SHAP et le modele sont charges avant la premiere alerte, pas pendant
        n = len(self.det.vars_flux) + len(VARS_T) + len(VARS_G)
        self.det.modele.predict_proba(np.zeros((100, n), np.float32))
        self.det.expliquer(np.zeros(n, np.float32), str(self.det.classes[0]))

    def __call__(self, lot, numero: int) -> None:
        t0 = time.time()
        df = decoder(lot.toPandas()["value"].tolist())
        if df.empty:
            return
        # au moins une fois (Kafka) + ce garde-fou : un lot rejoue n'est pas compte deux fois
        if self.db.lots.find_one({"_id": f"{self.execution}-{numero}"}):
            return
        t1 = time.time()
        df = df.sort_values(["fin_s", "seq"], kind="stable", ignore_index=True)
        df["ts"] = pd.to_datetime(df.ts_us, unit="us", utc=True)
        df, X = self.det.traiter(df)
        t2 = time.time()
        alertes = stockage.construire_alertes(df)
        expl = {}
        if len(alertes):
            connues = {d["_id"] for d in self.db.alertes.find({"_id": {"$in": alertes.cle.tolist()}}, {"_id": 1})}
            a_expliquer = alertes[~alertes.cle.isin(connues) & alertes.modele]
            for x in a_expliquer.head(MAX_EXPLICATIONS).itertuples():
                expl[x.ligne] = self.det.expliquer(X[x.ligne], x.famille_predite)
        nouvelles = stockage.ecrire_alertes(self.db, self.r, alertes, expl)
        t3 = time.time()
        # l'alerte est deja publiee ; le journal doit etre ecrit avant de valider le lot, le graphe suit
        self.graphe.ajouter(df, alertes)
        self.cass.ecrire(df)
        self.cass.compter(df)
        t4 = time.time()
        emis = df.emis_le.to_numpy()
        m = {"lot": numero, "execution": self.execution, "flux": len(df), "nouvelles_alertes": nouvelles,
             "debut": t0, "fin": t4, "lecture_s": t1 - t0, "detection_s": t2 - t1, "alertes_s": t3 - t2,
             "bases_s": t4 - t3, "neo4j_s": self.graphe.duree_s, "latence_alerte_p50_ms": float(1000 * (t3 - np.median(emis))),
             "latence_alerte_max_ms": float(1000 * (t3 - emis.min())),
             "latence_stockage_max_ms": float(1000 * (t4 - emis.min())), "seq_max": int(df.seq.max())}
        self.db.lots.insert_one({"_id": f"{self.execution}-{numero}", **m})
        p = self.r.pipeline(transaction=False)
        p.incrby("compteur:flux", len(df))
        p.incrby("compteur:suspects", int((df.famille_predite != "NORMAL").sum()))
        p.set("dernier:lot", json.dumps(m), ex=3600)
        p.execute()
        print(f"lot {numero:5d} | {len(df):6d} flux | {nouvelles:3d} alertes | {t4 - t0:5.2f} s "
              f"| latence alerte max {m['latence_alerte_max_ms']:.0f} ms", flush=True)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--max-par-lot", type=int, default=15000)
    p.add_argument("--sans-archive", action="store_true")
    a = p.parse_args()
    trait = Traitement()
    sp = bases.spark("graphsoc-streaming", coeurs=3, memoire="700m")
    sp.sparkContext.setLogLevel("ERROR")

    def lecture(maxi):
        return (sp.readStream.format("kafka").option("kafka.bootstrap.servers", c.KAFKA)
                .option("subscribe", c.SUJET_FLUX).option("startingOffsets", "latest")
                .option("failOnDataLoss", "false").option("maxOffsetsPerTrigger", maxi).load())

    if not a.sans_archive:
        (lecture(200000).select(F.col("value").cast("string").alias("message"), "partition", "offset",
                                F.col("timestamp").alias("recu_le"))
         .withColumn("jour_reception", F.to_date("recu_le"))
         .writeStream.format("parquet").option("path", f"{c.BRONZE}/kafka_flux")
         .option("checkpointLocation", f"{c.BRONZE}/_reprise/kafka_flux")
         .partitionBy("jour_reception").trigger(processingTime="30 seconds").start())

    flux = lecture(a.max_par_lot).select(F.col("value").cast("string"))
    q = flux.writeStream.foreachBatch(trait).start()
    print("GraphSOC : detection en ecoute", flush=True)
    trait.r.set("streaming:pret", trait.execution, ex=86400)
    while q.isActive:
        dernier = q.lastProgress
        if dernier and not dernier["numInputRows"]:
            trait.graphe.vider()               # le trafic s'est arrete : on solde le retard du graphe
        q.awaitTermination(5)
    if q.exception():
        raise SystemExit(str(q.exception())[:2000])


if __name__ == "__main__":
    main()
