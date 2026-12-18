med = lambda l, c: float(np.median([r[c] for r in l]))
# Contenu du rapport ; execute par build_rapport.py
q2 = {int(k): v for k, v in Q2.items()}
P50 = {k: med(v, "alerte_p50_ms") / 1000 for k, v in q2.items()}
P95 = {k: med(v, "alerte_p95_ms") / 1000 for k, v in q2.items()}
DEB = {k: med(v, "debit_traite") for k, v in q2.items()}
L3 = Q3["lectures_ms"]
n_demo = sum(x["n"] for x in DEMO["alertes"].values())
fp_demo = sum(x["fausses"] for x in DEMO["alertes"].values())

titre1("Résumé")
para("Ce rapport présente la réalisation complète de **GraphSOC**, la plateforme Big Data de détection d'intrusions définie dans le cahier des charges. "
     f"La chaîne fonctionne de bout en bout sur un seul poste : {n(QUAL['lignes_propres'])} flux réels de CIC-IDS2017 sont chargés dans HDFS, nettoyés avec Spark, enrichis de variables de graphe, "
     "puis rejoués en temps réel dans Kafka. Spark Structured Streaming détecte les attaques et alimente Cassandra, MongoDB, Redis et Neo4j ; un tableau de bord présente les alertes, "
     "leur explication et les chemins d'attaque.")
para(f"**Résultats principaux.** Le délai médian entre un flux et son alerte est de {f(P50[1000])} s à 1 000 flux/s. Le débit maximal mesuré est d'environ {n(max(DEB.values()))} flux/s, "
     "en dessous de l'objectif de 5 000. Les variables de graphe améliorent la forêt aléatoire sur les attaques connues, mais une expérience de contrôle montre que leur gain spectaculaire sur les attaques "
     "jamais vues s'explique surtout par la position fixe de l'attaquant dans le jeu de données. Ces résultats, favorables ou non, sont présentés tels quels.")

titre1("I. Introduction")
para("Le cahier des charges validé fixait trois questions de recherche : l'apport du graphe à la détection (QR1), la tenue en débit et en délai de la chaîne (QR2), et l'intérêt d'une base "
     "spécialisée par besoin face à MongoDB seul (QR3). Ce rapport décrit ce qui a été construit, comment le vérifier et ce que montrent les mesures. L'article scientifique, rédigé en anglais au format IEEE, "
     "en reprend les résultats sous une forme plus courte.")
para("**Projet individuel.** Ce projet n'a pas été réalisé en équipe : LOUA Pépé Marcel en est l'unique auteur, "
     "du choix du sujet jusqu'à la soutenance.")
tableau("Livrables produits", [
    ["N°", "Livrable", "Emplacement"],
    ["L1", "Cahier des charges", "documents/Cahier des charges ….pdf"],
    ["L2", "Code source et tests", "src/, experiences/, tests/"],
    ["L3", "Environnement", "docker-compose.yml, infra/, .env.example, README.md"],
    ["L4", "Tableau de bord", "tableau_de_bord/ (Streamlit) et resultats/etoile/ (Power BI)"],
    ["L5", "Article scientifique", "documents/Article IEEE ….docx, .pdf et article/graphsoc.tex"],
    ["L6", "Rapport et soutenance", "Ce document et la présentation"],
    ["L7", "Vidéo de démonstration", "documents/Vidéo de démonstration ….mp4 (4 min 47, sous-titrée)"],
], [0.8, 3.6, 7])

titre1("II. Environnement de réalisation")
titre2("II.1 Poste et contraintes")
para("Tout tourne sur un ordinateur portable : processeur Intel Core i7-8665U (4 cœurs, 8 fils), 16 Go de mémoire dont 7,7 Go pour la machine virtuelle de Docker Desktop. "
     "Cette contrainte a guidé plusieurs choix : mémoire plafonnée par conteneur, entraînement des modèles bases arrêtées, mise à jour asynchrone du graphe.")
titre2("II.2 Conteneurs")
para("La plateforme compte huit services décrits dans `docker-compose.yml`. Les mots de passe sont générés aléatoirement par `infra/generer_env.py` et ne sont jamais versionnés.")
code(sortie("docker", 12))
titre2("II.3 Écarts avec la proposition")
tableau("Changements par rapport à la proposition et justification", [
    ["Prévu", "Réalisé", "Raison"],
    ["MinIO ou HDFS", "HDFS 3.4.1", "Les images et binaires de MinIO ne sont plus distribués librement (erreur 410)"],
    ["Environ 2,8 millions de flux", f"{n(QUAL['lignes_propres'])} flux", "Version corrigée de CIC-IDS2017 (Liu et al., 2022), sans les erreurs d'étiquetage"],
    ["UNSW-NB15 (Argus)", "CIC-UNSW-NB15", "Même outil de mesure (CICFlowMeter) que CIC-IDS2017 : comparaison directe possible"],
    ["AbuseIPDB et OTX", "Listes publiques + API facultatives", "Les API demandent un compte personnel ; le collecteur les utilise si une clé est fournie"],
    ["Blockchain Ganache", "Registre chaîné SHA-256 et Merkle", "Même garantie d'intégrité, sans dépendance supplémentaire"],
    ["Power BI", "Streamlit + modèle en étoile", "Tableau temps réel en Streamlit ; tables et mesures DAX fournies pour Power BI"],
], [2.8, 3, 5.6])

titre1("III. Données et traitement ELT")
titre2("III.1 Zone Bronze")
para("Les fichiers d'origine sont copiés sans modification dans HDFS, ce qui garde une preuve exploitable en cas d'analyse forensique. Les messages Kafka bruts sont aussi archivés en continu.")
code(sortie("hdfs", 8))
titre2("III.2 Zone Silver : nettoyage avec PySpark")
tableau("Rapport de qualité de CIC-IDS2017", [
    ["Mesure", "Valeur"],
    ["Lignes lues", n(QUAL["lignes_brutes"])],
    ["Lignes invalides (adresse, date ou étiquette absente)", n(QUAL["lignes_invalides"])],
    ["Lignes contenant une valeur infinie ou manquante (corrigée à 0)", n(QUAL["lignes_avec_valeur_infinie_ou_manquante"])],
    ["Doublons retirés", n(QUAL["doublons_retires"])],
    ["Lignes propres", n(QUAL["lignes_propres"])],
    ["Variables de flux conservées", n(len(QUAL["variables_flux"]))],
    ["Durée du traitement Spark", f(QUAL["duree_s"] / 60, 1) + " min"],
], [7, 3])
para("Les étiquettes sont regroupées en huit familles d'attaque. Les flux marqués « Attempted » (attaque sans effet réel) restent dans les données pour alimenter le graphe, mais sont exclus de l'entraînement et des tests.")
lignes = [["Jour", "Normaux", "Attaques", "Familles"]]
for j, nom in (("2017-07-03", "Lundi 3"), ("2017-07-04", "Mardi 4"), ("2017-07-05", "Mercredi 5"), ("2017-07-06", "Jeudi 6"), ("2017-07-07", "Vendredi 7")):
    x = [r for r in QUAL["par_jour_et_etiquette"] if r["jour"] == j and not r["tentative"]]
    lignes.append([nom + " juillet 2017", n(sum(r["count"] for r in x if r["famille"] == "NORMAL")), n(sum(r["count"] for r in x if r["famille"] != "NORMAL")),
                   ", ".join(sorted({r["etiquette"] for r in x if r["famille"] != "NORMAL"})) or "aucune"])
tableau("Contenu de CIC-IDS2017 corrigé (hors tentatives)", lignes, [2.6, 1.6, 1.6, 5.6], size=19)
titre2("III.3 Zone Gold : variables temporelles et de graphe")
para("Le module `etat_graphe.py` parcourt les flux dans l'ordre de leur fin et tient à jour, sur une fenêtre glissante de 5 minutes, le graphe « qui contacte qui ». Pour chaque flux, il calcule 6 variables temporelles (T) "
     "et 14 variables de graphe (G) ; PageRank, intermédiarité et communautés de Louvain sont recalculés chaque minute avec igraph. Le même code sert à l'entraînement et au temps réel.")
code(["# extrait de src/graphsoc/etat_graphe.py",
      "def observer(self, t, src, dst, port, octets, echec):",
      "    t = self.maintenant = max(t, self.maintenant)   # le temps ne recule jamais",
      "    self._expirer(t - self.fenetre)                  # retire les flux de plus de 5 min",
      "    if t >= self.prochain:",
      "        self._instantane()                           # PageRank, Louvain, intermediarite",
      "    self.sortants[src][dst] += 1                     # degre sortant en hotes",
      "    self.services[src][(dst, port)] += 1             # degre sortant en services",
      "    ...",
      "    return (nb_flux_src, ..., len(self.sortants[src]), len(self.services[src]), ...)"])
para("Le calcul traite environ 50 000 flux par seconde : les 2,1 millions de flux sont enrichis en moins de deux minutes. Deux tests automatiques le contrôlent : la fenêtre glissante donne les mêmes valeurs qu'un recalcul naïf, "
     "et découper le flux en lots différents ne change aucune valeur. Ce second test a d'ailleurs révélé un défaut, corrigé depuis : l'algorithme de Louvain tirait au hasard sans graine fixe.")

titre1("IV. Modèles et réponse à QR1")
titre2("IV.1 Protocole")
tableau("Protocoles d'évaluation", [
    ["Protocole", "Entraînement", "Test", "Mesure"],
    ["A", "60 % premiers flux de chaque attaque", "40 % suivants", "F1 par classe, 9 classes"],
    ["B", "Quatre jours", "Cinquième jour entier", "Rappel à 1 % de faux positifs"],
    ["C", "CIC-IDS2017", "CIC-UNSW-NB15", "Aire sous la courbe précision-rappel"],
    ["D", "Lundi (sans attaque)", "Mardi à vendredi", "Détection d'anomalies"],
    ["E", "Comme B", "Comme B", "Variables de comportement contre de position"],
], [1.5, 3.6, 2.8, 3.6])
titre2("IV.2 Attaques connues (protocole A)")
lg = [["Modèle", "Mesure", "F", "F+T", "F+G", "F+T+G"]]
for nom, m in (("Gradient boosting", HGB), ("Forêt aléatoire", RF), ("Régression logistique", LR)):
    lg.append([nom, "F1 macro"] + [f(gA(m, s)["f1_macro"][0], 3) for s in ("F", "F+T", "F+G", "F+T+G")])
    lg.append(["", "Faux positifs"] + [pc(gA(m, s)["fpr"][0], 2) for s in ("F", "F+T", "F+G", "F+T+G")])
tableau("Protocole A : F1 macro et taux de faux positifs (moyenne des graines)", lg, [3, 2.2, 1.6, 1.6, 1.6, 1.6])
bRF, bHG = A["comparaisons"][f"{RF} : F -> F+G"]["bootstrap"], A["comparaisons"][f"{HGB} : F -> F+G"]["bootstrap"]
para(f"Le graphe améliore nettement la forêt aléatoire : F1 macro de {f(gA(RF,'F')['f1_macro'][0],3)} à {f(gA(RF,'F+G')['f1_macro'][0],3)}, intervalle de confiance du gain "
     f"[{f(bRF['ic95'][0],3)} ; {f(bRF['ic95'][1],3)}], et moins de faux positifs. Le gain porte sur les classes rares, comme l'infiltration ({f(gA(RF,'F')['f1_classe']['INFILTRATION'][0])} → {f(gA(RF,'F+G')['f1_classe']['INFILTRATION'][0])}). "
     f"Le gradient boosting, lui, n'en profite pas (intervalle [{f(bHG['ic95'][0],3)} ; {f(bHG['ic95'][1],3)}]).")
figure(None, "F1 par classe de la forêt aléatoire, sans et avec variables de graphe", 11, png=FIG / "qr1_a.png")
para(f"Les faux positifs du modèle déployé ont été analysés : {pc(ERR['part_source_en_attaque'],0)} sont des flux légitimes émis par une machine qui attaquait dans les 5 minutes précédentes, "
     "surtout les requêtes DNS de la machine compromise. Les variables de contexte signalent la machine plutôt que la connexion : pour un analyste, c'est une alerte utile au niveau de l'hôte.")
titre2("IV.3 Attaques jamais vues (protocoles B et E)")
lb = [["Jour exclu, famille", "F", "F+T", "F+G", "F+T+G"]]
JN = {MAR: "Mardi", MER: "Mercredi", JEU: "Jeudi", VEN: "Vendredi"}
NOMS = {"FORCE_BRUTE": "force brute", "DOS": "DoS", "EXPLOIT": "exploitation", "INFILTRATION": "infiltration", "SCAN_INTERNE": "découverte interne", "BOTNET": "botnet", "DDOS": "DDoS", "SCAN": "balayage"}
for j in (MAR, MER, JEU, VEN):
    for fam in B[j]["F"][0]["par_famille"]:
        lb.append([f"{JN[j]}, {NOMS[fam]}"] + [rap(B, j, s, fam) for s in ("F", "F+T", "F+G", "F+T+G")])
tableau("Protocole B : rappel à 1 % de faux positifs (moyenne de 3 graines, [min – max])", lb, [3.4, 2, 2, 2, 2], size=19)
para(f"Sur la force brute du mardi, inconnue du modèle, le graphe fait passer le rappel de {rap(B,MAR,'F','FORCE_BRUTE')} à {rap(B,MAR,'F+G','FORCE_BRUTE')}. "
     f"Sur la découverte interne du jeudi, c'est l'inverse : {rap(B,JEU,'F','SCAN_INTERNE')} avec les flux seuls, {rap(B,JEU,'F+G','SCAN_INTERNE')} avec le graphe, mais {rap(B,JEU,'F+T','SCAN_INTERNE')} avec les simples compteurs temporels.")
para(f"**Explication (protocole E).** Dans CIC-IDS2017, une seule adresse, 172.16.0.1, émet {pc(IDT[MAR]['part_des_attaques'],0)} des attaques du mardi et du mercredi. "
     f"Avec les seules variables de **position** (degré entrant, PageRank, communauté), le rappel du mardi reste de {rap(E,MAR,'F+G position','FORCE_BRUTE')} : le modèle reconnaît la place de l'attaquant dans le graphe, "
     f"apprise les autres jours, et non un comportement de force brute. Le jeudi, l'attaquant est une machine nouvelle (192.168.10.8) : les variables de **comportement** y font mieux ({rap(E,JEU,'F+G comportement','SCAN_INTERNE')}) "
     f"que celles de position ({rap(E,JEU,'F+G position','SCAN_INTERNE')}), sans égaler les compteurs temporels. C'est le résultat scientifique central du projet.")
figure(None, "Protocole B : rappel à 1 % de faux positifs, sans et avec graphe", 11, png=FIG / "qr1_b.png")
titre2("IV.4 Autre réseau et détection sans étiquette (protocoles C et D)")
lc = [["Variables", "Transfert : aire PR", "Transfert : ROC", "UNSW seul : aire PR"]]
for j in ("F", "F+T", "F+G", "F+T+G"):
    lc.append([j, f(moy(C["transfert"][j], "pr_auc")[0], 3), f(moy(C["transfert"][j], "roc_auc")[0]), f(C["reference_unsw"][j]["pr_auc"], 3)])
tableau(f"Protocole C : entraînement sur CIC-IDS2017, test sur CIC-UNSW-NB15 ({n(C['n_test'])} flux)", lc, [2, 3, 3, 3])
para(f"Le nettoyage d'UNSW-NB15 a retiré {n(QU['doublons_retires'])} doublons sur {n(QU['lignes_brutes'])} lignes. Transféré sur ce réseau, aucun modèle ne fonctionne, mais le modèle avec graphe fait pire que le hasard : "
     f"sa courbe ROC est inversée ({f(moy(C['transfert']['F+G'],'roc_auc')[0])}), il signale le trafic normal et laisse passer les attaques. Les variables de graphe ont appris la topologie du laboratoire de CIC-IDS2017. "
     "Entraînés et testés sur UNSW-NB15 lui-même, les modèles réussissent, et ce sont encore les compteurs temporels qui apportent le gain, pas le graphe.")
DF = {j: moy(D[j], "pr_auc")[0] for j in D}
para(f"**Le protocole D apporte un résultat favorable au graphe.** Un Isolation Forest appris sur le lundi, sans aucune étiquette, obtient une aire précision-rappel de {f(DF['F'])} avec les variables de flux, "
     f"{f(DF['F+T'])} avec les compteurs temporels et {f(DF['G'])} avec les 14 variables de graphe seules. Sans étiquette, le modèle ne peut pas apprendre l'adresse de l'attaquant : il apprend la structure normale du réseau, "
     "et une machine qui contacte soudain beaucoup d'hôtes ou de services s'en écarte. C'est la preuve la plus nette que le graphe porte une information de comportement.")
figure(None, "Protocole D : détection d'anomalies sans étiquette selon les variables utilisées", 11, png=FIG / "qr1_d.png")
titre2("IV.5 Modèle déployé et explication")
para(f"Le modèle servi en temps réel est un gradient boosting à 60 itérations sur les variables F+T+G, entraîné uniquement sur la partie « entraînement » du protocole A : les flux rejoués en démonstration lui sont inconnus. "
     f"Sur le test, il obtient un F1 macro de {f(FIN['f1_macro'],3)}, détecte {pc(FIN['rappel_binaire'],2)} des flux d'attaque et produit {pc(FIN['fpr'],2)} de faux positifs. "
     "Pour chaque nouvelle alerte du modèle, les valeurs SHAP indiquent à l'analyste les variables qui ont le plus pesé.")
figure(None, "Variables les plus influentes pour la découverte interne (SHAP)", 11, png=FIG / "shap.png")

titre1("V. Chaîne temps réel")
titre2("V.1 Fonctionnement")
puces(["Le **rejoueur** lit un jour de la zone Silver et publie chaque flux dans le sujet Kafka `flux.bruts` (3 partitions, clé : adresse source), au débit choisi.",
       "Spark Structured Streaming lit Kafka par micro-lots ; une seconde requête archive les messages bruts dans HDFS toutes les 30 secondes.",
       "Pour chaque lot : variables de la fenêtre glissante, liste noire Redis, règles, modèle, regroupement en alertes.",
       "Les alertes sont écrites dans MongoDB puis publiées dans Redis ; tous les flux sont ensuite écrits dans Cassandra ; le graphe Neo4j suit de façon asynchrone.",
       "Un garde-fou évite de compter deux fois un lot rejoué après une panne (traitement au moins une fois de Kafka)."])
titre2("V.2 Démonstration : l'infiltration du jeudi 6 juillet 2017")
tableau("Bilan de la démonstration (16 h 30 – 18 h 50, 1 200 flux/s)", [
    ["Mesure", "Valeur"],
    ["Flux émis dans Kafka", n(DEMO["lots"]["flux"])],
    ["Flux enregistrés dans Cassandra", n(DEMO["flux_cassandra"])],
    ["Délai médian flux → alerte", f(DEMO["lots"]["alerte_p50_ms"] / 1000) + " s"],
    ["Alertes produites (dont sans flux malveillant)", f"{n(n_demo)} ({n(fp_demo)})"],
    ["Machines touchées par 192.168.10.8", n(DEMO["rayon_192.168.10.8"]["machines"])],
    ["Recherche des chemins d'attaque (Neo4j)", f(DEMO["chemins_ms_mediane"], 0) + " ms"],
], [7, 3.4])
para("Aucun flux n'est perdu ni dupliqué. La première version produisait 720 alertes, surtout des connexions de la machine compromise vers Internet, classées à tort en « découverte interne ». "
     f"Une contrainte de cohérence (une découverte interne vise une machine interne) les a ramenées à {n(n_demo)}. Les alertes restantes sans flux malveillant viennent surtout de la machine compromise elle-même.")

titre1("VI. Les quatre bases en fonctionnement")
titre2("VI.1 Cassandra : journal des flux")
code(sortie("cassandra", 12))
titre2("VI.2 MongoDB : alertes")
code(sortie("mongodb", 30))
titre2("VI.3 Redis : liste noire et diffusion")
code(sortie("redis", 16))
titre2("VI.4 Neo4j : graphe d'attaque")
code(sortie("neo4j", 14))
para("Le chemin 172.16.0.1 → 192.168.10.51 → 192.168.10.8 montre une limite : le saut du milieu est construit à partir de flux signalés pendant le balayage, alors que le jeu de données ne décrit aucune attaque "
     "venant de 192.168.10.51. Un chemin reste une piste pour l'analyste, pas une preuve.")

titre1("VII. Tableau de bord")
para("Le tableau de bord Streamlit (http://localhost:8501) se rafraîchit toutes les deux secondes. Il comporte cinq onglets.")
figure(None, "Supervision : activité du réseau, alertes par famille, dernières alertes", 15.5, png=CAP / "supervision.png")
figure(None, "Investigation : relations suspectes dans Neo4j, explication SHAP, chemins d'attaque", 15.5, png=CAP / "investigation.png")
figure(None, "Pilotage RSSI : fausses alertes, fiabilité des couches, couverture MITRE ATT&CK", 15.5, png=CAP / "pilotage.png")
figure(None, "Performances : délai et vitesse de chaque micro-lot", 15.5, png=CAP / "performances.png")
para("L'onglet **Audit** scelle les alertes dans le registre chaîné et le vérifie. Pour le RSSI, `python3 -m graphsoc.etoile` exporte un modèle en étoile (une table de faits, quatre dimensions) ; "
     "le guide `tableau_de_bord/power_bi/LISEZMOI.md` décrit les relations et les mesures DAX à créer dans Power BI.")

para("Une **vidéo de démonstration** sous-titrée (4 min 47) accompagne ce rapport. Elle montre la plateforme pendant le rejeu de l'infiltration : "
     "supervision en direct, investigation de la machine 192.168.10.8, pilotage, performances et vérification du registre d'audit, puis les résultats des trois questions de recherche.")

titre1("VIII. Performances (QR2 et QR3)")
titre2("VIII.1 Débit et délai")
l2 = [["Débit émis (flux/s)", "Débit traité (flux/s)", "Délai médian (s)", "95e centile (s)"]]
for k in sorted(q2):
    l2.append([n(k), n(DEB[k]), f(P50[k]), f(P95[k])])
tableau("QR2 : médiane de 5 répétitions de 20 secondes", l2, [2.6, 2.6, 2.4, 2.4])
figure(None, "Débit traité et délai flux → alerte selon le débit émis", 15.5, png=FIG / "qr2.png")
para(f"L'objectif de 3 secondes est tenu pour 95 % des flux jusqu'à {n(max(k for k in q2 if P95[k] < 3))} flux/s, et en médiane jusqu'à 3 000 flux/s. Le débit plafonne vers {n(max(DEB.values()))} flux/s : "
     "**l'objectif de 5 000 flux/s n'est pas atteint** sur ce poste. La détection elle-même est rapide ; le temps part dans le décodage des messages et l'écriture de chaque flux dans Cassandra, "
     "sur une machine où sept services se partagent quatre cœurs.")
titre2("VIII.2 Une base par besoin, ou MongoDB seul ?")
NQ = {"R1": "100 derniers flux d'une IP", "R2": "Flux d'une IP sur une heure", "R4": "10 IP en liste noire", "R5": "Incrémenter un compteur", "R6": "Plus court chemin (4 sauts)"}
l3 = [["Requête", "Base spécialisée", "Spécialisée (ms)", "MongoDB (ms)"]]
for k, v in L3.items():
    l3.append([NQ[k[:2]], v["specialisee"], f(v[v["specialisee"]]["p50"][0]), f(v["MongoDB"]["p50"][0])])
EC = Q3["ecriture_flux_s"]
l3.append(["Écriture de flux (flux/s)", "Cassandra", n(np.mean(EC["Cassandra"])), n(np.mean(EC["MongoDB"]))])
tableau(f"QR3 : temps médian, mêmes {n(Q3['n_flux'])} flux, 5 séries", l3, [4.2, 2.4, 2.2, 2.2])
figure(None, "Temps médian des requêtes : base spécialisée et MongoDB (échelle logarithmique)", 11, png=FIG / "qr3.png")
para("Neo4j est la base qui justifie le plus son rôle : le plus court chemin y prend quelques millisecondes, contre plus d'une seconde avec `$graphLookup` dans MongoDB. Redis est environ trois fois plus rapide "
     "pour la liste noire et les compteurs. En revanche, **Cassandra est plus lente que MongoDB** en lecture comme en écriture dans ces conditions : un seul nœud, une mémoire réduite et un pilote Python "
     "qui crée un objet par ligne. Ses atouts (écriture répartie sur plusieurs nœuds, disponibilité) n'apparaissent pas sur un seul poste.")

titre1("IX. Recette")
tableau("Résultats des tests d'acceptation", [
    ["N°", "Test", "Résultat"],
    ["T01", "docker compose up", "8 services démarrés, initialisation réussie"],
    ["T02", "Bronze → Silver", f"{n(QUAL['lignes_brutes'])} lignes lues, {n(QUAL['lignes_propres'])} propres"],
    ["T03-T04", "Fenêtre glissante et parité des lots", "14 tests unitaires réussis"],
    ["T05", "Infiltration du jeudi rejouée", f"Alertes de découverte interne sur 192.168.10.8, {n(DEMO['rayon_192.168.10.8']['machines'])} machines touchées"],
    ["T06", "Flux émis / enregistrés", f"{n(DEMO['lots']['flux'])} / {n(DEMO['flux_cassandra'])}"],
    ["T07", "Chemin d'attaque", f"{REC['T07']['chemins']} chemins trouvés en {f(DEMO['chemins_ms_mediane'],0)} ms"],
    ["T08", "IP ajoutée à la liste noire", f"{REC['T08']['alertes_cti']} alerte « renseignement » sur {REC['T08']['flux_rejoues']} flux"],
    ["T09", "Alerte scellée modifiée", "Détecté : « " + REC["T09"]["detecte"][0] + " »"],
    ["T10", "5 000 flux/s, alerte en moins de 3 s", f"Non atteint : environ {n(max(DEB.values()))} flux/s au maximum"],
    ["ENF03", "Liste noire en moins de 5 ms", f"{f(REC['ENF03_ms']['p50'])} ms (médiane)"],
], [1.4, 4.4, 5.6])

titre1("X. Difficultés rencontrées")
tableau("Problèmes et solutions", [
    ["Problème", "Solution"],
    ["Docker indisponible au début (hyperviseur Windows désactivé)", "Diagnostic dans les journaux de Docker Desktop ; reprise une fois Docker revenu"],
    ["MinIO retiré de Docker Hub", "Remplacement par HDFS, prévu comme alternative dans la proposition"],
    ["WebHDFS en erreur 500 sous Java 21", "Option --add-opens=java.base/java.lang pour la bibliothèque JAXB"],
    ["Louvain non reproductible", "Générateur aléatoire à graine fixe ; détecté par le test de parité"],
    ["Cassandra saturée (« connection overloaded »)", "Moins de requêtes simultanées et nouvelles tentatives, sans risque car les insertions sont idempotentes"],
    ["Mémoire insuffisante : fichier d'échange, chaîne lente", "Mémoire de chaque service réduite, Neo4j mis à jour de façon asynchrone"],
    ["Fausses alertes de « découverte interne » vers Internet", "Contrainte de cohérence sur la cible (720 → " + n(n_demo) + " alertes)"],
    ["Gain du graphe trop beau sur le mardi", "Expérience de contrôle : comportement contre position"],
], [5.2, 6.2])

titre1("XI. Limites et perspectives")
puces(["Un seul jeu de données principal, avec un scénario d'attaque par jour et un attaquant presque unique : les conclusions sur le graphe doivent être vérifiées sur d'autres réseaux.",
       "Mesures sur un seul poste : Cassandra et Spark devraient être évalués sur une grappe de plusieurs machines.",
       "L'état de la fenêtre glissante vit dans le pilote Spark : il est perdu en cas de redémarrage (5 minutes pour le reconstituer).",
       "Kafka, HDFS et le tableau de bord n'ont pas d'authentification : ils ne doivent pas être exposés hors du poste.",
       "Perspectives : réseaux de neurones sur graphes, jeux de données à plusieurs attaquants, blocage automatique sur pare-feu, déploiement en grappe."])

titre1("Conclusion")
para("GraphSOC réalise toute la chaîne Big Data du module sur un cas réel de cybersécurité : ingestion Kafka, lac de données HDFS en trois zones, nettoyage Spark, traitement en flux continu, "
     "quatre bases NoSQL choisies chacune pour un besoin précis, tableau de bord et registre d'audit. La plateforme détecte et explique l'infiltration rejouée en environ une seconde.")
para("Sur le plan scientifique, le projet apporte une réponse nuancée : le graphe aide sur les attaques connues et il est le meilleur signal pour détecter des anomalies sans étiquette, mais une partie de son succès apparent vient d'un biais du jeu de données, "
     "que l'expérience de contrôle met en évidence. Ce résultat, moins spectaculaire qu'un gain uniforme, est plus utile : il indique comment évaluer correctement une détection fondée sur le graphe.")
