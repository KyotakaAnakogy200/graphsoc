"""QR3 : MongoDB seul contre la base specialisee, sur les memes donnees et les memes requetes.

  R1  les 100 derniers flux d'une IP           Cassandra  /  MongoDB (index src_ip + ts)
  R2  tous les flux d'une IP sur une heure     Cassandra  /  MongoDB (index src_ip + ts)
  R3  ecriture de flux (lots de 5 000)         Cassandra  /  MongoDB (insert_many)
  R4  10 IP sont-elles en liste noire ?        Redis      /  MongoDB (cle primaire)
  R5  increment d'un compteur                  Redis      /  MongoDB ($inc)
  R6  plus court chemin, 4 sauts au plus       Neo4j      /  MongoDB ($graphLookup)
Chaque base recoit un index adapte. 5 series, requetes tirees au hasard avec la meme graine.
"""
import datetime as dt
import time

import numpy as np
import pandas as pd
from commun import enregistrer

from graphsoc import bases, stockage
from graphsoc.rejoueur import charger

N, SERIES, ESSAIS = 300_000, 5, 200
g = np.random.default_rng(42)
db, r, cass, neo = bases.mongo(), bases.redis(), bases.cassandra(), bases.neo4j()
COLS = ["src_ip", "src_port", "dst_ip", "dst_port", "protocole", "duree_us", "octets_aller", "octets_retour",
        "paquets_aller", "paquets_retour", "famille_predite", "score", "etiquette"]

df = charger("2017-07-06", "12:00", None, N).reset_index(drop=True)
df["ts"] = pd.to_datetime(df.ts_us, unit="us", utc=True).dt.floor("ms")     # precision commune aux deux bases
df = df.assign(famille_predite=df.famille, score=0.5)
print(len(df), "flux", flush=True)

# ---------------------------------------------------------------- chargement
cass.execute("DROP TABLE IF EXISTS essai_flux")
cass.execute("CREATE TABLE essai_flux (src_ip text, jour date, ts timestamp, flux_id bigint, src_port int, dst_ip text, "
             "dst_port int, protocole smallint, duree_us bigint, octets_aller bigint, octets_retour bigint, "
             "paquets_aller int, paquets_retour int, famille_predite text, score float, etiquette text, "
             "PRIMARY KEY ((src_ip, jour), ts, flux_id)) WITH CLUSTERING ORDER BY (ts DESC, flux_id DESC)")
db.essai_flux.drop()
db.essai_flux.create_index([("src_ip", 1), ("ts", -1)])
ecr = stockage.Cassandra(cass)
ecr.insert = cass.prepare(stockage.INSERT_FLUX.replace("flux_par_source", "essai_flux"))
docs = df[["ts", "seq", *COLS]].to_dict("records")
for d in docs:
    d["ts"] = d["ts"].to_pydatetime()
res = {"n_flux": len(df), "ecriture_flux_s": {"Cassandra": [], "MongoDB": []}, "lectures_ms": {}}
bornes = list(range(0, len(df), 5000))
coupes = np.array_split(bornes, SERIES)
for lot in coupes:                  # series alternees : les deux bases subissent les memes conditions
    t = time.time()
    for i in lot:
        ecr.ecrire(df.iloc[i:i + 5000])
    n = sum(len(df.iloc[i:i + 5000]) for i in lot)
    res["ecriture_flux_s"]["Cassandra"].append(n / (time.time() - t))
    t = time.time()
    for i in lot:
        db.essai_flux.insert_many(docs[i:i + 5000], ordered=False)
    res["ecriture_flux_s"]["MongoDB"].append(n / (time.time() - t))
print({k: np.round(v) for k, v in res["ecriture_flux_s"].items()}, flush=True)
assert db.essai_flux.count_documents({}) == len(df)

# ---------------------------------------------------------------- graphe commun
aretes = [dict(s=s, d=d, n=int(n)) for (s, d), n in df[df.est_attaque == 1].groupby(["src_ip", "dst_ip"]).size().items()]
fond = df[df.est_attaque == 0].groupby(["src_ip", "dst_ip"]).size().reset_index(name="n")
aretes += [dict(s=x.src_ip, d=x.dst_ip, n=int(x.n)) for x in fond.itertuples()]
vu, uniq = set(), []
for a in aretes:
    if (a["s"], a["d"]) not in vu:
        vu.add((a["s"], a["d"]))
        uniq.append(a)
db.essai_aretes.drop()
db.essai_aretes.insert_many([dict(a) for a in uniq])
db.essai_aretes.create_index("s")
with neo.session() as s:
    s.run("CREATE CONSTRAINT essai_ip IF NOT EXISTS FOR (h:Essai) REQUIRE h.ip IS UNIQUE").consume()
    s.run("MATCH (n:Essai) DETACH DELETE n").consume()
    for i in range(0, len(uniq), 5000):
        s.run("UNWIND $l AS x MERGE (a:Essai {ip:x.s}) MERGE (b:Essai {ip:x.d}) CREATE (a)-[:VERS {n:x.n}]->(b)",
              l=[dict(s=a["s"], d=a["d"], n=a["n"]) for a in uniq[i:i + 5000]]).consume()
res["n_aretes"] = len(uniq)

noires = [f"203.0.{i // 256}.{i % 256}" for i in range(10000)]
r.delete("essai:noire")
r.sadd("essai:noire", *noires)
db.essai_noire.drop()
db.essai_noire.insert_many([{"_id": x} for x in noires])
db.essai_compteur.drop()

# ---------------------------------------------------------------- requetes
jour = dt.date(2017, 7, 6)
ips = df.src_ip.value_counts()
ips = ips[ips > 500].index.to_numpy()
lire = ", ".join(["ts", *COLS])
p1 = cass.prepare(f"SELECT {lire} FROM essai_flux WHERE src_ip=? AND jour=? LIMIT 100")
p2 = cass.prepare(f"SELECT {lire} FROM essai_flux WHERE src_ip=? AND jour=? AND ts>=? AND ts<?")
proj = {"_id": 0, "ts": 1, **{c: 1 for c in COLS}}
sess = neo.session()


def heure():
    h = dt.datetime(2017, 7, 6, int(g.integers(12, 19)), tzinfo=dt.timezone.utc)
    return h, h + dt.timedelta(hours=1)


def r6_neo(a):
    return sess.run("MATCH p=shortestPath((x:Essai {ip:$a})-[:VERS*1..4]->(h:Essai {ip:$c})) RETURN length(p) AS l",
                    a=a[0], c=a[1]).single()


def r6_mongo(a):
    return list(db.essai_aretes.aggregate([
        {"$match": {"s": a[0]}}, {"$graphLookup": {"from": "essai_aretes", "startWith": "$d", "connectFromField": "d",
                                                   "connectToField": "s", "as": "c", "maxDepth": 2, "depthField": "p"}},
        {"$project": {"l": {"$cond": [{"$eq": ["$d", a[1]]}, 1, {"$min": {"$map": {
            "input": {"$filter": {"input": "$c", "cond": {"$eq": ["$$this.d", a[1]]}}}, "in": {"$add": ["$$this.p", 2]}}}}]}}},
        {"$group": {"_id": None, "l": {"$min": "$l"}}}]))[0]["l"]


internes = sorted({a["s"] for a in uniq if a["s"].startswith("192.168.10.")})
PLAN = {
    "R1 100 derniers flux d'une IP": ("Cassandra", lambda: (str(g.choice(ips)),), {
        "Cassandra": lambda a: list(cass.execute(p1, (a[0], jour))),
        "MongoDB": lambda a: list(db.essai_flux.find({"src_ip": a[0]}, proj).sort("ts", -1).limit(100))}, ESSAIS),
    "R2 flux d'une IP sur 1 h": ("Cassandra", lambda: (str(g.choice(ips)), *heure()), {
        "Cassandra": lambda a: list(cass.execute(p2, (a[0], jour, a[1], a[2]))),
        "MongoDB": lambda a: list(db.essai_flux.find({"src_ip": a[0], "ts": {"$gte": a[1], "$lt": a[2]}}, proj).sort("ts", -1))}, 40),
    "R4 10 IP en liste noire": ("Redis", lambda: [str(x) for x in g.choice(noires, 5)] + [f"198.51.100.{i}" for i in g.integers(0, 255, 5)], {
        "Redis": lambda a: r.smismember("essai:noire", a),
        "MongoDB": lambda a: list(db.essai_noire.find({"_id": {"$in": a}}))}, ESSAIS),
    "R5 incrementer un compteur": ("Redis", lambda: (f"c{g.integers(0, 50)}",), {
        "Redis": lambda a: r.incr("essai:" + a[0]),
        "MongoDB": lambda a: db.essai_compteur.update_one({"_id": a[0]}, {"$inc": {"n": 1}}, upsert=True)}, ESSAIS),
    "R6 plus court chemin (4 sauts max)": ("Neo4j", lambda: tuple(str(x) for x in g.choice(internes, 2, replace=False)), {
        "Neo4j": r6_neo, "MongoDB": r6_mongo}, 40),
}
for nom, (spec, tirer, fns, n) in PLAN.items():
    for a in [tirer() for _ in range(20)]:
        for f in fns.values():
            f(a)
    mes = {b: [] for b in fns}
    for s in range(SERIES):
        args = [tirer() for _ in range(n)]
        for b in (list(fns) if s % 2 else list(fns)[::-1]):
            t = []
            for a in args:
                t0 = time.perf_counter()
                fns[b](a)
                t.append(1000 * (time.perf_counter() - t0))
            mes[b].append([float(np.percentile(t, 50)), float(np.percentile(t, 95))])
    res["lectures_ms"][nom] = {"specialisee": spec, **{b: {
        "p50": [float(np.mean([x[0] for x in v])), float(np.std([x[0] for x in v], ddof=1))],
        "p95": [float(np.mean([x[1] for x in v])), float(np.std([x[1] for x in v], ddof=1))]} for b, v in mes.items()}}
    print(nom, res["lectures_ms"][nom], flush=True)
    enregistrer("qr3", res)

# les deux moteurs doivent donner la meme longueur de chemin
for _ in range(30):
    a = tuple(str(x) for x in g.choice(internes, 2, replace=False))
    n4 = r6_neo(a)
    assert (n4["l"] if n4 else None) == r6_mongo(a), a
# nettoyage des donnees d'essai
cass.execute("DROP TABLE essai_flux")
for c_ in ("essai_flux", "essai_aretes", "essai_noire", "essai_compteur"):
    db[c_].drop()
sess.run("MATCH (n:Essai) DETACH DELETE n").consume()
r.delete("essai:noire", *[f"essai:c{i}" for i in range(50)])
