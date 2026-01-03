"""
Scraper pour HelloWork
"""
import cloudscraper
from bs4 import BeautifulSoup
import time
import re
from datetime import datetime
from config import REQUEST_DELAY


class HelloWorkScraper:
    """Scraper pour HelloWork"""

    BASE_URL = "https://www.hellowork.com/fr-fr/emploi/recherche.html"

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
        Recherche des offres de stage sur HelloWork

        Args:
            keywords: Liste de mots-clés à rechercher
            location: Localisation

        Returns:
            Liste d'offres formatées
        """
        all_offers = []
        seen_ids = set()

        for keyword in keywords:
            try:
                offers = self._search_keyword(keyword)
                for offer in offers:
                    offer_id = offer.get("id", offer.get("lien", ""))
                    if offer_id and offer_id not in seen_ids:
                        seen_ids.add(offer_id)
                        all_offers.append(offer)
                time.sleep(REQUEST_DELAY)
            except Exception as e:
                print(f"[HelloWork] Erreur pour '{keyword}': {e}")
                continue

        return all_offers

    def _search_keyword(self, keyword: str) -> list[dict]:
        """Recherche pour un mot-clé spécifique"""
        params = {
            "k": keyword,
            "c": "Stage",
        }

        try:
            response = self.scraper.get(self.BASE_URL, params=params, timeout=20)
            response.raise_for_status()
            return self._parse_results(response.text)
        except Exception as e:
            print(f"[HelloWork] Requête échouée: {e}")
            return []

    def _parse_results(self, html: str) -> list[dict]:
        """Parse le HTML des résultats HelloWork"""
        soup = BeautifulSoup(html, "html.parser")
        offers = []

        # HelloWork utilise des <li> pour les offres dans une liste
        # Chercher les liens vers les offres
        job_links = soup.find_all("a", href=re.compile(r"/fr-fr/emplois/\d+\.html"))

        seen_urls = set()
        for link in job_links:
            try:
                href = link.get("href", "")
                if href in seen_urls:
                    continue
                seen_urls.add(href)

                offer = self._parse_job_link(link, href)
                if offer:
                    offers.append(offer)
            except Exception as e:
                continue

        return offers

    def _parse_job_link(self, link_elem, href: str) -> dict | None:
        """Parse un lien d'offre et son contexte"""
        # Remonter au conteneur parent (li ou div)
        parent = link_elem.find_parent("li") or link_elem.find_parent("div")

        # Titre - chercher h3 ou le texte du lien
        title_elem = link_elem.find("h3") or link_elem.find("span") or link_elem
        title = title_elem.get_text(strip=True) if title_elem else None

        if not title or len(title) < 5:
            return None

        # Construire l'URL complète
        if href.startswith("/"):
            full_url = f"https://www.hellowork.com{href}"
        else:
            full_url = href

        # Extraire l'ID de l'URL
        job_id_match = re.search(r"/(\d+)\.html", href)
        job_id = job_id_match.group(1) if job_id_match else href

        # Entreprise et lieu - chercher dans le parent
        company = "Non précisé"
        location = "Non précisé"

        if parent:
            # Chercher les textes dans le parent
            all_text = parent.get_text(" ", strip=True)

            # L'entreprise est souvent après le titre
            # Le lieu contient souvent un code postal (XX)
            loc_match = re.search(r'([A-Za-zÀ-ÿ\-\s]+)\s*-\s*\d{2}', all_text)
            if loc_match:
                location = loc_match.group(0).strip()

            # Chercher des images d'entreprise pour le nom
            img = parent.find("img", alt=True)
            if img and img.get("alt"):
                alt = img.get("alt", "")
                if alt and "logo" not in alt.lower():
                    company = alt

        return {
            "id": job_id,
            "titre": title,
            "entreprise": company,
            "lieu": location,
            "description": "",
            "lien": full_url,
            "source": "HelloWork",
            "date_recuperation": datetime.now().strftime("%Y-%m-%d %H:%M")
        }
