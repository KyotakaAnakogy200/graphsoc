"""Connexions aux services (une fonction par service)."""
from graphsoc import config as c


def mongo():
    from pymongo import MongoClient
    return MongoClient(c.MONGO_URL, username=c.MONGO_UTIL, password=c.MONGO_MDP,
                       serverSelectionTimeoutMS=10000)["graphsoc"]


def redis():
    import redis as r
    return r.Redis(host=c.REDIS_HOTE, port=c.REDIS_PORT, password=c.REDIS_MDP, decode_responses=True)


def neo4j():
    from neo4j import GraphDatabase
    return GraphDatabase.driver(c.NEO4J_URL, auth=(c.NEO4J_UTIL, c.NEO4J_MDP),
                                notifications_min_severity="OFF")


def cassandra(keyspace="graphsoc", utilisateur=None, mdp=None):
    from cassandra.auth import PlainTextAuthProvider
    from cassandra.cluster import EXEC_PROFILE_DEFAULT, Cluster, ExecutionProfile
    from cassandra.policies import DCAwareRoundRobinPolicy
    auth = PlainTextAuthProvider(utilisateur or c.CASSANDRA_UTIL, mdp or c.CASSANDRA_MDP)
    profil = ExecutionProfile(DCAwareRoundRobinPolicy(local_dc="datacenter1"), request_timeout=30)
    grappe = Cluster([c.CASSANDRA_HOTE], port=c.CASSANDRA_PORT, auth_provider=auth, protocol_version=5,
                     execution_profiles={EXEC_PROFILE_DEFAULT: profil}, connect_timeout=20)
    return grappe.connect(keyspace)


def hdfs():
    """Systeme de fichiers HDFS vu par Python (protocole WebHDFS)."""
    import fsspec
    return fsspec.filesystem("webhdfs", host=c.HDFS_HOTE, port=9870, user="spark")


def spark(nom: str, coeurs: int = 4, memoire: str = "2g"):
    from pyspark.sql import SparkSession
    return (SparkSession.builder.appName(nom).master(f"local[{coeurs}]")
            .config("spark.driver.memory", memoire)
            .config("spark.driver.extraJavaOptions", "-XX:+UseParallelGC -XX:ParallelGCThreads=2")
            .config("spark.sql.shuffle.partitions", coeurs * 2)
            .config("spark.sql.session.timeZone", "UTC")
            .config("spark.sql.execution.arrow.pyspark.enabled", "true")
            .config("spark.ui.showConsoleProgress", "false")
            .config("spark.hadoop.dfs.client.use.datanode.hostname", "true")
            .config("spark.hadoop.dfs.replication", "1")
            .getOrCreate())
