"""
Utility functions for URL validation, file naming, and metadata formatting.
"""

import re
import os
from urllib.parse import urlparse, urlunparse

SOUNDCLOUD_URL_PATTERN = re.compile(
    r'^(https?://)?(www\.)?(m\.)?(on\.)?soundcloud\.com/[A-Za-z0-9_.-]+'
)

def clean_url(url: str) -> str:
    """Clean query parameters and tracking parameters from SoundCloud URL."""
    if not url:
        return ""
    url = url.strip()
    parsed = urlparse(url)
    if not parsed.scheme:
        parsed = urlparse(f"https://{url}")
    # Strip tracking query parameters if present, keep path
    cleaned = urlunparse((parsed.scheme, parsed.netloc, parsed.path.rstrip('/'), '', '', ''))
    return cleaned

def validate_soundcloud_url(url: str) -> bool:
    """Validate if the string is a recognized SoundCloud URL."""
    if not url or not isinstance(url, str):
        return False
    cleaned = url.strip()
    return bool(SOUNDCLOUD_URL_PATTERN.search(cleaned))

def classify_soundcloud_url(url: str) -> str:
    """
    Classify the type of SoundCloud URL:
    - 'track': single track URL (e.g. soundcloud.com/artist/track-name)
    - 'playlist': set/playlist URL (e.g. soundcloud.com/artist/sets/playlist-name)
    - 'user': user profile (e.g. soundcloud.com/artist)
    - 'unknown': invalid or unrecognized
    """
    if not validate_soundcloud_url(url):
        return 'unknown'
    
    cleaned = clean_url(url)
    parts = [p for p in cleaned.split('/') if p]
    
    if '/sets/' in cleaned:
        return 'playlist'
    elif len(parts) >= 4: # https://soundcloud.com/user/track
        return 'track'
    elif len(parts) == 3: # https://soundcloud.com/user
        return 'user'
    
    return 'track'

def sanitize_filename(name: str) -> str:
    """Sanitize string to be safe for filenames across OS platforms."""
    if not name:
        return "track"
    # Remove invalid filename characters
    cleaned = re.sub(r'[\\/*?:"<>|]', "", name)
    cleaned = cleaned.strip().strip('.')
    return cleaned if cleaned else "track"

def format_bytes(bytes_num: float) -> str:
    """Format bytes into readable string (e.g. 3.4 MB)."""
    if not bytes_num:
        return "0 B"
    for unit in ['B', 'KB', 'MB', 'GB']:
        if bytes_num < 1024.0:
            return f"{bytes_num:.1f} {unit}"
        bytes_num /= 1024.0
    return f"{bytes_num:.1f} TB"

def format_duration(seconds: float) -> str:
    """Format seconds into HH:MM:SS or MM:SS format."""
    if not seconds:
        return "00:00"
    seconds = int(seconds)
    mins, secs = divmod(seconds, 60)
    hours, mins = divmod(mins, 60)
    if hours > 0:
        return f"{hours:02d}:{mins:02d}:{secs:02d}"
    return f"{mins:02d}:{secs:02d}"
