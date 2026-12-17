"""Configuration lue dans les variables d'environnement (fichier .env a la racine)."""
import os
from pathlib import Path

RACINE = Path(os.environ.get("GRAPHSOC_RACINE", Path(__file__).resolve().parents[2]))


def _charger_env(chemin: Path) -> None:
    if not chemin.exists():
        return
    for ligne in chemin.read_text(encoding="utf-8").splitlines():
        ligne = ligne.strip()
        if ligne and not ligne.startswith("#") and "=" in ligne:
            cle, val = ligne.split("=", 1)
            os.environ.setdefault(cle.strip(), val.strip())


_charger_env(RACINE / ".env")
e = os.environ.get

KAFKA = e("KAFKA_BOOTSTRAP", "localhost:29092")
SUJET_FLUX = e("SUJET_FLUX", "flux.bruts")
SUJET_CTI = e("SUJET_CTI", "cti.ioc")
HDFS_HOTE = e("HDFS_HOTE", "localhost")
ZONES = ("bronze", "silver", "gold")
BRONZE, SILVER, GOLD = (f"hdfs://{HDFS_HOTE}:8020/graphsoc/{z}" for z in ZONES)

CASSANDRA_HOTE = e("CASSANDRA_HOTE", "127.0.0.1")
CASSANDRA_PORT = int(e("CASSANDRA_PORT", "9042"))
CASSANDRA_UTIL, CASSANDRA_MDP = e("CASSANDRA_UTIL", "graphsoc"), e("CASSANDRA_MDP", "")
MONGO_URL = e("MONGO_URL", "mongodb://127.0.0.1:27018")
MONGO_UTIL, MONGO_MDP = e("MONGO_UTIL", "graphsoc"), e("MONGO_MDP", "")
REDIS_HOTE, REDIS_PORT = e("REDIS_HOTE", "127.0.0.1"), int(e("REDIS_PORT", "6380"))
REDIS_MDP = e("REDIS_MDP", "")
NEO4J_URL = e("NEO4J_URL", "bolt://127.0.0.1:7688")
NEO4J_UTIL, NEO4J_MDP = e("NEO4J_UTIL", "neo4j"), e("NEO4J_MDP", "")

ABUSEIPDB_CLE, OTX_CLE = e("ABUSEIPDB_CLE", ""), e("OTX_CLE", "")

GRAINE = 42
RESULTATS = RACINE / "resultats"
MODELES = RACINE / "resultats" / "modeles"
