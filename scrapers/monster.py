"""
Scraper pour Monster.fr
"""
import cloudscraper
from bs4 import BeautifulSoup
import requests
import time
import re
import json
from datetime import datetime
from config import REQUEST_DELAY


class MonsterScraper:
    """Scraper pour Monster.fr"""

    BASE_URL = "https://www.monster.fr/emploi/recherche"
    API_URL = "https://www.monster.fr/srp/jobs"

    def __init__(self):
        self.scraper = cloudscraper.create_scraper(
            browser={
                'browser': 'chrome',
                'platform': 'linux',
                'desktop': True
            }
        )
        self.session = requests.Session()
        self.session.headers.update({
            "Accept": "application/json",
            "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        })

    def search(self, keywords: list[str], location: str = "France") -> list[dict]:
        """
        Recherche des offres de stage sur Monster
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
                print(f"[Monster] Erreur pour '{keyword}': {e}")
                continue

        return all_offers

    def _search_keyword(self, keyword: str, location: str) -> list[dict]:
        """Recherche pour un mot-clé spécifique"""
        params = {
            "q": keyword,
            "where": location,
            "page": 1,
            "so": "m.h.sh",  # Sort by relevance
        }

        try:
            response = self.scraper.get(self.BASE_URL, params=params, timeout=20)
            response.raise_for_status()
            return self._parse_results(response.text)
        except Exception as e:
            print(f"[Monster] Requête échouée: {e}")
            return []

    def _parse_results(self, html: str) -> list[dict]:
        """Parse le HTML des résultats"""
        soup = BeautifulSoup(html, "html.parser")
        offers = []

        # Chercher les données JSON embarquées
        script_tags = soup.find_all("script", {"type": "application/ld+json"})
        for script in script_tags:
            try:
                if script.string:
                    data = json.loads(script.string)
                    if isinstance(data, dict) and data.get("@type") == "JobPosting":
                        offers.append(self._format_json_job(data))
                    elif isinstance(data, list):
                        for item in data:
                            if isinstance(item, dict) and item.get("@type") == "JobPosting":
                                offers.append(self._format_json_job(item))
            except Exception:
                pass

        # Fallback: parser le HTML
        if not offers:
            job_cards = soup.find_all("div", {"class": re.compile(r"job-card|job-search-card|result")})
            if not job_cards:
                job_cards = soup.find_all("article", {"class": re.compile(r"job")})
            if not job_cards:
                job_cards = soup.find_all("a", href=re.compile(r"/emploi/|/job-openings/"))

            for card in job_cards:
                try:
                    offer = self._parse_card(card)
                    if offer:
                        offers.append(offer)
                except Exception:
                    continue

        return offers

    def _format_json_job(self, data: dict) -> dict:
        """Formate un job depuis JSON-LD"""
        company = data.get("hiringOrganization", {})
        company_name = company.get("name", "Non précisé") if isinstance(company, dict) else "Non précisé"

        location = data.get("jobLocation", {})
        if isinstance(location, dict):
            address = location.get("address", {})
            if isinstance(address, dict):
                city = address.get("addressLocality", "")
                region = address.get("addressRegion", "")
                lieu = f"{city}, {region}" if city else region or "Non précisé"
            else:
                lieu = "Non précisé"
        elif isinstance(location, list) and location:
            first_loc = location[0]
            address = first_loc.get("address", {}) if isinstance(first_loc, dict) else {}
            city = address.get("addressLocality", "") if isinstance(address, dict) else ""
            lieu = city or "Non précisé"
        else:
            lieu = "Non précisé"

        return {
            "id": data.get("identifier", {}).get("value", data.get("title", "")[:50]),
            "titre": data.get("title", "Sans titre"),
            "entreprise": company_name,
            "lieu": lieu,
            "description": (data.get("description", "") or "")[:500],
            "lien": data.get("url", ""),
            "source": "Monster",
            "date_recuperation": datetime.now().strftime("%Y-%m-%d %H:%M")
        }

    def _parse_card(self, card) -> dict | None:
        """Parse une carte d'offre"""
        title_elem = card.find("h2") or card.find("h3") or card.find("a", {"class": re.compile(r"title")})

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
            full_url = f"https://www.monster.fr{href}"
        elif href.startswith("http"):
            full_url = href
        else:
            full_url = ""

        id_match = re.search(r'/([a-f0-9-]{20,})', href)
        job_id = id_match.group(1) if id_match else title[:50]

        company_elem = card.find("span", {"class": re.compile(r"company|employer")})
        company = company_elem.get_text(strip=True) if company_elem else "Non précisé"

        location_elem = card.find("span", {"class": re.compile(r"location|city")})
        location = location_elem.get_text(strip=True) if location_elem else "Non précisé"

        return {
            "id": job_id,
            "titre": title,
            "entreprise": company,
            "lieu": location,
            "description": "",
            "lien": full_url,
            "source": "Monster",
            "date_recuperation": datetime.now().strftime("%Y-%m-%d %H:%M")
        }
