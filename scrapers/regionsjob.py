"""
Scraper pour RegionsJob (groupe HelloWork)
"""
import cloudscraper
from bs4 import BeautifulSoup
import time
import re
from datetime import datetime
from config import REQUEST_DELAY


class RegionsJobScraper:
    """Scraper pour RegionsJob - offres régionales"""

    BASE_URL = "https://www.regionsjob.com/emploi/recherche"

    def __init__(self):
        self.scraper = cloudscraper.create_scraper(
            browser={
                'browser': 'chrome',
                'platform': 'linux',
                'desktop': True
            }
        )
        self.scraper.headers.update({
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "fr-FR,fr;q=0.9,en;q=0.8",
        })

    def search(self, keywords: list[str], location: str = "France") -> list[dict]:
        """
        Recherche des offres de stage sur RegionsJob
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
                print(f"[RegionsJob] Erreur pour '{keyword}': {e}")
                continue

        return all_offers

    def _search_keyword(self, keyword: str, location: str) -> list[dict]:
        """Recherche pour un mot-clé spécifique"""
        params = {
            "q": keyword,
            "c": "Stage",  # Type de contrat
        }

        try:
            response = self.scraper.get(self.BASE_URL, params=params, timeout=20)
            response.raise_for_status()
            return self._parse_results(response.text)
        except Exception as e:
            print(f"[RegionsJob] Requête échouée: {e}")
            return []

    def _parse_results(self, html: str) -> list[dict]:
        """Parse le HTML des résultats"""
        soup = BeautifulSoup(html, "html.parser")
        offers = []

        # RegionsJob utilise une structure similaire à HelloWork
        job_cards = soup.find_all("div", {"class": re.compile(r"offer|job|result|card")})
        if not job_cards:
            job_cards = soup.find_all("article")
        if not job_cards:
            job_cards = soup.find_all("a", href=re.compile(r"/emplois/|/offre"))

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
        title_elem = (
            card.find("h2") or
            card.find("h3") or
            card.find("a", {"class": re.compile(r"title|lien")}) or
            card.find("span", {"class": re.compile(r"title")})
        )

        if not title_elem:
            if card.name == "a":
                title = card.get_text(strip=True)
            else:
                return None
        else:
            title = title_elem.get_text(strip=True)

        if not title or len(title) < 5:
            return None

        if card.name == "a":
            href = card.get("href", "")
        else:
            link_elem = card.find("a", href=True)
            href = link_elem.get("href", "") if link_elem else ""

        if href.startswith("/"):
            full_url = f"https://www.regionsjob.com{href}"
        elif href.startswith("http"):
            full_url = href
        else:
            full_url = ""

        id_match = re.search(r'/emplois?/(\d+)|/offre[s]?/([^/?]+)', href)
        job_id = (id_match.group(1) or id_match.group(2)) if id_match else title[:50]

        company_elem = (
            card.find("span", {"class": re.compile(r"company|entreprise|employer")}) or
            card.find("div", {"class": re.compile(r"company")})
        )
        company = company_elem.get_text(strip=True) if company_elem else "Non précisé"

        location_elem = (
            card.find("span", {"class": re.compile(r"location|lieu|city")}) or
            card.find("div", {"class": re.compile(r"location")})
        )
        location = location_elem.get_text(strip=True) if location_elem else "Non précisé"

        return {
            "id": job_id,
            "titre": title,
            "entreprise": company,
            "lieu": location,
            "description": "",
            "lien": full_url,
            "source": "RegionsJob",
            "date_recuperation": datetime.now().strftime("%Y-%m-%d %H:%M")
        }
