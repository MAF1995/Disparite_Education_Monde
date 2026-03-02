# Disparité_Education_Monde

Fresque interactive sur la disparité femmes-hommes dans l'éducation, avec pipeline de données Kafka, observabilité Prometheus/Grafana et dataviz Streamlit.

## Objectif
Ce projet montre, de bout en bout, comment un Data Engineer:
- ingère des données éducatives multi-sources;
- alimente un flux Kafka;
- surveille la santé du pipeline;
- restitue des analyses lisibles pour un public métier.

## Architecture
- `class_simulator.py`: producteur Kafka (topic `edu-stream`).
- `analyzer.py`: consommateur / analyseur (topic `edu-highlights`).
- `docker-compose.yml`: Kafka + Connect + monitoring.
- `monitoring/`: configuration JMX, Prometheus, Grafana.
- `dataviz_streamlit.py`: application de visualisation.
- `data/`: jeux de données CSV (libres d'usage).

## Lancer le projet en local
1. Démarrer l'infrastructure:
```powershell
docker compose up -d
```
2. Lancer les scripts flux:
```powershell
python .\class_simulator.py
python .\analyzer.py
```
3. Lancer la dataviz:
```powershell
python -m streamlit run .\streamlit_app.py --server.port 8502
```

## Accès administrateur monitoring
L'onglet `Surveillance trafic` est masqué en mode visiteur.

Configurer le mot de passe admin dans les secrets Streamlit:
```toml
MONITORING_ADMIN_PASSWORD = "change-me"
PROMETHEUS_URL = "http://localhost:9090"
```

Voir l'exemple: `.streamlit/secrets.toml.example`.

## Déploiement sur Streamlit Cloud
1. Créer un dépôt GitHub nommé `Disparite_Education_Monde`.
2. Pousser ce code dans ce dépôt.
3. Ouvrir https://share.streamlit.io/new
4. Sélectionner le repo + la branche + le fichier `streamlit_app.py`.
5. Ajouter les secrets (`MONITORING_ADMIN_PASSWORD`, `PROMETHEUS_URL`) dans l'interface Streamlit Cloud.

## Sources de données
Voir `docs/SOURCES.md`.
- Source initiale du bundle CSV (notebook d'import): https://www.kaggle.com/datasets/imtkaggleteam/global-education

## Auteur
- Marc-Alfred FALIGANT
- LinkedIn: https://www.linkedin.com/in/mafaligant/
