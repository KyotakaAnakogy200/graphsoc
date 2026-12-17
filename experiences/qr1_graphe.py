"""QR1 : les variables de graphe ameliorent-elles la detection ?

  A  coupe chronologique dans chaque attaque (9 classes) : 3 graines, 4 jeux de variables
  B  jour entierement exclu de l'entrainement : attaques jamais vues (binaire)
  C  entrainement sur CIC-IDS2017, test sur UNSW-NB15 (binaire)
  D  Isolation Forest entraine sur le lundi, jour sans attaque (non supervise)
  E  controle du protocole B : variables de comportement contre variables de position
Usage : python3 experiences/qr1_graphe.py A B C D E
"""
import json
import sys
import time

import joblib
import numpy as np
import pandas as pd
from commun import CLASSES, JEUX, charger, coupe_chronologique, enregistrer, poids, sous_echantillon
from scipy.stats import binomtest, chi2
from sklearn.ensemble import HistGradientBoostingClassifier, IsolationForest, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (average_precision_score, confusion_matrix, precision_recall_fscore_support,
                             roc_auc_score, roc_curve)
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import FunctionTransformer, StandardScaler

from graphsoc import config as c
from graphsoc.referentiel import NORMAL

GRAINES = [42, 43, 44]
MAXI = 120_000          # flux d'entrainement par classe, au plus


def log_signe(x):
    return np.sign(x) * np.log1p(np.abs(x))


def modele(nom: str, graine: int, arbres: int = 150):
    if nom == "gradient boosting":
        return HistGradientBoostingClassifier(max_iter=arbres, learning_rate=0.1, max_leaf_nodes=31,
                                              min_samples_leaf=20, l2_regularization=1.0,
                                              early_stopping=False, random_state=graine)
    if nom == "foret aleatoire":
        return RandomForestClassifier(100, min_samples_leaf=2, n_jobs=6, random_state=graine)
    return make_pipeline(FunctionTransformer(log_signe), StandardScaler(),
                         LogisticRegression(max_iter=300, random_state=graine))


def entrainer(nom, X, y, graine, arbres=150):
    m = modele(nom, graine, arbres)
    w = poids(y)
    return m.fit(X, y, **({"logisticregression__sample_weight": w} if nom == "regression logistique"
                          else {"sample_weight": w}))


def mesures(y, p) -> dict:
    pr, ra, f1, n = precision_recall_fscore_support(y, p, labels=CLASSES, zero_division=0)
    normal = y == NORMAL
    return {"f1_macro": f1[n > 0].mean(), "fpr": float((p[normal] != NORMAL).mean()),
            "rappel_binaire": float((p[~normal] != NORMAL).mean()),
            "par_classe": {k: {"precision": pr[i], "rappel": ra[i], "f1": f1[i], "n": int(n[i])}
                           for i, k in enumerate(CLASSES)}}


def mcnemar(ok1, ok2) -> dict:
    b, k = int((ok1 & ~ok2).sum()), int((~ok1 & ok2).sum())
    if b + k < 25:
        return {"b": b, "c": k, "p": binomtest(b, b + k).pvalue if b + k else 1.0}
    s = (abs(b - k) - 1) ** 2 / (b + k)
    return {"b": b, "c": k, "chi2": s, "p": float(chi2.sf(s, 1))}


def bootstrap_blocs(y, p1, p2, blocs, tirages=500) -> dict:
    """IC a 95 % du gain de F1 macro ; on retire des tranches de 5 min, car les flux voisins se ressemblent."""
    k = {n: i for i, n in enumerate(CLASSES)}
    yi, a, b = (np.array([k[v] for v in u]) for u in (y, p1, p2))
    _, inv = np.unique(blocs, return_inverse=True)
    nb, K = inv.max() + 1, len(CLASSES)
    M = np.zeros((2, nb, K, K))
    for j, pr in enumerate((a, b)):
        np.add.at(M[j], (inv, yi, pr), 1)
    g, gains = np.random.default_rng(0), []

    def f1m(m):
        vp, reel, pred = np.diag(m), m.sum(1), m.sum(0)
        return (2 * vp / np.maximum(reel + pred, 1))[reel > 0].mean()
    for _ in range(tirages):
        w = np.bincount(g.integers(0, nb, nb), minlength=nb)
        gains.append(f1m(np.tensordot(w, M[1], 1)) - f1m(np.tensordot(w, M[0], 1)))
    return {"gain_moyen": np.mean(gains), "ic95": np.percentile(gains, [2.5, 97.5]).tolist(),
            "gain_observe": f1m(M[1].sum(0)) - f1m(M[0].sum(0))}


def protocole_a():
    df = charger()
    tr = coupe_chronologique(df)
    y = df.famille.to_numpy()
    te = np.flatnonzero(~tr)
    itr = np.flatnonzero(tr)
    # reprise : une combinaison deja mesuree n'est pas recalculee
    f = c.RESULTATS / "qr1_a.json"
    res = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
    res |= {"n_entrainement": len(itr), "n_test": len(te), "modeles": {}}
    faits = {k: len(v) for k, v in res.setdefault("par_graine", {}).items()}
    gardes = {}
    plans = [("gradient boosting", j, g) for g in GRAINES for j in JEUX]
    plans += [("foret aleatoire", j, g) for g in GRAINES for j in JEUX]
    plans += [("regression logistique", j, 42) for j in JEUX]
    for nom, jeu, g in plans:
        if GRAINES.index(g) < faits.get(f"{nom}|{jeu}", 0) and not (g == 42 and nom != "regression logistique"):
            continue
        t = time.time()
        s = itr[sous_echantillon(y[itr], MAXI if nom == "gradient boosting" else 60_000, g)]
        X = df[JEUX[jeu]].to_numpy(np.float32)
        m = entrainer(nom, X[s], y[s], g)
        t1 = time.time()
        p = m.predict(X[te])
        r = mesures(y[te], p) | {"entrainement_s": t1 - t, "prediction_flux_s": len(te) / (time.time() - t1)}
        if GRAINES.index(g) >= faits.get(f"{nom}|{jeu}", 0):
            res["par_graine"].setdefault(f"{nom}|{jeu}", []).append(r)
        if g == 42:
            gardes[nom, jeu] = p
        print(f"A {nom:22s} {jeu:6s} g={g} F1={r['f1_macro']:.4f} FPR={r['fpr']:.5f} {time.time() - t:.0f}s", flush=True)
        enregistrer("qr1_a", res)
    for cle, l in res["par_graine"].items():
        res["modeles"][cle] = {k: [float(np.mean([r[k] for r in l])), float(np.std([r[k] for r in l], ddof=1)) if len(l) > 1 else 0.0]
                               for k in ("f1_macro", "fpr", "rappel_binaire")}
        res["modeles"][cle]["f1_classe"] = {k: [float(np.mean([r["par_classe"][k]["f1"] for r in l])),
                                                float(np.std([r["par_classe"][k]["f1"] for r in l]))] for k in CLASSES}
    yt, blocs = y[te], (df.fin_s.to_numpy()[te] // 300).astype(np.int64)
    res["comparaisons"] = {}
    for nom in ("gradient boosting", "foret aleatoire"):
        for a, b in (("F", "F+T"), ("F", "F+G"), ("F", "F+T+G"), ("F+T", "F+T+G")):
            pa, pb = gardes[nom, a], gardes[nom, b]
            res["comparaisons"][f"{nom} : {a} -> {b}"] = {"mcnemar": mcnemar(pa == yt, pb == yt),
                                                          "bootstrap": bootstrap_blocs(yt, pa, pb, blocs)}
    res["confusion"] = {j: confusion_matrix(yt, gardes["foret aleatoire", j], labels=CLASSES).tolist() for j in JEUX}
    enregistrer("qr1_a", res)


def scores_binaires(y, s) -> dict:
    fpr, tpr, seuils = roc_curve(y, s)
    i = np.searchsorted(fpr, 0.01, side="right") - 1
    i3 = np.searchsorted(fpr, 0.001, side="right") - 1
    return {"pr_auc": average_precision_score(y, s), "roc_auc": roc_auc_score(y, s),
            "rappel_fpr_1pct": float(tpr[i]), "rappel_fpr_01pct": float(tpr[i3]), "seuil_1pct": float(seuils[i])}


def rappel_par_famille(d, s, seuil):
    return {k: {"rappel": float((s[(d == k)] >= seuil).mean()), "n": int((d == k).sum())}
            for k in np.unique(d) if k != NORMAL}


COMPORTEMENT = ["g_deg_sortant_src", "g_deg_services_src", "g_services_paire", "g_arete_nouvelle", "g_nouveaux_voisins_src"]


def protocole_e():
    """Controle : le modele apprend-il un comportement, ou la place de l'attaquant dans le graphe ?
    Dans CIC-IDS2017, presque toutes les attaques viennent de la meme machine."""
    toutes = [x for x in JEUX["F+G"] if x.startswith("g_")]
    protocole_b({"F+G comportement": JEUX["F"] + COMPORTEMENT,
                 "F+G position": JEUX["F"] + [x for x in toutes if x not in COMPORTEMENT]}, "qr1_e")


def protocole_b(jeux=JEUX, sortie="qr1_b"):
    df = charger()
    res = {}
    for jour in sorted(df.jour.unique())[1:]:
        te, itr = np.flatnonzero(df.jour == jour), np.flatnonzero(df.jour != jour)
        fam = df.famille.to_numpy()
        for g in GRAINES:
            s = itr[sous_echantillon(fam[itr], MAXI, g)]
            for jeu, v in jeux.items():
                X = df[v].to_numpy(np.float32)
                ys = (fam[s] != NORMAL).astype(int)
                m = modele("gradient boosting", g).fit(X[s], ys, sample_weight=poids(ys))
                p = m.predict_proba(X[te])[:, 1]
                yt = (fam[te] != NORMAL).astype(int)
                r = scores_binaires(yt, p)
                r["par_famille"] = rappel_par_famille(fam[te], p, r["seuil_1pct"])
                r["a_seuil_05"] = {"fpr": float((p[yt == 0] >= .5).mean()), "rappel": float((p[yt == 1] >= .5).mean())}
                res.setdefault(jour, {}).setdefault(jeu, []).append(r)
                print(f"{sortie} {jour} {jeu:6s} g={g} PR-AUC={r['pr_auc']:.4f} rappel@1%={r['rappel_fpr_1pct']:.4f}", flush=True)
        enregistrer(sortie, res)


def protocole_c():
    a, b = charger(), charger("unsw_nb15")
    fam, yt, res = a.famille.to_numpy(), b.est_attaque.to_numpy().astype(int), {}
    ub = {}
    for g in GRAINES:
        s = sous_echantillon(fam, MAXI, g)
        ys = (fam[s] != NORMAL).astype(int)
        for jeu, v in JEUX.items():
            m = modele("gradient boosting", g).fit(a[v].to_numpy(np.float32)[s], ys, sample_weight=poids(ys))
            p = m.predict_proba(b[v].to_numpy(np.float32))[:, 1]
            r = scores_binaires(yt, p)
            r["a_seuil_05"] = {"fpr": float((p[yt == 0] >= .5).mean()), "rappel": float((p[yt == 1] >= .5).mean())}
            res.setdefault(jeu, []).append(r)
            print(f"C {jeu:6s} g={g} PR-AUC={r['pr_auc']:.4f} ROC={r['roc_auc']:.4f}", flush=True)
    # reference : meme protocole, entrainement et test sur UNSW-NB15 (coupe chronologique)
    t = b.fin_s.rank(pct=True).to_numpy() <= 0.6
    itr, te = np.flatnonzero(t), np.flatnonzero(~t)
    for jeu, v in JEUX.items():
        s = itr[sous_echantillon(yt[itr], MAXI, 42)]
        X = b[v].to_numpy(np.float32)
        p = modele("gradient boosting", 42).fit(X[s], yt[s], sample_weight=poids(yt[s])).predict_proba(X[te])[:, 1]
        ub[jeu] = scores_binaires(yt[te], p)
        print("C reference UNSW", jeu, round(ub[jeu]["pr_auc"], 4), flush=True)
    enregistrer("qr1_c", {"transfert": res, "reference_unsw": ub, "n_test": len(b), "n_attaques": int(yt.sum())})


def protocole_d():
    df = charger()
    jours = sorted(df.jour.unique())
    fam, res = df.famille.to_numpy(), {}
    lundi, te = np.flatnonzero(df.jour == jours[0]), np.flatnonzero(df.jour != jours[0])
    for jeu, v in (JEUX | {"G": [x for x in JEUX["F+G"] if x.startswith("g_")]}).items():
        X = log_signe(df[v].to_numpy(np.float32))
        for g in GRAINES:
            m = IsolationForest(n_estimators=200, max_samples=4096, n_jobs=6, random_state=g).fit(X[lundi])
            s = -np.concatenate([m.score_samples(b) for b in np.array_split(X[te], 20)])
            r = scores_binaires((fam[te] != NORMAL).astype(int), s)
            r["par_famille"] = rappel_par_famille(fam[te], s, r["seuil_1pct"])
            res.setdefault(jeu, []).append(r)
            print(f"D {jeu:6s} g={g} PR-AUC={r['pr_auc']:.4f} ROC={r['roc_auc']:.4f} rappel@1%={r['rappel_fpr_1pct']:.4f}", flush=True)
        enregistrer("qr1_d", res)


def final():
    """Modele servi en temps reel : entraine sur la partie entrainement du protocole A uniquement,
    afin que les flux rejoues en demonstration (partie test) soient inconnus du modele."""
    df = charger()
    tr = np.flatnonzero(coupe_chronologique(df))
    y, v = df.famille.to_numpy(), JEUX["F+T+G"]
    g = np.random.default_rng(42)
    val = g.random(len(tr)) < 0.15                     # validation pour fixer le seuil
    s = tr[~val][sous_echantillon(y[tr[~val]], MAXI, 42)]
    X = df[v].to_numpy(np.float32)
    m = entrainer("gradient boosting", X[s], y[s], 42, arbres=60)      # 60 iterations : prediction 2,5 fois plus rapide
    i = list(m.classes_).index(NORMAL)
    sn = 1 - m.predict_proba(X[tr[val]])[:, i][y[tr[val]] == NORMAL]
    seuil = float(max(0.5, np.quantile(sn, 0.999)))    # vise 0,1 % de faux positifs
    c.MODELES.mkdir(parents=True, exist_ok=True)
    joblib.dump({"modele": m, "vars_flux": JEUX["F"], "classes": list(m.classes_), "seuil": seuil},
                c.MODELES / "detecteur.joblib", compress=3)
    te = np.flatnonzero(~np.isin(np.arange(len(df)), tr))
    P = m.predict_proba(X[te])
    Q = P.copy()
    Q[:, i] = -1
    p = np.where(1 - P[:, i] >= seuil, m.classes_[Q.argmax(1)], NORMAL)
    r = mesures(y[te], p) | {"seuil": seuil}
    enregistrer("modele_final", r)
    print("final", {k: r[k] for k in ("f1_macro", "fpr", "rappel_binaire", "seuil")})
    # importance globale (SHAP) sur un echantillon equilibre du test
    import shap
    e = te[sous_echantillon(y[te], 150, 0)]
    S = np.abs(np.asarray(shap.TreeExplainer(m).shap_values(X[e], check_additivity=False)))
    imp = {k: dict(sorted(((v[j], float(S[y[e] == k][:, j, list(m.classes_).index(k)].mean())) for j in range(len(v))),
                          key=lambda t: -t[1])[:10]) for k in m.classes_}
    enregistrer("shap", imp)


if __name__ == "__main__":
    for x in sys.argv[1:]:
        {"A": protocole_a, "B": protocole_b, "C": protocole_c, "D": protocole_d, "E": protocole_e, "final": final}[x]()
