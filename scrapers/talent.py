"""
Scraper pour Talent.com (agrégateur d'offres)
"""
import cloudscraper
from bs4 import BeautifulSoup
import time
import re
from datetime import datetime
from config import REQUEST_DELAY


class TalentScraper:
    """Scraper pour Talent.com"""

    BASE_URL = "https://fr.talent.com/jobs"

    def __init__(self):
        self.scraper = cloudscraper.create_scraper(
            browser={
                'browser': 'chrome',
                'platform': 'linux',
                'desktop': True
            }
        )

    def search(self, keywords: list[str], location: str = "France") -> list[dict]:
        """
        Recherche des offres de stage sur Talent.com
        """
        all_offers = []
        seen_ids = set()

        for keyword in keywords:
            try:
                offers = self._search_keyword(keyword, location)
                for offer in offers:
                    if offer.get("id") not in seen_ids:
                        seen_ids.add(offer.get("id"))
                        all_offers.append(offer)
                time.sleep(REQUEST_DELAY)
            except Exception as e:
                print(f"[Talent] Erreur pour '{keyword}': {e}")
                continue

        return all_offers

    def _search_keyword(self, keyword: str, location: str) -> list[dict]:
        """Recherche pour un mot-clé spécifique"""
        # Ne pas ajouter "stage" si le mot-clé le contient déjà
        search_term = keyword if "stage" in keyword.lower() else f"stage {keyword}"
        params = {
            "k": search_term,
            "l": location,
        }

        try:
            response = self.scraper.get(self.BASE_URL, params=params, timeout=20)
            response.raise_for_status()
            return self._parse_results(response.text)
        except Exception as e:
            print(f"[Talent] Requête échouée: {e}")
            return []

    def _parse_results(self, html: str) -> list[dict]:
        """Parse le HTML des résultats"""
        soup = BeautifulSoup(html, "html.parser")
        offers = []

        # Talent.com utilise des divs avec class card
        job_cards = soup.find_all("div", {"class": re.compile(r"card|job-card|result")})
        if not job_cards:
            # Alternative: chercher les liens d'offres
            job_cards = soup.find_all("a", href=re.compile(r"/job/"))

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
        # Titre
        title_elem = (
            card.find("h2") or
            card.find("h3") or
            card.find("a", {"class": re.compile(r"title|link")}) or
            card.find("span", {"class": re.compile(r"title")})
        )

        if not title_elem:
            return None

        title = title_elem.get_text(strip=True)
        if not title or len(title) < 5:
            return None

        # Lien
        link_elem = card.find("a", href=True) if card.name != "a" else card
        href = link_elem.get("href", "") if link_elem else ""

        if href.startswith("/"):
            full_url = f"https://fr.talent.com{href}"
        elif href.startswith("http"):
            full_url = href
        else:
            full_url = ""

        # ID
        id_match = re.search(r'/job/([^/?]+)', href)
        job_id = id_match.group(1) if id_match else href

        # Entreprise
        company_elem = card.find("span", {"class": re.compile(r"company|employer")})
        if not company_elem:
            company_elem = card.find("div", {"class": re.compile(r"company")})
        company = company_elem.get_text(strip=True) if company_elem else "Non précisé"

        # Lieu
        location_elem = card.find("span", {"class": re.compile(r"location|city")})
        if not location_elem:
            location_elem = card.find("div", {"class": re.compile(r"location")})
        location = location_elem.get_text(strip=True) if location_elem else "Non précisé"

        return {
            "id": job_id or title,
            "titre": title,
            "entreprise": company,
            "lieu": location,
            "description": "",
            "lien": full_url,
            "source": "Talent.com",
            "date_recuperation": datetime.now().strftime("%Y-%m-%d %H:%M")
        }
