# Dataviz Streamlit - Guide rapide

## Lancer
```powershell
python -m streamlit run .\dataviz_streamlit.py --server.port 8502
```

## URL
- http://localhost:8502

## Structure
- **Onglet 1: Dataviz pays**
  - Globes barres verticales Femmes/Hommes (rose/bleu).
  - Comparaison directe des ecarts.
  - Comparaison multi-indicateurs (pas seulement le genre).
- **Onglet 2: Surveillance trafic**
  - Volume messages/s, debit, latence P95, lag, taille des partitions.
  - Libelles vulgarises pour lecture non technique.

## Theme
- Vert `#3F7C5A`, beige `#DCC9A7`, creme `#FAF6EE`, marron `#6E4B3A`.
- Couleurs genre sur globe: bleu `#4C78A8` (hommes), rose `#E07BAA` (femmes).

## Prerequis
- Stack Docker active (`kafka`, `kafka-connect`, `prometheus`, `grafana`).
- Flux actif pour les courbes trafic (`class_simulator.py` / `analyzer.py`).
