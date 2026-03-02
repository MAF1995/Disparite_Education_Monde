# Journal de bord - Pipeline Data Kafka Education

## 1) Contexte et objectif
- Projet de TP Data Engineering centre sur un pipeline de donnees education.
- Objectif: ingerer des donnees (CSV, extensible DB/SQL/Parquet), produire un flux Kafka, analyser les ecarts, monitorer la plateforme, puis visualiser les indicateurs.

## 2) Chronologie d'avancement

### 23/02/2026 - Preparation des donnees
- Recuperation du dataset education (Kaggle) via notebook `importeur.ipynb`.
- Depot des 4 CSV dans `data/`.
- Definition d'un format de message JSON unifie:
  - `dataset`, `entity`, `code`, `year`, `metrics`.

### 23/02/2026 - Pipeline applicatif Python
- Creation du producteur `class_simulator.py`:
  - lecture multi-CSV,
  - mapping des colonnes vers `metrics`,
  - emission continue vers le topic `edu-stream`.
- Creation du consommateur `analyzer.py`:
  - lecture `edu-stream`,
  - detection d'ecarts F/H et donnees manquantes,
  - emission d'alertes vers `edu-highlights`.

### 24/02/2026 - Infrastructure Kafka
- Mise en place Docker Compose:
  - `zookeeper`, `kafka`, `kafka-ui`, `kafka-connect`.
- Correctifs de coherence:
  - alignement des noms de fichier CSV source,
  - volume Kafka Connect corrige vers `./data:/data`,
  - configuration connecteur source mise au format API Connect (`connecteur.json`).

### 26/02/2026 - Observabilite (Session 7 Part 2)
- Activation exposition JMX:
  - Kafka: `KAFKA_JMX_PORT=9101`,
  - Kafka Connect: `KAFKA_JMX_PORT=9102`.
- Ajout des briques monitoring:
  - `jmx-kafka`, `jmx-connect`,
  - `prometheus`,
  - `grafana`.
- Provisioning Grafana:
  - datasource Prometheus,
  - dashboard auto-charge "Kafka Observability - TP Session 7".

### 26/02/2026 - Dataviz metier Streamlit
- Creation de `dataviz_streamlit.py` connecte a Prometheus:
  - KPI: erreurs scrape, taille topics, req/s, latence p95,
  - series: throughput, debit reseau, latence, consommation,
  - tables: top partitions par taille, top consumer lag.
- Fix applique sur la dataviz:
  - gestion des doublons temporels Prometheus via `pivot_table` (evite `ValueError: duplicate entries`).

## 3) Architecture actuelle

### Branche Flux/Qualite
- `class_simulator.py` -> topic `edu-stream` -> `analyzer.py` -> topic `edu-highlights`.

### Branche Monitoring
- Kafka/Connect (JMX) -> JMX Exporter -> Prometheus -> Grafana.

### Branche Dataviz
- Prometheus -> Streamlit (`dataviz_streamlit.py`).

## 4) Etat courant (fonctionnel)
- Stack Docker montee et stable.
- Topics principaux presents:
  - `edu-stream`,
  - `edu-highlights`,
  - `edu-raw-stream` (si connecteur source active).
- Dashboard Grafana operationnel.
- Dataviz Streamlit operationnelle.
- Test de production/consommation valide (ACK Kafka + lecture message).

## 5) Incidents rencontres et resolutions
- Incident: daemon Docker non demarre.
  - Resolution: redemarrage Docker Desktop + verification `docker info`.
- Incident: package `kafka-python` corrompu dans `.venv` (`kafka/__init__.py` pollue).
  - Resolution: nettoyage du fichier.
- Incident: `streamlit` indisponible en `.venv` avec `PIP_NO_INDEX=1` et proxy local bloque.
  - Resolution: liaison temporaire du venv vers les `site-packages` globaux via `.pth`.
- Incident: erreur pandas `Index contains duplicate entries`.
  - Resolution: remplacement `pivot` par `pivot_table(aggfunc="mean")`.

## 6) Commandes de run (reference)

### Monter la stack
```powershell
docker compose up -d
```

### Flux Python
```powershell
python .\analyzer.py
python .\class_simulator.py
```

### Connecteur source CSV (option)
```powershell
curl -X POST http://localhost:8083/connectors -H "Content-Type: application/json" -d "@connecteur.json"
```

### Dataviz Streamlit
```powershell
python -m streamlit run .\dataviz_streamlit.py --server.port 8502
```

## 7) Prochaines etapes proposees
- Ajouter `ksqldb-server` et definir streams/tables pour agregations metier.
- Ajouter un sink connector (ex: JDBC) vers une base cible pour historisation.
- Ajouter des alertes Grafana (seuil latence p95, erreurs scrape, lag anormal).
- Finaliser la soutenance avec captures standardisees + script de demo minute par minute.
