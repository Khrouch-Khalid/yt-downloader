import http.server
import json
import os
import threading
import subprocess
import sys
import urllib.parse
import time
from pathlib import Path

# --- State ---
download_jobs = {}   # job_id -> job dict
job_counter = [0]
job_lock = threading.Lock()
download_history = []  # list of completed job summaries

STATIC_DIR = Path(__file__).parent / "static"
HISTORY_FILE = Path(__file__).parent / "history.json"


def new_job_id():
    with job_lock:
        job_counter[0] += 1
        return str(job_counter[0])


def load_history():
    global download_history
    if HISTORY_FILE.exists():
        try:
            download_history = json.loads(HISTORY_FILE.read_text(encoding="utf-8"))
        except:
            download_history = []


def save_history():
    try:
        HISTORY_FILE.write_text(json.dumps(download_history[-200:], ensure_ascii=False, indent=2), encoding="utf-8")
    except:
        pass


def has_ffmpeg():
    try:
        subprocess.run(["ffmpeg", "-version"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return True
    except FileNotFoundError:
        return False


def fetch_info(url):
    """Fetch playlist/video info without downloading. Returns list of video dicts."""
    cmd = [
        sys.executable, "-m", "yt_dlp",
        "--dump-json", "--flat-playlist",
        "--no-warnings", "--ignore-errors",
        url
    ]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30)
        videos = []
        for line in result.stdout.splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                data = json.loads(line)
                videos.append({
                    "id": data.get("id", ""),
                    "title": data.get("title", "Unknown"),
                    "duration": data.get("duration"),
                    "thumbnail": data.get("thumbnail") or data.get("thumbnails", [{}])[-1].get("url", "") if data.get("thumbnails") else "",
                    "url": data.get("url") or data.get("webpage_url") or f"https://www.youtube.com/watch?v={data.get('id','')}",
                    "filesize": data.get("filesize") or data.get("filesize_approx"),
                    "uploader": data.get("uploader") or data.get("channel", ""),
                })
            except:
                pass
        return videos
    except Exception as e:
        return []


def fmt_size(b):
    if b is None:
        return "?"
    if b < 1024:
        return f"{b} B"
    elif b < 1024**2:
        return f"{b/1024:.1f} KB"
    elif b < 1024**3:
        return f"{b/1024**2:.1f} MB"
    else:
        return f"{b/1024**3:.2f} GB"


def fmt_duration(secs):
    if not secs:
        return ""
    secs = int(secs)
    h, m, s = secs // 3600, (secs % 3600) // 60, secs % 60
    if h:
        return f"{h}:{m:02d}:{s:02d}"
    return f"{m}:{s:02d}"


def run_download(job_id, url, fmt, folder, audio_only, save_thumb, skip_indices):
    job = download_jobs[job_id]
    job["status"] = "running"
    job["log"] = []
    job["progress"] = 0
    job["done"] = 0
    job["cancelled"] = False

    os.makedirs(folder, exist_ok=True)
    ffmpeg = has_ffmpeg()

    if not ffmpeg:
        job["log"].append("⚠️ ffmpeg not found — using merged formats. Quality may be limited.")

    cmd = [sys.executable, "-m", "yt_dlp", "--newline", "--ignore-errors", "--no-abort-on-error"]

    if audio_only:
        if ffmpeg:
            cmd += ["-x", "--audio-format", "mp3", "--audio-quality", "0"]
        else:
            cmd += ["-f", "bestaudio"]
            job["log"].append("⚠️ No ffmpeg — audio saved as .m4a/.webm")
    else:
        if ffmpeg:
            if fmt == "best":
                cmd += ["-f", "bestvideo[ext=mp4]+bestaudio[ext=m4a]/bestvideo+bestaudio/best"]
            elif fmt == "720p":
                cmd += ["-f", "bestvideo[height<=720][ext=mp4]+bestaudio[ext=m4a]/bestvideo[height<=720]+bestaudio/best[height<=720]"]
            elif fmt == "480p":
                cmd += ["-f", "bestvideo[height<=480][ext=mp4]+bestaudio[ext=m4a]/bestvideo[height<=480]+bestaudio/best[height<=480]"]
            elif fmt == "360p":
                cmd += ["-f", "bestvideo[height<=360][ext=mp4]+bestaudio[ext=m4a]/bestvideo[height<=360]+bestaudio/best[height<=360]"]
            cmd += ["--merge-output-format", "mp4"]
        else:
            if fmt == "best":
                cmd += ["-f", "best[ext=mp4]/best"]
            elif fmt == "720p":
                cmd += ["-f", "best[height<=720][ext=mp4]/best[height<=720]/best"]
            elif fmt == "480p":
                cmd += ["-f", "best[height<=480][ext=mp4]/best[height<=480]/best"]
            elif fmt == "360p":
                cmd += ["-f", "best[height<=360][ext=mp4]/best[height<=360]/best"]

    if save_thumb:
        cmd += ["--write-thumbnail", "--convert-thumbnails", "jpg"]

    # Build a single --playlist-items argument with only the wanted indices
    if skip_indices:
        total = job.get("total_videos", 0)
        if total:
            wanted = sorted(set(range(1, total + 1)) - set(skip_indices))
            if wanted:
                cmd += ["--playlist-items", ",".join(str(i) for i in wanted)]
        else:
            # fallback: exclude syntax as a single comma-separated string
            cmd += ["--playlist-items", ",".join(f"!{i}" for i in sorted(skip_indices))]

    cmd += [
        "--output", os.path.join(folder, "%(playlist_title|Videos)s", "%(playlist_index)s - %(title)s.%(ext)s"),
        "--progress-template", "PROG:%(progress._percent_str)s|%(progress.total_bytes_estimate)s|%(progress.filename)s",
        "--retries", "3",
        "--fragment-retries", "3",
        url
    ]

    total_bytes_downloaded = 0

    try:
        proc = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
            encoding="utf-8",
            errors="replace"
        )
        job["pid"] = proc.pid

        for line in proc.stdout:
            # Check for cancellation
            if job.get("cancelled"):
                proc.terminate()
                break

            line = line.strip()
            if not line:
                continue

            if line.startswith("PROG:"):
                parts = line[5:].split("|", 2)
                pct_str = parts[0].strip().replace("%", "").strip()
                size_str = parts[1].strip() if len(parts) > 1 else ""
                fname = parts[2].strip() if len(parts) > 2 else ""
                try:
                    pct = float(pct_str)
                    job["progress"] = pct
                    if size_str and size_str != "NA" and size_str.isdigit():
                        job["current_size"] = fmt_size(int(size_str))
                    if fname:
                        short = os.path.basename(fname)
                        job["current_file"] = short
                except:
                    pass
            elif line.startswith("[download] Destination:"):
                fname = line.replace("[download] Destination:", "").strip()
                short = os.path.basename(fname)
                job["log"].append(f"💾 {short}")
                job["done"] = job.get("done", 0) + 1
            elif line.startswith("[Merger]") or "Merging formats" in line:
                job["log"].append("🔧 Merging video + audio...")
            elif line.startswith("[ExtractAudio]"):
                job["log"].append("🎵 Converting to audio...")
            elif line.startswith("[ThumbnailsConvertor]"):
                job["log"].append("🖼 Saving thumbnail...")
            elif "[youtube:playlist]" in line or "[youtube] Extracting" in line:
                job["log"].append(f"📋 {line}")
            elif "has already been downloaded" in line:
                short = os.path.basename(line.split("]")[-1].strip())
                job["log"].append(f"✔ Already exists: {short}")
            elif "unavailable" in line.lower() or "private" in line.lower():
                job["log"].append(f"⏭ Skipped: {line[:80]}")
            elif line.startswith("ERROR:") or "[error]" in line.lower():
                job["log"].append(f"⚠️ {line[:120]}")

            if len(job["log"]) > 300:
                job["log"] = job["log"][-300:]

        proc.wait()

        if job.get("cancelled"):
            job["status"] = "cancelled"
            job["log"].append("🚫 Download cancelled.")
        elif proc.returncode == 0 or job.get("done", 0) > 0:
            job["status"] = "done"
            job["progress"] = 100
            msg = f"✅ Done! {job.get('done',0)} file(s) saved to: {folder}"
            job["log"].append(msg)
            # Save to history
            download_history.append({
                "job_id": job_id,
                "url": job["url"],
                "folder": folder,
                "format": fmt,
                "audio_only": audio_only,
                "files_downloaded": job.get("done", 0),
                "timestamp": time.strftime("%Y-%m-%d %H:%M"),
            })
            save_history()
        else:
            job["status"] = "error"
            job["log"].append("❌ Download failed. See log above.")

    except FileNotFoundError:
        job["status"] = "error"
        job["log"].append(f"❌ yt-dlp not found. Run: {sys.executable} -m pip install yt-dlp")
    except Exception as e:
        job["status"] = "error"
        job["log"].append(f"❌ Error: {e}")


class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        pass

    def send_json(self, data, code=200):
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", len(body))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)

    def send_file(self, path):
        ext = Path(path).suffix.lower()
        types = {".html": "text/html", ".js": "application/javascript", ".css": "text/css"}
        ctype = types.get(ext, "text/plain")
        with open(path, "rb") as f:
            data = f.read()
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", len(data))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path

        if path in ("/", "/index.html"):
            self.send_file(STATIC_DIR / "index.html")

        elif path == "/api/status":
            qs = urllib.parse.parse_qs(parsed.query)
            job_id = qs.get("job_id", [None])[0]
            if job_id and job_id in download_jobs:
                self.send_json(download_jobs[job_id])
            else:
                self.send_json({"error": "not found"}, 404)

        elif path == "/api/history":
            self.send_json(list(reversed(download_history[-50:])))

        elif path == "/api/ping":
            self.send_json({"ok": True})

        elif path == "/api/open-folder":
            qs = urllib.parse.parse_qs(parsed.query)
            folder = qs.get("path", [""])[0]
            if not folder:
                self.send_json({"error": "No path provided"}, 400)
                return
            # Create the folder if it doesn't exist yet
            os.makedirs(folder, exist_ok=True)
            try:
                if sys.platform == "win32":
                    os.startfile(folder)
                elif sys.platform == "darwin":
                    subprocess.Popen(["open", folder])
                else:
                    subprocess.Popen(["xdg-open", folder])
                self.send_json({"ok": True})
            except Exception as e:
                self.send_json({"error": str(e)}, 500)

        else:
            self.send_response(404)
            self.end_headers()

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        length = int(self.headers.get("Content-Length", 0))
        body = json.loads(self.rfile.read(length)) if length else {}

        if path == "/api/preview":
            url = body.get("url", "").strip()
            if not url:
                self.send_json({"error": "URL required"}, 400)
                return
            videos = fetch_info(url)
            self.send_json({"videos": videos, "count": len(videos)})

        elif path == "/api/download":
            url = body.get("url", "").strip()
            fmt = body.get("format", "best")
            raw_folder = body.get("folder", "").strip()
            folder = raw_folder if raw_folder else os.path.join(os.path.expanduser("~"), "Downloads", "YT-Downloads")
            audio_only = body.get("audio_only", False)
            save_thumb = body.get("save_thumb", False)
            skip_indices = body.get("skip_indices", [])

            if not url:
                self.send_json({"error": "URL required"}, 400)
                return

            total_videos = body.get("total_videos", 0)
            job_id = new_job_id()
            download_jobs[job_id] = {
                "status": "starting",
                "progress": 0,
                "log": ["🔍 Starting download..."],
                "done": 0,
                "url": url,
                "folder": folder,
                "format": fmt,
                "audio_only": audio_only,
                "current_file": "",
                "current_size": "",
                "cancelled": False,
                "total_videos": total_videos,
            }

            t = threading.Thread(
                target=run_download,
                args=(job_id, url, fmt, folder, audio_only, save_thumb, skip_indices),
                daemon=True
            )
            t.start()
            self.send_json({"job_id": job_id})

        elif path == "/api/cancel":
            job_id = body.get("job_id", "")
            if job_id in download_jobs:
                download_jobs[job_id]["cancelled"] = True
                self.send_json({"ok": True})
            else:
                self.send_json({"error": "Job not found"}, 404)

        elif path == "/api/clear-history":
            download_history.clear()
            save_history()
            self.send_json({"ok": True})

        else:
            self.send_response(404)
            self.end_headers()

    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()


def main():
    PORT = 7821
    os.makedirs(STATIC_DIR, exist_ok=True)
    load_history()
    server = http.server.HTTPServer(("127.0.0.1", PORT), Handler)
    print(f"✅ YouTube Downloader running at http://127.0.0.1:{PORT}")
    print("   Open that URL in your browser. Press Ctrl+C to stop.")
    try:
        import webbrowser
        threading.Timer(0.5, lambda: webbrowser.open(f"http://127.0.0.1:{PORT}")).start()
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n👋 Server stopped.")


if __name__ == "__main__":
    main()
