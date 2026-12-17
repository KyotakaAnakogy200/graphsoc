"""Collecteur de renseignement (CTI) : flux publics et API -> Kafka -> MongoDB (STIX 2.1) et Redis.

Sans cle : Feodo Tracker (abuse.ch), Emerging Threats, blocklist.de.
Avec cle dans .env : AbuseIPDB et AlienVault OTX.
Aucune adresse du projet n'est envoyee a ces services : on telecharge leurs listes.
"""
import ipaddress
import json
import time

import requests
import stix2
from pymongo import UpdateOne

from graphsoc import bases, config as c

LIMITE = 5000     # indicateurs conserves par source


def _ips(texte: str):
    for l in texte.splitlines():
        l = l.split("#")[0].strip()
        try:
            if l and ipaddress.ip_address(l).is_global:
                yield l
        except ValueError:
            continue


def _get(url, **k):
    r = requests.get(url, timeout=60, headers={"User-Agent": "Mozilla/5.0", **k.pop("entetes", {})}, **k)
    r.raise_for_status()
    return r


def collecter():
    """Renvoie (source, ip, confiance sur 100)."""
    publiques = [
        ("feodo_tracker", "https://feodotracker.abuse.ch/downloads/ipblocklist.txt", 95),
        ("emerging_threats", "https://rules.emergingthreats.net/blockrules/compromised-ips.txt", 80),
        ("blocklist_de_ssh", "https://lists.blocklist.de/lists/ssh.txt", 75),
    ]
    for nom, url, conf in publiques:
        try:
            ips = list(_ips(_get(url).text))[:LIMITE]
            print(f"{nom:20s} {len(ips)} IP")
            yield from ((nom, ip, conf) for ip in ips)
        except requests.RequestException as err:
            print(f"{nom:20s} indisponible ({type(err).__name__})")
    if c.ABUSEIPDB_CLE:
        d = _get("https://api.abuseipdb.com/api/v2/blacklist", params={"confidenceMinimum": 90, "limit": LIMITE},
                 entetes={"Key": c.ABUSEIPDB_CLE, "Accept": "application/json"}).json()["data"]
        yield from (("abuseipdb", x["ipAddress"], x["abuseConfidenceScore"]) for x in d)
    if c.OTX_CLE:
        d = _get("https://otx.alienvault.com/api/v1/indicators/export", params={"types": "IPv4", "limit": LIMITE},
                 entetes={"X-OTX-API-KEY": c.OTX_CLE}).json()["results"]
        yield from (("otx", x["indicator"], 70) for x in d)


def en_stix(source: str, ip: str, confiance: int) -> dict:
    ver = ipaddress.ip_address(ip).version
    ind = stix2.Indicator(name=f"IP malveillante {ip}", pattern_type="stix", labels=[source],
                          pattern=f"[ipv{ver}-addr:value = '{ip}']", confidence=confiance,
                          indicator_types=["malicious-activity"], valid_from=stix2.utils.get_timestamp())
    return json.loads(ind.serialize())


def main():
    from confluent_kafka import Consumer, Producer
    iocs = list(collecter())
    p = Producer({"bootstrap.servers": c.KAFKA, "linger.ms": 20})
    campagne = str(int(time.time()))
    for i, (s, ip, conf) in enumerate(iocs):
        p.produce(c.SUJET_CTI, json.dumps({"source": s, "ip": ip, "confiance": conf}), key=campagne)
        if i % 1000 == 0:
            p.poll(0)
    p.flush(60)

    k = Consumer({"bootstrap.servers": c.KAFKA, "group.id": "collecteur-cti", "auto.offset.reset": "earliest",
                  "enable.auto.commit": False})
    k.subscribe([c.SUJET_CTI])
    db, r, recus, vides = bases.mongo(), bases.redis(), 0, 0
    while vides < 5:
        msgs = [m for m in k.consume(1000, timeout=3) if not m.error()]
        vides = 0 if msgs else vides + 1
        ops, tuyau = [], r.pipeline(transaction=False)
        for m in msgs:
            x = json.loads(m.value())
            stix = en_stix(x["source"], x["ip"], x["confiance"])
            ops.append(UpdateOne({"_id": x["ip"]}, {
                "$set": {"valeur": x["ip"], f"stix.{x['source']}": stix},
                "$max": {"confiance": x["confiance"]}, "$addToSet": {"sources": x["source"]}}, upsert=True))
            tuyau.sadd("liste_noire", x["ip"])
            tuyau.hset(f"reputation:{x['ip']}", mapping={"confiance": x["confiance"], "source": x["source"]})
            tuyau.expire(f"reputation:{x['ip']}", 86400)
        if ops:
            db.ioc.bulk_write(ops, ordered=False)
            tuyau.execute()
            k.commit(message=msgs[-1], asynchronous=False)      # sujet a une seule partition
            recus += len(ops)
    k.close()
    print(f"{recus} messages traites ; liste noire Redis : {r.scard('liste_noire')} IP ; "
          f"IOC MongoDB : {db.ioc.estimated_document_count()}")


if __name__ == "__main__":
    main()
