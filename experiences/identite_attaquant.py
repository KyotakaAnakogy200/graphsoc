"""Temoin : une regle triviale « la source est 172.16.0.1 » suffit-elle ?  (aucun apprentissage)"""
import pandas as pd
from commun import enregistrer

from graphsoc import config as c

r = {}
for f in sorted((c.RACINE / "donnees/gold/cic_ids2017").glob("*.parquet")):
    d = pd.read_parquet(f, columns=["src_ip", "est_attaque", "tentative", "famille"])
    d = d[~d.tentative]
    x, att = d[d.src_ip == "172.16.0.1"], d[d.est_attaque == 1]
    r[f.stem] = {"flux_attaquant": len(x), "dont_attaque": int(x.est_attaque.sum()), "attaques": len(att),
                 "part_des_attaques": float((att.src_ip == "172.16.0.1").mean()) if len(att) else None,
                 "autres_sources": {f"{a}|{b}": int(n) for (a, b), n in
                                    att[att.src_ip != "172.16.0.1"].groupby(["famille", "src_ip"]).size().items()}}
    print(f.stem, r[f.stem])
enregistrer("identite_attaquant", r)
