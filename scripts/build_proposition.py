# -*- coding: utf-8 -*-
"""Proposition de projet GraphSOC dans la mise en forme du compte rendu TP2 MongoDB
(meme page de garde, en-tetes, pied de page, sommaire et styles Garamond).
Le .docx du TP2 sert de gabarit : on garde la page de garde et le sommaire, on remplace le corps.
Usage : python build_proposition.py"""
import html, pathlib, re, shutil, zipfile
from lxml import etree
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent.parent
MOD = ROOT / "modeles"
GABARIT = ROOT.parent.parent / "TP2 – NoSQL orienté documents avec MongoDB.docx"
OUT = ROOT / "Proposition de projet GraphSOC LOUA Pépé Marcel.docx"
W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
NS = {"w": W}
esc = lambda t: html.escape(t, quote=False)
GAR = '<w:rFonts w:ascii="Garamond" w:hAnsi="Garamond" w:cs="Garamond"/>'
MONO = '<w:rFonts w:ascii="Consolas" w:hAnsi="Consolas" w:cs="Consolas"/>'
FR = '<w:lang w:val="fr-FR"/>'


def run(t, rpr=""):
    return f'<w:r><w:rPr>{rpr}</w:rPr><w:t xml:space="preserve">{esc(t)}</w:t></w:r>'


def inline(text, size=24, extra=""):
    sz = f'<w:sz w:val="{size}"/><w:szCs w:val="{size}"/>'
    out = ""
    for part in re.split(r"(\*\*[^*]+\*\*|`[^`]+`|_[^_]+_)", text):
        if part.startswith("**") and part.endswith("**") and len(part) > 4:
            out += run(part[2:-2], GAR + "<w:b/><w:bCs/>" + extra + sz + FR)
        elif part.startswith("`") and part.endswith("`") and len(part) > 2:
            out += run(part[1:-1], MONO + f'<w:noProof/><w:sz w:val="{size-4}"/><w:szCs w:val="{size-4}"/>')
        elif part.startswith("_") and part.endswith("_") and len(part) > 2 and " " not in part[:2]:
            out += run(part[1:-1], GAR + "<w:i/><w:iCs/>" + extra + sz + FR)
        elif part:
            out += run(part, GAR + extra + sz + FR)
    return out


B = []
add = B.append
bm = [500]


def titre1(t):
    bm[0] += 1
    add(f'<w:p><w:pPr><w:pStyle w:val="Titre1"/><w:keepNext/><w:keepLines/><w:spacing w:before="300" w:after="160"/><w:jc w:val="both"/></w:pPr>'
        f'<w:bookmarkStart w:id="{bm[0]}" w:name="_Toc9{bm[0]}"/>'
        f'{run(t, GAR + "<w:b/><w:bCs/><w:color w:val=\"1F3864\"/><w:sz w:val=\"36\"/><w:szCs w:val=\"36\"/>" + FR)}'
        f'<w:bookmarkEnd w:id="{bm[0]}"/></w:p>')


def titre2(t):
    bm[0] += 1
    add(f'<w:p><w:pPr><w:pStyle w:val="Titre2"/><w:keepNext/><w:keepLines/><w:spacing w:before="200" w:after="100"/><w:jc w:val="both"/></w:pPr>'
        f'<w:bookmarkStart w:id="{bm[0]}" w:name="_Toc9{bm[0]}"/>'
        f'{run(t, GAR + "<w:b/><w:bCs/><w:color w:val=\"000000\"/><w:sz w:val=\"30\"/><w:szCs w:val=\"30\"/>" + FR)}'
        f'<w:bookmarkEnd w:id="{bm[0]}"/></w:p>')


def para(t, keep=False):
    add(f'<w:p><w:pPr>{"<w:keepNext/>" if keep else ""}<w:spacing w:after="100"/><w:jc w:val="both"/></w:pPr>{inline(t)}</w:p>')


def puces(items):
    for t in items:
        add(f'<w:p><w:pPr><w:pStyle w:val="Paragraphedeliste"/><w:numPr><w:ilvl w:val="0"/><w:numId w:val="1"/></w:numPr>'
            f'<w:spacing w:after="40"/><w:jc w:val="both"/></w:pPr>{inline(t)}</w:p>')
    add('<w:p><w:pPr><w:spacing w:after="0" w:line="120" w:lineRule="exact"/></w:pPr></w:p>')


def code(lignes):
    for i, c in enumerate(lignes):
        last = i == len(lignes) - 1
        add(f'<w:p><w:pPr>{"" if last else "<w:keepNext/>"}<w:shd w:val="clear" w:color="auto" w:fill="F2F2F2"/>'
            f'<w:spacing w:after="{120 if last else 0}" w:line="240" w:lineRule="auto"/><w:ind w:left="284"/></w:pPr>'
            f'{run(c, MONO + "<w:noProof/><w:sz w:val=\"19\"/><w:szCs w:val=\"19\"/>")}</w:p>')


num = {"Figure": 0, "Tableau": 0}


def legende(kind, texte, keep=False):
    num[kind] += 1
    rpr = GAR + '<w:color w:val="2F5496"/><w:sz w:val="22"/><w:szCs w:val="22"/>' + FR
    add(f'<w:p><w:pPr><w:pStyle w:val="Lgende"/>{"<w:keepNext/>" if keep else ""}<w:spacing w:before="40" w:after="160"/><w:jc w:val="center"/></w:pPr>'
        f'{run(kind + " ", rpr)}<w:r><w:rPr>{rpr}</w:rPr><w:fldChar w:fldCharType="begin"/></w:r>'
        f'<w:r><w:rPr>{rpr}</w:rPr><w:instrText xml:space="preserve"> SEQ {kind} \\* ARABIC </w:instrText></w:r>'
        f'<w:r><w:rPr>{rpr}</w:rPr><w:fldChar w:fldCharType="separate"/></w:r>{run(str(num[kind]), rpr)}'
        f'<w:r><w:rPr>{rpr}</w:rPr><w:fldChar w:fldCharType="end"/></w:r>{run(" : " + texte, rpr)}</w:p>')


def tableau(titre, lignes, widths, size=21):
    legende("Tableau", titre, keep=True)
    total = 9360
    widths = [round(w * total / sum(widths)) for w in widths]
    rows = ""
    for i, ln in enumerate(lignes):
        cells = ""
        for j, t in enumerate(ln):
            fill = '<w:shd w:val="clear" w:color="auto" w:fill="D9E2F3"/>' if i == 0 else ""
            c = inline(f"**{t}**" if i == 0 else t, size)
            cells += (f'<w:tc><w:tcPr><w:tcW w:w="{widths[j]}" w:type="dxa"/>{fill}<w:vAlign w:val="center"/></w:tcPr>'
                      f'<w:p><w:pPr>{"<w:keepNext/>" if i < len(lignes) - 1 else ""}<w:spacing w:before="30" w:after="30" w:line="240" w:lineRule="auto"/></w:pPr>{c}</w:p></w:tc>')
        rows += f'<w:tr><w:trPr><w:cantSplit/>{"<w:tblHeader/>" if i == 0 else ""}</w:trPr>{cells}</w:tr>'
    grid = "".join(f'<w:gridCol w:w="{x}"/>' for x in widths)
    b = "".join(f'<w:{s} w:val="single" w:sz="4" w:space="0" w:color="8EAADB"/>' for s in ("top", "left", "bottom", "right", "insideH", "insideV"))
    add(f'<w:tbl><w:tblPr><w:tblW w:w="{total}" w:type="dxa"/><w:jc w:val="center"/><w:tblBorders>{b}</w:tblBorders>'
        f'<w:tblLayout w:type="fixed"/><w:tblCellMar><w:left w:w="85" w:type="dxa"/><w:right w:w="85" w:type="dxa"/></w:tblCellMar></w:tblPr>'
        f'<w:tblGrid>{grid}</w:tblGrid>{rows}</w:tbl>'
        f'<w:p><w:pPr><w:spacing w:after="60"/></w:pPr></w:p>')


medias = []


def figure(base, texte, largeur_cm):
    png = MOD / f"{base}_hd.png"
    w, h = Image.open(png).size
    n = len(medias) + 1
    rid = f"rIdGS{n}"
    medias.append((rid, f"media/gs_{base}.png", png))
    cx = int(largeur_cm * 360000)
    cy = int(cx * h / w)
    a = "http://schemas.openxmlformats.org/drawingml/2006"
    add(f'<w:p><w:pPr><w:keepNext/><w:spacing w:before="120" w:after="40"/><w:jc w:val="center"/></w:pPr><w:r><w:rPr><w:noProof/></w:rPr><w:drawing>'
        f'<wp:inline distT="0" distB="0" distL="0" distR="0"><wp:extent cx="{cx}" cy="{cy}"/><wp:effectExtent l="0" t="0" r="0" b="0"/>'
        f'<wp:docPr id="{900 + n}" name="Figure GS {n}" descr="{html.escape(texte)}"/>'
        f'<wp:cNvGraphicFramePr><a:graphicFrameLocks xmlns:a="{a}/main" noChangeAspect="1"/></wp:cNvGraphicFramePr>'
        f'<a:graphic xmlns:a="{a}/main"><a:graphicData uri="{a}/picture"><pic:pic xmlns:pic="{a}/picture">'
        f'<pic:nvPicPr><pic:cNvPr id="0" name="{base}.png"/><pic:cNvPicPr/></pic:nvPicPr>'
        f'<pic:blipFill><a:blip r:embed="{rid}"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill>'
        f'<pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr>'
        f'</pic:pic></a:graphicData></a:graphic></wp:inline></w:drawing></w:r></w:p>')
    legende("Figure", texte)


def saut_page():
    add('<w:p><w:r><w:br w:type="page"/></w:r></w:p>')


# ================================================================== contenu
titre1("Résumé")
para("Ce document propose le sujet du projet de fin de module Big Data : **GraphSOC**, un mini-centre de supervision de la sécurité (SOC) "
     "qui détecte en temps réel les intrusions réseau et reconstitue le chemin d'un attaquant à l'intérieur du réseau (mouvement latéral) "
     "grâce à un graphe. La plateforme reprend la chaîne vue en cours : sources, ingestion, stockage, nettoyage, traitement et visualisation, "
     "avec Kafka, Spark et les quatre bases NoSQL étudiées (MongoDB, Cassandra, Redis et Neo4j).")
para("**Titre scientifique proposé :** _GraphSOC: A Graph-Enhanced Polyglot NoSQL Big Data Framework for Real-Time Network Intrusion Detection and Lateral Movement Discovery._")
para("**Question centrale :** des indicateurs calculés sur le graphe des communications (centralité, communautés, nombre de machines contactées) "
     "améliorent-ils la détection des attaques furtives par rapport à un modèle qui analyse chaque connexion isolément ? "
     "Le travail sera mené de bout en bout et rédigé sous la forme d'un article scientifique au format IEEE, accompagné d'un tableau de bord décisionnel.")

titre1("I. Présentation du projet")
titre2("I.1 Contexte")
para("Un réseau d'entreprise produit chaque jour des millions d'événements : connexions, journaux système, alertes. Les équipes SOC doivent "
     "les collecter, les corréler et réagir en quelques minutes. Ce volume, cette vitesse et cette variété en font un cas typique de Big Data.")
para("Les systèmes de détection d'intrusions (IDS) classiques jugent chaque flux réseau isolément. Ils repèrent bien un balayage de ports brutal "
     "ou un déni de service, mais ratent l'attaquant qui progresse lentement d'une machine à l'autre. Or ce comportement se lit naturellement "
     "dans un **graphe** de « qui communique avec qui » : une machine compromise change soudain de place dans ce graphe.")
titre2("I.2 Problématique")
para("**Comment concevoir une architecture Big Data distribuée capable d'ingérer et d'analyser en temps réel de gros volumes de trafic réseau, "
     "en servant chaque besoin d'un SOC par le modèle NoSQL le plus adapté, et en exploitant la structure des communications pour mieux détecter "
     "les attaques furtives ?**")
titre2("I.3 Questions de recherche")
tableau("Questions de recherche et méthode de réponse", [
    ["Question", "Énoncé", "Méthode de réponse"],
    ["QR1", "Les indicateurs de graphe (Neo4j) améliorent-ils la détection, surtout pour les classes rares et furtives ?",
     "Modèle « flux seul » contre modèle « flux + graphe » : F1 par classe, rappel, taux de faux positifs"],
    ["QR2", "L'architecture tient-elle le débit et la latence d'un SOC sur un poste étudiant ?",
     "Débit Kafka → Spark → Cassandra, délai entre l'arrivée d'un flux et l'alerte"],
    ["QR3", "La persistance polyglotte est-elle plus rapide qu'une base unique pour les requêtes d'un SOC ?",
     "Mêmes requêtes exécutées sur MongoDB seul puis sur la base spécialisée"],
], [1.2, 5, 5])
para("**Hypothèse principale (QR1) :** une machine compromise contacte soudain beaucoup d'hôtes nouveaux et devient un relais dans le graphe. "
     "Ces signaux devraient augmenter le rappel sur les classes Botnet, Infiltration et PortScan sans multiplier les fausses alertes.")
titre2("I.4 Positionnement par rapport aux sujets proposés")
para("Le sujet rejoint les deux propositions cybersécurité de l'encadrant : la détection d'intrusions et le partage de renseignement sur les menaces (CTI). "
     "Il en reprend aussi l'idée de traçabilité infalsifiable des alertes, proposée ici en option (section VII.4). Il comporte enfin un volet "
     "décisionnel complet (section VII.3), qui peut constituer à lui seul la version « processus décisionnel Big Data » du projet.")

titre1("II. Objectifs")
titre2("II.1 Objectif général")
para("Concevoir et réaliser une plateforme Big Data de détection d'intrusions qui combine Kafka, Spark, MongoDB, Cassandra, Redis et Neo4j, "
     "chacune utilisée pour le besoin auquel elle répond le mieux, puis évaluer scientifiquement l'apport du graphe à la détection.")
titre2("II.2 Compétences visées")
tableau("Compétences nouvelles travaillées dans le projet", [
    ["Domaine", "Ce qui est appris", "Outils"],
    ["Analyse réseau", "Caractériser des flux, reconnaître la signature des attaques", "CICFlowMeter, Wireshark, Zeek (option)"],
    ["Renseignement sur les menaces", "Consommer des indicateurs de compromission (IOC), format STIX 2.1, réputation d'IP", "AbuseIPDB, AlienVault OTX"],
    ["Référentiel d'attaque", "Rattacher une détection à une tactique et une technique", "MITRE ATT&CK, ATT&CK Navigator"],
    ["Ingénierie SOC / SIEM", "Collecter, normaliser, corréler, alerter, mesurer le MTTD", "Kafka, Spark Structured Streaming"],
    ["Apprentissage pour la sécurité", "Classes déséquilibrées, détection d'anomalies, explicabilité", "Spark MLlib, scikit-learn, SHAP"],
    ["Analyse de graphe", "Chemins d'attaque, centralité, communautés", "Neo4j, Cypher, Graph Data Science"],
    ["Recherche scientifique", "Protocole expérimental, rédaction au format IEEE", "LaTeX, Overleaf, Zotero"],
], [3, 5, 3.4])
titre2("II.3 Objectifs mesurables")
tableau("Indicateurs cibles", [
    ["Indicateur", "Cible"],
    ["Flux réseau ingérés", "Environ 2,8 millions (CIC-IDS2017 complet)"],
    ["Débit d'ingestion soutenu", "Au moins 5 000 flux par seconde sur un poste de 16 Go"],
    ["Délai entre un flux et l'alerte affichée", "Moins de 3 secondes"],
    ["Vérification d'une IP dans la liste noire Redis", "Moins de 5 ms"],
    ["Recherche d'un chemin d'attaque dans Neo4j", "Moins de 500 ms"],
    ["Taux de faux positifs du meilleur modèle", "Moins de 1 %"],
    ["Démarrage de toute la plateforme", "Une seule commande docker compose up"],
], [6, 5])

titre1("III. Acteurs et cas d'utilisation")
tableau("Acteurs de la plateforme", [
    ["Acteur", "Rôle", "Actions principales"],
    ["Analyste SOC", "Surveille et traite les alertes", "Consulter les alertes, investiguer dans le graphe, qualifier un incident, bloquer une IP"],
    ["RSSI", "Pilote la sécurité", "Suivre les indicateurs du SOC et la couverture MITRE ATT&CK"],
    ["Administrateur", "Responsable technique", "Déployer la plateforme, entraîner les modèles, surveiller les bases"],
    ["Rejoueur de trafic", "Acteur système", "Rejouer les flux des jeux de données comme un trafic réel"],
    ["Plateforme CTI", "Service externe", "Fournir la réputation des adresses IP et des IOC"],
], [2.6, 3, 6])
para("Le diagramme de cas d'utilisation ci-dessous, réalisé avec PowerAMC, résume les interactions de chaque acteur avec la plateforme.", keep=True)
figure("GraphSOC_CasUtilisation", "Diagramme de cas d'utilisation (PowerAMC)", 15.5)

titre1("IV. Données")
titre2("IV.1 Jeux de données")
tableau("Sources de données", [
    ["Source", "Contenu", "Usage"],
    ["CIC-IDS2017 (Canadian Institute for Cybersecurity)", "Environ 2,8 millions de flux sur 5 jours, attaques étiquetées (DoS, DDoS, PortScan, force brute, attaques web, botnet, infiltration)", "Entraînement et test principal"],
    ["UNSW-NB15 (UNSW Canberra)", "Environ 2,5 millions d'enregistrements, 9 familles d'attaques", "Test de généralisation sur un autre réseau"],
    ["API AbuseIPDB et AlienVault OTX", "Réputation des IP et indicateurs de compromission", "Enrichissement en temps réel"],
    ["Référentiel MITRE ATT&CK", "Tactiques et techniques d'attaque", "Classement des alertes"],
], [3.4, 5.6, 2.6])
para("Les volumes sont donnés à titre indicatif et seront confirmés au téléchargement. Les deux jeux sont publics et destinés à la recherche ; "
     "aucun trafic réel d'un tiers n'est utilisé.")
titre2("IV.2 Traitement en ELT")
para("Conformément à la démarche vue en cours, les données sont d'abord **chargées telles quelles** dans la zone brute (MinIO ou HDFS), "
     "puis transformées avec Spark. La donnée d'origine reste ainsi disponible comme preuve pour une analyse forensique.")
puces(["**Zone Bronze :** fichiers CSV bruts et messages Kafka archivés.",
       "**Zone Silver :** données nettoyées (valeurs infinies, doublons, étiquettes incohérentes, champs normalisés).",
       "**Zone Gold :** variables calculées pour la détection, alertes et agrégats destinés au tableau de bord."])

titre1("V. Architecture technique")
titre2("V.1 Vue d'ensemble")
para("L'architecture applique au SOC la chaîne Sources → Ingestion → Stockage → Nettoyage → Traitement → Visualisation. "
     "Tous les composants tournent sous Docker Compose sur un seul poste, avec authentification sur chaque base et ports publiés uniquement en local.", keep=True)
figure("GraphSOC_Architecture", "Architecture technique de GraphSOC (Microsoft Visio)", 15.5)
para("Le rejoueur lit les fichiers CSV et publie chaque flux dans Kafka, comme le ferait une sonde réseau. Le collecteur CTI y publie la réputation "
     "des IP. Kafka archive les messages bruts dans MinIO et les transmet à Spark Structured Streaming, qui applique les règles, calcule les "
     "variables, exécute le modèle et écrit les résultats dans les quatre bases. Les tableaux de bord lisent ces bases.")
titre2("V.2 Rôle de chaque base NoSQL")
tableau("Répartition des données et théorème CAP", [
    ["Base", "Données stockées", "Justification", "Priorité CAP"],
    ["Cassandra", "Flux et journaux horodatés, partitionnés par IP et par jour, avec durée de rétention (TTL)",
     "Écritures massives ; requête « tout ce qu'a fait cette IP entre 14 h et 15 h »", "Disponibilité : ne jamais perdre un journal"],
    ["MongoDB", "Alertes, incidents, IOC au format STIX 2.1, réponses des API CTI",
     "Schéma souple (chaque source CTI a son format), agrégations", "Cohérence : un incident ne doit pas être perdu"],
    ["Redis", "Liste noire d'IP, compteurs glissants, cache de réputation, alertes Pub/Sub",
     "Réponse en mémoire en moins de 5 ms, vérification à chaque flux", "Rapidité"],
    ["Neo4j", "Hôtes, IP, services, utilisateurs, alertes, techniques ATT&CK et leurs relations",
     "Chemins d'attaque, PageRank, communautés (Louvain)", "Cohérence à terme"],
], [1.7, 3.8, 3.8, 2.3])

titre1("VI. Modélisation des données")
titre2("VI.1 Modèle conceptuel des données (Merise)")
para("Le modèle conceptuel décrit les données métier une seule fois, indépendamment des bases. Chaque base NoSQL en reprend la partie qui la concerne, "
     "sous la forme adaptée à ses requêtes. Un flux est émis par une adresse IP et reçu par une autre ; une alerte est déclenchée par un ou plusieurs "
     "flux, rattachée à des techniques ATT&CK et regroupée dans un incident traité par un analyste.", keep=True)
figure("GraphSOC_MCD", "Modèle conceptuel des données (PowerAMC, notation Merise)", 15.5)
titre2("VI.2 Modèle du graphe d'attaque (Neo4j)")
para("Le graphe relie les hôtes internes, les IP externes, les services exposés, les utilisateurs, les alertes et les techniques ATT&CK. "
     "La relation CONNECTE entre deux hôtes internes matérialise le mouvement latéral.", keep=True)
figure("GraphSOC_GrapheNeo4j", "Modèle du graphe d'attaque Neo4j (Microsoft Visio)", 13.5)
para("Exemple de requête : chemins de moins de 4 sauts entre une IP externe malveillante et un serveur critique.", keep=True)
code(["MATCH p = (x:IPExterne)-[:CONNECTE*1..4]->(h:Hote {criticite: 'haute'})",
      "WHERE x.reputation < 20",
      "RETURN p ORDER BY length(p) LIMIT 10;"])

titre1("VII. Démarche de détection")
titre2("VII.1 Trois couches complémentaires")
puces(["**Règles et renseignement (temps réel, Redis) :** IP présente en liste noire ou mal notée par AbuseIPDB / OTX, seuils dépassés "
       "(nombreuses connexions refusées en une minute pour un balayage, échecs répétés pour une force brute SSH ou FTP).",
       "**Apprentissage automatique (Spark MLlib) :** classification des flux en normal, DoS, DDoS, PortScan, force brute, attaque web, botnet ou infiltration. "
       "Deux jeux de variables sont comparés : les variables « flux » (durée, octets, paquets, drapeaux TCP, environ 80 colonnes CICFlowMeter) "
       "et les variables « graphe » (degré sortant, nouveaux hôtes contactés, PageRank, communauté Louvain, centralité d'intermédiarité).",
       "**Analyse de graphe (Neo4j, Cypher) :** recherche des chemins d'attaque et des machines qui deviennent soudain des relais."])
para("Les modèles comparés sont la forêt aléatoire, le gradient boosting, la régression logistique et, pour les attaques inconnues, l'Isolation Forest "
     "(non supervisé). Le déséquilibre des classes est traité par pondération et suréchantillonnage. Les valeurs SHAP expliquent à l'analyste "
     "pourquoi un flux est jugé suspect.")
titre2("VII.2 Rattachement au référentiel MITRE ATT&CK")
tableau("Exemples de correspondance entre détections et techniques ATT&CK", [
    ["Détection", "Technique ATT&CK", "Tactique"],
    ["Balayage de ports", "T1046 Network Service Discovery", "Découverte"],
    ["Force brute SSH / FTP", "T1110 Brute Force", "Accès aux identifiants"],
    ["Attaque web (injection SQL, XSS)", "T1190 Exploit Public-Facing Application", "Accès initial"],
    ["Déni de service", "T1498 Network Denial of Service", "Impact"],
    ["Mouvement latéral entre hôtes", "T1021 Remote Services", "Mouvement latéral"],
], [4, 4.6, 3])
titre2("VII.3 Volet décisionnel")
para("Un modèle en étoile (faits : alertes ; dimensions : temps, IP source, IP cible, type d'attaque, technique ATT&CK, gravité) alimente un tableau de bord Power BI destiné au RSSI.", keep=True)
tableau("Indicateurs clés du tableau de bord SOC", [
    ["Indicateur", "Décision éclairée"],
    ["Alertes par gravité, type et heure", "Où concentrer les analystes"],
    ["Délai moyen de détection (MTTD)", "La détection est-elle assez rapide ?"],
    ["Taux de faux positifs par règle et par modèle", "Quelles règles ajuster ou retirer"],
    ["Top des IP attaquantes, pays, réputation", "Quelles IP bloquer au pare-feu"],
    ["Couverture MITRE ATT&CK (carte de chaleur)", "Quelles techniques ne sont pas encore détectées"],
], [5.5, 5.5])
titre2("VII.4 Option : traçabilité des alertes par blockchain")
para("Si le temps le permet, chaque lot d'alertes est haché (SHA-256, arbre de Merkle) et son empreinte est ancrée dans une blockchain locale "
     "(Ganache ou Hyperledger Fabric). Toute modification d'une alerte après coup devient détectable, ce qui fournit une piste d'audit infalsifiable.")

titre1("VIII. Protocole expérimental")
tableau("Métriques d'évaluation", [
    ["QR", "Métrique", "Cible ou comparaison"],
    ["QR1", "F1 macro et F1 par classe, rappel sur Botnet, Infiltration et PortScan", "Gain du modèle « flux + graphe », test de McNemar"],
    ["QR1", "Taux de faux positifs", "Moins de 1 %"],
    ["QR1", "Généralisation : entraînement sur CIC-IDS2017, test sur UNSW-NB15", "Perte de F1 mesurée et discutée"],
    ["QR2", "Débit Kafka → Spark → Cassandra", "Au moins 5 000 flux/s"],
    ["QR2", "Délai flux → alerte", "Moins de 3 s"],
    ["QR3", "Latence p50 / p95 par requête, MongoDB seul contre base spécialisée", "Tableau comparatif"],
], [1, 6, 4.4])
puces(["**Découpage temporel :** entraînement et test sur des jours de capture différents, pour éviter toute fuite de données.",
       "**Répétabilité :** 5 exécutions par mesure de performance, moyenne et écart-type.",
       "**Reproductibilité :** code versionné sous Git, graine aléatoire fixée, déploiement en une commande, jeux de données publics cités.",
       "**Limite connue :** CIC-IDS2017 contient des erreurs d'étiquetage documentées ; la version corrigée publiée par Engelen et al. sera utilisée."])

titre1("IX. Valorisation scientifique")
para("Les résultats seront rédigés sous la forme d'un article au format IEEE conférence (deux colonnes, 6 à 8 pages), avec le plan suivant :")
puces(["**Abstract** et mots-clés.",
       "**Introduction :** limites des IDS par flux, problématique, questions de recherche, contributions.",
       "**Related Work :** IDS par apprentissage sur CIC-IDS2017 et UNSW-NB15, détection par graphe, architectures SIEM Big Data, persistance polyglotte.",
       "**Proposed Framework :** architecture, rôle de chaque base, modèle du graphe d'attaque.",
       "**Methodology :** données, ELT, variables, modèles, protocole.",
       "**Experimental Results :** résultats de QR1 à QR3 et étude d'un chemin d'attaque reconstitué.",
       "**Discussion, Conclusion and Future Work :** apport du graphe, limites, réseaux de neurones sur graphes (GNN), déploiement en cluster."])

titre1("X. Planning prévisionnel")
tableau("Planning sur huit semaines après validation du sujet", [
    ["Semaine", "Tâches", "Jalon"],
    ["S1", "Docker Compose (Kafka, Spark, MinIO, 4 bases sécurisées), étude des jeux de données, état de l'art", "Environnement opérationnel"],
    ["S2", "Rejoueur Kafka, collecteur CTI, dépôt brut dans MinIO", "Zone Bronze alimentée"],
    ["S3", "Nettoyage PySpark, chargement de Cassandra et MongoDB", "Zone Silver, bases alimentées"],
    ["S4", "Règles temps réel (Spark Streaming + Redis), graphe Neo4j et indicateurs GDS", "Premières alertes en direct"],
    ["S5", "Modèles « flux seul » et « flux + graphe », SHAP, rattachement ATT&CK", "Résultats QR1"],
    ["S6", "Bancs d'essai QR2 et QR3, tableau de bord Power BI", "Résultats QR2 et QR3"],
    ["S7", "Rédaction de l'article (option blockchain si le temps le permet)", "Brouillon complet"],
    ["S8", "Relecture, démonstration d'une attaque rejouée en direct, soutenance", "Livraison finale"],
], [1.3, 6.6, 3.2])

titre1("XI. Livrables")
tableau("Livrables du projet", [
    ["N°", "Livrable", "Description"],
    ["L1", "Cahier des charges", "Rédigé après validation du sujet"],
    ["L2", "Code source", "Dépôt Git : rejoueur, traitements Spark, modèles, scripts d'initialisation"],
    ["L3", "Environnement", "docker-compose.yml, fichier .env.example, README"],
    ["L4", "Tableau de bord", "Fichier Power BI et tableau de bord temps réel"],
    ["L5", "Article scientifique", "PDF au format IEEE"],
    ["L6", "Soutenance", "Présentation et démonstration en direct"],
], [1, 3.2, 7])

titre1("XII. Risques et parades")
tableau("Principaux risques", [
    ["Risque", "Parade"],
    ["Erreurs d'étiquetage connues dans CIC-IDS2017", "Version corrigée publiée par des chercheurs, limite signalée dans l'article"],
    ["Adresses IP absentes de certaines versions du jeu", "Utiliser les fichiers CSV complets, avec IP, pour construire le graphe"],
    ["Mémoire insuffisante pour lancer tous les services", "Mémoire limitée par conteneur, Spark en mode local, échantillon pour les tests"],
    ["Gain du graphe faible sur QR1", "Un résultat négatif bien mesuré et discuté reste publiable"],
    ["Retard sur le planning", "Priorité au pipeline et au tableau de bord ; blockchain et Zeek en option"],
], [5, 6])

titre1("Conclusion")
para("GraphSOC permet de mettre en œuvre l'ensemble de la chaîne Big Data du module sur un cas concret de cybersécurité, en justifiant le choix "
     "de chaque base par la nature des données et des requêtes. La question de l'apport du graphe à la détection donne au projet une contribution "
     "mesurable, publiable sous forme d'article, tandis que le tableau de bord en fait un véritable outil d'aide à la décision pour un SOC. "
     "Ce sujet est soumis à votre validation ; il peut être ajusté selon vos remarques.")

titre1("Références")
for r in ["I. Sharafaldin, A. H. Lashkari, A. A. Ghorbani, « Toward Generating a New Intrusion Detection Dataset and Intrusion Traffic Characterization », ICISSP, 2018.",
          "N. Moustafa, J. Slay, « UNSW-NB15: A Comprehensive Data Set for Network Intrusion Detection Systems », MilCIS, IEEE, 2015.",
          "G. Engelen, V. Rimmer, W. Joosen, « Troubleshooting an Intrusion Detection Dataset: the CICIDS2017 Case Study », IEEE Security and Privacy Workshops, 2021.",
          "B. E. Strom et al., « MITRE ATT&CK: Design and Philosophy », The MITRE Corporation, 2018.",
          "M. Zaharia et al., « Apache Spark: A Unified Engine for Big Data Processing », Communications of the ACM, 59(11), 2016.",
          "S. M. Lundberg, S.-I. Lee, « A Unified Approach to Interpreting Model Predictions », NeurIPS, 2017."]:
    puces([r])

# ================================================================== assemblage
tmp = ROOT / "_gabarit"
if tmp.exists():
    shutil.rmtree(tmp)
with zipfile.ZipFile(GABARIT) as z:
    z.extractall(tmp)
doc = tmp / "word" / "document.xml"
tree = etree.parse(str(doc))
root = tree.getroot()
body = root.find("w:body", NS)
elems = list(body)
# 0 : vide, 1 : page de garde (+ fin de section), 2 : sommaire, 3 : fin de section du sommaire, 4..n-2 : corps, n-1 : sectPr final
for el in elems[4:-1]:
    body.remove(el)

# page de garde : textes
T = list(elems[1].iter(f"{{{W}}}t"))
def set_t(i, txt, sz=None):
    T[i].text = txt
    if sz:
        rpr = T[i].getparent().find("w:rPr", NS)
        for tag in ("sz", "szCs"):
            e = rpr.find(f"w:{tag}", NS)
            if e is not None:
                e.set(f"{{{W}}}val", str(sz))
for base in (0, 4):                       # parchemin (Choice + Fallback)
    set_t(base, ""); set_t(base + 1, ""); set_t(base + 2, "GraphSOC", 72); set_t(base + 3, "")
for i in (8, 9):                          # titre au-dessus du parchemin
    set_t(i, "Proposition de projet", 48)
for i in (11, 14):
    set_t(i, " 3ème Année Cycle Ingénieur – Cybersécurité"); set_t(i + 1, "")

# corps
frag = etree.fromstring(
    f'<w:body xmlns:w="{W}" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
    f'xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing">{"".join(B)}</w:body>')
pos = list(body).index(elems[3]) + 1
for i, el in enumerate(frag):
    body.insert(pos + i, el)
tree.write(str(doc), xml_declaration=True, encoding="UTF-8", standalone=True)

# relations : nouvelles figures, embleme a la place du logo TP, nettoyage des images inutilisees
rels_p = tmp / "word" / "_rels" / "document.xml.rels"
rels = rels_p.read_text(encoding="utf-8")
shutil.copy(MOD / "GraphSOC_embleme.png", tmp / "word" / "media" / "gs_embleme.png")
rels = re.sub(r'(Id="rId9"[^>]*Target=")media/[^"]+"', r'\1media/gs_embleme.png"', rels)
for rid, target, src in medias:
    shutil.copy(src, tmp / "word" / target)
    rels = rels.replace("</Relationships>", f'<Relationship Id="{rid}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="{target}"/></Relationships>')
xml = doc.read_text(encoding="utf-8")
used = set(re.findall(r'r:(?:embed|id|link)="([^"]+)"', xml))
for m in re.finditer(r'<Relationship Id="([^"]+)" Type="[^"]+/image" Target="([^"]+)"/>', rels):
    if m.group(1) not in used:
        rels = rels.replace(m.group(0), "")
rels_p.write_text(rels, encoding="utf-8")
refs = set(re.findall(r'Target="media/([^"]+)"', rels))
for p in (tmp / "word" / "_rels").glob("*.rels"):
    refs |= set(re.findall(r'Target="media/([^"]+)"', p.read_text(encoding="utf-8")))
for f in (tmp / "word" / "media").iterdir():
    if f.name not in refs:
        f.unlink()
# sommaire plus compact : il doit tenir sur une page
st_p = tmp / "word" / "styles.xml"
st = st_p.read_text(encoding="utf-8")
for sid in ("TM1", "TM2"):
    i = st.index(f'w:styleId="{sid}"'); j = st.index("</w:style>", i)
    st = st[:i] + st[i:j].replace('<w:spacing w:after="100"/>', '<w:spacing w:after="40"/>') + st[j:]
st_p.write_text(st, encoding="utf-8")
# le type png doit etre declare
ct = (tmp / "[Content_Types].xml").read_text(encoding="utf-8")
if 'Extension="png"' not in ct:
    ct = ct.replace("<Default ", '<Default Extension="png" ContentType="image/png"/><Default ', 1)
    (tmp / "[Content_Types].xml").write_text(ct, encoding="utf-8")

if OUT.exists():
    OUT.unlink()
with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
    for f in sorted(tmp.rglob("*")):
        if f.is_file():
            z.write(f, f.relative_to(tmp).as_posix())
shutil.rmtree(tmp)
print(OUT, "figures:", num["Figure"], "tableaux:", num["Tableau"])
