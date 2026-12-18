"""Cahier des charges GraphSOC : python scripts/build_cahier.py"""
from gabarit import code, figure, para, produire, puces, tableau, titre1, titre2

titre1("I. Présentation générale")
titre2("I.1 Contexte")
para("Ce cahier des charges fait suite à la validation de la proposition **GraphSOC** par l'encadrant du module Big Data. Il fixe ce que la plateforme "
     "doit faire, avec quelles données, quelle architecture et quels critères de réussite. Il s'agit d'un **projet individuel**, "
     "conduit de bout en bout par l'auteur.")
para("Un centre de supervision de la sécurité (SOC) reçoit en continu les traces des communications du réseau. Les outils classiques jugent chaque "
     "connexion isolément et laissent passer l'attaquant qui progresse d'une machine à l'autre. GraphSOC analyse aussi la **structure** des "
     "communications : qui contacte qui, combien de services, depuis quand.")
titre2("I.2 Problématique")
para("**Comment concevoir une architecture Big Data capable d'ingérer et d'analyser en temps réel un fort volume de trafic réseau, en servant chaque "
     "besoin d'un SOC par le modèle NoSQL le plus adapté, et en exploitant le graphe des communications pour mieux détecter les attaques furtives ?**")
titre2("I.3 Objectifs et questions de recherche")
tableau("Questions de recherche et critères de réponse", [
    ["Question", "Énoncé", "Critère de réponse"],
    ["QR1", "Les variables de graphe améliorent-elles la détection, surtout pour les attaques rares ou jamais vues ?", "F1 par classe, rappel à 1 % de faux positifs, test de McNemar et intervalle de confiance"],
    ["QR2", "La chaîne complète tient-elle le débit et le délai d'un SOC sur un poste étudiant ?", "Au moins 5 000 flux par seconde, alerte en moins de 3 secondes"],
    ["QR3", "Une base spécialisée par besoin est-elle plus rapide que MongoDB seul ?", "Temps médian et 95e centile, mêmes données et mêmes requêtes"],
], [1.5, 5, 5])
titre2("I.4 Périmètre")
tableau("Ce qui est inclus et exclu", [
    ["Inclus", "Exclu"],
    ["Rejeu de trafic réel étiqueté issu de jeux de données publics", "Capture de trafic sur un réseau en production"],
    ["Détection, explication, investigation et qualification des alertes", "Blocage automatique sur un pare-feu"],
    ["Déploiement sur un seul poste avec Docker Compose", "Déploiement en grappe de plusieurs serveurs"],
    ["Renseignement sur les menaces à partir de listes publiques", "Envoi d'adresses du projet à des services externes"],
    ["Registre d'audit chaîné des alertes (prototype)", "Blockchain publique ou à plusieurs participants"],
], [1, 1])

titre1("II. Acteurs et cas d'utilisation")
tableau("Acteurs de la plateforme", [
    ["Acteur", "Rôle", "Actions principales"],
    ["Analyste SOC", "Surveille et traite les alertes", "Consulter, investiguer dans le graphe, lire l'explication, qualifier, mettre une IP en liste noire"],
    ["RSSI", "Pilote la sécurité", "Suivre les indicateurs, la couverture MITRE ATT&CK et le taux de fausses alertes"],
    ["Administrateur", "Exploite la plateforme", "Déployer, initialiser, entraîner le modèle, sceller et vérifier le registre"],
    ["Rejoueur de trafic", "Acteur système", "Rejouer les flux d'un jour de capture au débit choisi"],
    ["Source CTI", "Service externe", "Fournir des listes d'adresses malveillantes"],
], [2.4, 2.8, 6])
figure("GraphSOC_CasUtilisation", "Diagramme de cas d'utilisation (PowerAMC)", 15.5)

titre1("III. Exigences")
para("Les exigences sont classées selon la méthode **MoSCoW** : M (indispensable), S (important), C (souhaitable).")
titre2("III.1 Exigences fonctionnelles")
tableau("Exigences fonctionnelles", [
    ["N°", "Exigence", "Priorité"],
    ["EF01", "Charger les CSV d'origine sans modification dans la zone Bronze (ELT)", "M"],
    ["EF02", "Nettoyer les données avec Spark et produire un rapport de qualité", "M"],
    ["EF03", "Rejouer un jour de capture dans Kafka, à un débit réglable", "M"],
    ["EF04", "Archiver les messages Kafka bruts dans HDFS", "M"],
    ["EF05", "Calculer en continu les variables temporelles et de graphe sur une fenêtre glissante de 5 minutes", "M"],
    ["EF06", "Détecter par trois couches : renseignement, règles, modèle d'apprentissage", "M"],
    ["EF07", "Rattacher chaque alerte à une technique et une tactique MITRE ATT&CK", "M"],
    ["EF08", "Regrouper les flux suspects en alertes, puis les alertes en incidents par machine source", "M"],
    ["EF09", "Enregistrer chaque flux analysé et permettre la recherche par IP et par période", "M"],
    ["EF10", "Construire le graphe d'attaque et retrouver les chemins de l'extérieur vers les machines internes", "M"],
    ["EF11", "Afficher un tableau de bord temps réel : activité, alertes, investigation, pilotage", "M"],
    ["EF12", "Expliquer chaque alerte du modèle par les variables qui ont le plus pesé (SHAP)", "S"],
    ["EF13", "Collecter des indicateurs de compromission et les stocker au format STIX 2.1", "S"],
    ["EF14", "Permettre à l'analyste de qualifier une alerte et d'alimenter la liste noire", "S"],
    ["EF15", "Sceller les alertes dans un registre chaîné et détecter toute modification", "C"],
    ["EF16", "Fournir les données du tableau décisionnel sous forme de modèle en étoile pour Power BI", "S"],
], [1, 8.4, 1.3])
titre2("III.2 Exigences non fonctionnelles")
tableau("Exigences non fonctionnelles", [
    ["N°", "Exigence", "Mesure attendue"],
    ["ENF01", "Débit soutenu de la chaîne", "Au moins 5 000 flux/s"],
    ["ENF02", "Délai entre l'arrivée d'un flux et l'alerte", "Moins de 3 s"],
    ["ENF03", "Recherche d'une IP dans la liste noire", "Moins de 5 ms"],
    ["ENF04", "Recherche d'un chemin d'attaque", "Moins de 500 ms"],
    ["ENF05", "Faux positifs du modèle", "Moins de 1 % des flux normaux"],
    ["ENF06", "Sécurité", "Authentification sur les quatre bases, ports publiés sur 127.0.0.1, secrets hors du dépôt Git"],
    ["ENF07", "Déploiement", "Une commande docker compose up"],
    ["ENF08", "Reproductibilité", "Versions figées, graines aléatoires fixées, données publiques"],
    ["ENF09", "Ressources", "Fonctionnement sur un poste de 16 Go de mémoire"],
], [1.1, 4.6, 5.2])

titre1("IV. Données")
titre2("IV.1 Sources")
tableau("Jeux de données et sources", [
    ["Source", "Contenu", "Usage"],
    ["CIC-IDS2017, version corrigée (Liu et al., 2022)", "2 099 976 flux, 5 jours, du 3 au 7 juillet 2017", "Entraînement, test, démonstration"],
    ["CIC-UNSW-NB15", "Trafic UNSW-NB15 mesuré avec le même outil (CICFlowMeter)", "Test de généralisation"],
    ["Feodo Tracker, Emerging Threats, blocklist.de", "Adresses IP malveillantes connues", "Liste noire, IOC"],
    ["AbuseIPDB, AlienVault OTX (clé personnelle)", "Réputation d'adresses IP", "Facultatif"],
    ["MITRE ATT&CK", "Tactiques et techniques d'attaque", "Classement des alertes"],
], [4, 4.6, 2.8])
para("La proposition annonçait environ 2,8 millions de flux pour CIC-IDS2017 : c'est le volume de la version d'origine. La version corrigée, "
     "retenue parce qu'elle supprime des erreurs d'étiquetage documentées, en compte 2 099 976.")
titre2("IV.2 Zones du lac de données (ELT)")
tableau("Organisation de HDFS", [
    ["Zone", "Contenu", "Format"],
    ["Bronze", "CSV d'origine et messages Kafka bruts, jamais modifiés", "CSV, Parquet"],
    ["Silver", "Flux typés, dédoublonnés, valeurs infinies corrigées, étiquettes regroupées en familles", "Parquet partitionné par jour"],
    ["Gold", "Flux enrichis des variables temporelles et de graphe", "Parquet"],
], [1.2, 7, 3])
titre2("IV.3 Familles d'attaque")
tableau("Familles retenues et techniques MITRE ATT&CK", [
    ["Famille", "Étiquettes d'origine", "Technique"],
    ["Déni de service", "DoS Hulk, GoldenEye, Slowloris, Slowhttptest", "T1499"],
    ["Déni de service distribué", "DDoS", "T1498"],
    ["Balayage externe", "Portscan", "T1046"],
    ["Découverte interne", "Infiltration - Portscan", "T1046"],
    ["Force brute", "FTP-Patator, SSH-Patator", "T1110"],
    ["Exploitation", "Attaques web, Heartbleed", "T1190"],
    ["Botnet", "Botnet", "T1071"],
    ["Infiltration", "Infiltration", "T1204"],
], [3, 5.6, 1.8])
para("La **découverte interne** est séparée du balayage externe : une machine déjà compromise y explore le réseau. C'est l'étape qui précède le "
     "mouvement latéral, donc celle où le graphe doit être le plus utile.")

titre1("V. Architecture technique")
titre2("V.1 Vue d'ensemble")
figure("GraphSOC_Architecture_v2", "Architecture technique de GraphSOC (Microsoft Visio)", 14.2)
titre2("V.2 Composants")
tableau("Composants logiciels", [
    ["Composant", "Version", "Rôle"],
    ["Apache Kafka", "4.1 (KRaft)", "Ingestion : sujets flux.bruts (3 partitions) et cti.ioc"],
    ["Hadoop HDFS", "3.4.1", "Lac de données Bronze, Silver, Gold"],
    ["Apache Spark", "4.0.1", "Nettoyage par lots et traitement en flux continu"],
    ["Cassandra", "5.0", "Journal de tous les flux, écriture massive"],
    ["MongoDB", "8.2", "Alertes, incidents, IOC, registre d'audit"],
    ["Redis", "7.4", "Liste noire, compteurs, publication des alertes"],
    ["Neo4j", "5.26 avec GDS", "Graphe d'attaque, chemins, centralité, communautés"],
    ["Streamlit", "1.54", "Tableau de bord"],
], [2.4, 2.2, 6.6])
para("La proposition prévoyait « MinIO ou HDFS » pour la zone brute. **HDFS est retenu** : les images publiques de MinIO ne sont plus distribuées "
     "librement, et HDFS a été étudié dans le module.")
titre2("V.3 Répartition entre les bases")
tableau("Une base par besoin", [
    ["Besoin du SOC", "Base", "Justification"],
    ["Tout ce qu'a fait cette IP entre 14 h et 15 h", "Cassandra", "Partition (IP, jour) triée par date : une seule lecture séquentielle"],
    ["Fiche d'alerte, explication, qualification", "MongoDB", "Document à structure variable, agrégations"],
    ["Cette IP est-elle connue comme malveillante ?", "Redis", "Recherche en mémoire, faite pour chaque lot de flux"],
    ["Par où l'attaquant est-il passé ?", "Neo4j", "Parcours de relations sans jointure"],
], [4.2, 1.8, 5.2])

titre1("VI. Modélisation des données")
titre2("VI.1 Modèle conceptuel (Merise)")
figure("GraphSOC_MCD", "Modèle conceptuel des données (PowerAMC)", 15.5)
titre2("VI.2 Cassandra")
code(["CREATE TABLE flux_par_source (",
      "  src_ip text, jour date, ts timestamp, flux_id bigint,",
      "  src_port int, dst_ip text, dst_port int, protocole smallint,",
      "  duree_us bigint, octets_aller bigint, octets_retour bigint,",
      "  paquets_aller int, paquets_retour int,",
      "  famille_predite text, score float, etiquette text,",
      "  PRIMARY KEY ((src_ip, jour), ts, flux_id)",
      ") WITH CLUSTERING ORDER BY (ts DESC, flux_id DESC)",
      "  AND default_time_to_live = 2592000;   -- 30 jours",
      "",
      "CREATE TABLE activite_par_minute (",
      "  jour date, minute timestamp, famille text,",
      "  flux counter, octets counter,",
      "  PRIMARY KEY (jour, minute, famille));"])
titre2("VI.3 MongoDB")
code(["{ _id: 'empreinte(source, cible, famille, tranche de 5 min)',",
      "  src_ip, dst_ip, famille, gravite: 1..4, score,",
      "  technique: { id: 'T1046', nom, tactique },",
      "  premiere, derniere, nb_flux, ports: [ ... ],",
      "  couches: ['modele', 'regle', 'cti'],",
      "  explication: [ { variable, valeur, poids } ],",
      "  latence_ms, statut: 'nouvelle', bloc }"])
para("Autres collections : `incidents` (une machine source par jour), `ioc` (objets STIX 2.1), `registre` (blocs d'audit), `lots` (mesures de performance). "
     "La collection `alertes` est protégée par un schéma de validation.")
titre2("VI.4 Redis")
tableau("Clés Redis", [
    ["Clé", "Type", "Usage"],
    ["liste_noire", "Set", "Adresses malveillantes, testées par SMISMEMBER"],
    ["reputation:{ip}", "Hash, 24 h", "Confiance et source du renseignement"],
    ["alertes (canal), alertes:recentes", "Pub/Sub, List", "Diffusion immédiate et 200 dernières alertes"],
    ["top:sources", "Sorted Set", "Classement des machines les plus alertées"],
    ["compteur:flux, compteur:suspects", "String", "Compteurs globaux"],
], [4, 2.4, 5])
titre2("VI.5 Neo4j")
figure("GraphSOC_GrapheNeo4j_v2", "Modèle du graphe d'attaque (Microsoft Visio)", 9.5)
para("Un chemin d'attaque n'est retenu que si chaque relation porte du trafic suspect et si les dates se suivent : un attaquant ne peut pas "
     "utiliser un relais avant de l'avoir atteint.")

titre1("VII. Méthode de détection")
titre2("VII.1 Trois couches")
puces(["**Renseignement :** les adresses de chaque lot sont comparées à la liste noire Redis.",
       "**Règles :** seuils fixés à l'avance sur la fenêtre de 5 minutes (100 ports essayés sur une machine, 200 services contactés depuis l'intérieur, "
       "30 connexions vers un service d'authentification, 1 000 connexions vers un même site).",
       "**Modèle :** gradient boosting à 9 classes, seuil réglé sur des données de validation."])
titre2("VII.2 Variables")
tableau("Trois groupes de variables", [
    ["Groupe", "Nombre", "Exemples"],
    ["F : flux", "77", "Durée, octets, paquets, drapeaux TCP, intervalles entre paquets"],
    ["T : temporelles", "6", "Flux émis par la source en 5 min, part de connexions échouées, octets envoyés"],
    ["G : graphe", "14", "Hôtes et services contactés, degré entrant, nouveaux voisins, PageRank, intermédiarité, communauté de Louvain"],
], [2.2, 1.4, 7.6])
para("Les variables T sont séparées des variables G pour savoir si un gain vient vraiment de la **structure du graphe** ou d'un simple comptage. "
     "Les adresses IP, les ports et l'heure ne sont jamais donnés au modèle, pour qu'il n'apprenne pas par cœur l'adresse de l'attaquant. "
     "Le calcul est causal : un flux ne voit que les flux terminés avant lui.")
titre2("VII.3 Protocole expérimental")
tableau("Quatre protocoles complémentaires", [
    ["Protocole", "Entraînement", "Test", "Ce qu'il mesure"],
    ["A", "60 % premiers flux de chaque attaque", "40 % suivants", "Détection d'attaques connues, 9 classes"],
    ["B", "Quatre jours", "Cinquième jour entier", "Détection d'attaques jamais vues"],
    ["C", "CIC-IDS2017", "CIC-UNSW-NB15", "Généralisation à un autre réseau"],
    ["D", "Lundi, sans attaque", "Mardi à vendredi", "Détection d'anomalies sans étiquette"],
], [1.4, 3.6, 2.8, 4])
para("Le protocole B respecte l'engagement de la proposition (jours d'entraînement et de test différents). Il ne suffit pas seul : dans CIC-IDS2017, "
     "chaque attaque n'a lieu qu'un seul jour, donc un modèle à 9 classes ne peut pas être évalué ainsi. Le protocole A complète ce point.")

titre1("VIII. Sécurité et éthique")
puces(["Aucun trafic réel d'un tiers : les deux jeux de données sont publics et destinés à la recherche.",
       "Mots de passe aléatoires générés localement dans un fichier `.env` exclu du dépôt Git.",
       "Compte par défaut de Cassandra désactivé à l'initialisation ; authentification sur Redis, MongoDB et Neo4j.",
       "Ports publiés uniquement sur 127.0.0.1. Kafka, HDFS et le tableau de bord n'ont pas d'authentification : ils ne doivent pas être exposés.",
       "Les listes de renseignement sont téléchargées ; aucune adresse du projet n'est envoyée à l'extérieur."])

titre1("IX. Recette")
tableau("Tests d'acceptation", [
    ["N°", "Test", "Résultat attendu"],
    ["T01", "Lancer docker compose up", "Tous les services sont opérationnels"],
    ["T02", "Comparer le nombre de lignes Bronze et Silver", "Écart expliqué par le rapport de qualité"],
    ["T03", "Comparer la fenêtre glissante à un recalcul naïf", "Valeurs identiques"],
    ["T04", "Découper le même trafic en lots différents", "Variables identiques (parité hors ligne / temps réel)"],
    ["T05", "Rejouer l'infiltration du jeudi après-midi", "Alertes de découverte interne sur 192.168.10.8"],
    ["T06", "Comparer le nombre de flux émis et enregistrés dans Cassandra", "Aucune perte, aucun doublon"],
    ["T07", "Chercher un chemin externe → interne → interne", "Au moins un chemin, en moins de 500 ms"],
    ["T08", "Ajouter une IP à la liste noire puis rejouer", "Alerte de la couche renseignement"],
    ["T09", "Modifier une alerte scellée", "Le registre signale le bloc altéré"],
    ["T10", "Banc d'essai à 5 000 flux/s", "Débit tenu, alerte en moins de 3 s"],
], [0.9, 5.6, 5])

titre1("X. Planning, livrables et risques")
tableau("Planning", [
    ["Phase", "Travaux", "Jalon"],
    ["1", "Cahier des charges, environnement Docker, données", "Zone Bronze alimentée"],
    ["2", "Nettoyage Spark, variables de graphe, tests", "Zones Silver et Gold"],
    ["3", "Entraînement et protocoles A à D", "Réponse à QR1"],
    ["4", "Chaîne temps réel et quatre bases", "Premières alertes en direct"],
    ["5", "Bancs d'essai, tableau de bord, recette", "Réponses à QR2 et QR3"],
    ["6", "Article IEEE, rapport, soutenance", "Livraison"],
], [1, 6.4, 3.8])
tableau("Livrables", [
    ["N°", "Livrable", "Contenu"],
    ["L1", "Cahier des charges", "Ce document"],
    ["L2", "Code source", "Dépôt Git, tests automatiques"],
    ["L3", "Environnement", "docker-compose.yml, .env.example, README"],
    ["L4", "Tableau de bord", "Application Streamlit et modèle en étoile pour Power BI"],
    ["L5", "Article scientifique", "Format IEEE, deux colonnes, en anglais"],
    ["L6", "Rapport et soutenance", "Rapport de réalisation et présentation"],
], [0.8, 3.2, 7])
tableau("Risques et parades", [
    ["Risque", "Parade"],
    ["Mémoire insuffisante pour tous les services", "Mémoire limitée par conteneur, entraînement lancé bases arrêtées"],
    ["Fuite de données entre entraînement et test", "Calcul causal, protocoles B et C sans jour ni réseau commun"],
    ["Classes très rares (moins de 100 flux)", "Pondération, résultats donnés par classe avec l'effectif"],
    ["Gain du graphe faible", "Un résultat négatif bien mesuré reste publiable et sera présenté tel quel"],
    ["Image ou source indisponible", "Versions figées, solution de remplacement documentée (MinIO remplacé par HDFS)"],
], [4.4, 6.8])

titre1("Conclusion")
para("Ce cahier des charges traduit la proposition validée en exigences vérifiables. Chaque objectif est relié à une mesure, et chaque mesure à un test "
     "ou à un protocole expérimental. Le rapport de réalisation et l'article scientifique présenteront les résultats obtenus, y compris ceux qui "
     "ne confirment pas les hypothèses de départ.")
produire("Cahier des charges GraphSOC LOUA Pépé Marcel", "Cahier des charges")
