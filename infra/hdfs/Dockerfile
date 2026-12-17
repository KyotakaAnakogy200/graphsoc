# HDFS 3.4.1 sur un seul noeud (NameNode + DataNode), a partir du paquet officiel Apache
FROM spark:4.0.1-scala2.13-java21-python3-r-ubuntu
USER root
ADD hadoop-3.4.1-lean.tar.gz /opt/
RUN mv /opt/hadoop-3.4.1 /opt/hadoop && rm -rf /opt/hadoop/share/doc \
 && mkdir -p /donnees && chown -R spark:spark /opt/hadoop /donnees
COPY core-site.xml hdfs-site.xml /opt/hadoop/etc/hadoop/
COPY demarrer.sh /demarrer.sh
ENV HADOOP_HOME=/opt/hadoop JAVA_HOME=/opt/java/openjdk PATH=/opt/hadoop/bin:/opt/java/openjdk/bin:/usr/bin:/bin
USER spark
ENTRYPOINT ["bash", "/demarrer.sh"]
