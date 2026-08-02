#!/usr/bin/env python3
"""
SoundCloud Audio Downloader Main Entry Point.
"""

import sys
import os

# Auto-redirect execution to virtualenv if running outside virtual environment
BASE_DIR = os.path.abspath(os.path.dirname(__file__))
VENV_PYTHON = os.path.join(BASE_DIR, "venv", "bin", "python")

if sys.prefix == sys.base_prefix and os.path.exists(VENV_PYTHON):
    try:
        os.execv(VENV_PYTHON, [VENV_PYTHON] + sys.argv)
    except Exception as e:
        print(f"Warning: Could not auto-switch to venv python: {e}")

sys.path.insert(0, BASE_DIR)

import argparse
import uvicorn
from soundcloud_downloader.cli.main import main as cli_main

def main():
    parser = argparse.ArgumentParser(
        description="SoundCloud Audio Downloader - Download SoundCloud tracks and playlists with ID3 metadata tags & artwork.",
        formatter_class=argparse.RawTextHelpFormatter
    )
    
    parser.add_argument(
        "--web", 
        action="store_true", 
        help="Launch the modern Web Application interface on http://localhost:8000"
    )
    parser.add_argument(
        "--port", 
        type=int, 
        default=8000, 
        help="Port number for Web Application (default: 8000)"
    )
    parser.add_argument(
        "--host", 
        type=str, 
        default="127.0.0.1", 
        help="Host address for Web Application (default: 127.0.0.1)"
    )
    parser.add_argument(
        "--cli", 
        action="store_true", 
        help="Explicitly launch interactive Terminal CLI mode"
    )
    parser.add_argument(
        "-u", "--url", 
        type=str, 
        help="SoundCloud URL to download (CLI mode)"
    )
    parser.add_argument(
        "-f", "--format", 
        type=str, 
        default="mp3", 
        help="Audio format: mp3, wav, flac, m4a, opus, aac (default: mp3)"
    )
    parser.add_argument(
        "-q", "--quality", 
        type=str, 
        default="320", 
        help="Audio quality kbps: 320, 256, 128, best (default: 320)"
    )
    parser.add_argument(
        "-o", "--output", 
        type=str, 
        help="Output destination folder"
    )

    args, unknown = parser.parse_known_args()

    if args.web:
        print(f"🚀 Starting SoundCloud Downloader Web Server on http://{args.host}:{args.port}...")
        uvicorn.run("soundcloud_downloader.web.app:app", host=args.host, port=args.port, reload=False)
    else:
        # Fall back to CLI
        cli_main()

if __name__ == "__main__":
    main()
