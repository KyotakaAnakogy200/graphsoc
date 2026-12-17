"""Bilan de la demonstration (jeudi 6 juillet 2017, 16 h 30 a 18 h 50 UTC) lu dans les quatre bases."""
import time

from commun import enregistrer

from graphsoc import analyse_graphe, bases

db, s = bases.mongo(), bases.cassandra()
r = {"lots": list(db.lots.aggregate([{"$group": {"_id": None, "flux": {"$sum": "$flux"}, "alerte_p50_ms": {"$avg": "$latence_alerte_p50_ms"}}}]))[0],
     "flux_cassandra": sum(x.flux for x in s.execute("SELECT flux FROM activite_par_minute WHERE jour='2017-07-06'")),
     "alertes": {x["_id"]: {k: x[k] for k in ("n", "fausses", "latence_ms")} for x in db.alertes.aggregate([{"$group": {
         "_id": "$famille", "n": {"$sum": 1}, "latence_ms": {"$avg": "$latence_ms"},
         "fausses": {"$sum": {"$cond": [{"$eq": ["$nb_flux_reellement_malveillants", 0]}, 1, 0]}}}}])}}
with bases.neo4j() as d, d.session() as n:
    r["graphe"] = analyse_graphe.calculer(n)
    t = []
    for _ in range(20):
        t0 = time.perf_counter()
        ch = analyse_graphe.chemins(n)
        t.append(1000 * (time.perf_counter() - t0))
    r["chemins"], r["chemins_ms_mediane"] = ch[:5], sorted(t)[10]
    r["rayon_192.168.10.8"] = n.run(analyse_graphe.RAYON, ip="192.168.10.8").data()[0]
print(r)
enregistrer("demonstration", r)
