"""Rejoue un extrait de la zone Silver dans Kafka comme le ferait une sonde reseau.

Exemple : python3 -m graphsoc.rejoueur --jour 2017-07-06 --de 17:30 --a 18:30 --debit 1000
Les heures sont celles du jeu de donnees (UTC). --debit 0 : aussi vite que possible.
"""
import argparse
import time

import orjson
import pandas as pd
import pyarrow.parquet as pq

from graphsoc import bases, config as c


def charger(jour: str, de: str | None, a: str | None, maxi: int | None) -> pd.DataFrame:
    df = pq.read_table(f"/graphsoc/silver/cic_ids2017/jour={jour}", filesystem=bases.hdfs(), partitioning=None).to_pandas()
    for borne, op in ((de, "ge"), (a, "lt")):
        if borne:
            lim = pd.Timestamp(f"{jour} {borne}", tz="UTC").timestamp()
            df = df[getattr(df.fin_s, op)(lim)]
    df = df.sort_values(["fin_s", "seq"], kind="stable")
    return df.head(maxi) if maxi else df


def emettre(df: pd.DataFrame, debit: float, producteur=None) -> dict:
    from confluent_kafka import Producer
    p = producteur or Producer({"bootstrap.servers": c.KAFKA, "linger.ms": 10, "compression.type": "lz4",
                                "batch.num.messages": 5000, "queue.buffering.max.messages": 200000})
    d = df.drop(columns=["jour", "famille"], errors="ignore")
    noms, colonnes = list(d.columns), [list(d[x].to_numpy()) for x in d.columns]     # les float32 restent courts en JSON
    lignes = [dict(zip(noms, v)) for v in zip(*colonnes)]
    cles = df.src_ip.tolist()
    pas = 0.05                                     # envoi par salves de 50 ms
    salve = max(1, int(debit * pas)) if debit else 2000
    t0 = time.time()
    for i in range(0, len(lignes), salve):
        if debit:
            attente = t0 + i / debit - time.time()
            if attente > 0:
                time.sleep(attente)
        for cle, l in zip(cles[i:i + salve], lignes[i:i + salve]):
            l["emis_le"] = time.time()
            while True:
                try:
                    p.produce(c.SUJET_FLUX, orjson.dumps(l, option=orjson.OPT_SERIALIZE_NUMPY), key=cle)
                    break
                except BufferError:
                    p.poll(0.05)
        p.poll(0)
    p.flush(60)
    d = time.time() - t0
    return {"flux": len(df), "duree_s": round(d, 2), "debit_reel": round(len(df) / d, 1)}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--jour", required=True)
    p.add_argument("--de")
    p.add_argument("--a")
    p.add_argument("--debit", type=float, default=1000)
    p.add_argument("--max", type=int)
    a = p.parse_args()
    d = charger(a.jour, a.de, a.a, a.max)
    print(f"{len(d)} flux a rejouer")
    print(emettre(d, a.debit))
