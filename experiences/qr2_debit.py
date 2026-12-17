"""QR2 : debit et delai de la chaine complete (Kafka -> Spark -> detection -> quatre bases).

Le service « streaming » doit tourner. Pour chaque debit vise : 5 repetitions de 30 s de trafic
(vendredi apres-midi : trafic normal, balayage et DDoS meles).
  docker compose run --rm outils python3 experiences/qr2_debit.py
"""
import argparse
import time

import numpy as np
from commun import enregistrer

from graphsoc import bases
from graphsoc.rejoueur import charger, emettre

p = argparse.ArgumentParser()
p.add_argument("--debits", type=int, nargs="+", default=[1000, 2500, 5000, 7500, 10000])
p.add_argument("--repetitions", type=int, default=5)
p.add_argument("--duree", type=int, default=30)
a = p.parse_args()
db = bases.mongo()
tout = charger("2017-07-07", "16:00", None, None).reset_index(drop=True)
print(len(tout), "flux disponibles", flush=True)
g, res = np.random.default_rng(42), {}


def attendre_fin(depuis: float, n: int, limite: float = 240) -> list:
    t0 = time.time()
    while time.time() - t0 < limite:
        lots = list(db.lots.find({"debut": {"$gte": depuis}}))
        if sum(x["flux"] for x in lots) >= n:
            return lots
        time.sleep(0.5)
    raise SystemExit("la chaine n'a pas tout traite dans le temps imparti")


emettre(tout.iloc[:3000], 1000)          # mise en chauffe
time.sleep(8)
for d in a.debits:
    for rep in range(a.repetitions):
        n = min(d * a.duree, len(tout))
        i = int(g.integers(0, len(tout) - n + 1))
        t0 = time.time()
        e = emettre(tout.iloc[i:i + n], d)
        lots = attendre_fin(t0 - 1, n)
        w = np.array([x["flux"] for x in lots], float)
        fin = max(x["fin"] for x in lots)

        def q(c, p):      # quantile des lots, pondere par le nombre de flux
            v = np.array([x[c] for x in lots])
            o = np.argsort(v)
            return float(v[o][np.searchsorted(np.cumsum(w[o]), p * w.sum())])
        r = {"debit_emis": e["debit_reel"], "debit_traite": n / (fin - t0), "retard_final_s": fin - t0 - e["duree_s"],
             "alerte_p50_ms": q("latence_alerte_p50_ms", .5), "alerte_p95_ms": q("latence_alerte_max_ms", .95),
             "stockage_p95_ms": q("latence_stockage_max_ms", .95), "lots": len(lots),
             **{k: float(sum(x[k] for x in lots)) for k in ("lecture_s", "detection_s", "alertes_s", "bases_s")}}
        res.setdefault(str(d), []).append(r)
        print(d, rep, {k: round(v, 1) for k, v in r.items()}, flush=True)
        enregistrer("qr2", res)
        time.sleep(3)
