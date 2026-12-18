"""Article scientifique au format IEEE : python scripts/build_article.py
Les nombres viennent directement des fichiers de resultats/ : rien n'est recopie a la main."""
import json
import pathlib
import shutil

import numpy as np
from ieee import Article

R = pathlib.Path(__file__).resolve().parent.parent
RES, FIG = R / "resultats", R / "resultats/figures/en"


def lire(n):
    return json.loads((RES / f"{n}.json").read_text(encoding="utf-8"))


A, B, C, D, E = (lire(f"qr1_{x}") for x in "abcde")
Q2, Q3, ERR, IDT, FIN, DEMO, REC, QUAL = (lire(x) for x in ("qr2", "qr3", "erreurs", "identite_attaquant", "modele_final", "demonstration", "recette", "qualite_cic_ids2017"))
MAR, MER, JEU, VEN = "2017-07-04", "2017-07-05", "2017-07-06", "2017-07-07"


def ms(v, d=3):
    return f"{v[0]:.{d}f}" + (f" ± {v[1]:.{d}f}" if v[1] else "")


def pc(x, d=1):
    return f"{100 * x:.{d}f}%"


def moy(l, *cles):
    v = []
    for r in l:
        for k in cles:
            r = r[k]
        v.append(r)
    return float(np.mean(v)), float(np.min(v)), float(np.max(v))


def rap(P, j, s, f):      # moyenne [min-max] du rappel a 1 % de FPR
    m, a, b = moy(P[j][s], "par_famille", f, "rappel")
    return f"{m:.2f}" if b - a < .005 else f"{m:.2f} [{a:.2f}–{b:.2f}]"


exec(compile((pathlib.Path(__file__).parent / "article_contenu.py").read_text(encoding="utf-8"), "article_contenu.py", "exec"))
d = R / "documents" / "article"
(d / "figures").mkdir(parents=True, exist_ok=True)
for f in FIG.glob("*.png"):
    shutil.copy(f, d / "figures" / f.name)
shutil.copy(R / "modeles/GraphSOC_Architecture_en.png", d / "figures")
shutil.copy(R / "resultats/captures/investigation.png", d / "figures")
a.enregistrer(R / "documents/Article IEEE GraphSOC LOUA Pépé Marcel.docx", d / "graphsoc.tex")
print("article ecrit :", a.nf, "figures,", a.nt, "tableaux")
