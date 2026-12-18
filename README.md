# GraphSOC

Détection d'intrusions en temps réel enrichie par l'analyse de graphe, avec une architecture Big Data polyglotte :
Kafka, HDFS, Spark, Cassandra, MongoDB, Redis et Neo4j.

Projet de fin de module Big Data (Pr. Hanine Mohamed) – LOUA Pépé Marcel, ISGA, 3ᵉ année Cycle Ingénieur, Cybersécurité.

```
CSV ──> HDFS Bronze ──Spark──> Silver ──> Gold (variables de graphe) ──> entraînement du modèle
                                 │
                             rejoueur ──> Kafka ──> Spark Structured Streaming ──> détection (CTI + règles + modèle)
                                                        │
                           Cassandra (flux) · MongoDB (alertes) · Redis (liste noire, diffusion) · Neo4j (graphe)
                                                        │
                                              tableau de bord Streamlit / Power BI
```

## Démarrage

Prérequis : Docker Desktop (8 Go de mémoire pour la machine virtuelle), Python 3.

```powershell
python infra/generer_env.py                 # mots de passe aléatoires dans .env
python infra/app/telecharger_jars.py        # connecteur Kafka de Spark
# placer hadoop-3.4.1-lean.tar.gz (https://dlcdn.apache.org/hadoop/common/hadoop-3.4.1/) dans infra/hdfs/
docker compose up -d --build                # bases, streaming, tableau de bord
```

Tableau de bord : http://localhost:8501 · Neo4j : http://localhost:7475 · HDFS : http://localhost:9870 · Spark : http://localhost:4040

## Données (non versionnées, à placer dans `donnees/brut/`)

| Fichier | Source |
|---|---|
| `CICIDS2017_improved.zip` | https://intrusion-detection.distrinet-research.be/CNS2022/ (Liu et al., IEEE CNS 2022) |
| `CICFlowMeter_out.csv` | CIC-UNSW-NB15, https://www.unb.ca/cic/datasets/cic-unsw-nb15.html |

## Commandes

Toutes se lancent avec `docker compose run --rm outils …`

| Étape | Commande |
|---|---|
| Zones Bronze, Silver, Gold | `python3 -m graphsoc.lots bronze`, puis `silver`, puis `gold` |
| Modèle et expériences QR1 | `python3 experiences/qr1_graphe.py final A B C D` |
| Renseignement sur les menaces | `python3 -m graphsoc.cti` |
| Démonstration : infiltration du jeudi | `python3 -m graphsoc.rejoueur --jour 2017-07-06 --de 17:00 --a 17:20 --debit 500` |
| Débit et délai (QR2) | `python3 experiences/qr2_debit.py` |
| Polyglotte contre MongoDB (QR3) | `python3 experiences/qr3_polyglotte.py` |
| Chemins d'attaque, centralité | `python3 -m graphsoc.analyse_graphe` |
| Registre d'audit | `python3 -m graphsoc.audit sceller`, puis `verifier` |
| Tables pour Power BI | `python3 -m graphsoc.etoile` |
| Figures | `python3 experiences/figures.py fr` ou `en` |
| Vidéo : enregistrement | `python video/enregistrer.py` (sous Windows, plateforme démarrée) |
| Vidéo : montage sous-titré | `python video/cartes.py`, puis `docker build -t graphsoc/video:1.0 video` et `docker run --rm -v "${PWD}:/projet" -w /projet graphsoc/video:1.0 python3 video/monter.py` |
| Tests | `python3 -m pytest -q tests` |

Avec 8 Go pour Docker, arrêter les bases pendant l'entraînement : `docker compose stop`.

## Organisation

| Dossier | Contenu |
|---|---|
| `src/graphsoc/` | Code de la plateforme |
| `experiences/` | Protocoles QR1 à QR3, figures |
| `infra/` | Images Docker, schémas des bases |
| `tableau_de_bord/` | Application Streamlit, guide Power BI |
| `resultats/` | Mesures (JSON), figures, modèle |
| `documents/` | Cahier des charges, rapport, article, présentation, vidéo sous-titrée |
| `video/` | Enregistrement et montage de la vidéo |
| `modeles/`, `scripts/` | Diagrammes PowerAMC et Visio, générateurs de documents |

## Sécurité

Les ports sont publiés sur 127.0.0.1 uniquement. Kafka, HDFS et le tableau de bord n'ont pas d'authentification :
ne pas les exposer sur un réseau.

## Résultats principaux

| Question | Résultat |
|---|---|
| QR1, attaques connues | Le graphe améliore la forêt aléatoire (F1 macro 0,932 → 0,961), pas le gradient boosting |
| QR1, attaques jamais vues | Gain apparent sur la force brute, mais expliqué par la position fixe de l'attaquant (protocole E) ; transfert vers UNSW-NB15 inversé avec le graphe |
| QR1, sans étiquette | Isolation Forest : graphe seul aire PR 0,95 contre 0,85 avec les flux |
| QR2, temps réel | Alerte en moins d'une seconde (médiane) jusqu'à 1 000 flux/s ; environ 2 300 flux/s au maximum sur un portable (objectif de 5 000 non atteint) |
| QR3, polyglotte | Neo4j environ 400 fois plus rapide que MongoDB pour un chemin, Redis 3 fois plus rapide ; Cassandra plus lente que MongoDB sur un seul nœud |

Les chiffres exacts sont dans `resultats/*.json` ; le rapport et l'article les relisent automatiquement.
