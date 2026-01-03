"""
Scraper pour France Travail (ex Pôle Emploi)
Utilise l'API publique des offres d'emploi
"""
import requests
import time
from datetime import datetime
from config import USER_AGENT, REQUEST_DELAY


class FranceTravailScraper:
    """Scraper pour France Travail via leur API publique"""

    # API publique France Travail (anciennement Pôle Emploi)
    BASE_URL = "https://api.francetravail.io/partenaire/offresdemploi/v2/offres/search"

    # Alternativement, on peut utiliser le site directement
    SITE_URL = "https://candidat.francetravail.fr/offres/recherche"

    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": USER_AGENT,
            "Accept": "application/json",
        })

    def search(self, keywords: list[str], location: str = "France") -> list[dict]:
        """
        Recherche des offres de stage sur France Travail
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
                print(f"[FranceTravail] Erreur pour '{keyword}': {e}")
                continue

        return all_offers

    def _search_keyword(self, keyword: str) -> list[dict]:
        """Recherche pour un mot-clé spécifique via scraping du site"""
        import cloudscraper
        from bs4 import BeautifulSoup
        import re

        scraper = cloudscraper.create_scraper()

        params = {
            "motsCles": keyword,
            "typeContrat": "NS",  # NS = Stage
            "range": "0-49",
        }

        try:
            # Essayer l'API d'abord
            response = scraper.get(
                "https://candidat.francetravail.fr/offres/recherche",
                params={
                    "motsCles": keyword,
                    "typeContrat": "NS",
                },
                timeout=20
            )
            response.raise_for_status()
            return self._parse_html(response.text)
        except Exception as e:
            print(f"[FranceTravail] Requête échouée: {e}")
            return []

    def _parse_html(self, html: str) -> list[dict]:
        """Parse le HTML des résultats"""
        from bs4 import BeautifulSoup
        import re

        soup = BeautifulSoup(html, "html.parser")
        offers = []

        # Chercher les offres dans la liste
        job_cards = soup.find_all("li", {"class": re.compile(r"result")})
        if not job_cards:
            job_cards = soup.find_all("div", {"class": re.compile(r"offer|result")})

        for card in job_cards:
            try:
                offer = self._parse_card(card)
                if offer:
                    offers.append(offer)
            except Exception:
                continue

        return offers

    def _parse_card(self, card) -> dict | None:
        """Parse une carte d'offre"""
        import re

        # Titre
        title_elem = card.find("h2") or card.find("h3") or card.find("a")
        if not title_elem:
            return None
        title = title_elem.get_text(strip=True)
        if not title or len(title) < 5:
            return None

        # Lien
        link_elem = card.find("a", href=True)
        href = link_elem.get("href", "") if link_elem else ""
        if href.startswith("/"):
            full_url = f"https://candidat.francetravail.fr{href}"
        else:
            full_url = href

        # ID
        id_match = re.search(r'/(\d+)', href)
        job_id = id_match.group(1) if id_match else href

        # Entreprise
        company_elem = card.find("p", {"class": re.compile(r"company|entreprise")})
        company = company_elem.get_text(strip=True) if company_elem else "Non précisé"

        # Lieu
        location_elem = card.find("span", {"class": re.compile(r"location|lieu")})
        location = location_elem.get_text(strip=True) if location_elem else "Non précisé"

        return {
            "id": job_id,
            "titre": title,
            "entreprise": company,
            "lieu": location,
            "description": "",
            "lien": full_url,
            "source": "France Travail",
            "date_recuperation": datetime.now().strftime("%Y-%m-%d %H:%M")
        }
