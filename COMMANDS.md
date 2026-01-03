# Commandes du Bot de Stages IA

## Installation

```bash
cd ~/Desktop/bot
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

## Utilisation de base

```bash
# Activer l'environnement virtuel
source venv/bin/activate

# Exécution simple (une fois, avec Google Sheets)
python main.py

# Mode test (sans Google Sheets)
python main.py --no-sheets
```

## Options de durée et extinction

```bash
# Exécuter pendant 30 minutes (relance toutes les 5 min)
python main.py -d 30

# Exécuter pendant 1 heure puis éteindre le PC
python main.py -d 60 -s

# Exécuter une fois puis éteindre le PC
python main.py -s

# Mode test pendant 10 minutes
python main.py --no-sheets -d 10
```

## Options de recherche

```bash
# Mots-clés personnalisés
python main.py --keywords "stage deep learning" "stage NLP" "stage data science"

# Localisation spécifique
python main.py --location "Paris"

# Combinaison
python main.py --keywords "stage IA" --location "Lyon" -d 30
```

## Tous les paramètres

| Option | Court | Description |
|--------|-------|-------------|
| `--no-sheets` | | Ne pas envoyer vers Google Sheets |
| `--keywords` | | Mots-clés personnalisés |
| `--location` | | Localisation (défaut: France) |
| `--duration` | `-d` | Durée en minutes (0 = une seule exécution) |
| `--shutdown` | `-s` | Éteindre le PC à la fin |

## Exemples complets

```bash
# Recherche rapide de test
python main.py --no-sheets

# Recherche complète avec export Sheets
python main.py

# Laisser tourner 2 heures la nuit et éteindre
python main.py -d 120 -s

# Recherche ciblée sur Paris pendant 1 heure
python main.py --location "Paris" -d 60

# Recherche spécifique NLP/LLM
python main.py --keywords "stage NLP" "stage LLM" "stage transformers"
```

## Configuration Google Sheets

1. Activer les APIs :
   - [Google Sheets API](https://console.cloud.google.com/apis/api/sheets.googleapis.com)
   - [Google Drive API](https://console.cloud.google.com/apis/api/drive.googleapis.com)

2. Créer un compte de service et télécharger `credentials.json`

3. Créer une Google Sheet nommée : `Offres Stages IA - Master IAAA`

4. Partager la Sheet avec l'email du compte de service (rôle Éditeur)

## Arrêter le bot

- `Ctrl+C` : Arrête le bot proprement
- Si `--shutdown` est activé, vous avez 10 secondes pour annuler avec `Ctrl+C`
