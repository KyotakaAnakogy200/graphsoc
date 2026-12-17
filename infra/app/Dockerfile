# Image applicative unique : Spark 4.0.1 + connecteur Kafka + bibliotheques Python
FROM spark:4.0.1-scala2.13-java21-python3-r-ubuntu
USER root
COPY requirements.txt /tmp/
# cache persistant et nouvelles tentatives : la construction reprend apres une coupure reseau
RUN --mount=type=cache,target=/root/.cache/pip \
    for i in 1 2 3 4 5 6 7 8 9 10; do \
      pip3 install --timeout 60 --retries 10 -r /tmp/requirements.txt && exit 0; sleep 5; \
    done; exit 1
COPY jars/*.jar /opt/spark/jars/
ENV PYTHONPATH=/projet/src:/opt/spark/python:/opt/spark/python/lib/py4j-0.10.9.9-src.zip \
    PATH=/opt/spark/bin:/usr/local/bin:/usr/bin:/bin:/opt/java/openjdk/bin \
    PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 HOME=/home/spark MPLCONFIGDIR=/tmp/mpl
RUN mkdir -p /home/spark /tmp/mpl && chown -R spark:spark /home/spark /tmp/mpl
USER spark
