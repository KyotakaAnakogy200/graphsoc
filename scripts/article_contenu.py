med = lambda l, c: float(np.median([r[c] for r in l]))
# Contenu de l'article ; execute par build_article.py
a = Article("GraphSOC: A Polyglot NoSQL Streaming Framework for Network Intrusion Detection, and What Graph Features Really Learn",
            "LOUA Pépé Marcel", ["Engineering Cycle, Cybersecurity", "ISGA, Morocco", "Supervised by Pr. Mohamed Hanine"])

gA = lambda m, s: A["modeles"][f"{m}|{s}"]
HGB, RF, LR = "gradient boosting", "foret aleatoire", "regression logistique"
bRF = A["comparaisons"][f"{RF} : F -> F+G"]["bootstrap"]
bHG = A["comparaisons"][f"{HGB} : F -> F+G"]["bootstrap"]
q2 = {int(k): v for k, v in Q2.items()}
p50 = {k: med(v, "alerte_p50_ms") / 1000 for k, v in q2.items()}
p95 = {k: med(v, "alerte_p95_ms") / 1000 for k, v in q2.items()}
deb = {k: med(v, "debit_traite") for k, v in q2.items()}
dmax = max(deb.values())
tenu = max(k for k in q2 if p95[k] < 3)
L3 = Q3["lectures_ms"]
fp_demo = sum(x["fausses"] for x in DEMO["alertes"].values())
n_demo = sum(x["n"] for x in DEMO["alertes"].values())

a.resume(
    "Flow-based intrusion detection systems judge each connection in isolation and may miss an attacker who moves from one host to the next. "
    "We present GraphSOC, an open streaming framework that combines Kafka, Spark, HDFS and four NoSQL stores (Cassandra, MongoDB, Redis, Neo4j), each serving one need of a "
    "security operations centre, and we use it to test whether causal graph features improve detection. On the corrected CIC-IDS2017 dataset (2.1 million flows), graph features raise the macro F1 of a random forest "
    f"from {gA(RF,'F')['f1_macro'][0]:.3f} to {gA(RF,'F+G')['f1_macro'][0]:.3f} on known attacks, but do not help gradient boosting. "
    f"On attack days never seen in training, they lift brute-force recall from {moy(B[MAR]['F'],'par_famille','FORCE_BRUTE','rappel')[0]:.2f} to {moy(B[MAR]['F+G'],'par_famille','FORCE_BRUTE','rappel')[0]:.2f} at a 1% false positive rate, "
    f"yet reduce recall on internal discovery from {moy(B[JEU]['F'],'par_famille','SCAN_INTERNE','rappel')[0]:.2f} to {moy(B[JEU]['F+G'],'par_famille','SCAN_INTERNE','rappel')[0]:.2f}. "
    "A control experiment explains the paradox: one host launches almost every attack in the dataset, so graph features can encode the attacker's place in the network rather than its behaviour; "
    f"transferred to UNSW-NB15, the graph-based model even becomes inverted (ROC-AUC {moy(C['transfert']['F+G'],'roc_auc')[0]:.2f}). "
    f"Without labels, however, graph features are the best anomaly signal (PR-AUC {moy(D['G'],'pr_auc')[0]:.2f} against {moy(D['F'],'pr_auc')[0]:.2f}). "
    f"The full pipeline runs on a laptop and raises alerts in {p50[1000]:.1f} s (median) at 1,000 flows/s.",
    "intrusion detection, graph features, NoSQL, polyglot persistence, stream processing, Apache Spark, Neo4j, dataset bias, MITRE ATT&CK")

a.sec("Introduction")
a.p("A security operations centre (SOC) must collect, correlate and act on a continuous stream of network events. Most machine learning detectors used for this task classify each network flow on its own. "
    "This works for noisy attacks such as denial of service, but an intruder who has compromised one workstation and quietly probes its neighbours produces flows that look ordinary one by one. What changes is the structure: the workstation suddenly contacts many hosts and services.")
a.p("Graph representations are a natural answer, and recent work reports gains with graph neural networks [5]. Two questions are less often asked. First, does the gain come from the graph structure itself, or from simple temporal counters that need no graph? "
    "Second, public datasets are generated in a small laboratory network: does a graph model learn how an attacker behaves, or where the attacker sits?")
a.p("We study three research questions:")
a.puces(["**RQ1.** Do causal graph features improve detection, for known attacks, for attacks never seen in training, and on another network?",
         "**RQ2.** Which load and which flow-to-alert delay can a complete polyglot pipeline sustain on a single commodity laptop?",
         "**RQ3.** Is one specialised NoSQL store per need faster than MongoDB alone?"])
a.p("Our contributions are: (i) an open, reproducible pipeline in which the same code computes features offline and online; (ii) an ablation that separates flow, temporal and graph features under four evaluation protocols; "
    "(iii) evidence that CIC-IDS2017 lets graph features memorise the attacker's position, with a control experiment to detect it; and (iv) measurements of the streaming path and of five typical SOC queries.")

a.sec("Related Work")
a.p("**Datasets.** CIC-IDS2017 [1] is one of the most used benchmarks. Engelen et al. [2] and Liu et al. [3] found errors in its traffic, feature extraction and labels, and released corrected versions; we use the latter. UNSW-NB15 [4] offers a different network; "
    "its raw traffic was later processed with the same flow meter as CIC-IDS2017 [6], which makes a direct transfer test possible. Sarhan et al. [7] argue for such common feature sets.")
a.p("**Graph-based detection.** E-GraphSAGE [5] classifies flows as edges of a graph and reports gains on several benchmarks. Latte [8] targets lateral movement in enterprise graphs by looking for rare paths between machines. "
    "These systems learn representations; we deliberately use explicit, cheap features so that their effect can be isolated and explained.")
a.p("**Evaluation pitfalls.** Sommer and Paxson [9] warned that the success of machine learning in this field depends on understanding what the system actually learns. Our control experiment follows this advice.")
a.p("**Big data platforms.** Spark Structured Streaming [10] provides incremental processing with checkpointed offsets, and Cassandra [11] provides write-optimised storage. We combine them with document, key-value and graph stores, and measure the benefit instead of assuming it.")

a.sec("Proposed Framework")
a.sub("Architecture")
a.p("Fig. 1 shows the platform. Data follow an ELT flow: original CSV files are loaded untouched into the Bronze zone of HDFS, cleaned with PySpark into Silver, then enriched with temporal and graph features into Gold. At run time, a replayer publishes Silver flows to Kafka as a probe would. "
    "Spark Structured Streaming archives raw messages and runs detection on each micro-batch. All services run in Docker containers with authentication on the four stores and ports bound to the local interface.")
a.figure(R / "modeles/GraphSOC_Architecture_en.png", "Architecture of GraphSOC. Orange: ingestion; blue: writes; dashed: dashboard queries.")
a.sub("One store per need")
a.p("**Cassandra** logs every flow, partitioned by source address and day, so that “everything this address did between 2 and 3 p.m.” is a single sequential read. **MongoDB** stores alerts, incidents and STIX 2.1 indicators, whose structure varies. "
    "**Redis** holds the blocklist, checked for every batch, and broadcasts new alerts. **Neo4j** holds hosts, services, alerts and ATT&CK techniques. Alerts and the flow log are written before a batch is committed; Neo4j is updated asynchronously and is eventually consistent, since it can be rebuilt from the log.")
a.sub("Three detection layers")
a.p("A flow is suspicious if (i) an address is in the threat intelligence blocklist, (ii) a fixed threshold rule fires on the sliding window (for instance 100 ports tried on one host), or (iii) the classifier score exceeds a threshold tuned on validation data. "
    "Suspicious flows with the same source, target and family are merged into one alert per five-minute slot, mapped to a MITRE ATT&CK technique, and explained with SHAP values [12]. "
    "An attack path is returned only if each hop carries suspicious traffic and the hops are in chronological order.")

a.sec("Methodology")
a.sub("Data")
n_att = sum(x["count"] for x in QUAL["par_jour_et_etiquette"] if x["famille"] != "NORMAL" and not x["tentative"])
n_ten = sum(x["count"] for x in QUAL["par_jour_et_etiquette"] if x["tentative"])
a.p(f"The corrected CIC-IDS2017 contains {QUAL['lignes_propres']:,} flows over five days, including {n_att:,} effective attack flows. The {n_ten:,} flows labelled “Attempted” (attacks without effect) feed the graph state but are excluded from training and testing, because their label is ambiguous. "
    "We group labels into eight attack families. We separate **internal discovery**, a port scan launched by an already compromised workstation, from external scans, because it is the step that precedes lateral movement.")
a.sub("Features")
a.p("We compare three groups. **F**: 77 CICFlowMeter statistics of the flow. **T**: six temporal counters over a five-minute sliding window (flows per source, per target and per pair, failure ratio, bytes, inter-arrival time). **G**: 14 graph features on the host graph of the same window: "
    "out-degree in hosts and in services, in-degrees, ports per pair, new edges and new neighbours, PageRank, betweenness [13] and Louvain community [14], the last three being refreshed every minute.")
a.p("Computation is strictly causal: flows are ordered by their end time, and a flow only sees itself and flows that ended before it. Addresses, port numbers and timestamps are never given to the models. Unit tests check that the incremental window equals a naive recomputation and that splitting the stream differently yields identical features.")
a.sub("Protocols")
a.puces(["**A, known attacks.** For each label and day, the first 60% of flows train and the last 40% test; nine classes.",
         "**B, unseen attacks.** One full day is held out; the families of that day are absent from training; binary decision.",
         "**C, transfer.** Train on CIC-IDS2017, test on UNSW-NB15.",
         "**D, unsupervised.** Isolation Forest [15] trained on Monday, which contains no attack."])
a.p("The main model is histogram gradient boosting; random forest and logistic regression serve as references. Training sets are capped at 120,000 flows per class (60,000 for the references) with softened class weights; test sets are complete. Supervised tree models are trained with three random seeds. "
    "For protocol A we report McNemar’s test [16] and, because neighbouring flows are not independent, a bootstrap over five-minute blocks. For B to D we report recall at a 1% false positive rate (FPR), with the threshold read on the test ROC curve.")

a.sec("Experimental Results")
a.sub("RQ1: known attacks")
lg = [["Model", "F", "F+T", "F+G", "F+T+G"]]
for nom, m in (("GB", HGB), ("RF", RF), ("LR", LR)):
    lg.append([nom + ", F1"] + [ms(gA(m, s)["f1_macro"]) for s in ("F", "F+T", "F+G", "F+T+G")])
    lg.append([nom + ", FPR (%)"] + [f"{100 * gA(m, s)['fpr'][0]:.2f}" for s in ("F", "F+T", "F+G", "F+T+G")])
a.tableau("Protocol A: macro F1 and FPR (GB: gradient boosting, RF: random forest, LR: logistic regression)", lg, [2.2, 2, 2, 2, 2])
a.p(f"Graph features help the random forest: macro F1 rises from {gA(RF,'F')['f1_macro'][0]:.3f} to {gA(RF,'F+G')['f1_macro'][0]:.3f} and the FPR falls from "
    f"{100*gA(RF,'F')['fpr'][0]:.2f}% to {100*gA(RF,'F+G')['fpr'][0]:.2f}% (block bootstrap 95% CI of the F1 gain: [{bRF['ic95'][0]:+.3f}, {bRF['ic95'][1]:+.3f}]). "
    f"The gain concentrates on the rare classes: infiltration F1 goes from {gA(RF,'F')['f1_classe']['INFILTRATION'][0]:.2f} to {gA(RF,'F+G')['f1_classe']['INFILTRATION'][0]:.2f} and internal discovery from "
    f"{gA(RF,'F')['f1_classe']['SCAN_INTERNE'][0]:.2f} to {gA(RF,'F+G')['f1_classe']['SCAN_INTERNE'][0]:.2f}. Gradient boosting, in contrast, does not benefit "
    f"(CI [{bHG['ic95'][0]:+.3f}, {bHG['ic95'][1]:+.3f}]) and its FPR rises from {100*gA(HGB,'F')['fpr'][0]:.2f}% to {100*gA(HGB,'F+G')['fpr'][0]:.2f}%. "
    "With this many test flows McNemar’s test is significant for every pair, so we rely on the block bootstrap, which accounts for correlated neighbouring flows.")
a.figure(FIG / "qr1_a.png", "Protocol A, random forest: F1 per class with flow features only (orange) and with graph features (blue).")
a.p(f"Where do the extra false positives come from? For the deployed gradient boosting model, {pc(ERR['part_source_en_attaque'],0)} of them are benign flows emitted by a host that was attacking during the previous five minutes, mostly DNS requests of the compromised workstation. "
    f"Context features flag the host rather than the flow. Excluding those hosts, the FPR is {100*ERR['fpr_hors_machines_en_attaque']:.2f}%. For an analyst this is closer to a correct host-level alert than to a false alarm, but it must be reported.")

a.sub("RQ1: unseen attacks")
lb = [["Held-out day, family (n)", "F", "F+T", "F+G", "F+T+G"]]
JN = {MAR: "Tue", MER: "Wed", JEU: "Thu", VEN: "Fri"}
NOMS = {"FORCE_BRUTE": "brute force", "DOS": "DoS", "EXPLOIT": "exploitation", "INFILTRATION": "infiltration", "SCAN_INTERNE": "internal discovery",
        "BOTNET": "botnet", "DDOS": "DDoS", "SCAN": "external scan"}
for j in (MAR, MER, JEU, VEN):
    for f in B[j]["F"][0]["par_famille"]:
        lb.append([f"{JN[j]}, {NOMS[f]} ({B[j]['F'][0]['par_famille'][f]['n']:,})"] + [f"{moy(B[j][s], 'par_famille', f, 'rappel')[0]:.2f}" for s in ("F", "F+T", "F+G", "F+T+G")])
a.tableau("Protocol B: recall at 1% FPR on a held-out day (mean of 3 seeds)", lb, [4.4, 1.5, 1.5, 1.5, 1.5])
a.p(f"Table II shows a contrasted picture. On Tuesday, flow features miss the unseen brute-force attacks ({rap(B,MAR,'F','FORCE_BRUTE')}), while any graph set finds all of them. "
    f"On Thursday the opposite occurs: graph features lower the recall of internal discovery to {rap(B,JEU,'F+G','SCAN_INTERNE')}, while temporal counters alone reach {rap(B,JEU,'F+T','SCAN_INTERNE')}. "
    f"The botnet traffic of Friday, short and low-rate, is missed by every feature set.")

a.sub("Control: behaviour or position?")
a.p(f"In CIC-IDS2017, a single address, 172.16.0.1 (the firewall that hides the attacker), emits {pc(IDT[MAR]['part_des_attaques'],0)} of Tuesday’s and {pc(IDT[MER]['part_des_attaques'],0)} of Wednesday’s attacks, and only {IDT[MAR]['flux_attaquant'] - IDT[MAR]['dont_attaque'] + IDT[MER]['flux_attaquant'] - IDT[MER]['dont_attaque']} benign flows over these two days. "
    "A trivial rule on the source address would therefore be almost perfect. The internal discovery of Thursday is the exception: it comes from an internal workstation, 192.168.10.8. "
    "We split G into **behaviour** features, which describe what the source does (hosts and services contacted, ports per pair, new edges, new neighbours), and **position** features, which describe where it sits (in-degrees, PageRank, betweenness, community).")
le = [["Held-out day, family", "F + behaviour", "F + position"]]
for j, f in ((MAR, "FORCE_BRUTE"), (JEU, "SCAN_INTERNE"), (JEU, "INFILTRATION"), (VEN, "BOTNET")):
    le.append([f"{JN[j]}, {NOMS[f]}", rap(E, j, "F+G comportement", f), rap(E, j, "F+G position", f)])
a.tableau("Protocol B with split graph features: recall at 1% FPR", le, [3.6, 2.4, 2.4])
a.p(f"Position features alone still detect Tuesday’s brute force ({rap(E,MAR,'F+G position','FORCE_BRUTE')}): the model recognises the attacker’s place in the graph, learned from the other days, not a brute-force behaviour. "
    f"On Thursday, where the attacker is a new host, behaviour features do better than position features ({rap(E,JEU,'F+G comportement','SCAN_INTERNE')} against {rap(E,JEU,'F+G position','SCAN_INTERNE')}) but vary strongly between seeds. "
    "The Tuesday gain is thus not evidence that graph features generalise; Thursday is the only honest test of an unseen attacker in this dataset, and there simple temporal counters win.")
a.sub("RQ1: transfer and unsupervised detection")
lc = [["Features", "Transfer PR-AUC", "Transfer ROC-AUC", "Within UNSW PR-AUC"]]
for j in ("F", "F+T", "F+G", "F+T+G"):
    pr, ro = moy(C["transfert"][j], "pr_auc"), moy(C["transfert"][j], "roc_auc")
    lc.append([j, f"{pr[0]:.3f}", f"{ro[0]:.2f} [{ro[1]:.2f}–{ro[2]:.2f}]", f"{C['reference_unsw'][j]['pr_auc']:.3f}"])
a.tableau(f"Protocol C: CIC-IDS2017 → UNSW-NB15 ({C['n_test']:,} flows, {pc(C['n_attaques']/C['n_test'])} attacks)", lc, [1.6, 2.2, 2.6, 2.4])
a.p(f"Transfer to another network fails for every feature set, which matches earlier observations on these benchmarks, but the failure is not uniform. With flow features the model keeps a weak signal (ROC-AUC {moy(C['transfert']['F'],'roc_auc')[0]:.2f}). "
    f"With graph features it becomes **inverted** (ROC-AUC {moy(C['transfert']['F+G'],'roc_auc')[0]:.2f}): it ranks benign UNSW traffic above attacks, and at the default threshold it flags {pc(moy(C['transfert']['F+G'],'a_seuil_05','fpr')[0],0)} of benign flows. "
    "Graph features learned the topology of the CIC-IDS2017 laboratory, which does not exist elsewhere. When the model is trained and tested on UNSW-NB15 itself (last column), graph features bring almost nothing over flow features, while temporal counters do.")
dd = D
DF = {j: moy(D[j], "pr_auc")[0] for j in D}
a.p(f"The unsupervised setting tells a different story. An Isolation Forest trained on attack-free Monday reaches a PR-AUC of {DF['F']:.2f} with flow features, {DF['F+T']:.2f} with temporal counters and "
    f"{DF['G']:.2f} with the 14 graph features alone. Without labels the model cannot learn the attacker’s address; it only learns what normal structure looks like, and hosts that suddenly contact many hosts or services stand out. "
    f"This is the clearest evidence in our study that graph features carry behavioural information.")
a.figure(FIG / "qr1_d.png", "Protocol D: Isolation Forest trained on Monday, tested on Tuesday to Friday (mean of 3 seeds).")

a.sub("RQ2: streaming pipeline")
a.p(f"All services ran on one laptop (Intel Core i7-8665U, 4 cores, 16 GB, of which 7.7 GB for Docker). The replayer sent Friday-afternoon traffic at a fixed rate for 20 s, five times per rate. "
    "The delay is measured from the moment a flow is published to Kafka until its alert is stored in MongoDB and published in Redis.")
l2 = [["Offered (flows/s)", "Processed (flows/s)", "Median delay (s)", "95th pct. (s)"]]
for k in sorted(q2):
    l2.append([f"{k:,}", f"{deb[k]:,.0f}", f"{p50[k]:.2f}", f"{p95[k]:.2f}"])
a.tableau("RQ2: throughput and flow-to-alert delay (median of 5 runs)", l2, [2.4, 2.4, 2.4, 2.2])
a.p(f"The 3-second target holds at the 95th percentile up to {tenu:,} flows/s, and the median stays below 3 s up to 3,000 flows/s. Beyond about {dmax:,.0f} flows/s the pipeline saturates. "
    "The 5,000 flows/s goal of the specification is therefore not reached on this machine. Profiling shows that detection itself is cheap (about 0.1 s per 15,000 flows for the graph state); "
    "time goes to decoding messages in the Spark driver and to writing every flow to Cassandra, on a machine where seven services share four cores and memory had to be reduced to avoid swapping.")
a.p(f"A complete replay of Thursday afternoon (16:30–18:50, {DEMO['lots']['flux']:,} flows at 1,200 flows/s) stored exactly the same number of flows in Cassandra, with no loss or duplicate, and a median delay of {DEMO['lots']['alerte_p50_ms']/1000:.2f} s. "
    f"Neo4j returned attack paths in {DEMO['chemins_ms_mediane']:.0f} ms, and the audit chain detected a deliberately modified alert. "
    "The reconstructed path 172.16.0.1 → 192.168.10.51 → 192.168.10.8 shows a limit: the middle hop is built from flows that the model flagged during the scan, and the dataset documents no attack from 192.168.10.51; the path must be read as a lead for the analyst, not a proof.")

a.figure(R / "resultats/captures/investigation.png", "Investigation view of the dashboard during the Thursday replay: hosts reached by the compromised workstation (Neo4j), SHAP explanation of the alert, and reconstructed attack paths.", largeur=2.6)

a.sub("RQ3: polyglot persistence")
NQ = {"R1": "100 latest flows of an IP", "R2": "one hour of an IP", "R4": "10 IPs in blocklist", "R5": "increment a counter", "R6": "shortest path, ≤ 4 hops"}
l3 = [["Query (specialised store)", "Specialised (ms)", "MongoDB (ms)", "Ratio"]]
for k, v in L3.items():
    sp, mo = v[v["specialisee"]]["p50"][0], v["MongoDB"]["p50"][0]
    l3.append([f"{NQ[k[:2]]} ({v['specialisee']})", f"{sp:.2f}", f"{mo:.2f}" if mo < 100 else f"{mo:,.0f}", f"{mo/sp:.1f}×" if mo > sp else f"1/{sp/mo:.1f}"])
EC = Q3["ecriture_flux_s"]
l3.append(["Write flows (Cassandra), flows/s", f"{np.mean(EC['Cassandra']):,.0f}", f"{np.mean(EC['MongoDB']):,.0f}", f"1/{np.mean(EC['MongoDB'])/np.mean(EC['Cassandra']):.1f}"])
a.tableau(f"RQ3: median latency, same {Q3['n_flux']:,} flows, 5 series", l3, [3.8, 1.9, 1.9, 1.2])
r6 = L3[next(k for k in L3 if k.startswith("R6"))]
a.p(f"The graph store is the clear winner: a shortest path query takes {r6['Neo4j']['p50'][0]:.1f} ms in Neo4j against {r6['MongoDB']['p50'][0]:,.0f} ms with MongoDB’s $graphLookup, which explores the whole neighbourhood before filtering. "
    "Redis is about three times faster than MongoDB for blocklist checks and counters, a margin that matters because these operations run for every batch. "
    "Cassandra, however, is slower than MongoDB both for reads and for writes in our setting: one node with a reduced heap, and a Python driver that builds one object per row. "
    "Cassandra’s advantages, linear scaling of writes and availability across nodes, do not appear on a single machine. Polyglot persistence is thus justified here by the graph and in-memory stores, not by the wide-column store.")

a.sec("Discussion")
a.p("**What graph features learn.** Graph features are not a free gain. They help when the training data contain the same kind of structural signal as the test data, and they can mislead a model when the dataset links attacks to one address. "
    "Any benchmark built in a small laboratory network with a single attacking host invites this shortcut. We recommend reporting a position-only control, or a source-address baseline, next to any graph-based result.")
a.p("**Temporal counters are strong.** On the only test with a genuinely new attacking host, six counters without any graph structure gave the best recall. Graph-specific measures such as PageRank or communities should be compared with such counters before being credited.")
a.p(f"**Alert level matters.** Flow-level false positive rates hide what an analyst sees. In the Thursday replay, the first version produced 720 alerts, most of them from the compromised workstation contacting the Internet. A simple consistency constraint (internal discovery must target an internal host) "
    f"reduced this to {n_demo} alerts, of which {fp_demo} still contain no malicious flow.")
a.p("**Limitations.** The results come from one dataset with a single attack scenario per day, three seeds, and one machine. Thresholds of the rule layer were fixed beforehand but not validated on other networks. The attack path search can include a hop that did not exist, as shown above. "
    "The blockchain-style audit chain is a single-node prototype without consensus.")

a.sec("Conclusion")
a.p("GraphSOC shows that a complete SOC pipeline, from ingestion to explained and auditable alerts, can run on one laptop with open-source components. Each store earns its place except, at this scale, Cassandra. "
    "On the main research question, the answer is nuanced: graph features improve a random forest on known attacks, and they are the best signal for unsupervised anomaly detection, but their spectacular supervised gain on unseen attacks is explained by the attacker’s fixed position in the dataset. "
    "Future work will test graph features on datasets with several attacking hosts and on real enterprise traffic, compare them with graph neural networks, and deploy the pipeline on a cluster.")
a.p("**Availability.** The code, the Docker configuration, the raw results and a subtitled demonstration video (4 min 47) are provided with the project deliverables; every number in this paper is read from the result files by the script that generates it.")

a.references([
    "I. Sharafaldin, A. Habibi Lashkari, and A. A. Ghorbani, “Toward generating a new intrusion detection dataset and intrusion traffic characterization,” in _Proc. ICISSP_, 2018, pp. 108–116.",
    "G. Engelen, V. Rimmer, and W. Joosen, “Troubleshooting an intrusion detection dataset: The CICIDS2017 case study,” in _Proc. IEEE SPW_, 2021, pp. 7–12.",
    "L. Liu, G. Engelen, T. Lynar, D. Essam, and W. Joosen, “Error prevalence in NIDS datasets: A case study on CIC-IDS-2017 and CSE-CIC-IDS-2018,” in _Proc. IEEE CNS_, 2022, pp. 254–262.",
    "N. Moustafa and J. Slay, “UNSW-NB15: A comprehensive data set for network intrusion detection systems,” in _Proc. MilCIS_, 2015, pp. 1–6.",
    "W. W. Lo, S. Layeghy, M. Sarhan, M. Gallagher, and M. Portmann, “E-GraphSAGE: A graph neural network based intrusion detection system for IoT,” in _Proc. IEEE/IFIP NOMS_, 2022, pp. 1–9.",
    "H. Mohammadian, A. Habibi Lashkari, and A. A. Ghorbani, “Poisoning and evasion: Deep learning-based NIDS under adversarial attacks,” in _Proc. PST_, 2024, pp. 1–9.",
    "M. Sarhan, S. Layeghy, and M. Portmann, “Towards a standard feature set for network intrusion detection system datasets,” _Mobile Networks and Applications_, vol. 27, no. 1, pp. 357–370, 2022.",
    "Q. Liu et al., “Latte: Large-scale lateral movement detection,” in _Proc. IEEE MILCOM_, 2018, pp. 1–6.",
    "R. Sommer and V. Paxson, “Outside the closed world: On using machine learning for network intrusion detection,” in _Proc. IEEE S&P_, 2010, pp. 305–316.",
    "M. Armbrust et al., “Structured streaming: A declarative API for real-time applications in Apache Spark,” in _Proc. ACM SIGMOD_, 2018, pp. 601–613.",
    "A. Lakshman and P. Malik, “Cassandra: A decentralized structured storage system,” _ACM SIGOPS Oper. Syst. Rev._, vol. 44, no. 2, pp. 35–40, 2010.",
    "S. M. Lundberg and S.-I. Lee, “A unified approach to interpreting model predictions,” in _Proc. NeurIPS_, 2017, pp. 4765–4774.",
    "U. Brandes, “A faster algorithm for betweenness centrality,” _J. Math. Sociol._, vol. 25, no. 2, pp. 163–177, 2001.",
    "V. D. Blondel, J.-L. Guillaume, R. Lambiotte, and E. Lefebvre, “Fast unfolding of communities in large networks,” _J. Stat. Mech._, vol. 2008, no. 10, p. P10008, 2008.",
    "F. T. Liu, K. M. Ting, and Z.-H. Zhou, “Isolation forest,” in _Proc. IEEE ICDM_, 2008, pp. 413–422.",
    "Q. McNemar, “Note on the sampling error of the difference between correlated proportions or percentages,” _Psychometrika_, vol. 12, no. 2, pp. 153–157, 1947.",
])
