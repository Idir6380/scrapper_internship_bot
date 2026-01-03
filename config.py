"""
Configuration du bot de recherche de stages
"""

# Mots-clés pour la recherche (adaptés au Master IAAA)
KEYWORDS = [
    "stage intelligence artificielle",
    "stage machine learning",
    "stage data science",
    "stage deep learning",
    "stage NLP",
    "stage computer vision",
    "stage data engineer",
    "stage ML engineer",
    "stage IA",
]

# Localisation
LOCATION = "France"

# Nom de la Google Sheet (sera créée si elle n'existe pas)
SPREADSHEET_NAME = "Offres Stages IA - Master IAAA"

# Colonnes de la feuille
COLUMNS = [
    "Titre",
    "Entreprise",
    "Lieu",
    "Description",
    "Lien",
    "Source",
    "Date récupération"
]

# User-Agent pour les requêtes HTTP
USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"

# Délai entre les requêtes (en secondes) - pour éviter d'être bloqué
REQUEST_DELAY = 2
