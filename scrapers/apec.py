"""
Scraper pour Apec (Association Pour l'Emploi des Cadres)
"""
import requests
import time
from datetime import datetime
from config import USER_AGENT, REQUEST_DELAY


class ApecScraper:
    """Scraper pour Apec via leur API"""

    # API publique Apec
    BASE_URL = "https://api.apec.fr/offres/v1/offres"

    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": USER_AGENT,
            "Accept": "application/json",
            "Content-Type": "application/json",
        })

    def search(self, keywords: list[str], location: str = "France") -> list[dict]:
        """
        Recherche des offres de stage sur Apec
        """
        all_offers = []
        seen_ids = set()

        for keyword in keywords:
            try:
                offers = self._search_keyword(keyword)
                for offer in offers:
                    if offer.get("id") not in seen_ids:
                        seen_ids.add(offer.get("id"))
                        all_offers.append(offer)
                time.sleep(REQUEST_DELAY)
            except Exception as e:
                print(f"[Apec] Erreur pour '{keyword}': {e}")
                continue

        return all_offers

    def _search_keyword(self, keyword: str) -> list[dict]:
        """Recherche pour un mot-clé spécifique"""
        payload = {
            "motsCles": keyword,
            "typeContrat": ["Stage"],
            "pagination": {
                "startIndex": 0,
                "range": 50
            },
            "sort": {
                "type": "DATE",
                "direction": "DESCENDING"
            }
        }

        try:
            response = self.session.post(self.BASE_URL, json=payload, timeout=15)
            response.raise_for_status()
            data = response.json()
            results = data.get("resultats", [])
            return [self._format_offer(r) for r in results]
        except requests.exceptions.RequestException as e:
            print(f"[Apec] Requête échouée: {e}")
            return []

    def _format_offer(self, raw: dict) -> dict:
        """Formate une offre brute"""
        # Extraire la localisation
        lieu = "Non précisé"
        lieux = raw.get("lieux", [])
        if lieux and isinstance(lieux, list):
            premier_lieu = lieux[0] if lieux else {}
            ville = premier_lieu.get("ville", "")
            region = premier_lieu.get("region", "")
            lieu = f"{ville}, {region}" if ville else region

        return {
            "id": str(raw.get("numeroOffre", "")),
            "titre": raw.get("intitule", "Sans titre"),
            "entreprise": raw.get("nomEntreprise", "Entreprise confidentielle"),
            "lieu": lieu,
            "description": (raw.get("texte", "") or "")[:500],
            "lien": f"https://www.apec.fr/candidat/recherche-emploi.html/emploi/detail-offre/{raw.get('numeroOffre', '')}",
            "source": "Apec",
            "date_recuperation": datetime.now().strftime("%Y-%m-%d %H:%M")
        }
