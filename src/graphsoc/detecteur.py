"""Assemble les trois couches de detection : renseignement (Redis), regles, modele."""
import joblib
import numpy as np
import pandas as pd

from graphsoc import config as c, regles
from graphsoc.etat_graphe import VARS_G, VARS_T, EtatGraphe
from graphsoc.referentiel import NORMAL, est_interne

COL_ETAT = {n: i for i, n in enumerate(VARS_T + VARS_G)}


def echec_connexion(df: pd.DataFrame) -> np.ndarray:
    """Connexion sans reponse utile : aucun octet de donnees recu de la cible."""
    return (df.octets_retour.to_numpy() == 0) & (df.protocole.to_numpy() == 6)


def variables_etat(etat: EtatGraphe, df: pd.DataFrame) -> np.ndarray:
    """df doit etre trie par date de fin de flux (colonne fin_s)."""
    return etat.observer_lot(df.fin_s.tolist(), df.src_ip.tolist(), df.dst_ip.tolist(),
                             df.dst_port.tolist(), (df.octets_aller + df.octets_retour).tolist(),
                             echec_connexion(df).tolist())


class Detecteur:
    def __init__(self, chemin=None, redis=None):
        m = joblib.load(chemin or c.MODELES / "detecteur.joblib")
        self.modele, self.vars_flux, self.classes = m["modele"], m["vars_flux"], np.array(m["classes"])
        self.seuil = m["seuil"]
        self.i_normal = int(np.where(self.classes == NORMAL)[0][0])
        self.etat, self.redis = EtatGraphe(), redis
        self._expl = None

    def noires(self, df: pd.DataFrame) -> np.ndarray:
        """Chaque IP du lot est cherchee dans la liste noire Redis, en un seul aller-retour."""
        ips = pd.unique(pd.concat([df.src_ip, df.dst_ip]))
        trouvees = {ip for ip, v in zip(ips, self.redis.smismember("liste_noire", list(ips))) if v}
        return (df.src_ip.isin(trouvees) | df.dst_ip.isin(trouvees)).to_numpy()

    def traiter(self, df: pd.DataFrame) -> tuple[pd.DataFrame, np.ndarray]:
        E = variables_etat(self.etat, df)
        X = np.hstack([df[self.vars_flux].to_numpy(np.float32), E])
        P = self.modele.predict_proba(X)
        score = 1 - P[:, self.i_normal]
        sans_normal = P.copy()
        sans_normal[:, self.i_normal] = -1
        par_modele = score >= self.seuil
        si = df.src_ip.map(est_interne).to_numpy(bool)
        di = df.dst_ip.map(est_interne).to_numpy(bool)
        r = regles.appliquer(E, COL_ETAT, si, di, df.dst_port)
        noire = self.noires(df) if self.redis is not None else np.zeros(len(df), bool)
        fam = np.where(par_modele, self.classes[sans_normal.argmax(1)],
                       np.where(r != "", r, np.where(noire, "LISTE_NOIRE", NORMAL)))
        # coherence : une decouverte interne vise, par definition, une machine interne
        hors_sujet = (fam == "SCAN_INTERNE") & ~di
        fam = np.where(hors_sujet, np.where(noire, "LISTE_NOIRE", NORMAL), fam)
        par_modele &= ~hors_sujet
        return df.assign(score=score, par_modele=par_modele, par_regle=r != "", par_cti=noire,
                         famille_predite=fam, src_interne=si, dst_interne=di, ligne=np.arange(len(df))), X

    def expliquer(self, x: np.ndarray, famille: str, k: int = 5) -> list:
        """Les k variables qui ont le plus pousse la decision (valeurs SHAP)."""
        if famille not in self.classes:
            return []
        if self._expl is None:
            import shap
            self._expl = shap.TreeExplainer(self.modele)
        s = np.asarray(self._expl.shap_values(x.reshape(1, -1), check_additivity=False))[0]
        s = s[:, list(self.classes).index(famille)]
        noms = self.vars_flux + VARS_T + VARS_G
        return [{"variable": noms[i], "valeur": float(x[i]), "poids": round(float(s[i]), 4)}
                for i in np.argsort(-s)[:k]]
