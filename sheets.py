"""
Module d'intégration Google Sheets
"""
import gspread
from google.oauth2.service_account import Credentials
from config import SPREADSHEET_NAME, COLUMNS


class GoogleSheetsManager:
    """Gestionnaire pour Google Sheets"""

    SCOPES = [
        "https://www.googleapis.com/auth/spreadsheets",
        "https://www.googleapis.com/auth/drive"
    ]

    def __init__(self, credentials_file: str = "credentials.json"):
        """
        Initialise la connexion à Google Sheets

        Args:
            credentials_file: Chemin vers le fichier JSON des credentials
        """
        self.credentials_file = credentials_file
        self.client = None
        self.spreadsheet = None
        self.worksheet = None

    def connect(self):
        """Établit la connexion à Google Sheets"""
        try:
            creds = Credentials.from_service_account_file(
                self.credentials_file,
                scopes=self.SCOPES
            )
            self.client = gspread.authorize(creds)
            print("[Sheets] Connexion établie avec succès")
        except Exception as e:
            raise Exception(f"Erreur de connexion à Google Sheets: {e}")

    def open_or_create_spreadsheet(self, name: str = None):
        """
        Ouvre ou crée une spreadsheet

        Args:
            name: Nom de la spreadsheet (utilise SPREADSHEET_NAME par défaut)
        """
        sheet_name = name or SPREADSHEET_NAME

        try:
            # Essayer d'ouvrir une spreadsheet existante
            self.spreadsheet = self.client.open(sheet_name)
            print(f"[Sheets] Spreadsheet '{sheet_name}' ouverte")
        except gspread.SpreadsheetNotFound:
            # Créer une nouvelle spreadsheet
            self.spreadsheet = self.client.create(sheet_name)
            print(f"[Sheets] Spreadsheet '{sheet_name}' créée")

        self.worksheet = self.spreadsheet.sheet1

        # Configurer les en-têtes si la feuille est vide
        if not self.worksheet.row_values(1):
            self._setup_headers()

    def _setup_headers(self):
        """Configure les en-têtes de colonnes"""
        self.worksheet.update("A1", [COLUMNS])
        # Formater la ligne d'en-tête
        self.worksheet.format("A1:G1", {
            "backgroundColor": {"red": 0.2, "green": 0.4, "blue": 0.8},
            "textFormat": {"bold": True, "foregroundColor": {"red": 1, "green": 1, "blue": 1}},
            "horizontalAlignment": "CENTER"
        })
        print("[Sheets] En-têtes configurés")

    def get_existing_links(self) -> set:
        """Récupère les liens déjà présents pour éviter les doublons"""
        try:
            # La colonne "Lien" est la 5ème (index E)
            links = self.worksheet.col_values(5)
            return set(links[1:])  # Exclure l'en-tête
        except Exception:
            return set()

    def add_offers(self, offers: list[dict]) -> int:
        """
        Ajoute des offres à la spreadsheet

        Args:
            offers: Liste d'offres à ajouter

        Returns:
            Nombre d'offres ajoutées
        """
        if not offers:
            return 0

        existing_links = self.get_existing_links()
        new_offers = []

        for offer in offers:
            if offer.get("lien") and offer["lien"] not in existing_links:
                row = [
                    offer.get("titre", ""),
                    offer.get("entreprise", ""),
                    offer.get("lieu", ""),
                    offer.get("description", ""),
                    offer.get("lien", ""),
                    offer.get("source", ""),
                    offer.get("date_recuperation", "")
                ]
                new_offers.append(row)

        if new_offers:
            # Ajouter toutes les nouvelles offres en une seule requête
            self.worksheet.append_rows(new_offers, value_input_option="USER_ENTERED")
            print(f"[Sheets] {len(new_offers)} nouvelles offres ajoutées")

        return len(new_offers)

    def get_spreadsheet_url(self) -> str:
        """Retourne l'URL de la spreadsheet"""
        if self.spreadsheet:
            return self.spreadsheet.url
        return ""
