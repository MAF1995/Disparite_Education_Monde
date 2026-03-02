# Note explicative du projet

## Contexte pédagogique
Ce projet est issu du cours **Infrastructure et orchestration de données**, dans le cadre des TP sur Kafka, l'observabilité et la restitution métier.  
Le fil conducteur a été de transformer un exercice technique en démonstrateur Data Engineering complet: ingestion, streaming, contrôle de qualité, monitoring et visualisation.

## Problématique
Comment expliquer et surveiller, de manière fiable, la disparité femmes-hommes dans l'éducation à l'échelle mondiale, tout en gardant une architecture exploitable en production?

## Démarche d'ingénierie de données
1. **Ingestion**: structuration de données éducatives CSV dans un format commun.
2. **Streaming**: production continue dans Kafka (`edu-stream`).
3. **Analyse en flux**: détection d'écarts et d'alertes (`edu-highlights`).
4. **Observabilité**: métriques JMX -> Prometheus -> Grafana.
5. **Dataviz**: application Streamlit, lecture métier et contextualisation géopolitique.

## Ce que démontre le projet
- Capacité à concevoir un pipeline de données de bout en bout.
- Capacité à interpréter la performance d'une plateforme de streaming.
- Capacité à traduire des indicateurs techniques en narration compréhensible.
- Capacité à articuler données éducatives et événements extérieurs (politiques, économiques, climatiques).

## Choix de gouvernance des données
- Conservation des fichiers sources dans `data/`.
- Journalisation des transformations dans le code Python.
- Séparation claire entre:
  - flux opérationnel;
  - observabilité;
  - visualisation.
- Contrôle d'accès: onglet monitoring réservé à l'administrateur.

## Limites connues
- Les événements géopolitiques dépendent d'une base éditoriale évolutive.
- Les corrélations affichées sont indicatives et ne prouvent pas une causalité.
- La précision du zoom pays dépend des métadonnées de géolocalisation disponibles.

## Suite recommandée
1. Ajouter un schéma contractuel (Schema Registry + validation).
2. Ajouter un stockage historisé (sink JDBC / lakehouse).
3. Ajouter des tests automatiques de qualité des données.
4. Versionner explicitement les sources événementielles.
