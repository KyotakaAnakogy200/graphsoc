#!/bin/bash
# Formate au premier demarrage, puis lance NameNode et DataNode ; l'arret de l'un arrete le conteneur
[ -d /donnees/nn/current ] || hdfs namenode -format -nonInteractive
# Java 17+ : WebHDFS (JAXB) a besoin d'acceder a java.lang
export HADOOP_OPTS="--add-opens=java.base/java.lang=ALL-UNNAMED"
export HDFS_NAMENODE_OPTS="-Xmx160m -XX:+UseSerialGC" HDFS_DATANODE_OPTS="-Xmx160m -XX:+UseSerialGC"
hdfs namenode & hdfs datanode &
trap 'kill $(jobs -p)' TERM INT
wait -n
