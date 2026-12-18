"""Cahier des charges GraphSOC dans la mise en forme du rapport de stage CMC-CS : python scripts/build_cahier_stage.py

Le contenu vient de cahier_contenu.py (titres numerotes I. a X.) ; ce script le redistribue en cinq chapitres,
chacun avec sa page de titre, son en-tete, une introduction et une conclusion.
"""
import pathlib
import re

from PIL import Image

from gabarit_stage import ROOT, Rapport

r = Rapport()
MOD = ROOT / "modeles"
W_ = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"

# titre de premier niveau du contenu -> chapitre qu'il ouvre (les autres deviennent des sections)
CHAPITRES = {
    "I": ("I", "Présentation générale",
          "Ce chapitre situe le projet : son contexte, la problématique, les questions de recherche et le périmètre retenu.",
          "Le cadre du projet étant fixé, le chapitre suivant définit les acteurs et les exigences de la plateforme."),
    "II": ("II", "Acteurs et exigences",
           "Ce chapitre présente les utilisateurs de la plateforme et les exigences, fonctionnelles et non fonctionnelles, qu'elle doit satisfaire.",
           "Chaque exigence est priorisée et mesurable. Le chapitre suivant décrit les données et l'architecture qui y répondent."),
    "IV": ("III", "Données et architecture",
           "Ce chapitre présente les jeux de données, l'organisation du lac de données et l'architecture technique de la plateforme.",
           "L'architecture associe chaque besoin du SOC à une technologie. Le chapitre suivant détaille la modélisation des données et la méthode de détection."),
    "VI": ("IV", "Modélisation et détection",
           "Ce chapitre décrit le modèle de chaque base NoSQL, puis la méthode de détection et le protocole expérimental.",
           "Les modèles et la méthode sont définis. Le dernier chapitre fixe la sécurité, la recette, le planning et les risques."),
    "VIII": ("V", "Sécurité, recette et planning",
             "Ce chapitre précise les règles de sécurité, les tests d'acceptation, le planning, les livrables et les risques du projet.",
             "Ces éléments permettront de vérifier, à la livraison, que la plateforme répond au cahier des charges."),
}
etat = {"chap": None, "n1": 0, "n2": 0}


def fermer_chapitre():
    if etat["chap"]:
        r.h2("Conclusion")
        r.para(CHAPITRES[etat["chap"]][3])
        r.fin_section(236, r.entete(CHAPITRES[etat["chap"]][1]))


def titre1(t):
    m = re.match(r"([IVX]+)\. (.*)", t)
    if not m:                                   # « Conclusion » du cahier
        fermer_chapitre()
        etat["chap"] = None
        r.titre_centre(t, 40)
        return
    rom, nom = m.groups()
    if rom in CHAPITRES:
        fermer_chapitre()
        etat["chap"], etat["n1"] = rom, 0
        num, titre, intro, _ = CHAPITRES[rom]
        r.chapitre(num, titre)
        r.h1("Introduction")
        r.para(intro)
        if rom == "I":                          # le titre du chapitre I recouvre deja ses sections
            return
    etat["n1"] += 1
    etat["n2"] = 0
    r.h1(f"{etat['n1']}. {nom}")


def titre2(t):
    nom = re.sub(r"^[IVX]+\.\d+ ", "", t)
    if etat["n1"] == 0:                         # sous-sections d'un chapitre dont le titre vaut section
        etat["n1"] = 1
    etat["n2"] += 1
    r.h1(f"{etat['n2']}. {nom}") if etat["chap"] in ("I",) else r.h2(f"{etat['n1']}.{etat['n2']}. {nom}")


def figure(base, texte, largeur):
    r.figure(MOD / f"{base}_hd.png", texte, min(largeur, 15))


para, puces, tableau, code = r.para, r.puces, r.tableau, r.code


def produire(*_):
    pass


# ---------------------------------------------------------------- listes des figures et des tableaux
for i in range(27, 39):
    r.gab(i)
for i in range(27, 38):
    e = r.gab(i, {"Table des figures": "Liste des tableaux"})
    for t in e.iter(W_ + "instrText"):
        t.text = t.text.replace('"Figure"', '"Tableau"')
r.fin_section(39)

# ---------------------------------------------------------------- introduction
r.titre_centre("Introduction", 40)
r.para("Ce cahier des charges fait suite à la validation de la proposition **GraphSOC** par l'encadrant du module Big Data, le Pr. Hanine Mohamed. "
       "Il fixe ce que la plateforme doit faire, avec quelles données, quelle architecture et quels critères de réussite.")
r.para("Il est organisé en cinq chapitres : la présentation générale du projet, les acteurs et les exigences, les données et l'architecture, "
       "la modélisation et la méthode de détection, puis la sécurité, la recette et le planning.")
r.fin_section(129)

# ---------------------------------------------------------------- contenu
exec(compile((pathlib.Path(__file__).parent / "cahier_contenu.py").read_text(encoding="utf-8"), "cahier_contenu.py", "exec"))
r.fin_section(581, r.entete("Conclusion"))

# ---------------------------------------------------------------- references (derniere section du gabarit)
r.titre_centre("Bibliographie", 40)
r.puces([
    "L. Liu, G. Engelen, T. Lynar, D. Essam, W. Joosen, « Error prevalence in NIDS datasets: A case study on CIC-IDS-2017 and CSE-CIC-IDS-2018 », IEEE CNS, 2022.",
    "I. Sharafaldin, A. Habibi Lashkari, A. A. Ghorbani, « Toward generating a new intrusion detection dataset and intrusion traffic characterization », ICISSP, 2018.",
    "N. Moustafa, J. Slay, « UNSW-NB15: A comprehensive data set for network intrusion detection systems », MilCIS, 2015.",
    "MITRE ATT&CK : https://attack.mitre.org",
    "Documentation Apache Kafka, Hadoop HDFS, Apache Spark, Apache Cassandra, MongoDB, Redis, Neo4j Graph Data Science.",
])

# ---------------------------------------------------------------- page de garde
arch = Image.open(MOD / "GraphSOC_Architecture_v2_hd.png").convert("RGB")
cadre = Image.new("RGB", (1470, 834), "white")
arch.thumbnail((1400, 800), Image.LANCZOS)
cadre.paste(arch, ((1470 - arch.width) // 2, (834 - arch.height) // 2))
cadre.save(ROOT / "_garde.jpg", quality=92)
Image.open(MOD / "logo_isga.png").save(ROOT / "_logo_isga.png")
r.produire("Cahier des charges GraphSOC LOUA Pépé Marcel", {
    "Rapport de Stage": "Cahier des charges",
    "Conception d’un ": "Détection d’intrusions en temps réel par ",
    "chatbot": "graphe",
    " avec avatar pour l’accueil, l’orientation et l’assistance digitale des usagers de la ": " sur une architecture Big Data polyglotte : ",
    "CMC-CS – Digital Factory": "GraphSOC",
    "CMC-CS – Digital ": "GraphSOC",
    "Factory": "",
    "Encandrante de Stage": "Encadré par",
    "Encandrante Pédagogique": "Module",
    "Encandrante": "Encadré",
    " de Stage": " par",
    " Pédagogique": "",
    "Mme Hafsa EL-KAIME": "Pr. Hanine Mohamed",
    "Hafsa": "Pr. Hanine",
    " EL-KAIME": " Mohamed",
    "GHAZLAI\xa0N Yasmine": "Big Data",
    "Mme ": "",
    "Réalisé par": "Rédigé par",
    " Du 12 juin 2025 au 14 juillet 2025": " Du 26 novembre au 18 décembre 2026",
    "2024-2025": "2026-2027",
    " Ingénierie Informatique et Intelligence Artificielle": " 3ème Année Cycle Ingénieur – Cybersécurité",
}, ROOT / "_garde.jpg")
(ROOT / "_garde.jpg").unlink()
