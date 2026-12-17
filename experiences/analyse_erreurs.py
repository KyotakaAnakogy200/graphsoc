"""D'ou viennent les faux positifs du modele final ? (donnees de test du protocole A)"""
import joblib
import numpy as np
import pandas as pd
from commun import JEUX, charger, coupe_chronologique, enregistrer

from graphsoc import config as c
from graphsoc.referentiel import NORMAL

df = charger()
te = np.flatnonzero(~coupe_chronologique(df) & (df.famille == NORMAL).to_numpy())
m = joblib.load(c.MODELES / "detecteur.joblib")
P = m["modele"].predict_proba(df[JEUX["F+T+G"]].to_numpy(np.float32)[te])
cl = list(m["classes"])
score = 1 - P[:, cl.index(NORMAL)]
d = df.iloc[te][["jour", "seq", "fin_s"]].assign(score=score, famille=np.array(cl)[np.argmax(P, 1)])
fp = d[d.score >= m["seuil"]]
ident = pd.concat([pd.read_parquet(c.RACINE / f"donnees/gold/cic_ids2017/{j}.parquet",
                                   columns=["seq", "src_ip", "dst_ip", "dst_port"]).assign(jour=j)
                   for j in sorted(fp.jour.unique())])
fp = fp.merge(ident, on=["jour", "seq"])
att = pd.concat([pd.read_parquet(f, columns=["fin_s", "src_ip", "dst_ip", "est_attaque"]).query("est_attaque==1")
                 for f in sorted((c.RACINE / "donnees/gold/cic_ids2017").glob("*.parquet"))])
plages = {ip: np.sort(g.fin_s.to_numpy()) for ip, g in att.groupby("src_ip")}


def pres_attaque(ip, t):        # la source a-t-elle attaque dans les 5 minutes qui precedent ?
    p = plages.get(ip)
    if p is None:
        return False
    i = np.searchsorted(p, t, "right")
    return bool(i and t - p[i - 1] <= 300)


fp["source_en_attaque"] = [pres_attaque(i, t) for i, t in zip(fp.src_ip, fp.fin_s)]
r = {"faux_positifs": len(fp), "normaux_testes": len(te),
     "part_source_en_attaque": float(fp.source_en_attaque.mean()),
     "fpr_hors_machines_en_attaque": float((~fp.source_en_attaque).sum() / len(te)),
     "fpr_avec_contrainte_interne": float((~((fp.famille == "SCAN_INTERNE") & ~fp.dst_ip.str.startswith("192.168.10."))).sum() / len(te)),
     "par_famille": fp.famille.value_counts().to_dict(),
     "par_source": fp.src_ip.value_counts().head(8).to_dict(), "par_jour": fp.jour.value_counts().to_dict()}
print(r)
enregistrer("erreurs", r)
