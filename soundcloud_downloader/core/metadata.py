"""
Metadata & Album Art tagger using Mutagen for MP3, M4A, FLAC, and WAV.
"""

import os
import logging
import requests
from typing import Optional, Dict, Any

try:
    from mutagen.easyid3 import EasyID3
    from mutagen.id3 import ID3, APIC, TIT2, TPE1, TALB, TDRC, TCON, ID3NoHeaderError
    from mutagen.mp4 import MP4, MP4Cover
    from mutagen.flac import FLAC, Picture
except ImportError:
    pass

logger = logging.getLogger(__name__)

def download_image_bytes(image_url: str) -> Optional[bytes]:
    """Download cover artwork image bytes from URL."""
    if not image_url:
        return None
    try:
        # Upgrade SoundCloud artwork URL resolution if possible (e.g. t500x500 for high-res)
        high_res_url = image_url.replace("-large.", "-t500x500.").replace("-small.", "-t500x500.")
        resp = requests.get(high_res_url, timeout=10)
        if resp.status_code == 200:
            return resp.content
        # Fallback to original image URL
        resp_orig = requests.get(image_url, timeout=10)
        if resp_orig.status_code == 200:
            return resp_orig.content
    except Exception as e:
        logger.warning(f"Failed to download artwork from {image_url}: {e}")
    return None


def embed_metadata(file_path: str, info: Dict[str, Any], cover_url: Optional[str] = None) -> bool:
    """
    Embed ID3/metadata tags and cover artwork into an audio file.
    
    :param file_path: Absolute path to the audio file
    :param info: Dictionary containing 'title', 'artist', 'album', 'upload_date', 'genre', etc.
    :param cover_url: URL for thumbnail cover image
    :return: True if successfully tagged, False otherwise
    """
    if not os.path.exists(file_path):
        return False

    title = info.get("title") or "Unknown Title"
    artist = info.get("artist") or info.get("uploader") or "Unknown Artist"
    album = info.get("album") or info.get("playlist_title") or "SoundCloud Single"
    genre = info.get("genre") or "SoundCloud"
    upload_date = info.get("upload_date") or "" # Format YYYYMMDD
    year = upload_date[:4] if len(upload_date) >= 4 else ""
    
    ext = os.path.splitext(file_path)[1].lower()
    artwork_bytes = download_image_bytes(cover_url or info.get("thumbnail"))

    try:
        if ext == ".mp3":
            _tag_mp3(file_path, title, artist, album, year, genre, artwork_bytes)
        elif ext in [".m4a", ".mp4"]:
            _tag_m4a(file_path, title, artist, album, year, genre, artwork_bytes)
        elif ext == ".flac":
            _tag_flac(file_path, title, artist, album, year, genre, artwork_bytes)
        return True
    except Exception as e:
        logger.error(f"Metadata embedding error for {file_path}: {e}")
        return False


def _tag_mp3(file_path: str, title: str, artist: str, album: str, year: str, genre: str, image_bytes: Optional[bytes]):
    try:
        audio = ID3(file_path)
    except ID3NoHeaderError:
        audio = ID3()

    audio.add(TIT2(encoding=3, text=title))
    audio.add(TPE1(encoding=3, text=artist))
    audio.add(TALB(encoding=3, text=album))
    if year:
        audio.add(TDRC(encoding=3, text=year))
    if genre:
        audio.add(TCON(encoding=3, text=genre))

    if image_bytes:
        audio.add(APIC(
            encoding=3,
            mime='image/jpeg',
            type=3,  # Front cover
            desc='Cover',
            data=image_bytes
        ))
    audio.save(file_path)


def _tag_m4a(file_path: str, title: str, artist: str, album: str, year: str, genre: str, image_bytes: Optional[bytes]):
    audio = MP4(file_path)
    audio["\xa9nam"] = [title]
    audio["\xa9ART"] = [artist]
    audio["\xa9alb"] = [album]
    if year:
        audio["\xa9day"] = [year]
    if genre:
        audio["\xa9gen"] = [genre]
    if image_bytes:
        audio["covr"] = [MP4Cover(image_bytes, imageformat=MP4Cover.FORMAT_JPEG)]
    audio.save()


def _tag_flac(file_path: str, title: str, artist: str, album: str, year: str, genre: str, image_bytes: Optional[bytes]):
    audio = FLAC(file_path)
    audio["title"] = title
    audio["artist"] = artist
    audio["album"] = album
    if year:
        audio["date"] = year
    if genre:
        audio["genre"] = genre
    if image_bytes:
        pic = Picture()
        pic.type = 3
        pic.mime = "image/jpeg"
        pic.desc = "Cover"
        pic.data = image_bytes
        audio.add_picture(pic)
    audio.save()
