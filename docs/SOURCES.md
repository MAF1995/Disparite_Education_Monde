# Sources de données

## Jeux utilisés dans le projet

| Fichier local | Description | Source de référence |
|---|---|---|
| `data/1- Share of population with no formal education.csv` | Part de population sans/avec éducation formelle | Our World in Data - Éducation: https://ourworldindata.org/education |
| `data/2- learning-adjusted-years-of-school-lays.csv` | Learning-Adjusted Years of School | Our World in Data - Éducation: https://ourworldindata.org/education |
| `data/3- number-of-out-of-school-children.csv` | Enfants/adolescents hors école (F/H) | Banque mondiale (indicateurs éducation): https://data.worldbank.org/topic/education |
| `data/4- gender-gap-education-levels.csv` | Écart F/H par cycle (primaire, secondaire, supérieur) | Our World in Data - Éducation: https://ourworldindata.org/education |
| `data/country_events.csv` | Événements géopolitiques et liens d'articles | Base éditoriale locale (liens dans la colonne `links`) |

## Sources API appelées dans l'application
- Bonheur ressenti (Cantril ladder):  
  `https://ourworldindata.org/grapher/happiness-cantril-ladder.csv`
- Population totale:  
  `https://api.worldbank.org/v2/country/all/indicator/SP.POP.TOTL`
- PIB par habitant (constant):  
  `https://api.worldbank.org/v2/country/all/indicator/NY.GDP.PCAP.KD`
- Métadonnées pays (centroïdes approximatifs):  
  `https://api.worldbank.org/v2/country`

## Source initiale d'import (notebook)
- Jeu Kaggle importé via `importeur.ipynb`:
  `https://www.kaggle.com/datasets/imtkaggleteam/global-education`

## Note de traçabilité
Une partie des exports CSV a été importée et renommée localement pour le TP (`importeur.ipynb`).  
Si tu veux afficher une URL Data.gouv précise en soutenance, ajoute le lien exact du jeu récupéré dans cette section.
