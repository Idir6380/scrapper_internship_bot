# Bot de Recherche de Stages IA

Bot Python pour collecter automatiquement des offres de stages en Intelligence Artificielle depuis plusieurs plateformes et les centraliser dans Google Sheets.

## Plateformes supportées

- Welcome to the Jungle
- Indeed France
- HelloWork

## Installation

```bash
# Créer un environnement virtuel (recommandé)
python -m venv venv
source venv/bin/activate  # Linux/Mac
# ou: venv\Scripts\activate  # Windows

# Installer les dépendances
pip install -r requirements.txt
```

## Configuration Google Sheets API

### 1. Créer un projet Google Cloud

1. Aller sur [Google Cloud Console](https://console.cloud.google.com/)
2. Créer un nouveau projet
3. Activer les APIs suivantes :
   - Google Sheets API
   - Google Drive API

### 2. Créer un compte de service

1. Dans "APIs & Services" > "Credentials"
2. Cliquer sur "Create Credentials" > "Service Account"
3. Donner un nom au compte de service
4. Télécharger le fichier JSON des credentials
5. Renommer le fichier en `credentials.json` et le placer dans ce dossier

### 3. Partager la Spreadsheet (optionnel)

Si tu veux que le bot utilise une spreadsheet existante :
1. Ouvrir la spreadsheet
2. Cliquer sur "Partager"
3. Ajouter l'email du compte de service (visible dans credentials.json)

## Utilisation

### Lancement basique

```bash
python main.py
```

### Options

```bash
# Mode test (sans Google Sheets)
python main.py --no-sheets

# Mots-clés personnalisés
python main.py --keywords "stage deep learning" "stage NLP"

# Localisation spécifique
python main.py --location "Paris"
```

## Configuration des mots-clés

Modifier le fichier `config.py` pour personnaliser :

```python
KEYWORDS = [
    "stage intelligence artificielle",
    "stage machine learning",
    # Ajouter tes propres mots-clés...
]
```

## Structure du projet

```
bot/
├── main.py              # Point d'entrée
├── config.py            # Configuration
├── sheets.py            # Intégration Google Sheets
├── credentials.json     # Credentials Google (à créer)
├── requirements.txt     # Dépendances
├── README.md
└── scrapers/
    ├── __init__.py
    ├── wttj.py          # Welcome to the Jungle
    ├── indeed.py        # Indeed France
    └── hellowork.py     # HelloWork
```

## Automatisation (optionnel)

### Avec cron (Linux/Mac)

```bash
# Exécuter tous les jours à 9h
0 9 * * * cd /chemin/vers/bot && /chemin/vers/venv/bin/python main.py
```

### Avec GitHub Actions

Créer `.github/workflows/scrape.yml` :

```yaml
name: Scrape Jobs
on:
  schedule:
    - cron: '0 9 * * *'  # Tous les jours à 9h UTC
jobs:
  scrape:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: '3.11'
      - run: pip install -r requirements.txt
      - run: python main.py
        env:
          GOOGLE_CREDENTIALS: ${{ secrets.GOOGLE_CREDENTIALS }}
```

## Limitations

- Les scrapers peuvent nécessiter des ajustements si les sites changent leur structure HTML
- Respecter les CGU des plateformes
- Éviter de lancer trop fréquemment pour ne pas être bloqué
