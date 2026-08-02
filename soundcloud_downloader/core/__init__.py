"""
Core Downloader & Metadata Modules
"""
from .downloader import SoundCloudDownloader
from .metadata import embed_metadata
from .utils import validate_soundcloud_url, sanitize_filename

__all__ = ["SoundCloudDownloader", "embed_metadata", "validate_soundcloud_url", "sanitize_filename"]
