"""
Terminal CLI Interface for SoundCloud Audio Downloader.
"""

import sys
import os
import argparse
from typing import Optional

from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, DownloadColumn, TransferSpeedColumn, TimeRemainingColumn
from rich.prompt import Prompt, Confirm

from soundcloud_downloader.core.downloader import SoundCloudDownloader, SUPPORTED_FORMATS, DEFAULT_OUTPUT_DIR
from soundcloud_downloader.core.utils import validate_soundcloud_url, format_bytes, clean_url

console = Console()

def print_header():
    """Print stylish banner."""
    banner = """
   ─── SoundCloud Audio Downloader ───
   [orange3]♫ High Quality Audio • Metadata & Covers • CLI & Web ♫[/orange3]
    """
    console.print(Panel(banner.strip(), style="bold orange3", expand=False))


def display_info_table(info: dict):
    """Display track or playlist info in a formatted rich table."""
    table = Table(title="[bold yellow]Metadata Preview[/bold yellow]", show_header=True, header_style="bold cyan")
    table.add_column("Property", style="dim", width=15)
    table.add_column("Value")

    table.add_row("Type", info.get("type", "").upper())
    table.add_row("Title", info.get("title", "N/A"))
    
    if info.get("type") == "track":
        table.add_row("Artist", info.get("artist", info.get("uploader", "N/A")))
        table.add_row("Duration", info.get("duration_formatted", "N/A"))
        if info.get("genre"):
            table.add_row("Genre", info.get("genre"))
    else:
        table.add_row("Uploader", info.get("uploader", "N/A"))
        table.add_row("Tracks", str(info.get("track_count", 0)))
        table.add_row("Playlist URL", info.get("url", "N/A"))

    console.print(table)


def run_interactive_cli():
    """Launch interactive terminal wizard."""
    print_header()
    
    # 1. URL Prompt
    while True:
        raw_url = Prompt.ask("\n[bold cyan]Enter SoundCloud URL[/bold cyan] (Track, Playlist, or Artist Profile)")
        if validate_soundcloud_url(raw_url):
            url = clean_url(raw_url)
            break
        console.print("[bold red]Invalid SoundCloud URL. Please enter a valid soundcloud.com link.[/bold red]")

    downloader = SoundCloudDownloader()

    # 2. Fetch metadata preview
    with console.status("[bold green]Fetching metadata from SoundCloud...", spinner="dots"):
        try:
            info = downloader.fetch_info(url)
        except Exception as e:
            console.print(f"[bold red]Error fetching URL metadata:[/bold red] {e}")
            return

    console.print()
    display_info_table(info)
    console.print()

    # 3. Format selection
    audio_format = Prompt.ask("[bold cyan]Select Audio Format[/bold cyan]", choices=SUPPORTED_FORMATS, default="mp3")

    # 4. Quality selection
    quality_options = ["320", "256", "128", "best"]
    audio_quality = Prompt.ask("[bold cyan]Select Audio Quality (kbps)[/bold cyan]", choices=quality_options, default="320")

    # 5. Output directory
    output_dir = Prompt.ask("[bold cyan]Output Directory[/bold cyan]", default=DEFAULT_OUTPUT_DIR)

    # Confirm download
    if not Confirm.ask(f"\nProceed to download to [yellow]{output_dir}[/yellow]?", default=True):
        console.print("[yellow]Download cancelled.[/yellow]")
        return

    # 6. Execute download with Rich progress bar
    console.print("\n[bold green]Starting Download...[/bold green]\n")

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
        TransferSpeedColumn(),
        TimeRemainingColumn(),
        console=console
    ) as progress:
        task_id = progress.add_task(f"Downloading {info.get('title')[:30]}...", total=100)

        def progress_callback(p_data: dict):
            percentage = p_data.get("percentage", 0)
            status = p_data.get("status", "")
            if status == "downloading":
                progress.update(task_id, completed=percentage, description=f"[cyan]Downloading:[/cyan] {p_data.get('filename', '')}")
            elif status == "finished":
                progress.update(task_id, completed=100, description="[bold green]Processing & Tagging ID3 Metadata...[/bold green]")

        try:
            result = downloader.download(
                url=url,
                output_dir=output_dir,
                audio_format=audio_format,
                audio_quality=audio_quality,
                progress_callback=progress_callback
            )
            
            console.print("\n[bold green]✓ Download Completed Successfully![/bold green]")
            console.print(f"[bold white]Files saved in:[/bold white] [yellow]{result['output_dir']}[/yellow]")
            for f in result.get("downloaded_files", []):
                console.print(f"  • [green]{os.path.basename(f)}[/green]")
                
        except Exception as e:
            console.print(f"\n[bold red]✖ Download Failed:[/bold red] {e}")


def run_direct_cli(args):
    """Run CLI from command line flags."""
    print_header()

    downloader = SoundCloudDownloader(output_dir=args.output)
    
    urls = []
    if args.url:
        urls.append(clean_url(args.url))
    elif args.batch:
        if not os.path.exists(args.batch):
            console.print(f"[bold red]Batch file not found:[/bold red] {args.batch}")
            sys.exit(1)
        with open(args.batch, "r", encoding="utf-8") as f:
            for line in f:
                clean_line = line.strip()
                if clean_line and not clean_line.startswith("#"):
                    urls.append(clean_url(clean_line))

    if not urls:
        console.print("[bold red]Error: No URL provided. Specify --url or --batch.[/bold red]")
        sys.exit(1)

    for idx, url in enumerate(urls, 1):
        console.print(f"\n[bold yellow]Processing [{idx}/{len(urls)}]:[/bold yellow] {url}")
        if not validate_soundcloud_url(url):
            console.print(f"[bold red]Skipping invalid URL:[/bold red] {url}")
            continue

        try:
            info = downloader.fetch_info(url)
            console.print(f"Title: [bold white]{info.get('title')}[/bold white]")
            
            res = downloader.download(
                url=url,
                output_dir=args.output,
                audio_format=args.format,
                audio_quality=args.quality,
            )
            console.print(f"[bold green]✓ Downloaded {res['count']} file(s) to {res['output_dir']}[/bold green]")
        except Exception as e:
            console.print(f"[bold red]✖ Error downloading {url}:[/bold red] {e}")


def main():
    parser = argparse.ArgumentParser(description="SoundCloud Audio Downloader CLI")
    parser.add_argument("-u", "--url", type=str, help="SoundCloud Track, Playlist, or Artist URL")
    parser.add_argument("-f", "--format", type=str, default="mp3", choices=SUPPORTED_FORMATS, help="Audio output format (default: mp3)")
    parser.add_argument("-q", "--quality", type=str, default="320", help="Audio quality in kbps (e.g. 320, 256, 128, best)")
    parser.add_argument("-o", "--output", type=str, default=DEFAULT_OUTPUT_DIR, help="Output destination folder")
    parser.add_argument("-b", "--batch", type=str, help="Path to text file containing list of SoundCloud URLs")
    parser.add_argument("-i", "--interactive", action="store_true", help="Launch interactive terminal wizard")

    args = parser.parse_args()

    if args.interactive or (not args.url and not args.batch):
        run_interactive_cli()
    else:
        run_direct_cli(args)

if __name__ == "__main__":
    main()
