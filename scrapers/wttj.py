"""
Scraper pour Welcome to the Jungle (via scraping HTML)
"""
import cloudscraper
from bs4 import BeautifulSoup
import time
import re
import json
from datetime import datetime
from config import REQUEST_DELAY


class WTTJScraper:
    """Scraper pour Welcome to the Jungle"""

    BASE_URL = "https://www.welcometothejungle.com/fr/jobs"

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
        Recherche des offres de stage sur WTTJ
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
                print(f"[WTTJ] Erreur pour '{keyword}': {e}")
                continue

        return all_offers

    def _search_keyword(self, keyword: str) -> list[dict]:
        """Recherche pour un mot-clé spécifique"""
        # URL avec paramètres de recherche
        params = {
            "query": keyword,
            "refinementList[contract_type_names.fr][]": "Stage",
        }

        try:
            response = self.scraper.get(self.BASE_URL, params=params, timeout=20)
            response.raise_for_status()
            return self._parse_results(response.text)
        except Exception as e:
            print(f"[WTTJ] Requête échouée: {e}")
            return []

    def _parse_results(self, html: str) -> list[dict]:
        """Parse le HTML des résultats"""
        soup = BeautifulSoup(html, "html.parser")
        offers = []

        # Chercher les données JSON dans le script __INITIAL_STATE__
        script_tags = soup.find_all("script")
        for script in script_tags:
            if script.string and "__INITIAL_STATE__" in script.string:
                try:
                    # Extraire le JSON
                    match = re.search(r'__INITIAL_STATE__\s*=\s*"(.+?)"', script.string)
                    if match:
                        # Le JSON est encodé en Unicode escape
                        json_str = match.group(1).encode().decode('unicode_escape')
                        data = json.loads(json_str)
                        jobs = self._extract_jobs_from_state(data)
                        offers.extend(jobs)
                except Exception as e:
                    pass

        # Fallback: parser le HTML directement
        if not offers:
            offers = self._parse_html_directly(soup)

        return offers

    def _extract_jobs_from_state(self, data: dict) -> list[dict]:
        """Extrait les jobs du state initial"""
        jobs = []
        try:
            # Naviguer dans la structure des données
            api_data = data.get("api", {})
            for key, value in api_data.items():
                if isinstance(value, dict) and "jobs" in value:
                    for job in value.get("jobs", []):
                        jobs.append(self._format_offer(job))
        except Exception:
            pass
        return jobs

    def _parse_html_directly(self, soup: BeautifulSoup) -> list[dict]:
        """Parse le HTML directement si le JSON n'est pas disponible"""
        offers = []

        # Chercher les liens vers les offres
        job_links = soup.find_all("a", href=re.compile(r"/fr/companies/.+/jobs/"))

        seen_urls = set()
        for link in job_links:
            try:
                href = link.get("href", "")
                if href in seen_urls or not href:
                    continue
                seen_urls.add(href)

                # Extraire le titre
                title_elem = link.find("h4") or link.find("h3") or link.find("span")
                title = title_elem.get_text(strip=True) if title_elem else link.get_text(strip=True)

                if not title or len(title) < 3:
                    continue

                # Construire l'URL
                full_url = f"https://www.welcometothejungle.com{href}" if href.startswith("/") else href

                # Extraire l'ID
                slug_match = re.search(r'/jobs/([^/?]+)', href)
                job_id = slug_match.group(1) if slug_match else href

                # Chercher le nom de l'entreprise dans l'URL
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

    def _format_offer(self, raw: dict) -> dict:
        """Formate une offre brute"""
        office = raw.get("office", {})
        city = office.get("city", "Non précisé") if isinstance(office, dict) else "Non précisé"

        slug = raw.get("slug", "")
        company_slug = ""
        if isinstance(raw.get("organization"), dict):
            company_slug = raw["organization"].get("slug", "")

        if slug and company_slug:
            link = f"https://www.welcometothejungle.com/fr/companies/{company_slug}/jobs/{slug}"
        else:
            link = ""

        company_name = "Non précisé"
        if isinstance(raw.get("organization"), dict):
            company_name = raw["organization"].get("name", "Non précisé")

        return {
            "id": raw.get("objectID", raw.get("id", slug)),
            "titre": raw.get("name", "Sans titre"),
            "entreprise": company_name,
            "lieu": city,
            "description": (raw.get("description", "") or "")[:500],
            "lien": link,
            "source": "Welcome to the Jungle",
            "date_recuperation": datetime.now().strftime("%Y-%m-%d %H:%M")
        }
