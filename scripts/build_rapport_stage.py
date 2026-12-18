"""Rapport de realisation GraphSOC dans la mise en forme du rapport de stage CMC-CS : python scripts/build_rapport_stage.py"""
import numpy as np
from PIL import Image

from donnees_rapport import *  # noqa: F401,F403  (resultats et fonctions de formatage)
from gabarit_stage import ROOT, Rapport

r = Rapport()
q2 = {int(k): v for k, v in Q2.items()}
med = lambda v, c: float(np.median([x[c] for x in v]))
P50 = {k: med(v, "alerte_p50_ms") / 1000 for k, v in q2.items()}
P95 = {k: med(v, "alerte_p95_ms") / 1000 for k, v in q2.items()}
DEB = {k: med(v, "debit_traite") for k, v in q2.items()}
L3 = Q3["lectures_ms"]
n_demo = sum(x["n"] for x in DEMO["alertes"].values())
fp_demo = sum(x["fausses"] for x in DEMO["alertes"].values())
DF = {j: moy(D[j], "pr_auc")[0] for j in D}
bRF, bHG = A["comparaisons"][f"{RF} : F -> F+G"]["bootstrap"], A["comparaisons"][f"{HGB} : F -> F+G"]["bootstrap"]
MOD = ROOT / "modeles"
W_ = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"

# ============================================================ listes des figures et des tableaux
for i in range(27, 39):
    r.gab(i)
for i in range(27, 38):
    e = r.gab(i, {"Table des figures": "Liste des tableaux"})
    for t in e.iter(W_ + "instrText"):
        t.text = t.text.replace('"Figure"', '"Tableau"')
r.fin_section(39)

# ============================================================ resume et abstract
r.titre_centre("Résumé")
r.para("Ce rapport présente la réalisation de **GraphSOC**, une plateforme Big Data de détection d'intrusions réseau en temps réel, menée de bout en bout dans le cadre "
       "du module Big Data. La plateforme reprend toute la chaîne vue en cours : ingestion avec Kafka, lac de données HDFS organisé en zones Bronze, Silver et Gold, "
       "traitement avec Spark, puis stockage dans quatre bases NoSQL choisies chacune pour un besoin d'un centre de supervision de la sécurité (SOC) : Cassandra, MongoDB, Redis et Neo4j.")
r.para(f"Sur {n(QUAL['lignes_propres'])} flux réels du jeu CIC-IDS2017, la chaîne détecte, explique et trace une infiltration rejouée en temps réel, avec un délai médian de "
       f"{f(P50[1000])} seconde à 1 000 flux par seconde. L'étude scientifique montre que les variables de graphe améliorent la forêt aléatoire sur les attaques connues "
       "et constituent le meilleur signal pour détecter des anomalies sans étiquette, mais qu'une partie de leur succès apparent sur les attaques nouvelles vient d'un biais du jeu de données.")
r.para("**Mots-clés :** Big Data, cybersécurité, détection d'intrusions, graphe, Kafka, Spark, Cassandra, MongoDB, Redis, Neo4j, MITRE ATT&CK.", retrait=False)
r.saut_page()
r.titre_centre("Abstract")
r.para("This report presents **GraphSOC**, a Big Data platform for real-time network intrusion detection built end to end for the Big Data course. It covers the whole pipeline: "
       "Kafka ingestion, an HDFS data lake with Bronze, Silver and Gold zones, Spark processing, and four NoSQL stores, each serving one need of a security operations centre (SOC): "
       "Cassandra, MongoDB, Redis and Neo4j.")
r.para(f"On {QUAL['lignes_propres']:,} real flows from CIC-IDS2017, the pipeline detects, explains and traces a replayed infiltration in real time, with a median delay of "
       f"{P50[1000]:.2f} s at 1,000 flows per second. Graph features improve a random forest on known attacks and are the best signal for unsupervised anomaly detection, "
       "but part of their apparent success on unseen attacks comes from a bias of the dataset.")
r.para("**Keywords:** Big Data, cybersecurity, intrusion detection, graph, Kafka, Spark, Cassandra, MongoDB, Redis, Neo4j, MITRE ATT&CK.", retrait=False)
r.fin_section(117)

# ============================================================ introduction generale
r.titre_centre("Introduction Générale", 40)
r.citation("« Il n'existe que deux types d'entreprises : celles qui ont été piratées et celles qui le seront. »", "Robert Mueller, directeur du FBI, 2012")
r.para("Un réseau d'entreprise produit chaque jour des millions de connexions. Les équipes de supervision de la sécurité (SOC) doivent les collecter, les corréler et réagir en quelques minutes. "
       "Ce volume, cette vitesse et cette variété font de la détection d'intrusions un cas typique de Big Data.")
r.para("Les systèmes de détection classiques jugent chaque connexion isolément. Ils repèrent bien un déni de service ou un balayage brutal, mais laissent passer l'attaquant qui, "
       "après avoir pris le contrôle d'une machine, explore discrètement ses voisines. Chaque connexion paraît alors banale ; ce qui change, c'est la structure des échanges : "
       "qui parle à qui, combien de machines et de services sont contactés.")
r.para("D'où l'idée de **GraphSOC** : une plateforme qui analyse le trafic en temps réel avec les outils du module (Kafka, HDFS, Spark et quatre bases NoSQL) et qui ajoute "
       "au détecteur des variables calculées sur le graphe des communications. Le projet pose trois questions : le graphe améliore-t-il la détection ? La chaîne tient-elle le temps réel "
       "sur un poste étudiant ? Une base spécialisée par besoin est-elle plus efficace qu'une base unique ?")
r.para("Ce rapport est structuré en quatre chapitres. Le premier présente le contexte et les objectifs du projet. Le deuxième décrit l'analyse et la conception : exigences, "
       "architecture et modèles de données. Le troisième détaille la réalisation de la plateforme et sa vérification. Le quatrième présente les expériences et répond aux questions de recherche. "
       "Une conclusion générale dresse le bilan et ouvre des perspectives.")
r.fin_section(129)

# ============================================================ chapitre I
r.chapitre("I", "Contexte général")
r.h1("Introduction")
r.para("Ce chapitre présente le cadre du projet, la problématique, les questions de recherche et les objectifs mesurables, puis la démarche suivie et les écarts avec la proposition validée.")
r.h1("1. Cadre du projet")
r.para("Dans le cadre du module Big Data encadré par le Pr. Hanine Mohamed, chaque étudiant devait proposer un projet, le réaliser de bout en bout et le rédiger sous la forme d'une "
       "publication scientifique. Spécialisé en cybersécurité, j'ai proposé **GraphSOC**, un mini-centre de supervision de la sécurité qui applique la chaîne Big Data du cours "
       "à la détection d'intrusions. La proposition a été validée, puis formalisée dans un cahier des charges.")
r.para("**Projet individuel.** Ce projet n'a pas été réalisé en équipe : LOUA Pépé Marcel en est l'unique auteur, du choix du sujet jusqu'à la soutenance.")
r.tableau("Livrables du projet", [
    ["N°", "Livrable", "Contenu"],
    ["L1", "Cahier des charges", "Exigences, architecture, modèles, recette"],
    ["L2", "Code source et tests", "Plateforme, expériences, 14 tests automatiques, dépôt Git"],
    ["L3", "Environnement", "docker-compose.yml, images Docker, README"],
    ["L4", "Tableau de bord", "Application Streamlit et modèle en étoile pour Power BI"],
    ["L5", "Article scientifique", "Format IEEE, deux colonnes, en anglais"],
    ["L6", "Rapport et soutenance", "Ce rapport et la présentation"],
    ["L7", "Vidéo de démonstration", "4 min 47, sous-titrée"],
], [0.8, 3.4, 7])
r.h1("2. Problématique et questions de recherche")
r.para("**Comment concevoir une architecture Big Data capable d'analyser en temps réel un fort volume de trafic réseau, en servant chaque besoin d'un SOC par le modèle NoSQL le plus adapté, "
       "et en exploitant le graphe des communications pour mieux détecter les attaques furtives ?**")
r.tableau("Questions de recherche", [
    ["Question", "Énoncé", "Critère de réponse"],
    ["QR1", "Les variables de graphe améliorent-elles la détection, surtout pour les attaques rares ou jamais vues ?", "F1 par classe, rappel à 1 % de faux positifs, intervalle de confiance"],
    ["QR2", "La chaîne complète tient-elle le débit et le délai d'un SOC sur un poste étudiant ?", "Débit soutenu, délai entre un flux et son alerte"],
    ["QR3", "Une base spécialisée par besoin est-elle plus rapide que MongoDB seul ?", "Temps médian, mêmes données, mêmes requêtes"],
], [1.5, 5, 5])
r.h1("3. Objectifs mesurables")
r.tableau("Indicateurs cibles fixés par le cahier des charges", [
    ["Indicateur", "Cible"],
    ["Débit soutenu de la chaîne", "Au moins 5 000 flux par seconde"],
    ["Délai entre un flux et l'alerte", "Moins de 3 secondes"],
    ["Recherche d'une IP en liste noire", "Moins de 5 ms"],
    ["Recherche d'un chemin d'attaque", "Moins de 500 ms"],
    ["Faux positifs du modèle", "Moins de 1 %"],
    ["Déploiement", "Une seule commande docker compose up"],
], [6, 5])
r.h1("4. Démarche et planning")
r.tableau("Phases du projet", [
    ["Phase", "Travaux", "Jalon"],
    ["1", "Cahier des charges, environnement Docker, données", "Zone Bronze alimentée"],
    ["2", "Nettoyage Spark, variables de graphe, tests", "Zones Silver et Gold"],
    ["3", "Entraînement et protocoles d'évaluation", "Réponse à QR1"],
    ["4", "Chaîne temps réel et quatre bases", "Premières alertes en direct"],
    ["5", "Bancs d'essai, tableau de bord, recette", "Réponses à QR2 et QR3"],
    ["6", "Article, rapport, vidéo, soutenance", "Livraison"],
], [1, 6.4, 3.8])
r.h1("5. Écarts avec la proposition")
r.tableau("Changements par rapport à la proposition validée", [
    ["Prévu", "Réalisé", "Raison"],
    ["MinIO ou HDFS", "HDFS 3.4.1", "Les images et binaires de MinIO ne sont plus distribués librement"],
    ["Environ 2,8 millions de flux", f"{n(QUAL['lignes_propres'])} flux", "Version corrigée de CIC-IDS2017 (Liu et al., 2022), sans erreurs d'étiquetage"],
    ["UNSW-NB15 (Argus)", "CIC-UNSW-NB15", "Même outil de mesure que CIC-IDS2017 : comparaison directe possible"],
    ["AbuseIPDB et OTX", "Listes publiques et API facultatives", "Les API demandent un compte personnel"],
    ["Blockchain Ganache", "Registre chaîné SHA-256 et Merkle", "Même garantie d'intégrité, sans dépendance supplémentaire"],
], [2.8, 3, 5.6])
r.h2("Conclusion")
r.para("Ce chapitre a posé le cadre du projet et des critères de réussite vérifiables. Le chapitre suivant présente l'analyse des besoins et la conception de la plateforme.")
r.fin_section(236, r.entete("Contexte général"))

# ============================================================ chapitre II
r.chapitre("II", "Analyse et conception")
r.h1("Introduction")
r.para("Ce chapitre traduit les objectifs en exigences, puis décrit l'architecture technique, la répartition des données entre les bases et la méthode de détection.")
r.h1("1. Acteurs et cas d'utilisation")
r.tableau("Acteurs de la plateforme", [
    ["Acteur", "Rôle", "Actions principales"],
    ["Analyste SOC", "Surveille et traite les alertes", "Consulter, investiguer dans le graphe, lire l'explication, qualifier, mettre une IP en liste noire"],
    ["RSSI", "Pilote la sécurité", "Suivre les indicateurs, la couverture MITRE ATT&CK et les fausses alertes"],
    ["Administrateur", "Exploite la plateforme", "Déployer, initialiser, entraîner le modèle, sceller le registre"],
    ["Rejoueur de trafic", "Acteur système", "Rejouer un jour de capture au débit choisi"],
    ["Source CTI", "Service externe", "Fournir des listes d'adresses malveillantes"],
], [2.4, 2.8, 6])
r.figure(MOD / "GraphSOC_CasUtilisation_hd.png", "Diagramme de cas d'utilisation (PowerAMC)", 15)
r.h1("2. Exigences")
r.h2("2.1. Exigences fonctionnelles")
r.puces(["Charger les CSV d'origine sans modification dans la zone Bronze, puis les nettoyer avec Spark (démarche ELT).",
         "Rejouer un jour de capture dans Kafka et archiver les messages bruts dans HDFS.",
         "Calculer en continu des variables temporelles et de graphe sur une fenêtre glissante de 5 minutes.",
         "Détecter par trois couches (renseignement, règles, modèle) et rattacher chaque alerte à MITRE ATT&CK.",
         "Enregistrer tous les flux, construire le graphe d'attaque et retrouver les chemins de l'extérieur vers l'intérieur.",
         "Afficher un tableau de bord temps réel, expliquer chaque alerte du modèle et sceller les alertes dans un registre d'audit."])
r.h2("2.2. Exigences non fonctionnelles")
r.puces(["**Sécurité :** authentification sur les quatre bases, ports publiés sur 127.0.0.1, mots de passe hors du dépôt Git.",
         "**Reproductibilité :** versions figées, graines aléatoires fixées, données publiques, déploiement en une commande.",
         "**Ressources :** fonctionnement sur un ordinateur portable de 16 Go de mémoire."])
r.h1("3. Architecture technique")
r.figure(MOD / "GraphSOC_Architecture_v2_hd.png", "Architecture technique de GraphSOC (Microsoft Visio)", 14)
r.tableau("Composants logiciels", [
    ["Composant", "Version", "Rôle"],
    ["Apache Kafka", "4.1 (KRaft)", "Ingestion : sujets flux.bruts (3 partitions) et cti.ioc"],
    ["Hadoop HDFS", "3.4.1", "Lac de données Bronze, Silver, Gold"],
    ["Apache Spark", "4.0.1", "Nettoyage par lots et traitement en flux continu"],
    ["Cassandra", "5.0", "Journal de tous les flux"],
    ["MongoDB", "8.2", "Alertes, incidents, indicateurs STIX, registre d'audit"],
    ["Redis", "7.4", "Liste noire, compteurs, diffusion des alertes"],
    ["Neo4j", "5.26 avec GDS", "Graphe d'attaque, chemins, centralité, communautés"],
    ["Streamlit", "1.54", "Tableau de bord"],
], [2.4, 2.2, 6.6])
r.h1("4. Une base pour chaque besoin")
r.tableau("Répartition des données entre les bases", [
    ["Besoin du SOC", "Base", "Justification"],
    ["Tout ce qu'a fait cette IP entre 14 h et 15 h", "Cassandra", "Partition (IP, jour) triée par date : une lecture séquentielle"],
    ["Fiche d'alerte, explication, qualification", "MongoDB", "Document à structure variable, agrégations"],
    ["Cette IP est-elle malveillante ?", "Redis", "Recherche en mémoire, faite pour chaque lot de flux"],
    ["Par où l'attaquant est-il passé ?", "Neo4j", "Parcours de relations sans jointure"],
], [4.2, 1.8, 5.2])
r.h1("5. Modélisation des données")
r.h2("5.1. Modèle conceptuel")
r.figure(MOD / "GraphSOC_MCD_hd.png", "Modèle conceptuel des données (PowerAMC, Merise)", 15)
r.h2("5.2. Cassandra et MongoDB")
r.code(["CREATE TABLE flux_par_source (",
        "  src_ip text, jour date, ts timestamp, flux_id bigint,",
        "  dst_ip text, dst_port int, protocole smallint, duree_us bigint,",
        "  octets_aller bigint, octets_retour bigint, famille_predite text, score float, ...",
        "  PRIMARY KEY ((src_ip, jour), ts, flux_id)",
        ") WITH CLUSTERING ORDER BY (ts DESC) AND default_time_to_live = 2592000;"])
r.code(["{ _id: 'empreinte(source, cible, famille, tranche de 5 min)',",
        "  src_ip, dst_ip, famille, gravite: 1..4, score,",
        "  technique: { id: 'T1046', nom, tactique }, premiere, derniere, nb_flux,",
        "  couches: ['modele', 'regle', 'cti'], explication: [ { variable, valeur, poids } ],",
        "  latence_ms, statut: 'nouvelle', bloc }"])
r.h2("5.3. Neo4j")
r.figure(MOD / "GraphSOC_GrapheNeo4j_v2_hd.png", "Modèle du graphe d'attaque (Microsoft Visio)", 9)
r.para("Un chemin d'attaque n'est retenu que si chaque relation porte du trafic suspect et si les dates se suivent : un attaquant ne peut pas utiliser un relais avant de l'avoir atteint.")
r.h1("6. Méthode de détection")
r.puces(["**Renseignement :** les adresses de chaque lot sont comparées à la liste noire Redis.",
         "**Règles :** seuils fixés à l'avance sur la fenêtre de 5 minutes (100 ports essayés sur une machine, 200 services contactés depuis l'intérieur…).",
         "**Modèle :** gradient boosting à 9 classes, expliqué par les valeurs SHAP."])
r.tableau("Trois groupes de variables", [
    ["Groupe", "Nombre", "Exemples"],
    ["F : flux", "77", "Durée, octets, paquets, drapeaux TCP, intervalles entre paquets"],
    ["T : temporelles", "6", "Flux émis par la source en 5 min, part de connexions échouées, octets envoyés"],
    ["G : graphe", "14", "Hôtes et services contactés, nouveaux voisins, PageRank, intermédiarité, communauté de Louvain"],
], [2.2, 1.4, 7.6])
r.para("Les adresses IP, les ports et l'heure ne sont jamais donnés au modèle, et le calcul est causal : un flux ne voit que les flux terminés avant lui.")
r.h2("Conclusion")
r.para("La conception associe chaque besoin à une technologie et chaque objectif à une mesure. Le chapitre suivant décrit la réalisation de la plateforme.")
r.fin_section(236, r.entete("Analyse et conception"))

# ============================================================ chapitre III
r.chapitre("III", "Réalisation")
r.h1("Introduction")
r.para("Ce chapitre présente l'environnement de réalisation, le traitement des données, la chaîne temps réel, les bases en fonctionnement, le tableau de bord et la recette.")
r.h1("1. Environnement de réalisation")
r.para("Tout tourne sur un ordinateur portable : processeur Intel Core i7-8665U (4 cœurs, 8 fils), 16 Go de mémoire dont 7,7 Go pour Docker Desktop. La plateforme compte huit services "
       "décrits dans `docker-compose.yml` ; les mots de passe sont générés aléatoirement par `infra/generer_env.py`.")
r.code(sortie("docker", 12))
r.h1("2. Données et traitement ELT")
r.h2("2.1. Zone Bronze")
r.para("Les fichiers d'origine sont copiés sans modification dans HDFS : ils restent disponibles comme preuve pour une analyse forensique. Les messages Kafka bruts sont aussi archivés en continu.")
r.code(sortie("hdfs", 8))
r.h2("2.2. Zone Silver : nettoyage avec PySpark")
r.tableau("Rapport de qualité de CIC-IDS2017", [
    ["Mesure", "Valeur"],
    ["Lignes lues", n(QUAL["lignes_brutes"])],
    ["Lignes invalides", n(QUAL["lignes_invalides"])],
    ["Lignes avec une valeur infinie ou manquante (corrigée à 0)", n(QUAL["lignes_avec_valeur_infinie_ou_manquante"])],
    ["Doublons retirés", n(QUAL["doublons_retires"])],
    ["Lignes propres", n(QUAL["lignes_propres"])],
    ["Durée du traitement Spark", f(QUAL["duree_s"] / 60, 1) + " min"],
], [7, 3])
lignes = [["Jour", "Normaux", "Attaques", "Attaques présentes"]]
for j, nom in (("2017-07-03", "Lundi 3"), ("2017-07-04", "Mardi 4"), ("2017-07-05", "Mercredi 5"), ("2017-07-06", "Jeudi 6"), ("2017-07-07", "Vendredi 7")):
    x = [q for q in QUAL["par_jour_et_etiquette"] if q["jour"] == j and not q["tentative"]]
    lignes.append([nom + " juillet 2017", n(sum(q["count"] for q in x if q["famille"] == "NORMAL")), n(sum(q["count"] for q in x if q["famille"] != "NORMAL")),
                   ", ".join(sorted({q["etiquette"] for q in x if q["famille"] != "NORMAL"})) or "aucune"])
r.tableau("Contenu de CIC-IDS2017 corrigé (hors tentatives)", lignes, [2.6, 1.6, 1.6, 5.6], size=19)
r.h2("2.3. Zone Gold : variables de graphe")
r.para("Le module `etat_graphe.py` parcourt les flux dans l'ordre de leur fin et tient à jour, sur une fenêtre glissante de 5 minutes, le graphe « qui contacte qui ». Le même code sert à l'entraînement et au temps réel ; "
       "il traite environ 50 000 flux par seconde. Deux tests automatiques vérifient qu'il donne les mêmes valeurs qu'un recalcul naïf et que le découpage en lots ne change rien.")
r.code(["def observer(self, t, src, dst, port, octets, echec):",
        "    t = self.maintenant = max(t, self.maintenant)   # le temps ne recule jamais",
        "    self._expirer(t - self.fenetre)                  # retire les flux de plus de 5 min",
        "    if t >= self.prochain:",
        "        self._instantane()                           # PageRank, Louvain, intermediarite",
        "    self.sortants[src][dst] += 1                     # degre sortant en hotes",
        "    self.services[src][(dst, port)] += 1             # degre sortant en services",
        "    ..."])
r.h1("3. Chaîne temps réel")
r.puces(["Le **rejoueur** publie chaque flux de la zone Silver dans le sujet Kafka `flux.bruts`, au débit choisi.",
         "Spark Structured Streaming lit Kafka par micro-lots ; une seconde requête archive les messages bruts dans HDFS.",
         "Pour chaque lot : variables de la fenêtre, liste noire Redis, règles, modèle, regroupement en alertes.",
         "Les alertes vont dans MongoDB puis dans Redis ; tous les flux sont écrits dans Cassandra ; le graphe Neo4j suit de façon asynchrone."])
r.tableau("Démonstration : infiltration du jeudi 6 juillet 2017 (16 h 30 – 18 h 50)", [
    ["Mesure", "Valeur"],
    ["Flux émis dans Kafka", n(DEMO["lots"]["flux"])],
    ["Flux enregistrés dans Cassandra", n(DEMO["flux_cassandra"])],
    ["Délai médian flux → alerte", f(DEMO["lots"]["alerte_p50_ms"] / 1000) + " s"],
    ["Alertes produites (dont sans flux malveillant)", f"{n(n_demo)} ({n(fp_demo)})"],
    ["Machines touchées par 192.168.10.8", n(DEMO["rayon_192.168.10.8"]["machines"])],
    ["Recherche des chemins d'attaque (Neo4j)", f(DEMO["chemins_ms_mediane"], 0) + " ms"],
], [7, 3.4])
r.para(f"Aucun flux n'est perdu ni dupliqué. Une contrainte de cohérence (une découverte interne vise une machine interne) a ramené le nombre d'alertes de 720 à {n(n_demo)}.")
r.h1("4. Les quatre bases en fonctionnement")
for titre, nom, k in (("4.1. Cassandra : journal des flux", "cassandra", 12), ("4.2. MongoDB : alertes", "mongodb", 30),
                      ("4.3. Redis : liste noire et diffusion", "redis", 16), ("4.4. Neo4j : graphe d'attaque", "neo4j", 14)):
    r.h2(titre)
    r.code(sortie(nom, k))
r.para("Le chemin 172.16.0.1 → 192.168.10.51 → 192.168.10.8 montre une limite : le saut du milieu est construit à partir de flux signalés pendant le balayage, alors que le jeu de données ne décrit aucune attaque "
       "venant de 192.168.10.51. Un chemin reste une piste pour l'analyste, pas une preuve.")
r.h1("5. Tableau de bord")
r.para("Le tableau de bord Streamlit se rafraîchit toutes les deux secondes et comporte cinq onglets : supervision, investigation, pilotage, performances et audit.")
r.figure(CAP / "supervision.png", "Supervision : activité du réseau, alertes par famille, dernières alertes", 15.5)
r.figure(CAP / "investigation.png", "Investigation : relations suspectes dans Neo4j, explication SHAP, chemins d'attaque", 15.5)
r.figure(CAP / "pilotage.png", "Pilotage RSSI : fausses alertes, fiabilité des couches, couverture MITRE ATT&CK", 15.5)
r.h1("6. Recette")
r.tableau("Résultats des tests d'acceptation", [
    ["N°", "Test", "Résultat"],
    ["T01", "docker compose up", "8 services démarrés, initialisation réussie"],
    ["T02", "Bronze → Silver", f"{n(QUAL['lignes_brutes'])} lignes lues, {n(QUAL['lignes_propres'])} propres"],
    ["T03-T04", "Fenêtre glissante et parité des lots", "14 tests unitaires réussis"],
    ["T05", "Infiltration rejouée", f"Découverte interne détectée, {n(DEMO['rayon_192.168.10.8']['machines'])} machines touchées"],
    ["T06", "Flux émis / enregistrés", f"{n(DEMO['lots']['flux'])} / {n(DEMO['flux_cassandra'])}"],
    ["T07", "Chemin d'attaque", f"{REC['T07']['chemins']} chemins en {f(DEMO['chemins_ms_mediane'], 0)} ms"],
    ["T08", "IP ajoutée à la liste noire", f"{REC['T08']['alertes_cti']} alerte « renseignement »"],
    ["T09", "Alerte scellée modifiée", "Détecté : « " + REC["T09"]["detecte"][0] + " »"],
    ["T10", "5 000 flux/s", f"Non atteint : environ {n(max(DEB.values()))} flux/s au maximum"],
    ["ENF03", "Liste noire en moins de 5 ms", f"{f(REC['ENF03_ms']['p50'])} ms (médiane)"],
], [1.4, 4.4, 5.6])
r.h1("7. Difficultés rencontrées")
r.tableau("Problèmes et solutions", [
    ["Problème", "Solution"],
    ["MinIO retiré de Docker Hub", "Remplacement par HDFS, prévu comme alternative"],
    ["WebHDFS en erreur 500 sous Java 21", "Option --add-opens pour la bibliothèque JAXB"],
    ["Louvain non reproductible", "Graine fixe ; défaut révélé par le test de parité"],
    ["Cassandra saturée", "Moins de requêtes simultanées et nouvelles tentatives (insertions idempotentes)"],
    ["Mémoire insuffisante, chaîne lente", "Mémoire de chaque service réduite, Neo4j mis à jour de façon asynchrone"],
    ["Fausses alertes vers Internet", f"Contrainte de cohérence sur la cible (720 → {n(n_demo)} alertes)"],
    ["Gain du graphe trop beau sur le mardi", "Expérience de contrôle : comportement contre position"],
], [5, 6.4])
r.h2("Conclusion")
r.para("La plateforme fonctionne de bout en bout, sans perte de flux, et sa recette est validée à l'exception de l'objectif de débit. Le chapitre suivant présente les expériences.")
r.fin_section(236, r.entete("Réalisation"))

# ============================================================ chapitre IV
r.chapitre("IV", "Expérimentations et résultats")
r.h1("Introduction")
r.para("Ce chapitre répond aux trois questions de recherche. Pour QR1, cinq protocoles complémentaires sont utilisés.")
r.tableau("Protocoles d'évaluation de QR1", [
    ["Protocole", "Entraînement", "Test", "Mesure"],
    ["A", "60 % premiers flux de chaque attaque", "40 % suivants", "F1 par classe, 9 classes"],
    ["B", "Quatre jours", "Cinquième jour entier", "Rappel à 1 % de faux positifs"],
    ["C", "CIC-IDS2017", "CIC-UNSW-NB15", "Aire précision-rappel"],
    ["D", "Lundi (sans attaque)", "Mardi à vendredi", "Détection d'anomalies"],
    ["E", "Comme B", "Comme B", "Comportement contre position"],
], [1.5, 3.6, 2.8, 3.6])
r.h1("1. QR1 : attaques connues")
lg = [["Modèle", "Mesure", "F", "F+T", "F+G", "F+T+G"]]
for nom, m in (("Gradient boosting", HGB), ("Forêt aléatoire", RF), ("Régression logistique", LR)):
    lg.append([nom, "F1 macro"] + [f(gA(m, s)["f1_macro"][0], 3) for s in ("F", "F+T", "F+G", "F+T+G")])
    lg.append(["", "Faux positifs"] + [pc(gA(m, s)["fpr"][0], 2) for s in ("F", "F+T", "F+G", "F+T+G")])
r.tableau("Protocole A : F1 macro et taux de faux positifs", lg, [3, 2.2, 1.6, 1.6, 1.6, 1.6])
r.para(f"Le graphe améliore nettement la forêt aléatoire : F1 macro de {f(gA(RF, 'F')['f1_macro'][0], 3)} à {f(gA(RF, 'F+G')['f1_macro'][0], 3)}, intervalle de confiance du gain "
       f"[{f(bRF['ic95'][0], 3)} ; {f(bRF['ic95'][1], 3)}]. Le gradient boosting, lui, n'en profite pas (intervalle [{f(bHG['ic95'][0], 3)} ; {f(bHG['ic95'][1], 3)}]).")
r.figure(FIG / "qr1_a.png", "F1 par classe de la forêt aléatoire, sans et avec variables de graphe", 11)
r.para(f"Les faux positifs du modèle déployé ont été analysés : {pc(ERR['part_source_en_attaque'], 0)} sont des flux légitimes émis par une machine qui attaquait dans les 5 minutes précédentes. "
       "Les variables de contexte signalent la machine plutôt que la connexion.")
r.h1("2. QR1 : attaques jamais vues")
lb = [["Jour exclu, famille", "F", "F+T", "F+G", "F+T+G"]]
JN = {MAR: "Mardi", MER: "Mercredi", JEU: "Jeudi", VEN: "Vendredi"}
NOMS = {"FORCE_BRUTE": "force brute", "DOS": "DoS", "EXPLOIT": "exploitation", "INFILTRATION": "infiltration", "SCAN_INTERNE": "découverte interne",
        "BOTNET": "botnet", "DDOS": "DDoS", "SCAN": "balayage"}
for j in (MAR, MER, JEU, VEN):
    for fam in B[j]["F"][0]["par_famille"]:
        lb.append([f"{JN[j]}, {NOMS[fam]}"] + [f(moy(B[j][s], "par_famille", fam, "rappel")[0]) for s in ("F", "F+T", "F+G", "F+T+G")])
r.tableau("Protocole B : rappel à 1 % de faux positifs (moyenne de 3 graines)", lb, [3.4, 2, 2, 2, 2], size=19)
r.figure(FIG / "qr1_b.png", "Protocole B : rappel à 1 % de faux positifs, sans et avec graphe", 11)
r.para(f"Sur la force brute du mardi, inconnue du modèle, le graphe fait passer le rappel de {rap(B, MAR, 'F', 'FORCE_BRUTE')} à {rap(B, MAR, 'F+G', 'FORCE_BRUTE')}. "
       f"Sur la découverte interne du jeudi, c'est l'inverse : {rap(B, JEU, 'F', 'SCAN_INTERNE')} avec les flux seuls, {rap(B, JEU, 'F+G', 'SCAN_INTERNE')} avec le graphe, "
       f"mais {rap(B, JEU, 'F+T', 'SCAN_INTERNE')} avec de simples compteurs temporels.")
r.para(f"**Contrôle (protocole E).** Une seule adresse, 172.16.0.1, émet {pc(IDT[MAR]['part_des_attaques'], 0)} des attaques du mardi et du mercredi. Avec les seules variables de **position** "
       f"(degré entrant, PageRank, communauté), le rappel du mardi reste de {rap(E, MAR, 'F+G position', 'FORCE_BRUTE')} : le modèle reconnaît la place de l'attaquant, apprise les autres jours, "
       f"et non un comportement. Le jeudi, l'attaquant est une machine nouvelle : les variables de **comportement** y font mieux ({rap(E, JEU, 'F+G comportement', 'SCAN_INTERNE')}) "
       f"que celles de position ({rap(E, JEU, 'F+G position', 'SCAN_INTERNE')}). C'est le résultat scientifique central du projet.")
r.h1("3. QR1 : autre réseau et détection sans étiquette")
lc = [["Variables", "Transfert : aire PR", "Transfert : ROC", "UNSW seul : aire PR"]]
for j in ("F", "F+T", "F+G", "F+T+G"):
    lc.append([j, f(moy(C["transfert"][j], "pr_auc")[0], 3), f(moy(C["transfert"][j], "roc_auc")[0]), f(C["reference_unsw"][j]["pr_auc"], 3)])
r.tableau(f"Protocole C : entraînement sur CIC-IDS2017, test sur CIC-UNSW-NB15 ({n(C['n_test'])} flux)", lc, [2, 3, 3, 3])
r.para(f"Transféré sur un autre réseau, le modèle avec graphe fait pire que le hasard : sa courbe ROC est inversée ({f(moy(C['transfert']['F+G'], 'roc_auc')[0])}). Les variables de graphe ont appris "
       "la topologie du laboratoire de CIC-IDS2017.")
r.para(f"**Le protocole D est en revanche favorable au graphe.** Un Isolation Forest appris sur le lundi, sans étiquette, obtient une aire précision-rappel de {f(DF['F'])} avec les variables de flux "
       f"et {f(DF['G'])} avec les 14 variables de graphe seules. Sans étiquette, le modèle ne peut pas apprendre l'adresse de l'attaquant : le graphe porte ici un vrai signal de comportement.")
r.figure(FIG / "qr1_d.png", "Protocole D : détection d'anomalies sans étiquette selon les variables utilisées", 11)
r.h1("4. Modèle déployé et explication")
r.para(f"Le modèle servi en temps réel (gradient boosting, variables F+T+G) obtient sur le test un F1 macro de {f(FIN['f1_macro'], 3)}, détecte {pc(FIN['rappel_binaire'], 2)} des flux d'attaque "
       f"et produit {pc(FIN['fpr'], 2)} de faux positifs. Les valeurs SHAP indiquent pour chaque alerte les variables qui ont le plus pesé.")
r.figure(FIG / "shap.png", "Variables les plus influentes pour la découverte interne (SHAP)", 11)
r.h1("5. QR2 : débit et délai")
l2 = [["Débit émis (flux/s)", "Débit traité (flux/s)", "Délai médian (s)", "95e centile (s)"]]
for k in sorted(q2):
    l2.append([n(k), n(DEB[k]), f(P50[k]), f(P95[k])])
r.tableau("QR2 : médiane de 5 répétitions de 20 secondes", l2, [2.6, 2.6, 2.4, 2.4])
r.figure(FIG / "qr2.png", "Débit traité et délai flux → alerte selon le débit émis", 15.5)
r.para(f"L'objectif de 3 secondes est tenu pour 95 % des flux jusqu'à {n(max(k for k in q2 if P95[k] < 3))} flux/s. Le débit plafonne vers {n(max(DEB.values()))} flux/s : "
       "**l'objectif de 5 000 flux/s n'est pas atteint** sur ce poste, où sept services se partagent quatre cœurs.")
r.h1("6. QR3 : une base par besoin")
NQ = {"R1": "100 derniers flux d'une IP", "R2": "Flux d'une IP sur une heure", "R4": "10 IP en liste noire", "R5": "Incrémenter un compteur", "R6": "Plus court chemin (4 sauts)"}
l3 = [["Requête", "Base spécialisée", "Spécialisée (ms)", "MongoDB (ms)"]]
for k, v in L3.items():
    l3.append([NQ[k[:2]], v["specialisee"], f(v[v["specialisee"]]["p50"][0]), f(v["MongoDB"]["p50"][0])])
EC = Q3["ecriture_flux_s"]
l3.append(["Écriture de flux (flux/s)", "Cassandra", n(np.mean(EC["Cassandra"])), n(np.mean(EC["MongoDB"]))])
r.tableau(f"QR3 : temps médian, mêmes {n(Q3['n_flux'])} flux, 5 séries", l3, [4.2, 2.4, 2.2, 2.2])
r.figure(FIG / "qr3.png", "Temps médian : base spécialisée et MongoDB (échelle logarithmique)", 11)
r.para("Neo4j justifie pleinement son rôle : un plus court chemin y prend quelques millisecondes, contre plus d'une seconde avec MongoDB. Redis est environ trois fois plus rapide pour la liste noire et les compteurs. "
       "En revanche, **Cassandra est plus lente que MongoDB** sur un seul nœud : ses atouts (écriture répartie, disponibilité) n'apparaissent qu'en grappe.")
r.h2("Conclusion")
r.para("Les résultats sont nuancés : le graphe aide sur les attaques connues et sans étiquette, mais son gain supervisé sur les attaques nouvelles s'explique en partie par un biais du jeu de données.")
r.fin_section(236, r.entete("Expérimentations et résultats"))

# ============================================================ conclusion generale
r.titre_centre("Conclusion Générale et Perspectives", 40)
r.para("GraphSOC réalise toute la chaîne Big Data du module sur un cas réel de cybersécurité : ingestion Kafka, lac de données HDFS en trois zones, nettoyage Spark, traitement en flux continu, "
       "quatre bases NoSQL choisies chacune pour un besoin précis, tableau de bord et registre d'audit. La plateforme détecte, explique et trace l'infiltration rejouée en environ une seconde, sans perdre un seul flux.")
r.para("Sur le plan scientifique, le projet apporte une réponse nuancée à sa question centrale. Les variables de graphe améliorent la forêt aléatoire sur les attaques connues et sont le meilleur signal pour "
       "détecter des anomalies sans étiquette. Mais leur gain spectaculaire sur les attaques jamais vues vient en partie de la position fixe de l'attaquant dans CIC-IDS2017 : une expérience de contrôle "
       "le met en évidence. Ce résultat indique comment évaluer correctement une détection fondée sur le graphe.")
r.para("Ce projet a aussi montré les limites d'un seul poste : l'objectif de 5 000 flux par seconde n'est pas atteint, et Cassandra ne révèle pas ses avantages sur un seul nœud.")
r.h1("Perspectives")
r.puces(["Évaluer les variables de graphe sur des jeux de données à plusieurs attaquants et sur du trafic réel d'entreprise.",
         "Comparer avec des réseaux de neurones sur graphes (GNN).",
         "Déployer la plateforme sur une grappe de plusieurs machines pour mesurer le passage à l'échelle de Cassandra et Spark.",
         "Ajouter l'authentification sur Kafka, HDFS et le tableau de bord, et le blocage automatique sur pare-feu.",
         "Conserver l'état de la fenêtre glissante pour reprendre sans perte après un redémarrage."])
r.fin_section(581)

# ============================================================ annexes
r.titre_centre("Annexes", 40)
r.h1("A. Commandes principales")
r.code(["python infra/generer_env.py                    # mots de passe aleatoires dans .env",
        "docker compose up -d --build                   # bases, streaming, tableau de bord",
        "docker compose run --rm outils python3 -m graphsoc.lots bronze | silver | gold",
        "docker compose run --rm outils python3 experiences/qr1_graphe.py final A B C D E",
        "docker compose run --rm outils python3 -m graphsoc.rejoueur --jour 2017-07-06 --debit 1000",
        "docker compose run --rm outils python3 -m graphsoc.audit verifier",
        "docker compose run --rm outils python3 -m pytest -q tests"])
r.h1("B. Organisation du dépôt")
r.tableau("Contenu du dépôt Git", [
    ["Dossier", "Contenu"],
    ["src/graphsoc/", "Code de la plateforme (ELT, détection, stockage, streaming, audit)"],
    ["experiences/", "Protocoles QR1 à QR3, figures"],
    ["infra/", "Images Docker et schémas des bases"],
    ["tableau_de_bord/", "Application Streamlit, guide Power BI"],
    ["resultats/", "Mesures, figures, captures, modèle entraîné"],
    ["documents/", "Cahier des charges, rapport, article, présentation, vidéo"],
], [3, 8])
r.h1("C. Vidéo de démonstration")
r.para("La vidéo sous-titrée (4 min 47) montre la plateforme pendant le rejeu de l'infiltration : supervision, investigation, pilotage, performances et audit, puis les résultats des trois questions de recherche.")
r.figure(CAP / "performances.png", "Onglet Performances : délai et vitesse de chaque micro-lot", 15.5)
r.fin_section(617)

# ============================================================ bibliographie
r.titre_centre("Bibliographie", 40)
r.puces([
    "I. Sharafaldin, A. Habibi Lashkari, A. A. Ghorbani, « Toward generating a new intrusion detection dataset and intrusion traffic characterization », ICISSP, 2018, pp. 108-116.",
    "G. Engelen, V. Rimmer, W. Joosen, « Troubleshooting an intrusion detection dataset: The CICIDS2017 case study », IEEE SPW, 2021, pp. 7-12.",
    "L. Liu, G. Engelen, T. Lynar, D. Essam, W. Joosen, « Error prevalence in NIDS datasets: A case study on CIC-IDS-2017 and CSE-CIC-IDS-2018 », IEEE CNS, 2022, pp. 254-262.",
    "N. Moustafa, J. Slay, « UNSW-NB15: A comprehensive data set for network intrusion detection systems », MilCIS, 2015.",
    "W. W. Lo et al., « E-GraphSAGE: A graph neural network based intrusion detection system for IoT », IEEE/IFIP NOMS, 2022.",
    "R. Sommer, V. Paxson, « Outside the closed world: On using machine learning for network intrusion detection », IEEE S&P, 2010, pp. 305-316.",
    "M. Armbrust et al., « Structured streaming: A declarative API for real-time applications in Apache Spark », ACM SIGMOD, 2018, pp. 601-613.",
    "A. Lakshman, P. Malik, « Cassandra: A decentralized structured storage system », ACM SIGOPS OSR, 44(2), 2010, pp. 35-40.",
    "S. M. Lundberg, S.-I. Lee, « A unified approach to interpreting model predictions », NeurIPS, 2017.",
    "V. D. Blondel et al., « Fast unfolding of communities in large networks », J. Stat. Mech., 2008, P10008.",
    "F. T. Liu, K. M. Ting, Z.-H. Zhou, « Isolation forest », IEEE ICDM, 2008, pp. 413-422.",
    "MITRE ATT&CK : https://attack.mitre.org",
    "Documentation Apache Kafka, Apache Spark, Apache Cassandra, MongoDB, Redis, Neo4j Graph Data Science.",
])

# ============================================================ page de garde
cap = Image.open(CAP / "investigation.png").convert("RGB")
w, h = cap.size
zone = cap.crop((0, int(h * .22), w, int(h * .22) + int(w * 417 / 735)))     # meme proportion que le cadre d'origine
zone.resize((1470, 834), Image.LANCZOS).save(ROOT / "_garde.jpg", quality=92)
logo = Image.open(ROOT / "modeles/logo_isga.png")
logo.save(ROOT / "_logo_isga.png")
r.produire("Rapport de réalisation GraphSOC LOUA Pépé Marcel", {
    "Rapport de Stage": "Rapport de Projet",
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
    " Du 12 juin 2025 au 14 juillet 2025": " Du 26 novembre au 18 décembre 2026",
    "2024-2025": "2026-2027",
    " Ingénierie Informatique et Intelligence Artificielle": " 3ème Année Cycle Ingénieur – Cybersécurité",
}, ROOT / "_garde.jpg")
(ROOT / "_garde.jpg").unlink()
