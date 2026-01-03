"""
Scraper pour Indeed France (avec cloudscraper pour bypass anti-bot)

NOTE: Indeed bloque agressivement les scrapers. Ce module est désactivé par défaut.
Pour l'activer, passez enabled=True lors de l'initialisation.
"""
import cloudscraper
from bs4 import BeautifulSoup
import time
import re
from datetime import datetime
from config import REQUEST_DELAY


class IndeedScraper:
    """
    Scraper pour Indeed France

    ATTENTION: Indeed bloque la plupart des requêtes automatisées.
    Ce scraper est désactivé par défaut car il génère des erreurs 403.
    """

    BASE_URL = "https://fr.indeed.com/jobs"

    def __init__(self, enabled: bool = False):
        """
        Args:
            enabled: Si False, le scraper retourne une liste vide (désactivé par défaut)
        """
        self.enabled = enabled
        if enabled:
            self.scraper = cloudscraper.create_scraper(
                browser={
                    'browser': 'chrome',
                    'platform': 'linux',
                    'desktop': True
                }
            )
        else:
            self.scraper = None

    def search(self, keywords: list[str], location: str = "France") -> list[dict]:
        """
        Recherche des offres de stage sur Indeed

        Args:
            keywords: Liste de mots-clés à rechercher
            location: Localisation

        Returns:
            Liste d'offres formatées (vide si désactivé)
        """
        if not self.enabled:
            print("[Indeed] Scraper désactivé (anti-bot trop agressif)")
            return []

        all_offers = []
        seen_ids = set()
        consecutive_errors = 0

        for keyword in keywords:
            # Arrêter après 3 erreurs consécutives
            if consecutive_errors >= 3:
                print("[Indeed] Trop d'erreurs, arrêt du scraping")
                break

            try:
                offers = self._search_keyword(keyword, location)
                if offers:
                    consecutive_errors = 0
                    for offer in offers:
                        offer_id = offer.get("id", offer.get("titre", ""))
                        if offer_id and offer_id not in seen_ids:
                            seen_ids.add(offer_id)
                            all_offers.append(offer)
                else:
                    consecutive_errors += 1
                time.sleep(REQUEST_DELAY + 2)  # Délai plus long pour Indeed
            except Exception as e:
                consecutive_errors += 1
                continue

        return all_offers

    def _search_keyword(self, keyword: str, location: str) -> list[dict]:
        """Recherche pour un mot-clé spécifique"""
        params = {
            "q": keyword,
            "l": location,
            "sort": "date",
        }

        try:
            response = self.scraper.get(self.BASE_URL, params=params, timeout=20)
            response.raise_for_status()
            return self._parse_results(response.text)
        except Exception as e:
            # Message condensé pour éviter le spam
            error_type = "403 Forbidden" if "403" in str(e) else str(e)[:50]
            print(f"[Indeed] Bloqué: {error_type}")
            return []

    def _parse_results(self, html: str) -> list[dict]:
        """Parse le HTML des résultats Indeed"""
        soup = BeautifulSoup(html, "html.parser")
        offers = []

        # Indeed utilise plusieurs structures possibles
        job_cards = soup.find_all("div", class_="job_seen_beacon")
        if not job_cards:
            job_cards = soup.find_all("div", {"class": re.compile(r"cardOutline")})
        if not job_cards:
            job_cards = soup.find_all("td", {"class": "resultContent"})

        for card in job_cards:
            try:
                offer = self._parse_job_card(card)
                if offer:
                    offers.append(offer)
            except Exception:
                continue

        return offers

    def _parse_job_card(self, card) -> dict | None:
        """Parse une carte d'offre individuelle"""
        # Titre - plusieurs sélecteurs possibles
        title_elem = (
            card.find("h2", class_="jobTitle") or
            card.find("span", {"id": re.compile(r"jobTitle")}) or
            card.find("a", {"class": re.compile(r"jcs-JobTitle")})
        )

        if not title_elem:
            return None

        title = title_elem.get_text(strip=True)
        if not title:
            return None

        # Entreprise
        company_elem = (
            card.find("span", {"data-testid": "company-name"}) or
            card.find("span", class_="companyName") or
            card.find("span", {"class": re.compile(r"company")})
        )
        company = company_elem.get_text(strip=True) if company_elem else "Non précisé"

        # Lieu
        location_elem = (
            card.find("div", {"data-testid": "text-location"}) or
            card.find("div", class_="companyLocation") or
            card.find("span", {"class": re.compile(r"location")})
        )
        location = location_elem.get_text(strip=True) if location_elem else "Non précisé"

        # Lien et ID
        link_elem = card.find("a", href=True)
        job_id = ""
        link = ""

        if link_elem:
            href = link_elem.get("href", "")
            # Extraire l'ID du job
            jk_match = re.search(r'jk=([a-f0-9]+)', href)
            if jk_match:
                job_id = jk_match.group(1)
                link = f"https://fr.indeed.com/viewjob?jk={job_id}"
            elif href.startswith("/"):
                link = f"https://fr.indeed.com{href}"
                job_id = href

        # Description courte
        desc_elem = card.find("div", {"class": re.compile(r"job-snippet|snippet")})
        description = desc_elem.get_text(strip=True)[:500] if desc_elem else ""

        return {
            "id": job_id or title,
            "titre": title,
            "entreprise": company,
            "lieu": location,
            "description": description,
            "lien": link,
            "source": "Indeed",
            "date_recuperation": datetime.now().strftime("%Y-%m-%d %H:%M")
        }
