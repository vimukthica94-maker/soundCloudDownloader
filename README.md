<<<<<<< HEAD
# soundCloudDownloader
This sound cloud audio downloader 
=======
# ♫ SoundCloud Audio Downloader

A feature-rich, high-performance Python application to download SoundCloud tracks, playlists, sets, and artist profile uploads in high quality with ID3 metadata tagging, cover artwork embedding, and dual user interfaces (**CLI** & **Web UI**).

---

## 📖 How It Works

The application operates as a multi-stage pipeline combining URL resolution, media extraction, audio transcoding, and ID3 metadata tagging:

```
                  ┌──────────────────────────────────────────────┐
                  │          Paste SoundCloud Link               │
                  └──────────────────────┬───────────────────────┘
                                         │
                                         ▼
                  ┌──────────────────────────────────────────────┐
                  │ 1. URL Cleaner & Validator (utils.py)        │
                  │   Strips tracking params (?si=..., utm=...)  │
                  └──────────────────────┬───────────────────────┘
                                         │
                                         ▼
                  ┌──────────────────────────────────────────────┐
                  │ 2. Metadata Inspector (yt-dlp)               │
                  │   Fetches Title, Artist, Thumbnail, Duration │
                  └──────────────────────┬───────────────────────┘
                                         │
                                         ▼
                  ┌──────────────────────────────────────────────┐
                  │ 3. Audio Transcoder (FFmpeg)                 │
                  │   Converts stream to MP3, WAV, FLAC, M4A     │
                  └──────────────────────┬───────────────────────┘
                                         │
                                         ▼
                  ┌──────────────────────────────────────────────┐
                  │ 4. ID3 Tagger & Art Embedder (mutagen)       │
                  │   Embeds Title, Artist, Album & Cover Art    │
                  └──────────────────────┬───────────────────────┘
                                         │
                                         ▼
                  ┌──────────────────────────────────────────────┐
                  │ 5. Saved Audio File (./downloads/)           │
                  └──────────────────────────────────────────────┘
```

### Detailed Breakdown of Components:
1. **URL Sanitizer (`soundcloud_downloader/core/utils.py`)**:
   - Validates SoundCloud URL structure (tracks, sets, user profiles).
   - Automatically strips tracking parameter bloat like `?si=097e0c...` and `&utm_source=clipboard`.
2. **Download Engine (`soundcloud_downloader/core/downloader.py`)**:
   - Uses `yt-dlp` to fetch audio streams from SoundCloud servers.
   - Invokes `ffmpeg` post-processing to extract pure audio and encode it to your requested bitrate (up to 320 kbps).
3. **Metadata & Album Art Tagger (`soundcloud_downloader/core/metadata.py`)**:
   - Uses `mutagen` to inspect and embed ID3v2 tags directly into audio files (`TIT2` Title, `TPE1` Artist, `TALB` Album, `TCON` Genre).
   - Automatically downloads the highest resolution cover art thumbnail (`t500x500`) and embeds it as an `APIC` front cover frame into the audio file.
4. **Auto Virtualenv Redirection (`main.py`)**:
   - Automatically detects if the application is executed via system Python and seamlessly switches to the project's virtual environment (`./venv`) so you never get missing dependency errors.

---

## 🛠 Prerequisites & Installation

### 1. Requirements
- **Python**: 3.9 or higher installed.
- **FFmpeg**: Required for audio transcoding and metadata tagging.
  - **macOS**: `brew install ffmpeg`
  - **Ubuntu / Debian**: `sudo apt install ffmpeg`
  - **Arch Linux**: `sudo pacman -S ffmpeg`

### 2. Setup Virtual Environment
In your terminal, navigate to the project directory:

```bash
cd /Users/vimukthi/anty

# Create Python virtual environment
python3 -m venv venv

# Install dependencies into virtualenv
./venv/bin/pip install -r requirements.txt
```

---

## 🚀 How to Download (Usage Guide)

You can download SoundCloud audio using **3 different methods**:

---

### Method 1: Modern Web Application (Recommended)

The Web UI provides a glassmorphic dashboard to paste links, preview cover artwork, select audio formats, and download tracks directly in your browser.

#### Step 1: Launch Web Server
Run the following command in your terminal:
```bash
python3 main.py --web
```

#### Step 2: Open Web Interface
Open your browser and navigate to:
```
http://localhost:8000
```

#### Step 3: Download Audio
1. Paste any SoundCloud link (Track, Playlist, or Artist) into the URL bar.
2. Click **Inspect Link** to preview track details, duration, and cover art.
3. Select your target **Audio Format** (`MP3`, `WAV`, `FLAC`, `M4A`, `OPUS`) and **Bitrate** (`320 kbps`).
4. Click **Download Audio**. Once processing finishes, click **Save File 💾** to save your audio.

---

### Method 2: Command Line Interface (CLI)

#### Option A: Direct Command Download
Download a track instantly with command flags:

```bash
# Download track as 320kbps MP3 (default)
python3 main.py -u "https://soundcloud.com/artist/track-name"

# Download a playlist as WAV audio format
python3 main.py -u "https://soundcloud.com/artist/sets/playlist-name" -f wav

# Download track as 320kbps MP3 to custom directory
python3 main.py -u "https://soundcloud.com/artist/track-name" -f mp3 -q 320 -o ./my_music
```

#### Option B: Interactive Terminal Wizard
Launch the step-by-step interactive CLI wizard:

```bash
python3 main.py
```
1. Paste your SoundCloud URL when prompted.
2. View the formatted metadata table.
3. Select your audio format (`mp3`, `wav`, `flac`, etc.) using arrow keys.
4. Select audio quality (`320`, `256`, `128`, `best`).
5. Confirm download destination directory.

#### Option C: Batch Download from Text File
Create a text file (e.g. `links.txt`) with one SoundCloud URL per line:

```text
https://soundcloud.com/artist/track-1
https://soundcloud.com/artist/track-2
https://soundcloud.com/artist/sets/my-playlist
```

Then run:
```bash
python3 main.py -b links.txt -f mp3 -q 320
```

---

### Method 3: Python Code SDK

You can also import and use `SoundCloudDownloader` inside your own Python scripts:

```python
from soundcloud_downloader.core import SoundCloudDownloader

# Initialize downloader (downloads save to ./downloads by default)
downloader = SoundCloudDownloader(output_dir="./downloads")

# 1. Fetch metadata preview without downloading
url = "https://soundcloud.com/nocopyrightsounds/roy-knox-falling-4-u-ncs"
info = downloader.fetch_info(url)
print(f"Title: {info['title']}")
print(f"Artist: {info['artist']}")
print(f"Duration: {info['duration_formatted']}")

# 2. Execute audio download & metadata tagging
result = downloader.download(
    url=url,
    audio_format="mp3",
    audio_quality="320"
)

print(f"Downloaded audio files: {result['downloaded_files']}")
```

---

## 🔗 Supported SoundCloud Links

| Link Type | Example URL Structure | Action Taken |
| :--- | :--- | :--- |
| **Single Track** | `https://soundcloud.com/artist/track-title` | Downloads single track, tags ID3 & cover art |
| **Playlist / Set** | `https://soundcloud.com/artist/sets/playlist-name` | Batch downloads all tracks in set |
| **Artist Profile** | `https://soundcloud.com/artist-name` | Downloads all public uploads by artist |

---

## ❓ Frequently Asked Questions (FAQ)

#### Q: Where are downloaded files saved?
By default, audio files are saved in the project's **`./downloads/`** directory. You can specify a custom output path using the `-o` or `--output` flag in CLI mode or choosing a path in Python SDK mode.

#### Q: How do I fix `ModuleNotFoundError: No module named 'uvicorn'`?
Run `python3 main.py --web` instead of `python main.py`. `main.py` has built-in auto-redirection that automatically switches execution to `./venv/bin/python`.

#### Q: How do I exit `dquote>` in terminal?
If you see `dquote>` in your terminal after pasting a link, press **`Ctrl + C`** to clear the prompt. This occurs when double quotes are not closed when pasting multiline text into zsh.

---

## 📁 Project Architecture

```
/Users/vimukthi/anty/
├── soundcloud_downloader/
│   ├── core/
│   │   ├── downloader.py   # Core yt-dlp & ffmpeg downloader engine
│   │   ├── metadata.py     # Mutagen ID3 & cover art tagger
│   │   └── utils.py        # URL cleaner, sanitizer & formatters
│   ├── cli/
│   │   └── main.py         # Rich terminal interactive wizard
│   └── web/
│       ├── app.py          # FastAPI server with background job manager
│       └── static/
│           ├── index.html  # Glassmorphic Web UI HTML
│           ├── styles.css  # Dark aesthetic design system
│           └── app.js      # Frontend controller & live progress poller
├── downloads/              # Default audio output folder
├── main.py                 # Primary entrypoint launcher
├── requirements.txt        # Python package dependencies
└── README.md               # Documentation guide
```
>>>>>>> 6a7ffad (soundCloudDownloader)
