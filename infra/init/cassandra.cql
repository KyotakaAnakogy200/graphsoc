-- Requete servie : tous les flux emis par une IP un jour donne, du plus recent au plus ancien
CREATE KEYSPACE IF NOT EXISTS graphsoc
  WITH replication = {'class': 'SimpleStrategy', 'replication_factor': 1};

CREATE TABLE IF NOT EXISTS graphsoc.flux_par_source (
  src_ip text, jour date, ts timestamp, flux_id bigint,
  src_port int, dst_ip text, dst_port int, protocole smallint,
  duree_us bigint, octets_aller bigint, octets_retour bigint,
  paquets_aller int, paquets_retour int,
  famille_predite text, score float, etiquette text,
  PRIMARY KEY ((src_ip, jour), ts, flux_id)
) WITH CLUSTERING ORDER BY (ts DESC, flux_id DESC)
  AND default_time_to_live = 2592000
  AND compaction = {'class': 'TimeWindowCompactionStrategy',
                    'compaction_window_unit': 'DAYS', 'compaction_window_size': 1};

-- Requete servie : courbe d'activite du reseau, minute par minute
CREATE TABLE IF NOT EXISTS graphsoc.activite_par_minute (
  jour date, minute timestamp, famille text, flux counter, octets counter,
  PRIMARY KEY (jour, minute, famille)
) WITH CLUSTERING ORDER BY (minute DESC, famille ASC);
