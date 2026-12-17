"""Ecriture d'un micro-lot dans les quatre bases, chacune pour le besoin qu'elle sert le mieux."""
import datetime as dt
import hashlib
import json
import time

import pandas as pd
from pymongo import UpdateOne

from graphsoc.referentiel import FAMILLES, NORMAL

CONCURRENCE = 16        # lots Cassandra en vol ; au-dela, la connexion sature
PAS_ALERTE = "5min"     # une alerte par (source, cible, famille) et par tranche de 5 minutes

INSERT_FLUX = """INSERT INTO flux_par_source (src_ip, jour, ts, flux_id, src_port, dst_ip, dst_port,
 protocole, duree_us, octets_aller, octets_retour, paquets_aller, paquets_retour,
 famille_predite, score, etiquette) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)"""
MAJ_ACTIVITE = ("UPDATE activite_par_minute SET flux = flux + ?, octets = octets + ? "
                "WHERE jour=? AND minute=? AND famille=?")


# ------------------------------------------------------------------ Cassandra
class Cassandra:
    def __init__(self, session, taille_lot: int = 100):
        self.s, self.taille = session, taille_lot
        self.insert, self.activite = session.prepare(INSERT_FLUX), session.prepare(MAJ_ACTIVITE)

    def ecrire(self, df: pd.DataFrame) -> None:
        """Lots non journalises d'une seule partition (src_ip, jour), envoyes en parallele."""
        from cassandra.concurrent import execute_concurrent
        from cassandra.query import BatchStatement, BatchType
        jours = df.ts.dt.date
        cols = ["src_ip", "src_port", "dst_ip", "dst_port", "protocole", "duree_us", "octets_aller",
                "octets_retour", "paquets_aller", "paquets_retour", "famille_predite", "score", "etiquette"]
        lots, ouverts = [], {}
        for j, t, n, r in zip(jours, df.ts.tolist(), df.seq.tolist(),
                              zip(*(df[c].tolist() for c in cols))):
            cle = (r[0], j)
            lot = ouverts.get(cle)
            if lot is None or len(lot) >= self.taille:
                lot = ouverts[cle] = BatchStatement(BatchType.UNLOGGED)
                lots.append((lot, None))
            lot.add(self.insert, (r[0], j, t, n, *r[1:]))
        # une insertion peut etre rejouee sans creer de doublon (meme cle primaire)
        for essai in range(8):
            rep = execute_concurrent(self.s, lots, concurrency=CONCURRENCE, raise_on_first_error=False)
            echecs = [(l, r.result_or_exc) for l, r in zip(lots, rep) if not r.success]
            if not echecs:
                return
            time.sleep(0.1 * 2 ** essai)
            lots = [l for l, _ in echecs]
        raise echecs[0][1]

    def compter(self, df: pd.DataFrame) -> None:
        from cassandra.concurrent import execute_concurrent_with_args
        g = (df.assign(m=df.ts.dt.floor("min"), o=df.octets_aller + df.octets_retour)
             .groupby(["m", "famille_predite"]).agg(n=("o", "size"), o=("o", "sum")))
        execute_concurrent_with_args(self.s, self.activite, [
            (int(x.n), int(x.o), m.date(), m.to_pydatetime(), f) for (m, f), x in g.iterrows()])


# -------------------------------------------------------------------- alertes
def construire_alertes(df: pd.DataFrame) -> pd.DataFrame:
    """Regroupe les flux suspects : une ligne par (source, cible, famille, tranche de 5 minutes)."""
    s = df[df.famille_predite != NORMAL]
    if s.empty:
        return s
    s = s.assign(tranche=s.ts.dt.floor(PAS_ALERTE))
    g = s.groupby(["src_ip", "dst_ip", "famille_predite", "tranche"], sort=False)
    a = g.agg(premiere=("ts", "min"), derniere=("ts", "max"), nb_flux=("ts", "size"),
              score=("score", "max"), emis_le=("emis_le", "min"), ligne=("ligne", "first"),
              modele=("par_modele", "any"), regle=("par_regle", "any"), cti=("par_cti", "any"),
              vrais=("est_attaque", "sum"), ports=("dst_port", lambda p: sorted(set(p))[:20])).reset_index()
    a["cle"] = [hashlib.sha1(f"{x.src_ip}|{x.dst_ip}|{x.famille_predite}|{x.tranche}".encode()).hexdigest()[:16]
              for x in a.itertuples()]
    return a


def gravite(famille: str, nb_couches: int) -> int:
    return min(4, FAMILLES[famille][4] + (1 if nb_couches >= 2 else 0))


def ecrire_alertes(db, r, alertes: pd.DataFrame, explications: dict) -> int:
    """MongoDB (upsert) puis Redis Pub/Sub pour les nouvelles alertes ; renvoie le nombre de nouvelles."""
    if alertes.empty:
        return 0
    maintenant = time.time()
    ops, incidents = [], []
    for x in alertes.itertuples():
        couches = [n for n, v in (("modele", x.modele), ("regle", x.regle), ("cti", x.cti)) if v]
        lib, tech, nom, tac, _ = FAMILLES[x.famille_predite]
        g = gravite(x.famille_predite, len(couches))
        ops.append(UpdateOne({"_id": x.cle}, {
            "$setOnInsert": {"src_ip": x.src_ip, "dst_ip": x.dst_ip, "famille": x.famille_predite,
                             "libelle": lib, "technique": {"id": tech, "nom": nom, "tactique": tac},
                             "premiere": x.premiere.to_pydatetime(), "statut": "nouvelle",
                             "latence_ms": round(1000 * (maintenant - x.emis_le), 1),
                             "creee_le": dt.datetime.now(dt.timezone.utc),
                             "explication": explications.get(x.ligne, [])},
            "$max": {"derniere": x.derniere.to_pydatetime(), "score": float(x.score), "gravite": g},
            "$inc": {"nb_flux": int(x.nb_flux), "nb_flux_reellement_malveillants": int(x.vrais)},
            "$addToSet": {"couches": {"$each": couches}, "ports": {"$each": [int(p) for p in x.ports]}},
        }, upsert=True))
        incidents.append(UpdateOne({"_id": f"{x.src_ip}|{x.premiere.date()}"}, {
            "$setOnInsert": {"src_ip": x.src_ip, "statut": "ouvert"},
            "$min": {"premiere": x.premiere.to_pydatetime()},
            "$max": {"derniere": x.derniere.to_pydatetime(), "gravite": g},
            "$inc": {"nb_flux": int(x.nb_flux)},
            "$addToSet": {"tactiques": tac, "techniques": tech, "cibles": x.dst_ip},
        }, upsert=True))
    res = db.alertes.bulk_write(ops, ordered=False)
    db.incidents.bulk_write(incidents, ordered=False)
    nouvelles = sorted(res.upserted_ids)
    p = r.pipeline(transaction=False)
    for i in nouvelles:
        x = alertes.iloc[i]
        msg = {"id": x.cle, "src": x.src_ip, "dst": x.dst_ip, "famille": x.famille_predite,
               "ts": x.premiere.isoformat(), "score": round(float(x.score), 3)}
        p.publish("alertes", json.dumps(msg))
        p.lpush("alertes:recentes", json.dumps(msg))
        p.zincrby("top:sources", 1, x.src_ip)
    if nouvelles:
        p.ltrim("alertes:recentes", 0, 199)
    p.execute()
    return len(nouvelles)


# --------------------------------------------------------------------- graphe
CYPHER_ARETES = """
UNWIND $l AS x
MERGE (a:Hote {ip: x.s}) ON CREATE SET a.interne = x.si, a.criticite = 'inconnue'
MERGE (b:Hote {ip: x.d}) ON CREATE SET b.interne = x.di, b.criticite = 'inconnue'
MERGE (a)-[r:CONNECTE]->(b)
  ON CREATE SET r.premiere = x.t0, r.flux = 0, r.octets = 0, r.suspects = 0
SET r.derniere = x.t1, r.flux = r.flux + x.n, r.octets = r.octets + x.o, r.suspects = r.suspects + x.k"""
CYPHER_SERVICES = """
UNWIND $l AS x
MATCH (b:Hote {ip: x.d})
MERGE (s:Service {id: x.d + ':' + toString(x.p)}) ON CREATE SET s.port = x.p
MERGE (b)-[:EXPOSE]->(s)"""
CYPHER_ALERTES = """
UNWIND $l AS x
MATCH (a:Hote {ip: x.s}) MATCH (b:Hote {ip: x.d}) MATCH (t:Technique {id: x.tech})
MERGE (al:Alerte {id: x.id}) ON CREATE SET al.famille = x.f, al.ts = x.ts, al.gravite = x.g
MERGE (al)-[:SOURCE]->(a) MERGE (al)-[:CIBLE]->(b) MERGE (al)-[:UTILISE]->(t)"""


class EcrivainGraphe:
    """Mise a jour asynchrone de Neo4j (coherence a terme).

    Les micro-lots s'accumulent pendant qu'une ecriture est en cours, puis partent ensemble. L'alerte et le
    journal n'attendent jamais le graphe ; en cas d'arret brutal, il se reconstruit depuis Cassandra.
    """

    def __init__(self, session):
        from concurrent.futures import ThreadPoolExecutor
        self.session, self.pool = session, ThreadPoolExecutor(1)
        self.attente, self.encours, self.duree_s = [], None, 0.0

    def ajouter(self, df: pd.DataFrame, alertes: pd.DataFrame) -> None:
        self.attente.append((df[["src_ip", "dst_ip", "src_interne", "dst_interne", "octets_aller", "octets_retour",
                                 "paquets_retour", "dst_port", "famille_predite", "ts"]], alertes))
        if self.encours is None or self.encours.done():
            if self.encours is not None:
                self.encours.result()          # fait remonter une eventuelle erreur
            lot, self.attente = self.attente, []
            self.encours = self.pool.submit(self._ecrire, lot)

    def _ecrire(self, lot: list) -> None:
        t = time.time()
        ecrire_graphe(self.session, pd.concat([d for d, _ in lot]), pd.concat([a for _, a in lot]))
        self.duree_s = time.time() - t

    def vider(self) -> None:
        """Attend que tout soit ecrit (appele quand le trafic s'arrete)."""
        while self.encours is not None:
            self.encours.result()
            self.encours = None
            if self.attente:
                lot, self.attente = self.attente, []
                self.encours = self.pool.submit(self._ecrire, lot)


def ecrire_graphe(session, df: pd.DataFrame, alertes: pd.DataFrame) -> None:
    g = (df.assign(o=df.octets_aller + df.octets_retour, k=(df.famille_predite != NORMAL).astype(int))
         .groupby(["src_ip", "dst_ip", "src_interne", "dst_interne"])
         .agg(n=("o", "size"), o=("o", "sum"), k=("k", "sum"), t0=("ts", "min"), t1=("ts", "max")).reset_index())
    session.run(CYPHER_ARETES, l=[dict(
        s=x.src_ip, d=x.dst_ip, si=bool(x.src_interne), di=bool(x.dst_interne), n=int(x.n), o=int(x.o),
        k=int(x.k), t0=x.t0.to_pydatetime(), t1=x.t1.to_pydatetime()) for x in g.itertuples()]).consume()
    # services des machines internes : uniquement les ports qui ont repondu
    ok = df[df.dst_interne & (df.paquets_retour > 1) & (df.octets_retour > 0) & (df.dst_port < 10000)]
    serv = ok[["dst_ip", "dst_port"]].drop_duplicates()
    if len(serv):
        session.run(CYPHER_SERVICES, l=[dict(d=x.dst_ip, p=int(x.dst_port)) for x in serv.itertuples()]).consume()
    if len(alertes):
        session.run(CYPHER_ALERTES, l=[dict(
            id=x.cle, s=x.src_ip, d=x.dst_ip, f=x.famille_predite,
            tech=FAMILLES[x.famille_predite][1], ts=x.premiere.to_pydatetime(),
            g=gravite(x.famille_predite, int(x.modele) + int(x.regle) + int(x.cti)))
            for x in alertes.drop_duplicates("cle").itertuples()]).consume()
