"""Telecharge les connecteurs Spark (non versionnes) : python infra/app/telecharger_jars.py"""
import urllib.request
from pathlib import Path

M = "https://repo1.maven.org/maven2"
JARS = [
    "org/apache/spark/spark-sql-kafka-0-10_2.13/4.0.1/spark-sql-kafka-0-10_2.13-4.0.1.jar",
    "org/apache/spark/spark-token-provider-kafka-0-10_2.13/4.0.1/spark-token-provider-kafka-0-10_2.13-4.0.1.jar",
    "org/apache/kafka/kafka-clients/3.9.1/kafka-clients-3.9.1.jar",
    "org/apache/commons/commons-pool2/2.12.0/commons-pool2-2.12.0.jar",
]
d = Path(__file__).parent / "jars"
d.mkdir(exist_ok=True)
for j in JARS:
    f = d / j.rsplit("/", 1)[1]
    if not f.exists():
        print("telechargement", f.name)
        urllib.request.urlretrieve(f"{M}/{j}", f)
