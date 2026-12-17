"""Chargement des donnees Gold et decoupages d'evaluation."""
import json

import numpy as np
import pandas as pd

from graphsoc import config as c
from graphsoc.etat_graphe import VARS_G, VARS_T
from graphsoc.referentiel import NORMAL

VARS_F = json.loads((c.RESULTATS / "qualite_cic_ids2017.json").read_text(encoding="utf-8"))["variables_flux"]
JEUX = {"F": VARS_F, "F+T": VARS_F + VARS_T, "F+G": VARS_F + VARS_G, "F+T+G": VARS_F + VARS_T + VARS_G}
CLASSES = [NORMAL, "DOS", "DDOS", "SCAN", "SCAN_INTERNE", "FORCE_BRUTE", "EXPLOIT", "BOTNET", "INFILTRATION"]
COUPURE = 0.6


def charger(jeu="cic_ids2017", tentatives=False) -> pd.DataFrame:
    """Les flux « Attempted » (attaque sans effet, etiquette ambigue) servent a l'etat du graphe,
    mais sont exclus de l'entrainement et du test."""
    cols = ["seq", "fin_s", "famille", "etiquette", "tentative", "est_attaque", *JEUX["F+T+G"]]
    morceaux = []
    for f in sorted((c.RACINE / "donnees/gold" / jeu).glob("*.parquet")):
        d = pd.read_parquet(f, columns=cols)
        d["jour"] = f.stem
        for v in JEUX["F+T+G"]:
            d[v] = d[v].astype(np.float32)
        morceaux.append(d if tentatives else d[~d.tentative])
    return pd.concat(morceaux, ignore_index=True)


def coupe_chronologique(df: pd.DataFrame) -> np.ndarray:
    """Protocole A. Vrai = entrainement : les 60 % premiers flux de chaque etiquette, chaque jour."""
    rang = df.sort_values("fin_s", kind="stable").groupby(["jour", "etiquette"]).cumcount().sort_index()
    taille = df.groupby(["jour", "etiquette"])["seq"].transform("size")
    return ((rang + 1) <= COUPURE * taille).to_numpy()


def sous_echantillon(y: np.ndarray, maxi: int, graine: int) -> np.ndarray:
    """Au plus `maxi` flux par classe : les classes massives ne noient plus les classes rares."""
    g = np.random.default_rng(graine)
    idx = [g.choice(i, maxi, replace=False) if len(i := np.flatnonzero(y == k)) > maxi else i for k in np.unique(y)]
    return np.sort(np.concatenate(idx))


def poids(y: np.ndarray) -> np.ndarray:
    """Ponderation adoucie (racine de l'inverse de la frequence)."""
    u, inv, n = np.unique(y, return_inverse=True, return_counts=True)
    w = np.sqrt(len(y) / (len(u) * n))
    return w[inv]


def enregistrer(nom: str, d) -> None:
    (c.RESULTATS / f"{nom}.json").write_text(json.dumps(d, indent=1, ensure_ascii=False, default=float),
                                             encoding="utf-8")
