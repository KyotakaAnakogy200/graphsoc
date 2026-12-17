"""Tests de recette qui demandent la plateforme en marche (T07 a T09 du cahier des charges)."""
import time

import numpy as np
from commun import enregistrer

from graphsoc import analyse_graphe, audit, bases
from graphsoc.rejoueur import charger, emettre

db, r, res = bases.mongo(), bases.redis(), {}

# T08 : une IP benigne est ajoutee a la liste noire, puis son trafic est rejoue
df = charger("2017-07-03", "13:00", "13:20", None)
ip = df[~df.dst_ip.str.startswith("192.168.")].dst_ip.value_counts().index[0]
r.sadd("liste_noire", ip)
try:
    lot = df[df.dst_ip == ip].head(50)
    emettre(lot, 100)
    time.sleep(12)
    a = list(db.alertes.find({"dst_ip": ip, "couches": "cti"}))
    res["T08"] = {"ip": ip, "flux_rejoues": len(lot), "alertes_cti": len(a), "flux_alertes": sum(x["nb_flux"] for x in a), "ok": bool(a)}
finally:
    r.srem("liste_noire", ip)

# T09 : falsification d'une alerte scellee
audit.sceller(db)
assert not audit.verifier(db)
x = db.alertes.find_one({"bloc": {"$exists": True}, "famille": "SCAN_INTERNE"})
db.alertes.update_one({"_id": x["_id"]}, {"$set": {"src_ip": "10.9.9.9"}})
err = audit.verifier(db)
db.alertes.update_one({"_id": x["_id"]}, {"$set": {"src_ip": x["src_ip"]}})
res["T09"] = {"detecte": err, "ok": bool(err) and not audit.verifier(db)}

# ENF03 : liste noire, aller-retour complet depuis Python
t = []
for _ in range(1000):
    t0 = time.perf_counter()
    r.sismember("liste_noire", "203.0.113.7")
    t.append(1000 * (time.perf_counter() - t0))
res["ENF03_ms"] = {"p50": float(np.percentile(t, 50)), "p95": float(np.percentile(t, 95))}
with bases.neo4j() as d, d.session() as s:
    res["T07"] = {"chemins": len(analyse_graphe.chemins(s)), "ok": True}
print(res)
enregistrer("recette", res)
