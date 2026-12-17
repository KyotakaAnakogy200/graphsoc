"""Modele en etoile pour Power BI : MongoDB -> CSV (resultats/etoile), separateur « ; », UTF-8.

  python3 -m graphsoc.etoile
"""
import pandas as pd

from graphsoc import bases, config as c
from graphsoc.referentiel import FAMILLES, GRAVITES, est_interne


def main() -> None:
    a = pd.DataFrame(list(bases.mongo().alertes.find({}, {"explication": 0, "ports": 0})))
    if a.empty:
        raise SystemExit("aucune alerte : rejouez d'abord du trafic")
    d = c.RESULTATS / "etoile"
    d.mkdir(exist_ok=True)

    fam = list(FAMILLES)
    attaque = pd.DataFrame([{"id_attaque": i, "famille": k, "libelle": v[0], "technique": v[1], "nom_technique": v[2],
                             "tactique": v[3]} for i, (k, v) in enumerate(FAMILLES.items())])
    ips = sorted(set(a.src_ip) | set(a.dst_ip))
    hote = pd.DataFrame({"id_hote": range(len(ips)), "ip": ips, "zone": ["interne" if est_interne(i) else "externe" for i in ips]})
    with bases.neo4j() as n, n.session() as s:
        noms = {r["ip"]: (r["nom"], r["crit"]) for r in s.run("MATCH (h:Hote) WHERE h.nom IS NOT NULL RETURN h.ip AS ip, h.nom AS nom, h.criticite AS crit")}
    hote["nom"] = [noms.get(i, (i, ""))[0] for i in ips]
    hote["criticite"] = [noms.get(i, ("", "inconnue"))[1] for i in ips]
    h = a.premiere.dt.floor("h")
    temps = pd.DataFrame({"date_heure": sorted(h.unique())})
    temps["id_temps"] = temps.date_heure.dt.strftime("%Y%m%d%H").astype(int)
    temps["date"], temps["heure"] = temps.date_heure.dt.date, temps.date_heure.dt.hour
    temps["jour_semaine"] = temps.date_heure.dt.dayofweek.map(dict(enumerate(["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"])))
    rang = dict(zip(ips, range(len(ips))))
    fait = pd.DataFrame({
        "id_alerte": a._id, "id_temps": h.dt.strftime("%Y%m%d%H").astype(int), "id_source": a.src_ip.map(rang),
        "id_cible": a.dst_ip.map(rang), "id_attaque": a.famille.map(fam.index), "id_gravite": a.gravite,
        "nb_flux": a.nb_flux, "score": a.score.round(4), "latence_ms": a.latence_ms,
        "fausse_alerte": (a.nb_flux_reellement_malveillants == 0).astype(int),
        **{f"couche_{x}": a.couches.map(lambda l, x=x: int(x in l)) for x in ("modele", "regle", "cti")}, "statut": a.statut})
    grav = pd.DataFrame({"id_gravite": list(GRAVITES), "gravite": list(GRAVITES.values())})
    for nom, t in (("fait_alertes", fait), ("dim_temps", temps), ("dim_hote", hote), ("dim_attaque", attaque), ("dim_gravite", grav)):
        t.to_csv(d / f"{nom}.csv", index=False, sep=";", encoding="utf-8-sig")
        print(nom, len(t))


if __name__ == "__main__":
    main()
