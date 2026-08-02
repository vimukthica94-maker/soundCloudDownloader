"""
SoundCloud Downloader core wrapper around yt-dlp.
"""

import os
import sys
import logging
from typing import Dict, Any, Optional, Callable, List
import yt_dlp

from .utils import validate_soundcloud_url, sanitize_filename, format_duration, clean_url
from .metadata import embed_metadata

logger = logging.getLogger(__name__)

SUPPORTED_FORMATS = ["mp3", "wav", "flac", "m4a", "opus", "aac"]
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
DEFAULT_OUTPUT_DIR = os.path.join(BASE_DIR, "downloads")

class SoundCloudDownloader:
    """Core class for extracting SoundCloud track metadata and downloading audio."""

    def __init__(self, output_dir: Optional[str] = None):
        self.output_dir = output_dir or DEFAULT_OUTPUT_DIR
        os.makedirs(self.output_dir, exist_ok=True)

    def fetch_info(self, url: str) -> Dict[str, Any]:
        """
        Fetch track or playlist information without downloading.
        
        :param url: SoundCloud URL
        :return: Standardized dictionary with metadata
        """
        cleaned_url = clean_url(url)
        if not validate_soundcloud_url(cleaned_url):
            raise ValueError(f"Invalid SoundCloud URL: {url}")

        ydl_opts = {
            'extract_flat': 'in_playlist',
            'skip_download': True,
            'quiet': True,
            'no_warnings': True,
            'force_generic_extractor': False,
        }

        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            try:
                info = ydl.extract_info(cleaned_url, download=False)
            except Exception as e:
                raise RuntimeError(f"Could not extract info from URL: {e}")

        if not info:
            raise RuntimeError("Failed to retrieve SoundCloud metadata.")

        # Classify single track vs playlist/set
        is_playlist = 'entries' in info or info.get('_type') == 'playlist'
        
        if is_playlist:
            raw_entries = info.get('entries', [])
            entries = []
            for item in raw_entries:
                if not item:
                    continue
                entries.append({
                    "id": item.get("id"),
                    "title": item.get("title", "Unknown Track"),
                    "uploader": item.get("uploader") or item.get("artist") or info.get("uploader", "Unknown Artist"),
                    "url": item.get("url") or item.get("webpage_url") or f"https://soundcloud.com/{item.get('id')}",
                    "duration": item.get("duration", 0),
                    "duration_formatted": format_duration(item.get("duration", 0)),
                    "thumbnail": item.get("thumbnail") or info.get("thumbnail"),
                })

            return {
                "type": "playlist",
                "id": info.get("id"),
                "title": info.get("title", "SoundCloud Playlist"),
                "uploader": info.get("uploader", "Unknown Uploader"),
                "thumbnail": info.get("thumbnail"),
                "track_count": len(entries),
                "entries": entries,
                "url": cleaned_url,
            }
        else:
            return {
                "type": "track",
                "id": info.get("id"),
                "title": info.get("title", "Unknown Track"),
                "artist": info.get("uploader") or info.get("artist", "Unknown Artist"),
                "uploader": info.get("uploader", "Unknown Artist"),
                "duration": info.get("duration", 0),
                "duration_formatted": format_duration(info.get("duration", 0)),
                "thumbnail": info.get("thumbnail"),
                "upload_date": info.get("upload_date"),
                "genre": info.get("genre"),
                "description": info.get("description", ""),
                "view_count": info.get("view_count", 0),
                "like_count": info.get("like_count", 0),
                "repost_count": info.get("repost_count", 0),
                "comment_count": info.get("comment_count", 0),
                "url": cleaned_url,
            }

    def download(
        self,
        url: str,
        output_dir: Optional[str] = None,
        audio_format: str = "mp3",
        audio_quality: str = "320",
        progress_callback: Optional[Callable[[Dict[str, Any]], None]] = None
    ) -> Dict[str, Any]:
        """
        Download track or playlist audio from SoundCloud URL.
        
        :param url: SoundCloud URL
        :param output_dir: Directory to save audio files
        :param audio_format: Target audio extension ('mp3', 'wav', 'flac', 'm4a', 'opus', 'aac')
        :param audio_quality: Bitrate quality ('320', '256', '128', 'best')
        :param progress_callback: Function called on progress events
        :return: Result dict containing downloaded file paths and track info
        """
        if audio_format.lower() not in SUPPORTED_FORMATS:
            raise ValueError(f"Unsupported format '{audio_format}'. Choose from {SUPPORTED_FORMATS}")

        target_dir = output_dir or self.output_dir
        os.makedirs(target_dir, exist_ok=True)

        downloaded_files: List[str] = []
        cleaned_url = clean_url(url)

        def ydl_progress_hook(d: Dict[str, Any]):
            if progress_callback:
                status = d.get("status")
                downloaded = d.get("downloaded_bytes", 0)
                total = d.get("total_bytes") or d.get("total_bytes_estimate", 0)
                speed = d.get("speed", 0)
                eta = d.get("eta", 0)
                filename = d.get("filename", "")
                
                percentage = (downloaded / total * 100) if total > 0 else 0
                
                progress_callback({
                    "status": status,
                    "downloaded_bytes": downloaded,
                    "total_bytes": total,
                    "percentage": round(percentage, 2),
                    "speed": speed,
                    "eta": eta,
                    "filename": os.path.basename(filename)
                })

        postprocessors = [
            {
                'key': 'FFmpegExtractAudio',
                'preferredcodec': audio_format,
                'preferredquality': audio_quality if audio_quality != "best" else "0",
            },
            {
                'key': 'FFmpegMetadata',
                'add_metadata': True,
            }
        ]

        out_template = os.path.join(target_dir, '%(uploader)s - %(title)s.%(ext)s')

        ydl_opts = {
            'format': 'bestaudio/best',
            'outtmpl': out_template,
            'postprocessors': postprocessors,
            'progress_hooks': [ydl_progress_hook],
            'quiet': True,
            'no_warnings': True,
            'writethumbnail': True,
        }

        # Fetch metadata prior to download for accurate tagging
        info = self.fetch_info(cleaned_url)

        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            try:
                extract_result = ydl.extract_info(cleaned_url, download=True)
            except Exception as e:
                raise RuntimeError(f"Download failed: {e}")

        # Post-process files: Tag ID3/Metadata and cover art
        if info["type"] == "track":
            expected_filename = f"{sanitize_filename(info['uploader'])} - {sanitize_filename(info['title'])}.{audio_format}"
            target_path = os.path.join(target_dir, expected_filename)
            
            # Find matching file if exact sanitized name differs slightly
            if not os.path.exists(target_path):
                for f in os.listdir(target_dir):
                    if f.endswith(f".{audio_format}") and info['title'].lower() in f.lower():
                        target_path = os.path.join(target_dir, f)
                        break

            if os.path.exists(target_path):
                embed_metadata(target_path, info, info.get("thumbnail"))
                downloaded_files.append(target_path)
        
        elif info["type"] == "playlist":
            # For playlists, iterate through entries and embed metadata for created files
            for entry in info.get("entries", []):
                for f in os.listdir(target_dir):
                    if f.endswith(f".{audio_format}") and entry['title'].lower() in f.lower():
                        full_p = os.path.join(target_dir, f)
                        embed_metadata(full_p, entry, entry.get("thumbnail") or info.get("thumbnail"))
                        if full_p not in downloaded_files:
                            downloaded_files.append(full_p)

        return {
            "success": True,
            "info": info,
            "output_dir": target_dir,
            "downloaded_files": downloaded_files,
            "count": len(downloaded_files)
        }
