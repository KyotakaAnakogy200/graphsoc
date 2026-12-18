"""Presentation de soutenance : python scripts/build_presentation.py (necessite python-pptx)."""
import json
import pathlib

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN
from pptx.util import Emu, Pt

R = pathlib.Path(__file__).resolve().parent.parent
RES, FIG, CAP, MOD = R / "resultats", R / "resultats/figures/fr", R / "resultats/captures", R / "modeles"
NUIT, BLEU, ORANGE, GRIS, BLANC, ENCRE = RGBColor(0x11, 0x18, 0x27), RGBColor(0x25, 0x7d, 0xe0), RGBColor(0xf4, 0x72, 0x30), RGBColor(0x5f, 0x6b, 0x7a), RGBColor(255, 255, 255), RGBColor(0x19, 0x19, 0x19)
lire = lambda n: json.loads((RES / f"{n}.json").read_text(encoding="utf-8"))
A, B, E, Q2, Q3, DEMO, FIN, IDT, D = (lire(x) for x in ("qr1_a", "qr1_b", "qr1_e", "qr2", "qr3", "demonstration", "modele_final", "identite_attaquant", "qr1_d"))
DF = {j: sum(r["pr_auc"] for r in v) / len(v) for j, v in D.items()}
f = lambda x, d=2: f"{x:,.{d}f}".replace(",", " ").replace(".", ",")

p = Presentation()
p.slide_width, p.slide_height = Emu(12192000), Emu(6858000)
W, H = p.slide_width, p.slide_height
VIDE = p.slide_layouts[6]
num = [0]


def texte(s, x, y, w, h, t, taille=18, couleur=ENCRE, gras=False, al=PP_ALIGN.LEFT, police="Segoe UI"):
    b = s.shapes.add_textbox(x, y, w, h)
    tf = b.text_frame
    tf.word_wrap = True
    for i, ligne in enumerate(t if isinstance(t, list) else [t]):
        q = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        q.alignment = al
        q.space_after = Pt(8)
        r = q.add_run()
        r.text = ligne
        r.font.size, r.font.bold, r.font.name = Pt(taille), gras, police
        r.font.color.rgb = couleur
    return b


def diapo(titre, sous=None):
    s = p.slides.add_slide(VIDE)
    num[0] += 1
    bande = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, W, Emu(80000))
    bande.fill.solid()
    bande.fill.fore_color.rgb = BLEU
    bande.line.fill.background()
    texte(s, Emu(500000), Emu(300000), Emu(11000000), Emu(700000), titre, 28, NUIT, True)
    if sous:
        texte(s, Emu(500000), Emu(900000), Emu(11000000), Emu(450000), sous, 15, GRIS)
    texte(s, Emu(500000), Emu(6400000), Emu(6000000), Emu(300000), "GraphSOC · LOUA Pépé Marcel · ISGA", 10, GRIS)
    texte(s, Emu(11000000), Emu(6400000), Emu(700000), Emu(300000), str(num[0]), 10, GRIS, al=PP_ALIGN.RIGHT)
    return s


def image(s, chemin, x, y, w=None, h=None):
    """Place l'image dans le cadre (x, y, w, h) sans la deformer ni deborder, centree horizontalement."""
    from PIL import Image as I
    lw, lh = I.open(chemin).size
    w = w or Emu(int(W) - 500000 - int(x))
    h = h or Emu(6250000 - int(y))
    k = min(int(w) / lw, int(h) / lh)
    return s.shapes.add_picture(str(chemin), Emu(int(x) + (int(w) - int(lw * k)) // 2), y, width=Emu(int(lw * k)), height=Emu(int(lh * k)))


def puces(s, items, x=Emu(500000), y=Emu(1500000), w=Emu(11000000), taille=18):
    texte(s, x, y, w, Emu(4500000), ["▪  " + t for t in items], taille)


def chiffre(s, x, y, valeur, libelle, couleur=BLEU):
    texte(s, x, y, Emu(4600000), Emu(700000), valeur, 32, couleur, True)
    texte(s, x, y + Emu(650000), Emu(4600000), Emu(600000), libelle, 13, GRIS)


# 1. titre
s = p.slides.add_slide(VIDE)
fond = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, W, H)
fond.fill.solid()
fond.fill.fore_color.rgb = NUIT
fond.line.fill.background()
image(s, MOD / "GraphSOC_embleme.png", Emu(900000), Emu(1700000), w=Emu(3200000), h=Emu(3200000))
cartouche = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Emu(500000), Emu(350000), Emu(2500000), Emu(620000))
cartouche.fill.solid()
cartouche.fill.fore_color.rgb = BLANC
cartouche.line.fill.background()
image(s, MOD / "logo_isga.png", Emu(600000), Emu(420000), w=Emu(2300000), h=Emu(480000))
texte(s, Emu(4400000), Emu(1800000), Emu(7200000), Emu(900000), "GraphSOC", 54, BLANC, True)
texte(s, Emu(4400000), Emu(2750000), Emu(7200000), Emu(1200000), "Détection d'intrusions en temps réel enrichie par le graphe, sur une architecture Big Data polyglotte", 22, RGBColor(0xc9, 0xd6, 0xea))
texte(s, Emu(4400000), Emu(4300000), Emu(7200000), Emu(1200000), ["LOUA Pépé Marcel · 3ᵉ année Cycle Ingénieur, Cybersécurité", "Encadré par Pr. Hanine Mohamed · ISGA · 2026-2027"], 15, RGBColor(0x9c, 0xa8, 0xb8))

s = diapo("Le problème", "Un IDS classique juge chaque connexion isolément")
puces(s, ["Un attaquant qui a pris une machine explore ensuite ses voisines : chaque connexion paraît banale",
          "Ce qui change, c'est la structure : la machine contacte soudain des dizaines d'hôtes et des milliers de services",
          "Idée : ajouter au détecteur des variables calculées sur le graphe « qui parle à qui »",
          "QR1 · le graphe améliore-t-il la détection ?   QR2 · la chaîne tient-elle le temps réel ?   QR3 · une base par besoin vaut-elle mieux que MongoDB seul ?"])

s = diapo("Architecture", "Chaîne du cours : sources → ingestion → stockage → nettoyage → traitement → visualisation")
image(s, MOD / "GraphSOC_Architecture_v2_hd.png", Emu(3300000), Emu(1350000))
texte(s, Emu(500000), Emu(1700000), Emu(2700000), Emu(4000000), ["Kafka 4.1", "HDFS 3.4 (ELT)", "Spark 4.0 Streaming", "Cassandra 5.0", "MongoDB 8.2", "Redis 7.4", "Neo4j 5.26 + GDS", "Streamlit", "Docker Compose"], 16, ENCRE)

s = diapo("Une base pour chaque besoin du SOC")
for i, (base, besoin, ex) in enumerate((("Cassandra", "Journal de tous les flux", "Tout ce qu'a fait une IP entre 14 h et 15 h"),
                                        ("MongoDB", "Alertes, incidents, IOC STIX", "Fiche d'alerte avec explication"),
                                        ("Redis", "Liste noire, compteurs, diffusion", "Cette IP est-elle malveillante ?"),
                                        ("Neo4j", "Graphe d'attaque", "Par où l'attaquant est-il passé ?"))):
    x = Emu(500000 + i * 2850000)
    c = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, x, Emu(1700000), Emu(2650000), Emu(3600000))
    c.fill.solid()
    c.fill.fore_color.rgb = RGBColor(0xee, 0xf3, 0xfa)
    c.line.color.rgb = BLEU
    texte(s, x + Emu(150000), Emu(1900000), Emu(2350000), Emu(500000), base, 22, BLEU, True)
    texte(s, x + Emu(150000), Emu(2600000), Emu(2350000), Emu(900000), besoin, 16, ENCRE, True)
    texte(s, x + Emu(150000), Emu(3700000), Emu(2350000), Emu(1200000), "« " + ex + " »", 14, GRIS)

s = diapo("Données et variables", "CIC-IDS2017 corrigé : 2 099 976 flux réels sur 5 jours, 8 familles d'attaque")
puces(s, ["Bronze : CSV d'origine intacts dans HDFS (preuve forensique) · Silver : nettoyage PySpark · Gold : variables",
          "F : 77 variables du flux (durée, octets, drapeaux TCP…)",
          "T : 6 compteurs sur 5 minutes (connexions émises, échecs, octets…)",
          "G : 14 variables de graphe (hôtes et services contactés, nouveaux voisins, PageRank, intermédiarité, Louvain)",
          "Calcul strictement causal, 50 000 flux/s, même code hors ligne et en temps réel (vérifié par tests)"], taille=17)

s = diapo("Démonstration : l'infiltration du jeudi 6 juillet", f"{f(DEMO['lots']['flux'],0)} flux rejoués · aucun perdu · alerte en {f(DEMO['lots']['alerte_p50_ms']/1000)} s")
image(s, CAP / "supervision.png", Emu(500000), Emu(1400000))

s = diapo("Investigation : graphe, explication, chemin")
image(s, CAP / "investigation.png", Emu(500000), Emu(1000000))

VIDEO = R / "documents" / "Vidéo de démonstration GraphSOC LOUA Pépé Marcel.mp4"
s = diapo("Vidéo de démonstration", "4 min 47 · sous-titrée · enregistrée pendant le rejeu de l'infiltration")
affiche = CAP / "affiche_video.png"
if not affiche.exists():
    affiche = CAP / "supervision.png"
from PIL import Image as _I
_lw, _lh = _I.open(affiche).size
_h = 4700000
_w = int(_h * _lw / _lh)
s.shapes.add_movie(str(VIDEO), Emu((int(W) - _w) // 2), Emu(1450000), Emu(_w), Emu(_h), poster_frame_image=str(affiche), mime_type="video/mp4")

gA = lambda m, j: A["modeles"][f"{m}|{j}"]
s = diapo("QR1 · Attaques connues", "Protocole A : apprentissage sur le début de chaque attaque, test sur la suite")
image(s, FIG / "qr1_a.png", Emu(5400000), Emu(1350000))
chiffre(s, Emu(600000), Emu(1700000), f"{f(gA('foret aleatoire','F')['f1_macro'][0],3)} → {f(gA('foret aleatoire','F+G')['f1_macro'][0],3)}", "F1 macro de la forêt aléatoire avec le graphe")
chiffre(s, Emu(600000), Emu(3000000), f"{f(gA('foret aleatoire','F')['f1_classe']['INFILTRATION'][0])} → {f(gA('foret aleatoire','F+G')['f1_classe']['INFILTRATION'][0])}", "F1 sur l'infiltration, classe la plus rare")
chiffre(s, Emu(600000), Emu(4300000), "aucun gain", "pour le gradient boosting", ORANGE)

mo = lambda P, j, s_, fa: sum(r["par_famille"][fa]["rappel"] for r in P[j][s_]) / len(P[j][s_])
s = diapo("QR1 · Attaques jamais vues", "Protocole B : un jour entier exclu de l'apprentissage")
image(s, FIG / "qr1_b.png", Emu(5400000), Emu(1350000))
chiffre(s, Emu(600000), Emu(1700000), f"{f(mo(B,'2017-07-04','F','FORCE_BRUTE'))} → {f(mo(B,'2017-07-04','F+G','FORCE_BRUTE'))}", "Force brute (mardi) : rappel à 1 % de faux positifs")
chiffre(s, Emu(600000), Emu(3000000), f"{f(mo(B,'2017-07-06','F','SCAN_INTERNE'))} → {f(mo(B,'2017-07-06','F+G','SCAN_INTERNE'))}", "Découverte interne (jeudi) : le graphe fait moins bien", ORANGE)
chiffre(s, Emu(600000), Emu(4300000), f(mo(B, '2017-07-06', 'F+T', 'SCAN_INTERNE')), "avec de simples compteurs temporels")

s = diapo("Le contrôle qui change tout", "Le graphe apprend-il un comportement… ou une adresse ?")
puces(s, [f"Une seule adresse (172.16.0.1) lance {f(100*IDT['2017-07-04']['part_des_attaques'],0)} % des attaques du mardi et du mercredi",
          f"Variables de position seules (PageRank, degré entrant…) : rappel du mardi {f(mo(E,'2017-07-04','F+G position','FORCE_BRUTE'))}",
          "→ le modèle reconnaît la place de l'attaquant, apprise les autres jours",
          "Jeudi, attaquant nouveau : les variables de comportement font mieux que celles de position, mais moins bien que les compteurs",
          f"Sans étiquette (Isolation Forest), le graphe est le meilleur signal : aire PR {f(DF['G'])} contre {f(DF['F'])} pour les flux",
          "Conclusion : un gain du graphe sur CIC-IDS2017 doit toujours être accompagné d'un contrôle « position seule »"], taille=18)

q = {int(k): v for k, v in Q2.items()}
s = diapo("QR2 · Temps réel sur un ordinateur portable")
image(s, FIG / "qr2.png", Emu(500000), Emu(1500000), w=Emu(7600000))
chiffre(s, Emu(8400000), Emu(1500000), f"{f(sorted(r['alerte_p50_ms'] for r in q[1000])[2]/1000)} s", "délai médian flux → alerte à 1 000 flux/s")
chiffre(s, Emu(8400000), Emu(2900000), f"≈ {f(max(sorted(r['debit_traite'] for r in v)[len(v)//2] for v in q.values()),0)}", "flux/s au maximum (objectif 5 000 : non atteint)", ORANGE)
chiffre(s, Emu(8400000), Emu(4300000), "0", "flux perdu en démonstration")

L3 = Q3["lectures_ms"]
r6 = L3[next(k for k in L3 if k.startswith("R6"))]
s = diapo("QR3 · Une base par besoin ?")
image(s, FIG / "qr3.png", Emu(500000), Emu(1300000), w=Emu(7000000))
chiffre(s, Emu(7900000), Emu(1500000), f"× {f(r6['MongoDB']['p50'][0]/r6['Neo4j']['p50'][0],0)}", "Neo4j contre MongoDB pour un chemin d'attaque")
r4 = L3[next(k for k in L3 if k.startswith("R4"))]
chiffre(s, Emu(7900000), Emu(2900000), f"× {f(r4['MongoDB']['p50'][0] / r4['Redis']['p50'][0], 1)}", "Redis contre MongoDB pour la liste noire")
chiffre(s, Emu(7900000), Emu(4300000), "plus lente", "Cassandra sur un seul nœud", ORANGE)

s = diapo("Livrables", "Tout est dans le dépôt Git du projet")
for i, (code_, nom, detail) in enumerate((("L1", "Cahier des charges", "27 pages, 5 chapitres"), ("L2", "Code et tests", "14 tests, dépôt Git"),
                                         ("L3", "Environnement", "docker compose up"), ("L4", "Tableau de bord", "Streamlit + Power BI"),
                                         ("L5", "Article IEEE", "en anglais"), ("L6", "Rapport", "39 pages, 4 chapitres"), ("L7", "Vidéo", "4 min 47, sous-titrée"))):
    x, y = Emu(500000 + (i % 4) * 2850000), Emu(1600000 + (i // 4) * 2200000)
    c = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, x, y, Emu(2650000), Emu(1900000))
    c.fill.solid()
    c.fill.fore_color.rgb = RGBColor(0xee, 0xf3, 0xfa)
    c.line.color.rgb = BLEU
    texte(s, x + Emu(150000), y + Emu(150000), Emu(2350000), Emu(500000), code_, 16, BLEU, True)
    texte(s, x + Emu(150000), y + Emu(650000), Emu(2350000), Emu(600000), nom, 19, ENCRE, True)
    texte(s, x + Emu(150000), y + Emu(1250000), Emu(2350000), Emu(500000), detail, 14, GRIS)

s = diapo("Conclusion et perspectives")
puces(s, ["Chaîne Big Data complète et reproductible : une commande, 8 conteneurs, tests de recette réussis",
          "Détection expliquée (SHAP), rattachée à MITRE ATT&CK, alertes scellées dans un registre chaîné",
          "Résultat scientifique : le graphe aide sur les attaques connues et sans étiquette, mais son gain supervisé sur les attaques nouvelles vient en partie d'un biais du jeu de données",
          "Limites : un poste, un jeu de données principal, 5 000 flux/s non atteint",
          "Suite : jeux de données à plusieurs attaquants, réseaux de neurones sur graphes, déploiement en grappe"], taille=18)

s = p.slides.add_slide(VIDE)
fond = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, W, H)
fond.fill.solid()
fond.fill.fore_color.rgb = NUIT
fond.line.fill.background()
texte(s, 0, Emu(2700000), W, Emu(900000), "Merci de votre attention", 40, BLANC, True, PP_ALIGN.CENTER)
texte(s, 0, Emu(3600000), W, Emu(600000), "LOUA Pépé Marcel · Démonstration en direct : http://localhost:8501", 18, RGBColor(0x9c, 0xa8, 0xb8), al=PP_ALIGN.CENTER)
out = R / "documents" / "Soutenance GraphSOC LOUA Pépé Marcel.pptx"
p.save(out)
print(out, len(p.slides), "diapositives")
