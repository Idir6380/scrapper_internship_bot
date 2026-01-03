#!/usr/bin/env python3
"""
Bot de recherche de stages IA - Master IAAA Aix-Marseille

Ce script scrape les offres de stage sur:
- Welcome to the Jungle
- Indeed
- HelloWork
- Apec
- France Travail
- Talent.com

Et les enregistre dans Google Sheets.
"""
import argparse
import time
import subprocess
import sys
from rich.console import Console
from rich.table import Table
from rich.progress import Progress, SpinnerColumn, TextColumn

from config import KEYWORDS, LOCATION
from scrapers import (
    WTTJScraper,
    IndeedScraper,
    HelloWorkScraper,
    ApecScraper,
    FranceTravailScraper,
    TalentScraper,
)
from sheets import GoogleSheetsManager


console = Console()


def run_scrapers(keywords: list[str], location: str) -> list[dict]:
    """
    Lance tous les scrapers et collecte les offres

    Args:
        keywords: Mots-clés de recherche
        location: Localisation

    Returns:
        Liste de toutes les offres trouvées
    """
    all_offers = []

    scrapers = [
        ("Welcome to the Jungle", WTTJScraper()),
        ("HelloWork", HelloWorkScraper()),
        ("Apec", ApecScraper()),
        ("France Travail", FranceTravailScraper()),
        ("Talent.com", TalentScraper()),
        ("Indeed", IndeedScraper()),  # En dernier car souvent bloqué
    ]

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:
        for name, scraper in scrapers:
            task = progress.add_task(f"Recherche sur {name}...", total=None)
            try:
                offers = scraper.search(keywords, location)
                all_offers.extend(offers)
                console.print(f"  [green]✓[/green] {name}: {len(offers)} offres trouvées")
            except Exception as e:
                console.print(f"  [red]✗[/red] {name}: Erreur - {e}")
            progress.remove_task(task)

    return all_offers


def display_summary(offers: list[dict]):
    """Affiche un résumé des offres trouvées"""
    if not offers:
        console.print("[yellow]Aucune offre trouvée.[/yellow]")
        return

    # Compter par source
    sources = {}
    for offer in offers:
        source = offer.get("source", "Inconnu")
        sources[source] = sources.get(source, 0) + 1

    table = Table(title="Résumé des offres")
    table.add_column("Source", style="cyan")
    table.add_column("Nombre d'offres", style="green")

    for source, count in sources.items():
        table.add_row(source, str(count))

    table.add_row("TOTAL", str(len(offers)), style="bold")

    console.print(table)


def main():
    parser = argparse.ArgumentParser(
        description="Bot de recherche de stages IA"
    )
    parser.add_argument(
        "--no-sheets",
        action="store_true",
        help="Ne pas envoyer vers Google Sheets (affichage uniquement)"
    )
    parser.add_argument(
        "--keywords",
        nargs="+",
        default=KEYWORDS,
        help="Mots-clés personnalisés (ex: --keywords 'stage IA' 'stage ML')"
    )
    parser.add_argument(
        "--location",
        default=LOCATION,
        help="Localisation (défaut: France)"
    )
    parser.add_argument(
        "-d", "--duration",
        type=int,
        default=0,
        help="Durée d'exécution en minutes (0 = une seule exécution)"
    )
    parser.add_argument(
        "-s", "--shutdown",
        action="store_true",
        help="Éteindre le PC à la fin de l'exécution"
    )
    args = parser.parse_args()

    console.print("\n[bold blue]🔍 Bot de Recherche de Stages IA[/bold blue]")
    console.print(f"   Mots-clés: {len(args.keywords)} configurés")
    console.print(f"   Localisation: {args.location}")
    if args.duration > 0:
        console.print(f"   Durée: {args.duration} minutes")
    if args.shutdown:
        console.print("   [yellow]⚠ Le PC s'éteindra à la fin[/yellow]")
    console.print()

    start_time = time.time()
    duration_seconds = args.duration * 60
    iteration = 1

    try:
        while True:
            if args.duration > 0:
                elapsed = time.time() - start_time
                remaining = duration_seconds - elapsed
                if remaining <= 0:
                    console.print("\n[bold green]Durée écoulée, fin du programme.[/bold green]")
                    break
                console.print(f"\n[bold]--- Itération {iteration} (reste {int(remaining // 60)} min) ---[/bold]")

            # Lancer les scrapers
            console.print("[bold]Collecte des offres...[/bold]")
            offers = run_scrapers(args.keywords, args.location)

            # Afficher le résumé
            console.print()
            display_summary(offers)

            # Envoyer vers Google Sheets si demandé
            if offers and not args.no_sheets:
                console.print("\n[bold]Envoi vers Google Sheets...[/bold]")
                try:
                    sheets = GoogleSheetsManager()
                    sheets.connect()
                    sheets.open_or_create_spreadsheet()
                    added = sheets.add_offers(offers)

                    if added > 0:
                        console.print(f"[green]✓ {added} nouvelles offres ajoutées à Google Sheets[/green]")
                    else:
                        console.print("[yellow]Aucune nouvelle offre (toutes déjà présentes)[/yellow]")

                    console.print(f"\n[bold]📊 Spreadsheet:[/bold] {sheets.get_spreadsheet_url()}")

                except FileNotFoundError:
                    console.print("[red]✗ Fichier credentials.json non trouvé![/red]")
                    console.print("  Voir le README pour configurer Google Sheets API")
                except Exception as e:
                    console.print(f"[red]✗ Erreur Google Sheets: {e}[/red]")
            elif not offers:
                console.print("[yellow]Aucune offre trouvée.[/yellow]")
            elif args.no_sheets:
                console.print("\n[dim]Mode sans Google Sheets activé[/dim]")
                if offers:
                    console.print("\n[bold]Aperçu des premières offres:[/bold]")
                    for offer in offers[:5]:
                        console.print(f"  • {offer['titre']} - {offer['entreprise']} ({offer['source']})")

            # Si pas de durée, on sort après une itération
            if args.duration == 0:
                break

            # Attendre 5 minutes avant la prochaine itération
            iteration += 1
            console.print("\n[dim]Prochaine recherche dans 5 minutes... (Ctrl+C pour arrêter)[/dim]")
            time.sleep(300)  # 5 minutes

    except KeyboardInterrupt:
        console.print("\n[yellow]Arrêt demandé par l'utilisateur.[/yellow]")

    # Éteindre le PC si demandé
    if args.shutdown:
        console.print("\n[bold red]Extinction du PC dans 10 secondes...[/bold red]")
        console.print("[dim]Ctrl+C pour annuler[/dim]")
        try:
            time.sleep(10)
            subprocess.run(["systemctl", "poweroff"], check=True)
        except KeyboardInterrupt:
            console.print("[green]Extinction annulée.[/green]")
        except Exception as e:
            console.print(f"[red]Erreur lors de l'extinction: {e}[/red]")
            console.print("[dim]Essayez: sudo shutdown now[/dim]")


if __name__ == "__main__":
    main()
