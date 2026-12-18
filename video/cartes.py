"""Cartes fixes de la video (1920x1080), dans le style sombre du tableau de bord : python video/cartes.py"""
import json
import pathlib

from PIL import Image, ImageDraw, ImageFont

R = pathlib.Path(__file__).resolve().parent.parent
OUT = R / "video" / "travail" / "cartes"
OUT.mkdir(parents=True, exist_ok=True)
FIG, MOD, RES = R / "resultats/figures/fr", R / "modeles", R / "resultats"
FOND, PANNEAU, BLEU, ORANGE, ENCRE, ENCRE2 = "#111418", "#191d23", "#338ced", "#e76624", "#efefef", "#9c9c9c"
P = "C:/Windows/Fonts/"


def police(t, gras=False):
    return ImageFont.truetype(P + ("segoeuib.ttf" if gras else "segoeui.ttf"), t)


def carte(titre=None, sur=None):
    im = Image.new("RGB", (1920, 1080), FOND)
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 1920, 8], fill=BLEU)
    if sur:
        d.text((110, 70), sur.upper(), font=police(26, True), fill=BLEU)
    if titre:
        d.text((110, 108), titre, font=police(58, True), fill=ENCRE)
    d.text((110, 1030), "GraphSOC · LOUA Pépé Marcel · ISGA 2026-2027", font=police(22), fill=ENCRE2)
    return im, d


def lignes(d, x, y, items, taille=38, ecart=78, couleur=ENCRE, puce=True):
    for t in items:
        if puce:
            d.rounded_rectangle([x, y + taille * .45, x + 14, y + taille * .45 + 14], 3, fill=BLEU)
        d.text((x + (40 if puce else 0), y), t, font=police(taille), fill=couleur)
        y += ecart
    return y


def image_dans(im, chemin, boite, fond_blanc=True):
    x0, y0, x1, y1 = boite
    if fond_blanc:
        ImageDraw.Draw(im).rounded_rectangle(boite, 18, fill="white")
        x0, y0, x1, y1 = x0 + 30, y0 + 30, x1 - 30, y1 - 30
    f = Image.open(chemin).convert("RGB")
    f.thumbnail((x1 - x0, y1 - y0), Image.LANCZOS)
    im.paste(f, (x0 + (x1 - x0 - f.width) // 2, y0 + (y1 - y0 - f.height) // 2))


def chiffre(d, x, y, v, l, c=BLEU):
    d.text((x, y), v, font=police(64, True), fill=c)
    d.text((x, y + 82), l, font=police(28), fill=ENCRE2)


lire = lambda n: json.loads((RES / f"{n}.json").read_text(encoding="utf-8"))
A, B, D, Q2, Q3, QUAL, DEMO = (lire(x) for x in ("qr1_a", "qr1_b", "qr1_d", "qr2", "qr3", "qualite_cic_ids2017", "demonstration"))
f2 = lambda x, n=2: f"{x:,.{n}f}".replace(",", " ").replace(".", ",")

# 01 titre
im, d = carte()
e = Image.open(MOD / "GraphSOC_embleme.png").convert("RGB")
e.thumbnail((520, 640))
im.paste(e, (170, 220))
d.text((800, 300), "GraphSOC", font=police(120, True), fill=ENCRE)
d.text((806, 460), "Détection d'intrusions en temps réel", font=police(46), fill="#c9d6ea")
d.text((806, 520), "enrichie par le graphe des communications", font=police(46), fill="#c9d6ea")
d.text((806, 660), "LOUA Pépé Marcel", font=police(36, True), fill=ENCRE)
d.text((806, 712), "3ᵉ année Cycle Ingénieur · Cybersécurité · ISGA", font=police(30), fill=ENCRE2)
d.text((806, 760), "Module Big Data · Pr. Hanine Mohamed · 2026-2027", font=police(30), fill=ENCRE2)
im.save(OUT / "01_titre.png")

# 02 probleme
im, d = carte("Le problème", "Contexte")
y = lignes(d, 110, 260, ["Un IDS classique juge chaque connexion isolément.",
                         "Une machine compromise qui explore ses voisines passe inaperçue.",
                         "Ce qui change, c'est la structure : qui parle à qui, et combien.",
                         "Question : le graphe des communications améliore-t-il la détection ?"], 40, 88)
im.save(OUT / "02_probleme.png")

# 03 architecture
im, d = carte("Architecture Big Data", "Sources → ingestion → stockage → traitement → visualisation")
image_dans(im, MOD / "GraphSOC_Architecture_v2_hd.png", (700, 190, 1810, 900))
lignes(d, 110, 260, ["Kafka 4.1", "HDFS 3.4 (ELT)", "Spark 4.0 Streaming", "Cassandra 5.0", "MongoDB 8.2", "Redis 7.4", "Neo4j 5.26 + GDS", "Streamlit", "Docker Compose"], 34, 74)
im.save(OUT / "03_architecture.png")

# 04 donnees
im, d = carte("Données et lac HDFS", "CIC-IDS2017, version corrigée")
chiffre(d, 110, 250, f2(QUAL["lignes_propres"], 0), "flux réseau réels, 5 jours")
chiffre(d, 720, 250, "8", "familles d'attaque")
chiffre(d, 1250, 250, "50 000", "flux/s pour les variables de graphe")
lignes(d, 110, 560, ["Bronze : 1,1 Go de CSV d'origine, intacts (preuve forensique)",
                     "Silver : nettoyage PySpark, Parquet partitionné par jour",
                     "Gold : 6 variables temporelles + 14 variables de graphe, calcul causal"], 38, 86)
im.save(OUT / "04_donnees.png")

# 05 demo
im, d = carte("Démonstration en direct", "Jeudi 6 juillet 2017")
lignes(d, 110, 280, ["La machine 192.168.10.8 vient d'être compromise.",
                     "Elle explore le réseau interne : c'est le prélude au mouvement latéral.",
                     "Le trafic réel de la capture est rejoué dans Kafka, comme par une sonde.",
                     "La plateforme doit le détecter, l'expliquer et le tracer."], 40, 92)
im.save(OUT / "05_demo.png")

gA = lambda m, s: A["modeles"][f"{m}|{s}"]
moy = lambda P, j, s, f: sum(r["par_famille"][f]["rappel"] for r in P[j][s]) / len(P[j][s])
# 06 QR1 A
im, d = carte("QR1 · Attaques connues", "Résultats")
image_dans(im, FIG / "qr1_a.png", (900, 190, 1810, 900))
chiffre(d, 110, 280, f"{f2(gA('foret aleatoire','F')['f1_macro'][0],3)} → {f2(gA('foret aleatoire','F+G')['f1_macro'][0],3)}", "F1 macro de la forêt aléatoire")
chiffre(d, 110, 520, f"{f2(gA('foret aleatoire','F')['f1_classe']['INFILTRATION'][0])} → {f2(gA('foret aleatoire','F+G')['f1_classe']['INFILTRATION'][0])}", "F1 sur l'infiltration (classe rare)")
chiffre(d, 110, 760, "aucun gain", "pour le gradient boosting", ORANGE)
im.save(OUT / "06_qr1a.png")

# 07 QR1 B
im, d = carte("QR1 · Attaques jamais vues", "Un jour entier exclu de l'apprentissage")
image_dans(im, FIG / "qr1_b.png", (900, 190, 1810, 900))
chiffre(d, 110, 280, f"{f2(moy(B,'2017-07-04','F','FORCE_BRUTE'))} → {f2(moy(B,'2017-07-04','F+G','FORCE_BRUTE'))}", "force brute (mardi) avec le graphe")
chiffre(d, 110, 520, f"{f2(moy(B,'2017-07-06','F','SCAN_INTERNE'))} → {f2(moy(B,'2017-07-06','F+G','SCAN_INTERNE'))}", "découverte interne (jeudi) : moins bien", ORANGE)
chiffre(d, 110, 760, f2(moy(B, '2017-07-06', 'F+T', 'SCAN_INTERNE')), "avec de simples compteurs temporels")
im.save(OUT / "07_qr1b.png")

# 08 controle
im, d = carte("Le contrôle qui change tout", "Comportement ou position ?")
lignes(d, 110, 270, ["Une seule adresse, 172.16.0.1, lance 100 % des attaques du mardi et du mercredi.",
                     "Avec les seules variables de position, le rappel du mardi reste de 1,00.",
                     "Le modèle reconnaît donc la place de l'attaquant, pas son comportement.",
                     "Transféré sur un autre réseau (UNSW-NB15), le modèle avec graphe s'inverse.",
                     "Leçon : tout gain du graphe doit être vérifié par un contrôle « position seule »."], 36, 92)
im.save(OUT / "08_controle.png")

# 09 QR1 D
im, d = carte("QR1 · Détection sans étiquette", "Isolation Forest appris sur le lundi")
image_dans(im, FIG / "qr1_d.png", (900, 300, 1810, 860))
DF = {j: sum(r["pr_auc"] for r in v) / len(v) for j, v in D.items()}
chiffre(d, 110, 320, f"{f2(DF['F'])} → {f2(DF['G'])}", "aire précision-rappel : flux seuls → graphe seul")
lignes(d, 110, 600, ["Sans étiquette, le modèle ne peut pas apprendre", "l'adresse de l'attaquant : le graphe porte", "ici un vrai signal de comportement."], 36, 64, puce=False)
im.save(OUT / "09_qr1d.png")

# 10 QR2
q = {int(k): v for k, v in Q2.items()}
med = lambda v, c: sorted(r[c] for r in v)[len(v) // 2]
im, d = carte("QR2 · Temps réel sur un ordinateur portable", "Débit et délai")
image_dans(im, FIG / "qr2.png", (110, 200, 1250, 860))
chiffre(d, 1340, 280, f"{f2(med(q[1000],'alerte_p50_ms')/1000)} s", "délai médian à 1 000 flux/s")
chiffre(d, 1340, 500, f"≈ {f2(max(med(v,'debit_traite') for v in q.values()),0)}", "flux/s au maximum", ORANGE)
chiffre(d, 1340, 720, "0", "flux perdu en démonstration")
d.text((110, 880), "Objectif de 5 000 flux/s non atteint : sept services partagent quatre cœurs.", font=police(30), fill=ENCRE2)
im.save(OUT / "10_qr2.png")

# 11 QR3
L3 = Q3["lectures_ms"]
r6 = L3[next(k for k in L3 if k.startswith("R6"))]
im, d = carte("QR3 · Une base par besoin ?", "Mêmes données, mêmes requêtes")
image_dans(im, FIG / "qr3.png", (110, 190, 1250, 900))
chiffre(d, 1340, 280, f"× {f2(r6['MongoDB']['p50'][0]/r6['Neo4j']['p50'][0],0)}", "Neo4j contre MongoDB (chemin)")
chiffre(d, 1340, 500, "× 3", "Redis contre MongoDB (liste noire)")
chiffre(d, 1340, 720, "plus lente", "Cassandra sur un seul nœud", ORANGE)
im.save(OUT / "11_qr3.png")

# 12 conclusion
im, d = carte("Conclusion", "Bilan")
lignes(d, 110, 260, ["Chaîne Big Data complète, lancée par une seule commande, sans perte de flux.",
                     "Alertes expliquées (SHAP), rattachées à MITRE ATT&CK, scellées (SHA-256, Merkle).",
                     "Le graphe aide sur les attaques connues et sans étiquette…",
                     "… mais son gain sur les attaques nouvelles vient d'un biais du jeu de données.",
                     "Suite : plusieurs attaquants, réseaux de neurones sur graphe, grappe de serveurs."], 38, 92)
im.save(OUT / "12_conclusion.png")

# 13 fin
im, d = carte()
d.text((960, 430), "Merci de votre attention", font=police(80, True), fill=ENCRE, anchor="mm")
d.text((960, 560), "LOUA Pépé Marcel · ISGA · Cybersécurité", font=police(38), fill=ENCRE2, anchor="mm")
im.save(OUT / "13_fin.png")
print(len(list(OUT.glob("*.png"))), "cartes")
