"""Figures de l'article et du rapport : python3 experiences/figures.py [fr|en]"""
import json
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from graphsoc import config as c

LG = sys.argv[1] if len(sys.argv) > 1 else "fr"
FR = LG == "fr"
OUT = c.RESULTATS / "figures" / LG
OUT.mkdir(parents=True, exist_ok=True)
BLEU, ORANGE, AQUA, GRIS, ENCRE, ENCRE2 = "#257de0", "#f47230", "#00b894", "#c9ced4", "#191919", "#666666"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 8, "axes.edgecolor": GRIS, "axes.labelcolor": ENCRE2,
                     "xtick.color": ENCRE2, "ytick.color": ENCRE, "axes.spines.top": False, "axes.spines.right": False,
                     "text.color": ENCRE, "legend.frameon": False, "figure.dpi": 100, "savefig.dpi": 300})
NOMS = {"fr": {"NORMAL": "Normal", "DOS": "DoS", "DDOS": "DDoS", "SCAN": "Balayage externe", "SCAN_INTERNE": "Découverte interne",
               "FORCE_BRUTE": "Force brute", "EXPLOIT": "Exploitation", "BOTNET": "Botnet", "INFILTRATION": "Infiltration"},
        "en": {"NORMAL": "Benign", "DOS": "DoS", "DDOS": "DDoS", "SCAN": "External scan", "SCAN_INTERNE": "Internal discovery",
               "FORCE_BRUTE": "Brute force", "EXPLOIT": "Exploitation", "BOTNET": "Botnet", "INFILTRATION": "Infiltration"}}[LG]
JEUX = ["F", "F+T", "F+G", "F+T+G"]


def tr(fr, en):
    return fr if FR else en


def lire(n):
    return json.loads((c.RESULTATS / f"{n}.json").read_text(encoding="utf-8"))


def garder(f, n):
    f.savefig(OUT / f"{n}.png", bbox_inches="tight", facecolor="white")
    plt.close(f)


def nombre(x, d=2):
    s = f"{x:.{d}f}"
    return s.replace(".", ",") if FR else s


def ponts(ax, lignes, a, b, noms, xl):
    """Deux points relies par ligne : avant / apres."""
    y = np.arange(len(lignes))[::-1]
    for yi, (va, vb) in zip(y, lignes):
        ax.plot([va, vb], [yi, yi], color=GRIS, lw=2, zorder=1, solid_capstyle="round")
    ax.scatter([l[0] for l in lignes], y, s=46, color=ORANGE, zorder=3, edgecolor="white", lw=1, label=a)
    ax.scatter([l[1] for l in lignes], y, s=46, color=BLEU, zorder=3, edgecolor="white", lw=1, label=b)
    for yi, (va, vb) in zip(y, lignes):
        g, d = sorted((va, vb))
        if d - g < .004:
            ax.text(d + .02, yi, nombre(d), va="center", fontsize=7, color=ENCRE2)
        else:
            ax.text(g - .02, yi, nombre(g), va="center", ha="right", fontsize=7, color=ENCRE2)
            ax.text(d + .02, yi, nombre(d), va="center", fontsize=7, color=ENCRE2)
    ax.set_yticks(y, noms)
    ax.set_xlim(-.13, 1.13)
    ax.set_xticks([0, .25, .5, .75, 1], [nombre(v) for v in (0, .25, .5, .75, 1)])
    ax.set_xlabel(xl)
    ax.grid(axis="x", color="#eceff2", lw=.8)
    ax.set_axisbelow(True)
    ax.spines["left"].set_visible(False)
    ax.tick_params(length=0)
    ax.legend(loc="lower center", bbox_to_anchor=(.5, 1), ncol=2, handletextpad=.2)


def fig_a():
    m = lire("qr1_a")["modeles"]
    f1 = [(m["foret aleatoire|F"]["f1_classe"][k][0], m["foret aleatoire|F+G"]["f1_classe"][k][0]) for k in NOMS]
    f, ax = plt.subplots(figsize=(3.5, 3))
    ponts(ax, f1, tr("flux seul (F)", "flow only (F)"), tr("flux + graphe (F+G)", "flow + graph (F+G)"), list(NOMS.values()), "F1")
    garder(f, "qr1_a")


def fig_b():
    b = lire("qr1_b")
    J = {"fr": ["mardi", "mercredi", "jeudi", "vendredi"], "en": ["Tuesday", "Wednesday", "Thursday", "Friday"]}[LG]
    lignes, noms = [], []
    for j, n in zip(sorted(b), J):
        for k in b[j]["F"][0]["par_famille"]:
            v = [float(np.mean([r["par_famille"][k]["rappel"] for r in b[j][x]])) for x in ("F", "F+G")]
            lignes.append(v)
            noms.append(f"{NOMS[k]} ({n})")
    f, ax = plt.subplots(figsize=(3.5, 3.2))
    ponts(ax, lignes, tr("flux seul (F)", "flow only (F)"), tr("flux + graphe (F+G)", "flow + graph (F+G)"), noms,
          tr("Rappel à 1 % de faux positifs", "Recall at 1% FPR"))
    garder(f, "qr1_b")


def fig_shap():
    s = lire("shap")["SCAN_INTERNE"]
    k = list(s)[:8][::-1]
    coul = [BLEU if x.startswith("g_") else AQUA if x.startswith("t_") else ORANGE for x in k]
    f, ax = plt.subplots(figsize=(3.5, 2.3))
    ax.barh(k, [s[x] for x in k], color=coul, height=.6)
    for i, x in enumerate(k):
        ax.text(s[x], i, " " + nombre(s[x]), va="center", fontsize=7, color=ENCRE2)
    ax.set_xlabel(tr("|SHAP| moyen, découverte interne", "mean |SHAP|, internal discovery"))
    ax.spines["left"].set_visible(False)
    ax.tick_params(length=0)
    ax.legend(handles=[plt.Rectangle((0, 0), 1, 1, color=q) for q in (ORANGE, AQUA, BLEU)], labels=[tr("flux", "flow"), tr("temporel", "temporal"), tr("graphe", "graph")],
              loc="lower center", bbox_to_anchor=(.35, 1), ncol=3)
    garder(f, "shap")


def fig_qr2():
    q = lire("qr2")
    d = sorted(map(int, q))
    f, (a, b) = plt.subplots(1, 2, figsize=(7.1, 2.5))
    trai = [np.median([r["debit_traite"] for r in q[str(x)]]) for x in d]
    ec = [np.std([r["debit_traite"] for r in q[str(x)]], ddof=1) for x in d]
    a.plot([0, max(d)], [0, max(d)], color=GRIS, lw=1, ls="--")
    a.text(max(d), max(d), tr("idéal ", "ideal "), ha="right", va="bottom", color=ENCRE2, fontsize=7)
    a.errorbar(d, trai, ec, color=BLEU, lw=2, marker="o", ms=6, mec="white", capsize=3)
    a.set_xlabel(tr("débit émis (flux/s)", "offered load (flows/s)"))
    a.set_title(tr("Débit traité (flux/s)", "Sustained throughput (flows/s)"), loc="left", fontsize=8.5)
    for nom, cle, coul in ((tr("médiane", "median"), "alerte_p50_ms", BLEU), (tr("95e centile", "95th percentile"), "alerte_p95_ms", ORANGE)):
        v = [np.median([r[cle] for r in q[str(x)]]) / 1000 for x in d]
        b.plot(d, v, color=coul, lw=2, marker="o", ms=6, mec="white", label=nom)
    b.axhline(3, color=ENCRE2, lw=1, ls="--")
    b.text(min(d), 3, tr("objectif 3 s", "3 s target"), va="bottom", color=ENCRE2, fontsize=7)
    b.set_xlabel(tr("débit émis (flux/s)", "offered load (flows/s)"))
    b.set_title(tr("Délai flux → alerte (s)", "Flow-to-alert delay (s)"), loc="left", fontsize=8.5)
    b.legend(loc="upper left", bbox_to_anchor=(0, .9))
    for x in (a, b):
        x.grid(axis="y", color="#eceff2")
        x.set_ylim(0)
        x.set_axisbelow(True)
        x.tick_params(length=0)
    f.tight_layout()
    garder(f, "qr2")


def fig_qr3():
    q = lire("qr3")["lectures_ms"]
    N = {"en": ["100 latest flows of an IP", "one hour of an IP", "10 IPs in blocklist", "increment a counter", "shortest path, ≤ 4 hops"],
         "fr": ["100 derniers flux d'une IP", "une heure d'une IP", "10 IP en liste noire", "incrémenter un compteur", "plus court chemin, ≤ 4 sauts"]}[LG]
    f, ax = plt.subplots(figsize=(3.5, 2.6))
    y = np.arange(len(q))[::-1]
    for yi, v in zip(y, q.values()):
        s, m = v[v["specialisee"]]["p50"][0], v["MongoDB"]["p50"][0]
        ax.plot([s, m], [yi, yi], color=GRIS, lw=2, zorder=1)
        ax.scatter([s], [yi], color=BLEU, s=46, zorder=3, edgecolor="white", label=tr("base spécialisée", "specialised store") if yi == y[0] else None)
        ax.scatter([m], [yi], color=ORANGE, s=46, zorder=3, edgecolor="white", label="MongoDB" if yi == y[0] else None)
        for val, autre in ((s, m), (m, s)):
            ax.text(val * (1.22 if val >= autre else 1 / 1.22), yi, nombre(val, 1 if val >= 10 else 2), va="center", ha="left" if val >= autre else "right", fontsize=7, color=ENCRE2)
    ax.set_xscale("log")
    g, d = ax.get_xlim()
    ax.set_xlim(g / 2.5, d * 2.5)
    ax.set_yticks(y, [f"{n}\n({v['specialisee']})" for n, v in zip(N, q.values())])
    ax.set_xlabel(tr("temps médian (ms, échelle log)", "median time (ms, log scale)"))
    ax.grid(axis="x", color="#eceff2")
    ax.set_axisbelow(True)
    ax.spines["left"].set_visible(False)
    ax.tick_params(length=0)
    ax.legend(loc="lower center", bbox_to_anchor=(.4, 1), ncol=2, handletextpad=.2)
    garder(f, "qr3")


for fn in (fig_a, fig_b, fig_shap, fig_qr2, fig_qr3):
    try:
        fn()
        print(fn.__name__, "ok")
    except FileNotFoundError as e:
        print(fn.__name__, "resultats absents :", e.filename.rsplit("/", 1)[-1])


def fig_d():
    d = lire("qr1_d")
    J = ["F", "F+T", "F+G", "F+T+G", "G"]
    v = [np.mean([r["pr_auc"] for r in d[j]]) for j in J]
    f, ax = plt.subplots(figsize=(3.5, 1.9))
    coul = [ORANGE, AQUA, BLEU, BLEU, BLEU]
    ax.barh(J[::-1], v[::-1], color=coul[::-1], height=.6)
    for i, x in enumerate(v[::-1]):
        ax.text(x, i, " " + nombre(x), va="center", fontsize=7, color=ENCRE2)
    ax.set_xlim(0, 1.08)
    ax.set_xlabel(tr("aire sous la courbe précision-rappel", "PR-AUC") + " (Isolation Forest)")
    ax.spines["left"].set_visible(False)
    ax.tick_params(length=0)
    garder(f, "qr1_d")


try:
    fig_d()
    print("fig_d ok")
except FileNotFoundError:
    pass
