"""
Scraper pour Welcome to the Jungle (via API Algolia)
"""
import requests
import cloudscraper
from bs4 import BeautifulSoup
import time
import re
import json
from datetime import datetime
from config import REQUEST_DELAY


class WTTJScraper:
    """Scraper pour Welcome to the Jungle via API Algolia"""

    # API Algolia de WTTJ (publique)
    ALGOLIA_URL = "https://cckefflg41-dsn.algolia.net/1/indexes/*/queries"
    ALGOLIA_APP_ID = "CCKEFFLG41"
    ALGOLIA_API_KEY = "80a5546790eb3fcb70a1c34c9134ae40"

    BASE_URL = "https://www.welcometothejungle.com/fr/jobs"

    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            "x-algolia-application-id": self.ALGOLIA_APP_ID,
            "x-algolia-api-key": self.ALGOLIA_API_KEY,
            "Content-Type": "application/json",
        })
        # Fallback scraper pour HTML
        self.scraper = cloudscraper.create_scraper(
            browser={
                'browser': 'chrome',
                'platform': 'linux',
                'desktop': True
            }
        )

    def search(self, keywords: list[str], location: str = "France") -> list[dict]:
        """
        Recherche des offres de stage sur WTTJ
        """
        all_offers = []
        seen_ids = set()

        for keyword in keywords:
            try:
                # Essayer l'API Algolia d'abord
                offers = self._search_algolia(keyword, location)

                # Fallback sur le scraping HTML si Algolia échoue
                if not offers:
                    offers = self._search_html(keyword)

                for offer in offers:
                    if offer.get("id") not in seen_ids:
                        seen_ids.add(offer.get("id"))
                        all_offers.append(offer)
                time.sleep(REQUEST_DELAY)
            except Exception as e:
                print(f"[WTTJ] Erreur pour '{keyword}': {e}")
                continue

        return all_offers

    def _search_algolia(self, keyword: str, location: str) -> list[dict]:
        """Recherche via l'API Algolia"""
        # Construire la requête Algolia
        query = {
            "requests": [
                {
                    "indexName": "wttj_jobs_production_fr",
                    "params": f"query={keyword}&hitsPerPage=50&filters=contract_type_names.fr:Stage"
                }
            ]
        }

        try:
            response = self.session.post(self.ALGOLIA_URL, json=query, timeout=15)
            response.raise_for_status()
            data = response.json()

            results = data.get("results", [])
            if results and "hits" in results[0]:
                hits = results[0]["hits"]
                return [self._format_algolia_hit(hit) for hit in hits]
            return []
        except Exception as e:
            # Silencieux car on a un fallback
            return []

    def _format_algolia_hit(self, hit: dict) -> dict:
        """Formate un hit Algolia"""
        # Extraire les infos de l'organisation
        org = hit.get("organization", {})
        company_name = org.get("name", "Non précisé")
        company_slug = org.get("slug", "")

        # Extraire la localisation
        office = hit.get("office", {})
        city = office.get("city", "")
        country = office.get("country", {}).get("fr", "")
        lieu = f"{city}, {country}" if city else country or "Non précisé"

        # Construire le lien
        slug = hit.get("slug", "")
        if slug and company_slug:
            link = f"https://www.welcometothejungle.com/fr/companies/{company_slug}/jobs/{slug}"
        else:
            link = ""

        return {
            "id": hit.get("objectID", hit.get("id", slug)),
            "titre": hit.get("name", "Sans titre"),
            "entreprise": company_name,
            "lieu": lieu,
            "description": (hit.get("description", "") or "")[:500],
            "lien": link,
            "source": "Welcome to the Jungle",
            "date_recuperation": datetime.now().strftime("%Y-%m-%d %H:%M")
        }

    def _search_html(self, keyword: str) -> list[dict]:
        """Fallback: recherche par scraping HTML"""
        params = {
            "query": keyword,
            "refinementList[contract_type_names.fr][]": "Stage",
        }

        try:
            response = self.scraper.get(self.BASE_URL, params=params, timeout=20)
            response.raise_for_status()
            return self._parse_html(response.text)
        except Exception as e:
            print(f"[WTTJ] Requête HTML échouée: {e}")
            return []

    def _parse_html(self, html: str) -> list[dict]:
        """Parse le HTML des résultats"""
        soup = BeautifulSoup(html, "html.parser")
        offers = []

        # Chercher les données JSON embarquées
        script_tags = soup.find_all("script")
        for script in script_tags:
            if script.string and ("__NEXT_DATA__" in script.string or "jobs" in script.string):
                try:
                    # Essayer d'extraire du JSON
                    json_match = re.search(r'\{.*"jobs".*\}', script.string, re.DOTALL)
                    if json_match:
                        data = json.loads(json_match.group())
                        jobs = self._extract_jobs_from_json(data)
                        if jobs:
                            offers.extend(jobs)
                except Exception:
                    pass

        # Fallback: chercher les liens directement
        if not offers:
            offers = self._parse_links(soup)

        return offers

    def _extract_jobs_from_json(self, data: dict, depth: int = 0) -> list[dict]:
        """Extrait récursivement les jobs du JSON"""
        jobs = []
        if depth > 10:  # Limite de profondeur
            return jobs

        if isinstance(data, dict):
            # Chercher des listes de jobs
            for key, value in data.items():
                if key == "jobs" and isinstance(value, list):
                    for job in value:
                        if isinstance(job, dict) and job.get("name"):
                            jobs.append(self._format_algolia_hit(job))
                elif isinstance(value, (dict, list)):
                    jobs.extend(self._extract_jobs_from_json(value, depth + 1))
        elif isinstance(data, list):
            for item in data:
                if isinstance(item, (dict, list)):
                    jobs.extend(self._extract_jobs_from_json(item, depth + 1))

        return jobs

    def _parse_links(self, soup: BeautifulSoup) -> list[dict]:
        """Parse les liens d'offres directement depuis le HTML"""
        offers = []
        seen_urls = set()

        # Chercher tous les liens vers des offres
        patterns = [
            r"/fr/companies/.+/jobs/",
            r"/companies/.+/jobs/",
        ]

        for pattern in patterns:
            job_links = soup.find_all("a", href=re.compile(pattern))
            for link in job_links:
                try:
                    href = link.get("href", "")
                    if href in seen_urls or not href:
                        continue
                    seen_urls.add(href)

                    # Extraire le titre
                    title = self._extract_title(link)
                    if not title or len(title) < 3:
                        continue

                    # Construire l'URL complète
                    full_url = f"https://www.welcometothejungle.com{href}" if href.startswith("/") else href

                    # Extraire l'ID du slug
                    slug_match = re.search(r'/jobs/([^/?]+)', href)
                    job_id = slug_match.group(1) if slug_match else href

                    # Extraire le nom de l'entreprise
                    company_match = re.search(r'/companies/([^/]+)/', href)
                    company = company_match.group(1).replace("-", " ").title() if company_match else "Non précisé"

                    offers.append({
                        "id": job_id,
                        "titre": title,
                        "entreprise": company,
                        "lieu": "Non précisé",
                        "description": "",
                        "lien": full_url,
                        "source": "Welcome to the Jungle",
                        "date_recuperation": datetime.now().strftime("%Y-%m-%d %H:%M")
                    })
                except Exception:
                    continue

        return offers

    def _extract_title(self, element) -> str:
        """Extrait le titre depuis un élément"""
        # Chercher dans les éléments enfants
        for tag in ["h2", "h3", "h4", "span", "div"]:
            title_elem = element.find(tag)
            if title_elem:
                text = title_elem.get_text(strip=True)
                if text and len(text) > 3:
                    return text

        # Fallback sur le texte de l'élément lui-même
        return element.get_text(strip=True)
