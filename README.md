<div align="center">

# 🎬 YouTube Playlist Downloader

A clean, modern desktop tool to download YouTube videos and playlists — built with Python and a browser-based UI.

![Python](https://img.shields.io/badge/Python-3.8+-3776AB?style=flat&logo=python&logoColor=white)
![yt-dlp](https://img.shields.io/badge/yt--dlp-latest-FF0000?style=flat)
![License](https://img.shields.io/badge/License-MIT-green?style=flat)
![Platform](https://img.shields.io/badge/Platform-Windows-0078D6?style=flat&logo=windows)

</div>

---

## ✨ Features

- 🎬 **Download full playlists or single videos** — paste any YouTube URL and go
- 🔍 **Playlist preview** — see all videos with thumbnails, duration & file size before downloading. Pick exactly which videos you want
- 📁 **Auto folder per playlist** — each playlist gets its own subfolder named after the playlist title
- 🎚 **Quality selector** — Best (4K), 720p, 480p, or 360p
- 🎵 **Audio-only mode** — extract MP3 audio, skip the video
- 🖼 **Save thumbnails** — download cover images (.jpg) alongside each video
- 🚫 **Cancel downloads** — stop any download mid-way
- 🕓 **Download history** — full log of past downloads with one-click re-download
- 📂 **Open folder button** — jump straight to your files in Explorer after download
- ⚡ **Auto-merges video + audio** — uses ffmpeg for best quality MP4 output
- 🔁 **Auto-retries** — skips unavailable/private videos, retries failed ones

---

## 🖥 Preview

> The app runs locally in your browser — no internet needed to use the UI, only to download videos.

```
┌─────────────────────────────────────────────────────┐
│  🎬 YouTube Downloader          ⬇ Downloads  🕓 History │
├──────────────────┬──────────────────────────────────┤
│  Paste URL       │  Active Downloads                │
│  Preview         │                                  │
│  Quality         │  ✅ My Playlist (12 files)       │
│  Audio toggle    │  ⬇ Tutorial Series (3/8)...      │
│  Save folder     │                                  │
│  [Download]      │                                  │
└──────────────────┴──────────────────────────────────┘
```

---

## 🚀 Quick Start

### Prerequisites

| Tool | Required | Install |
|------|----------|---------|
| Python 3.8+ | ✅ Yes | [python.org](https://www.python.org/downloads/) |
| yt-dlp | ✅ Yes | Auto-installed by START.bat |
| ffmpeg | ⭐ Recommended | Auto-installed via winget, or [manually](https://www.gyan.dev/ffmpeg/builds/) |

> ⚠️ When installing Python, make sure to check **"Add Python to PATH"**

### Installation

```bash
# 1. Clone the repo
git clone https://github.com/YOUR_USERNAME/yt-downloader.git
cd yt-downloader

# 2. Install dependencies
pip install -r requirements.txt

# 3. Run
python server.py
```

### Windows (easiest)

Just double-click **`START.bat`** — it handles everything automatically:
- Checks Python is installed
- Installs yt-dlp if missing
- Tries to install ffmpeg via winget
- Opens the app in your browser

---

## 📖 How to Use

1. **Start the app** — double-click `START.bat` or run `python server.py`
2. **Paste a URL** — YouTube playlist or single video
3. *(Optional)* **Preview** — click "Preview playlist" to see all videos, uncheck any you want to skip
4. **Choose quality** — Best / 720p / 480p / 360p
5. **Toggle options** — Audio only, Save thumbnails
6. **Set folder** — or leave blank for default (`Downloads\YT-Downloads`)
7. **Click Download** — watch live progress in the dashboard

---

## 📁 Project Structure

```
yt-downloader/
├── server.py          # Python backend (HTTP server + yt-dlp integration)
├── static/
│   └── index.html     # Frontend UI (vanilla JS, no frameworks)
├── START.bat          # Windows one-click launcher
├── requirements.txt   # Python dependencies
└── README.md
```

---

## 🛠 Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend | Python 3 (stdlib `http.server`) |
| Downloader | [yt-dlp](https://github.com/yt-dlp/yt-dlp) |
| Video merging | [ffmpeg](https://ffmpeg.org/) |
| Frontend | Vanilla HTML + CSS + JavaScript |
| Fonts | Inter, JetBrains Mono (Google Fonts) |

No frameworks. No npm. No Docker. Just Python and a browser.

---

## ⚙️ Configuration

| Setting | Default | Description |
|---------|---------|-------------|
| Port | `7821` | Change `PORT` in `server.py` |
| Default folder | `~/Downloads/YT-Downloads` | Set in the UI or change default in `server.py` |
| History size | Last 200 entries | Saved in `history.json` |

---

## 📝 Notes

- Downloads happen on **your machine** — files go directly to your PC
- The server only listens on `127.0.0.1` (localhost) — not accessible from outside your network
- yt-dlp may need occasional updates: `pip install -U yt-dlp`
- ffmpeg is needed to merge 4K/1080p video + audio streams into a single MP4

---

## 📄 License

MIT License — free to use, modify, and share.

---

<div align="center">
Made with ❤️ | Built as a portfolio project
</div>
