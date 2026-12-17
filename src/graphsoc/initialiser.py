"""Cree sujets Kafka, dossiers HDFS, schemas, index et comptes. Peut etre relance sans risque."""
import time

from graphsoc import bases, config as c
from graphsoc.referentiel import FAMILLES

# Machines decrites par les auteurs de CIC-IDS2017 : (nom, systeme, criticite)
INVENTAIRE = {
    "192.168.10.50": ("Serveur web", "Ubuntu 16", "haute"),
    "192.168.10.51": ("Serveur Ubuntu", "Ubuntu 12", "haute"),
    "192.168.10.3": ("Controleur de domaine et DNS", "Windows Server 2016", "haute"),
    "192.168.10.19": ("Poste Ubuntu 14.4", "Ubuntu 14.4", "moyenne"),
    "192.168.10.17": ("Poste Ubuntu 14.4", "Ubuntu 14.4", "moyenne"),
    "192.168.10.16": ("Poste Ubuntu 16.4", "Ubuntu 16.4", "moyenne"),
    "192.168.10.12": ("Poste Ubuntu 16.4", "Ubuntu 16.4", "moyenne"),
    "192.168.10.9": ("Poste Windows 7", "Windows 7 Pro", "moyenne"),
    "192.168.10.5": ("Poste Windows 8.1", "Windows 8.1", "moyenne"),
    "192.168.10.8": ("Poste Windows Vista", "Windows Vista", "moyenne"),
    "192.168.10.14": ("Poste Windows 10", "Windows 10 Pro", "moyenne"),
    "192.168.10.15": ("Poste Windows 10", "Windows 10", "moyenne"),
    "192.168.10.25": ("Poste MAC", "macOS", "moyenne"),
}


def kafka():
    from confluent_kafka.admin import AdminClient, NewTopic
    a = AdminClient({"bootstrap.servers": c.KAFKA})
    existants = a.list_topics(timeout=30).topics
    voulus = [NewTopic(n, num_partitions=p, replication_factor=1)
              for n, p in ((c.SUJET_FLUX, 3), (c.SUJET_CTI, 1)) if n not in existants]
    for f in (a.create_topics(voulus) if voulus else {}).values():
        f.result()


def hdfs():
    fs = bases.hdfs()
    for z in c.ZONES:
        fs.makedirs(f"/graphsoc/{z}", exist_ok=True)


def cassandra():
    from cassandra.cluster import NoHostAvailable
    try:
        s = bases.cassandra(keyspace=None)
    except NoHostAvailable:       # premiere fois : creer le compte applicatif, neutraliser le compte par defaut
        for essai in range(12):   # le compte par defaut apparait quelques secondes apres le port
            try:
                d = bases.cassandra(keyspace=None, utilisateur="cassandra", mdp="cassandra")
                break
            except NoHostAvailable:
                time.sleep(10)
        else:
            raise
        d.execute(f"CREATE ROLE IF NOT EXISTS {c.CASSANDRA_UTIL} WITH PASSWORD='{c.CASSANDRA_MDP}' "
                  "AND LOGIN=true AND SUPERUSER=true")
        s = bases.cassandra(keyspace=None)
        s.execute("ALTER ROLE cassandra WITH LOGIN=false AND SUPERUSER=false")
    texte = (c.RACINE / "infra/init/cassandra.cql").read_text(encoding="utf-8")
    sans_com = "\n".join(l for l in texte.splitlines() if not l.startswith("--"))
    for req in filter(str.strip, sans_com.split(";")):
        s.execute(req)


def mongo():
    db = bases.mongo()
    if "alertes" not in db.list_collection_names():
        db.create_collection("alertes", validator={"$jsonSchema": {
            "bsonType": "object",
            "required": ["src_ip", "dst_ip", "famille", "gravite", "technique", "premiere", "nb_flux"],
            "properties": {"gravite": {"enum": [1, 2, 3, 4]},
                           "statut": {"enum": ["nouvelle", "en_cours", "confirmee", "faux_positif"]}}}})
    db.alertes.create_index([("premiere", -1)])
    db.alertes.create_index([("src_ip", 1), ("premiere", -1)])
    db.alertes.create_index([("gravite", -1), ("premiere", -1)])
    db.incidents.create_index([("derniere", -1)])
    db.ioc.create_index("valeur")


def neo4j():
    with bases.neo4j() as d, d.session() as s:
        for req in (c.RACINE / "infra/init/neo4j.cypher").read_text(encoding="utf-8").split(";"):
            if req.strip():
                s.run(req).consume()
        s.run("UNWIND $h AS x MERGE (h:Hote {ip: x.ip}) SET h.interne = true, h.nom = x.nom, "
              "h.systeme = x.sys, h.criticite = x.crit",
              h=[dict(ip=i, nom=n, sys=y, crit=k) for i, (n, y, k) in INVENTAIRE.items()]).consume()
        s.run("UNWIND $t AS x MERGE (t:Technique {id: x.id}) SET t.nom = x.nom, t.tactique = x.tac",
              t=[dict(id=v[1], nom=v[2], tac=v[3]) for v in FAMILLES.values()]).consume()


if __name__ == "__main__":
    for etape in (kafka, hdfs, cassandra, mongo, neo4j):
        t = time.time()
        etape()
        print(f"{etape.__name__:10s} pret ({time.time() - t:.1f} s)")
    assert bases.redis().ping()
    print("redis      pret")
