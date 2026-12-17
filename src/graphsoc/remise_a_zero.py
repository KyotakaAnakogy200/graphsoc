"""Vide les resultats de detection avant une demonstration. Les zones HDFS et la liste noire sont conservees."""
from graphsoc import bases, initialiser

if __name__ == "__main__":
    s, db, r = bases.cassandra(), bases.mongo(), bases.redis()
    for t in ("flux_par_source", "activite_par_minute"):
        s.execute(f"TRUNCATE {t}", timeout=60)
    for c in ("alertes", "incidents", "lots", "registre"):
        db[c].delete_many({})
    r.delete("alertes:recentes", "top:sources", "compteur:flux", "compteur:suspects", "dernier:lot")
    with bases.neo4j() as d, d.session() as n:
        n.run("MATCH (x) WHERE x:Hote OR x:Service OR x:Alerte CALL (x) { DETACH DELETE x } IN TRANSACTIONS OF 2000 ROWS").consume()
    initialiser.neo4j()
    print("remise a zero terminee ; relancez le service streaming pour vider aussi sa fenetre glissante")
