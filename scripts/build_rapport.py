"""Rapport de realisation GraphSOC : python scripts/build_rapport.py (chiffres lus dans resultats/)."""
import json
import pathlib

import numpy as np
from gabarit import code, figure, para, produire, puces, saut_page, tableau, titre1, titre2

R = pathlib.Path(__file__).resolve().parent.parent
RES, FIG, CAP = R / "resultats", R / "resultats/figures/fr", R / "resultats/captures"


def lire(n):
    p = RES / f"{n}.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


A, B, C, D, E = (lire(f"qr1_{x}") for x in "abcde")
Q2, Q3, ERR, IDT, FIN, DEMO, REC, QUAL = (lire(x) for x in ("qr2", "qr3", "erreurs", "identite_attaquant", "modele_final", "demonstration", "recette", "qualite_cic_ids2017"))
QU = lire("qualite_unsw_nb15")
MAR, MER, JEU, VEN = "2017-07-04", "2017-07-05", "2017-07-06", "2017-07-07"
HGB, RF, LR = "gradient boosting", "foret aleatoire", "regression logistique"


def f(x, d=2):
    return f"{x:,.{d}f}".replace(",", " ").replace(".", ",")


def n(x):
    return f"{int(x):,}".replace(",", " ")


def pc(x, d=1):
    return f(100 * x, d) + " %"


def moy(l, *cles):
    v = []
    for r in l:
        for k in cles:
            r = r[k]
        v.append(r)
    return float(np.mean(v)), float(np.min(v)), float(np.max(v))


def rap(P, j, s, fam):
    m, a, b = moy(P[j][s], "par_famille", fam, "rappel")
    return f(m) if b - a < .005 else f"{f(m)} [{f(a)}–{f(b)}]"


def sortie(nom, maxi=14):
    return (RES / "sorties" / f"{nom}.txt").read_text(encoding="utf-8").splitlines()[:maxi]


def gA(m, s):
    return A["modeles"][f"{m}|{s}"]


exec(compile((pathlib.Path(__file__).parent / "rapport_contenu.py").read_text(encoding="utf-8"), "rapport_contenu.py", "exec"))
produire("Rapport de réalisation GraphSOC LOUA Pépé Marcel", "Rapport de réalisation")
