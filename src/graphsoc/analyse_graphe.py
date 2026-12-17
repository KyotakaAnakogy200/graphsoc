"""Analyse du graphe d'attaque dans Neo4j avec Graph Data Science (GDS)."""
from graphsoc import bases

# Un chemin n'est retenu que si chaque relation porte du trafic suspect et que les dates se suivent :
# l'attaquant ne peut pas utiliser un relais avant de l'avoir atteint.
CHEMINS = """
MATCH p = (x:Hote {interne: false})-[r:CONNECTE*1..4]->(h:Hote {interne: true})
WHERE all(e IN r WHERE e.suspects > 0)
  AND all(i IN range(0, size(r) - 2) WHERE r[i].premiere <= r[i + 1].derniere)
  AND all(n IN nodes(p)[1..] WHERE n.interne)
  AND ($cible IS NULL OR h.ip = $cible)
RETURN [n IN nodes(p) | n.ip] AS hotes, [e IN r | e.suspects] AS flux_suspects,
       h.criticite AS criticite, length(p) AS sauts
ORDER BY sauts DESC, reduce(s = 0, e IN r | s + e.suspects) DESC LIMIT $limite"""

RAYON = """
MATCH (s:Hote {ip: $ip})-[r:CONNECTE]->(v:Hote) WHERE r.suspects > 0
RETURN count(v) AS machines, sum(r.suspects) AS flux_suspects,
       sum(CASE v.criticite WHEN 'haute' THEN 1 ELSE 0 END) AS critiques"""


def calculer(session) -> dict:
    """Ecrit pagerank, intermediarite et communaute sur chaque hote."""
    session.run("CALL gds.graph.drop('soc', false) YIELD graphName RETURN graphName").consume()
    n = session.run("MATCH (a:Hote)-[r:CONNECTE]->(b:Hote) RETURN gds.graph.project('soc', a, b, "
                    "{relationshipProperties: r {.flux}}) AS g").single()["g"]
    for algo, prop in (("pageRank", "pagerank"), ("betweenness", "intermediarite"), ("louvain", "communaute")):
        session.run(f"CALL gds.{algo}.write('soc', {{writeProperty: '{prop}'}}) YIELD computeMillis "
                    "RETURN computeMillis").consume()
    session.run("CALL gds.graph.drop('soc') YIELD graphName RETURN graphName").consume()
    return {"hotes": n["nodeCount"], "relations": n["relationshipCount"]}


def chemins(session, cible=None, limite=20) -> list[dict]:
    return session.run(CHEMINS, cible=cible, limite=limite).data()


if __name__ == "__main__":
    with bases.neo4j() as d, d.session() as s:
        print(calculer(s))
        for x in chemins(s):
            print(" -> ".join(x["hotes"]), x["flux_suspects"], x["criticite"])
        print(s.run(RAYON, ip="192.168.10.8").data())
