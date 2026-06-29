"""
X (Twitter) Real-Time Crawler - Main Entry Point

A production-ready crawler for collecting tweets from X (Twitter)
without using the official API.

Usage:
    python main.py
"""

import asyncio
import sys
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional

from rich.console import Console
from rich.table import Table
from rich.prompt import Prompt, Confirm
from rich.panel import Panel
from rich import box

from app.logger import setup_logger, get_logger
from app.config import BASE_QUERIES, DATABASE_PATH, DATA_DIR
from app.database import Database
from app.browser import BrowserManager
from app.login import LoginManager
from app.crawler import Crawler
from app.exporter import DataExporter
from app.scheduler import CrawlerScheduler

# Initialize Rich console
console = Console()
logger = None


def print_header():
    """Print application header."""
    console.print(Panel.fit(
        "[bold blue]X (Twitter) Real-Time Crawler[/bold blue]\n"
        "[dim]WFH ASN Sentiment Analysis Research Tool[/dim]",
        box=box.DOUBLE,
        border_style="blue",
    ))
    console.print()


def print_menu():
    """Print main menu options."""
    menu_items = [
        "[1] Login to X",
        "[2] Add Custom Query",
        "[3] View Configured Queries",
        "[4] Start Real-Time Crawler",
        "[5] Stop Crawler",
        "[6] Export Data",
        "[7] View Statistics",
        "[8] Backup Database",
        "[9] Exit",
    ]
    
    console.print(Panel(
        "\n".join(menu_items),
        title="[bold green]Main Menu[/bold green]",
        border_style="green",
    ))


async def do_login() -> bool:
    """Handle login process."""
    console.print("\n[yellow]Initializing browser...[/yellow]")
    
    try:
        browser = BrowserManager()
        await browser.initialize(headless=False)
        
        login_manager = LoginManager(browser.page)
        success = await login_manager.perform_manual_login()
        
        if success:
            console.print("[green]✓ Login successful! Session saved.[/green]")
        else:
            console.print("[red]✗ Login failed or timed out.[/red]")
        
        await browser.close()
        return success
        
    except Exception as e:
        console.print(f"[red]Login error: {e}[/red]")
        return False


async def do_add_query(scheduler: CrawlerScheduler) -> None:
    """Add a custom query."""
    console.print("\n[cyan]Add a new search query[/cyan]")
    query = Prompt.ask("Enter query (use quotes for exact match)")
    
    if query:
        if scheduler.add_query(query):
            console.print(f"[green]✓ Query added: {query}[/green]")
        else:
            console.print("[yellow]Query already exists[/yellow]")


def do_view_queries(scheduler: CrawlerScheduler) -> None:
    """View all configured queries."""
    queries = scheduler.list_queries()
    
    table = Table(title="Configured Search Queries", box=box.ROUNDED)
    table.add_column("#", style="dim")
    table.add_column("Query", style="cyan")
    
    for i, query in enumerate(queries, 1):
        table.add_row(str(i), query)
    
    console.print()
    console.print(table)
    console.print(f"\n[dim]Total: {len(queries)} queries[/dim]")


async def do_start_crawler(scheduler: CrawlerScheduler) -> None:
    """Start the real-time crawler."""
    if scheduler.is_running:
        console.print("[yellow]Crawler is already running![/yellow]")
        return
    
    console.print("\n[yellow]Starting real-time crawler...[/yellow]")
    console.print("[dim]Press Ctrl+C in the terminal to stop when needed[/dim]\n")
    
    # Run crawler in background task
    interval = Prompt.ask("Crawl interval in seconds", default="15")
    
    try:
        interval_seconds = int(interval)
        await scheduler.start(interval_seconds=interval_seconds)
    except ValueError:
        console.print("[red]Invalid interval value[/red]")
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user[/yellow]")
        await scheduler.stop()
    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        await scheduler.stop()


async def do_stop_crawler(scheduler: CrawlerScheduler) -> None:
    """Stop the crawler."""
    if not scheduler.is_running:
        console.print("[yellow]Crawler is not running[/yellow]")
        return
    
    console.print("\n[yellow]Stopping crawler...[/yellow]")
    await scheduler.stop()
    console.print("[green]✓ Crawler stopped[/green]")


async def do_export(database: Database) -> None:
    """Export data to file."""
    console.print("\n[cyan]Export Options[/cyan]")
    console.print("1. CSV")
    console.print("2. Excel (XLSX)")
    console.print("3. JSON")
    console.print("4. All Formats")
    
    choice = Prompt.ask("Select format", choices=["1", "2", "3", "4"], default="4")
    
    format_map = {"1": "csv", "2": "excel", "3": "json", "4": "all"}
    selected_format = format_map[choice]
    
    console.print(f"\n[yellow]Exporting to {selected_format}...[/yellow]")
    
    exporter = DataExporter(database)
    results = await exporter.export_all(format=selected_format)
    
    if results:
        console.print("[green]✓ Export completed![/green]")
        for fmt, path in results.items():
            console.print(f"  [dim]{fmt.upper()}:[/dim] {path}")
    else:
        console.print("[red]No data to export or export failed[/red]")


async def do_statistics(database: Database, scheduler: CrawlerScheduler) -> None:
    """Display statistics."""
    console.print("\n[cyan]Loading statistics...[/cyan]")
    
    stats = await database.get_statistics()
    scheduler_stats = scheduler.get_statistics()
    
    # Create statistics table
    table = Table(title="Crawler Statistics", box=box.ROUNDED)
    table.add_column("Metric", style="cyan")
    table.add_column("Value", style="green")
    
    # Database stats
    table.add_row("Total Tweets", str(stats.get("total_tweets", 0)))
    table.add_row("Unique Users", str(stats.get("unique_users", 0)))
    table.add_row("Tweets (Last Hour)", str(stats.get("tweets_last_hour", 0)))
    table.add_row("Database Size", f"{stats.get('database_size_mb', 0)} MB")
    
    # Scheduler stats
    table.add_row("Status", "[green]Running[/green]" if scheduler_stats["is_running"] else "[red]Stopped[/red]")
    if scheduler_stats["start_time"]:
        table.add_row("Started At", scheduler_stats["start_time"])
    if scheduler_stats["runtime"]:
        table.add_row("Runtime", scheduler_stats["runtime"])
    table.add_row("Queries Count", str(scheduler_stats["queries_count"]))
    table.add_row("Tweets Collected (Session)", str(scheduler_stats["tweets_collected"]))
    table.add_row("Errors (Session)", str(scheduler_stats["error_count"]))
    
    console.print(table)
    
    # Show tweets per query
    if stats.get("tweets_per_query"):
        query_table = Table(title="Tweets per Query", box=box.SIMPLE)
        query_table.add_column("Query", style="cyan")
        query_table.add_column("Count", style="green", justify="right")
        
        for query, count in stats["tweets_per_query"].items():
            short_query = query[:50] + "..." if len(query) > 50 else query
            query_table.add_row(short_query, str(count))
        
        console.print()
        console.print(query_table)


async def do_backup(database: Database) -> None:
    """Backup the database."""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_path = DATA_DIR / f"backup_{timestamp}.db"
    
    console.print(f"\n[yellow]Creating backup: {backup_path}[/yellow]")
    
    success = await database.backup_database(backup_path)
    
    if success:
        console.print(f"[green]✓ Backup created successfully[/green]")
    else:
        console.print("[red]✗ Backup failed[/red]")


async def main():
    """Main application entry point."""
    global logger
    
    # Setup logging
    setup_logger()
    logger = get_logger(__name__)
    
    print_header()
    
    # Initialize components
    database = Database()
    scheduler = CrawlerScheduler()
    
    try:
        # Initialize database
        await database.initialize()
        
        while True:
            print_menu()
            choice = Prompt.ask(
                "\n[bold]Select option[/bold]",
                choices=["1", "2", "3", "4", "5", "6", "7", "8", "9"],
                default="9"
            )
            
            if choice == "1":
                await do_login()
            
            elif choice == "2":
                await do_add_query(scheduler)
            
            elif choice == "3":
                do_view_queries(scheduler)
            
            elif choice == "4":
                await do_start_crawler(scheduler)
            
            elif choice == "5":
                await do_stop_crawler(scheduler)
            
            elif choice == "6":
                await do_export(database)
            
            elif choice == "7":
                await do_statistics(database, scheduler)
            
            elif choice == "8":
                await do_backup(database)
            
            elif choice == "9":
                # Cleanup
                if scheduler.is_running:
                    await scheduler.stop()
                await database.close()
                
                console.print("\n[bold blue]Thank you for using X Crawler![/bold blue]")
                break
            
            console.print()
            
    except KeyboardInterrupt:
        console.print("\n[yellow]Application interrupted[/yellow]")
        if scheduler.is_running:
            await scheduler.stop()
        await database.close()
    except Exception as e:
        console.print(f"[red]Fatal error: {e}[/red]")
        logger.exception("Fatal error occurred")
        if scheduler.is_running:
            await scheduler.stop()
        await database.close()
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
