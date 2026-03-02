# Déploiement GitHub + Streamlit Cloud

## 1) Créer le dépôt GitHub
Nom recommandé: `Disparite_Education_Monde`

## 2) Initialiser le dépôt local et pousser
```powershell
git init
git add .
git commit -m "Initialisation du projet Disparite_Education_Monde"
git branch -M main
git remote add origin https://github.com/<ton_compte>/Disparite_Education_Monde.git
git push -u origin main
```

## 3) Publier sur Streamlit Cloud
1. Ouvrir: https://share.streamlit.io/new  
2. Choisir le dépôt `Disparite_Education_Monde`.  
3. Fichier d'entrée: `streamlit_app.py`.  
4. Ajouter les secrets:
```toml
MONITORING_ADMIN_PASSWORD = "change-me"
PROMETHEUS_URL = "http://localhost:9090"
```
5. Déployer.

## 4) Vérification post-déploiement
- La page s'ouvre avec la carte animée en autoplay.
- L'onglet monitoring est masqué sans connexion admin.
- Le QR de soutien créateur est visible en pied de page.
