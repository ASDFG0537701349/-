import json
import os
import re
import shutil
import signal
import subprocess
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from urllib.parse import parse_qs, quote_plus, urlparse

APP_NAME = "YouTube Playlist Downloader"
PREFS_PATH = Path.home() / ".yt_playlist_downloader_prefs.json"

DEFAULT_PREFS = {
    "default_output_dir": str(Path.home() / "Downloads"),
    "source_type": "playlist",
    "default_mode": "video",
    "video_quality": "1080p",
    "video_container": "mp4",
    "audio_quality": "320",
    "audio_format": "mp3",
    "download_archive": True,
    "embed_metadata": True,
    "embed_cover_art": True,
    "verbose_logs": False,
    "use_accelerator": True,
    "parallel_parts": "8",
    "speed_limit_mbps": "0",
    "separate_playlist_folder": True,
    "keep_exact_title": True,
}

VIDEO_QUALITY_TO_FORMAT = {
    "Best": "bv*+ba/b",
    "1080p": "bestvideo[height<=1080]+bestaudio/best[height<=1080]",
    "720p": "bestvideo[height<=720]+bestaudio/best[height<=720]",
    "480p": "bestvideo[height<=480]+bestaudio/best[height<=480]",
}

AUDIO_QUALITY_TO_FLAG = {
    "320": "0",
    "192": "4",
    "128": "6",
}


class DownloaderApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title(f"{APP_NAME} (macOS)")
        self.root.geometry("1040x760")
        self.root.minsize(900, 660)

        self.prefs = self.load_prefs()
        self.downloading = False
        self.cancel_requested = False
        self.current_process = None
        self.total_items = 0
        self.current_item = 0
        self.current_item_percent = 0.0
        self.search_process = None
        self.search_results = []

        self.url_var = tk.StringVar()
        self.output_var = tk.StringVar(value=self.prefs["default_output_dir"])
        self.source_type_var = tk.StringVar(value=self.prefs["source_type"])
        self.mode_var = tk.StringVar(value=self.prefs["default_mode"])
        self.video_quality_var = tk.StringVar(value=self.prefs["video_quality"])
        self.video_container_var = tk.StringVar(value=self.prefs["video_container"])
        self.audio_quality_var = tk.StringVar(value=self.prefs["audio_quality"])
        self.audio_format_var = tk.StringVar(value=self.prefs["audio_format"])
        self.archive_var = tk.BooleanVar(value=self.prefs["download_archive"])
        self.metadata_var = tk.BooleanVar(value=self.prefs["embed_metadata"])
        self.cover_var = tk.BooleanVar(value=self.prefs["embed_cover_art"])
        self.verbose_log_var = tk.BooleanVar(value=self.prefs["verbose_logs"])
        self.use_accel_var = tk.BooleanVar(value=self.prefs["use_accelerator"])
        self.parallel_parts_var = tk.StringVar(value=self.prefs["parallel_parts"])
        self.speed_limit_var = tk.StringVar(value=self.prefs["speed_limit_mbps"])
        self.separate_playlist_var = tk.BooleanVar(value=self.prefs["separate_playlist_folder"])
        self.exact_title_var = tk.BooleanVar(value=self.prefs["keep_exact_title"])

        self.pref_default_dir_var = tk.StringVar(value=self.prefs["default_output_dir"])
        self.pref_default_mode_var = tk.StringVar(value=self.prefs["default_mode"])

        self.search_query_var = tk.StringVar()
        self.search_playlist_only_var = tk.BooleanVar(value=True)
        self.search_status_var = tk.StringVar(value="הקלד חיפוש ולחץ חפש")

        self._setup_style()
        self._build_ui()
        self._sync_mode_fields()
        self._sync_source_fields()

    def _setup_style(self):
        self.root.configure(bg="#F6F8FF")
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass

        style.configure("Root.TFrame", background="#F6F8FF")
        style.configure("Card.TLabelframe", background="#FFFFFF", borderwidth=1, relief="solid", padding=14)
        style.configure("Card.TLabelframe.Label", font=("SF Pro Text", 12, "bold"), foreground="#1A237E")
        style.configure("TLabel", background="#F6F8FF", foreground="#1F2937", font=("SF Pro Text", 11))
        style.configure("Title.TLabel", font=("SF Pro Display", 26, "bold"), foreground="#0B57D0", background="#F6F8FF")
        style.configure("SubTitle.TLabel", font=("SF Pro Text", 11), foreground="#475569", background="#F6F8FF")
        style.configure("Primary.TButton", font=("SF Pro Text", 11, "bold"), padding=(14, 8))
        style.configure("TButton", font=("SF Pro Text", 11), padding=(10, 7))
        style.configure("TCheckbutton", background="#FFFFFF", font=("SF Pro Text", 10))
        style.configure("TRadiobutton", background="#FFFFFF", font=("SF Pro Text", 10))
        style.configure("TNotebook", background="#F6F8FF", borderwidth=0)
        style.configure("TNotebook.Tab", font=("SF Pro Text", 11, "bold"), padding=(14, 8))

    def _build_ui(self):
        shell = ttk.Frame(self.root, padding=16, style="Root.TFrame")
        shell.pack(fill="both", expand=True)

        header = ttk.Frame(shell, style="Root.TFrame")
        header.pack(fill="x", pady=(0, 12))

        ttk.Label(header, text="YouTube Playlist Studio", style="Title.TLabel").pack(anchor="w")
        ttk.Label(
            header,
            text="Material-like UI, הורדת פלייליסט או שיר בודד, בחירת פורמטים ומהירות",
            style="SubTitle.TLabel",
        ).pack(anchor="w", pady=(3, 0))

        self.tabs = ttk.Notebook(shell)
        self.tabs.pack(fill="both", expand=True)

        self.download_tab = ttk.Frame(self.tabs, padding=12, style="Root.TFrame")
        self.search_tab = ttk.Frame(self.tabs, padding=12, style="Root.TFrame")
        self.settings_tab = ttk.Frame(self.tabs, padding=12, style="Root.TFrame")
        self.tabs.add(self.download_tab, text="הורדה")
        self.tabs.add(self.search_tab, text="חיפוש")
        self.tabs.add(self.settings_tab, text="העדפות")

        self._build_download_tab()
        self._build_search_tab()
        self._build_settings_tab()

    def _build_download_tab(self):
        source_card = ttk.LabelFrame(self.download_tab, text="מקור ויעד", style="Card.TLabelframe")
        source_card.pack(fill="x", pady=(0, 10))

        source_type_row = ttk.Frame(source_card)
        source_type_row.pack(fill="x", pady=(0, 8))
        ttk.Label(source_type_row, text="סוג הורדה:", width=14).pack(side="left")
        ttk.Radiobutton(
            source_type_row,
            text="פלייליסט",
            value="playlist",
            variable=self.source_type_var,
            command=self._sync_source_fields,
        ).pack(side="left")
        ttk.Radiobutton(
            source_type_row,
            text="שיר בודד",
            value="single",
            variable=self.source_type_var,
            command=self._sync_source_fields,
        ).pack(side="left", padx=12)

        url_row = ttk.Frame(source_card)
        url_row.pack(fill="x", pady=(4, 8))
        ttk.Label(url_row, text="קישור:", width=14).pack(side="left")
        ttk.Entry(url_row, textvariable=self.url_var).pack(side="left", fill="x", expand=True)
        ttk.Button(url_row, text="הדבק", command=self.paste_from_clipboard).pack(side="left", padx=(8, 0))
        ttk.Button(url_row, text="נקה", command=lambda: self.url_var.set("")).pack(side="left", padx=(6, 0))

        out_row = ttk.Frame(source_card)
        out_row.pack(fill="x", pady=(0, 4))
        ttk.Label(out_row, text="תיקיית יעד:", width=14).pack(side="left")
        ttk.Entry(out_row, textvariable=self.output_var).pack(side="left", fill="x", expand=True)
        ttk.Button(out_row, text="בחר", command=self.choose_output_dir).pack(side="left", padx=(8, 0))

        self.playlist_opts_row = ttk.Frame(source_card)
        self.playlist_opts_row.pack(fill="x", pady=(4, 2))
        ttk.Checkbutton(
            self.playlist_opts_row,
            text="כל פלייליסט בתיקייה נפרדת",
            variable=self.separate_playlist_var,
        ).pack(side="left")

        mode_card = ttk.LabelFrame(self.download_tab, text="פורמט ואיכות", style="Card.TLabelframe")
        mode_card.pack(fill="x", pady=(0, 10))

        mode_row = ttk.Frame(mode_card)
        mode_row.pack(fill="x", pady=(2, 8))
        ttk.Label(mode_row, text="מצב:", width=14).pack(side="left")
        ttk.Radiobutton(mode_row, text="וידאו", value="video", variable=self.mode_var, command=self._sync_mode_fields).pack(side="left")
        ttk.Radiobutton(mode_row, text="אודיו בלבד", value="audio", variable=self.mode_var, command=self._sync_mode_fields).pack(side="left", padx=12)

        video_row = ttk.Frame(mode_card)
        video_row.pack(fill="x", pady=(0, 6))
        ttk.Label(video_row, text="איכות וידאו:", width=14).pack(side="left")
        self.video_quality_combo = ttk.Combobox(
            video_row,
            textvariable=self.video_quality_var,
            values=["Best", "1080p", "720p", "480p"],
            width=12,
            state="readonly",
        )
        self.video_quality_combo.pack(side="left")
        ttk.Label(video_row, text="פורמט וידאו:", width=12).pack(side="left", padx=(14, 4))
        self.video_format_combo = ttk.Combobox(
            video_row,
            textvariable=self.video_container_var,
            values=["mp4", "mkv", "webm", "auto"],
            width=10,
            state="readonly",
        )
        self.video_format_combo.pack(side="left")

        audio_row = ttk.Frame(mode_card)
        audio_row.pack(fill="x", pady=(0, 6))
        ttk.Label(audio_row, text="איכות אודיו:", width=14).pack(side="left")
        self.audio_quality_combo = ttk.Combobox(
            audio_row,
            textvariable=self.audio_quality_var,
            values=["320", "192", "128"],
            width=12,
            state="readonly",
        )
        self.audio_quality_combo.pack(side="left")

        ttk.Label(audio_row, text="פורמט אודיו:", width=12).pack(side="left", padx=(14, 4))
        self.audio_format_combo = ttk.Combobox(
            audio_row,
            textvariable=self.audio_format_var,
            values=["mp3", "m4a", "wav", "flac"],
            width=10,
            state="readonly",
        )
        self.audio_format_combo.pack(side="left")

        extras_row = ttk.Frame(mode_card)
        extras_row.pack(fill="x", pady=(4, 2))
        ttk.Checkbutton(extras_row, text="שמור שם שיר מדויק", variable=self.exact_title_var).pack(side="left")
        ttk.Checkbutton(extras_row, text="Embed metadata", variable=self.metadata_var).pack(side="left", padx=10)
        ttk.Checkbutton(extras_row, text="הטמע תמונת עטיפה באודיו", variable=self.cover_var).pack(side="left")

        speed_card = ttk.LabelFrame(self.download_tab, text="מהירות והאצה", style="Card.TLabelframe")
        speed_card.pack(fill="x", pady=(0, 10))

        speed_row = ttk.Frame(speed_card)
        speed_row.pack(fill="x", pady=(2, 6))
        ttk.Checkbutton(speed_row, text="האצה עם aria2c (חיבורים מקבילים)", variable=self.use_accel_var).pack(side="left")

        speed_row2 = ttk.Frame(speed_card)
        speed_row2.pack(fill="x", pady=(2, 2))
        ttk.Label(speed_row2, text="מספר חלקים:", width=14).pack(side="left")
        ttk.Combobox(
            speed_row2,
            textvariable=self.parallel_parts_var,
            values=["1", "4", "8", "12", "16"],
            state="readonly",
            width=8,
        ).pack(side="left")
        ttk.Label(speed_row2, text="הגבלת מהירות MB/s (0=ללא):", width=28).pack(side="left", padx=(12, 4))
        ttk.Entry(speed_row2, textvariable=self.speed_limit_var, width=8).pack(side="left")
        ttk.Checkbutton(speed_row2, text="מניעת הורדות כפולות (archive)", variable=self.archive_var).pack(side="left", padx=(14, 0))

        action_row = ttk.Frame(self.download_tab, style="Root.TFrame")
        action_row.pack(fill="x", pady=(0, 8))

        self.start_btn = ttk.Button(action_row, text="התחל הורדה", style="Primary.TButton", command=self.start_download)
        self.start_btn.pack(side="left")

        self.stop_btn = ttk.Button(action_row, text="עצור", command=self.stop_download, state="disabled")
        self.stop_btn.pack(side="left", padx=(8, 0))

        self.status_label = ttk.Label(action_row, text="מוכן")
        self.status_label.pack(side="left", padx=(12, 0))

        ttk.Button(action_row, text="פתח תיקייה", command=self.open_output_folder).pack(side="right")

        self.progress = ttk.Progressbar(self.download_tab, mode="determinate", maximum=100)
        self.progress.pack(fill="x", pady=(0, 6))

        self.progress_label = ttk.Label(self.download_tab, text="0.0%")
        self.progress_label.pack(anchor="w", pady=(0, 10))

        log_card = ttk.LabelFrame(self.download_tab, text="יומן", style="Card.TLabelframe")
        log_card.pack(fill="both", expand=True)

        self.log = tk.Text(log_card, height=12, wrap="word", relief="flat", padx=10, pady=10, bg="#FFFFFF")
        self.log.pack(fill="both", expand=True)
        self.log.configure(state="disabled")

    def _build_search_tab(self):
        search_card = ttk.LabelFrame(self.search_tab, text="חיפוש יוטיוב", style="Card.TLabelframe")
        search_card.pack(fill="x", pady=(0, 10))

        row = ttk.Frame(search_card)
        row.pack(fill="x", pady=(4, 6))
        ttk.Label(row, text="חיפוש:", width=10).pack(side="left")
        ttk.Entry(row, textvariable=self.search_query_var).pack(side="left", fill="x", expand=True)
        ttk.Checkbutton(row, text="תוצאות פלייליסט", variable=self.search_playlist_only_var).pack(side="left", padx=(10, 4))
        self.search_btn = ttk.Button(row, text="חפש", command=self.start_search)
        self.search_btn.pack(side="left")

        ttk.Label(search_card, textvariable=self.search_status_var).pack(anchor="w")

        results_card = ttk.LabelFrame(self.search_tab, text="תוצאות", style="Card.TLabelframe")
        results_card.pack(fill="both", expand=True)

        list_wrap = ttk.Frame(results_card)
        list_wrap.pack(fill="both", expand=True)

        self.results_list = tk.Listbox(list_wrap, height=16, bg="#FFFFFF", relief="flat")
        self.results_list.pack(side="left", fill="both", expand=True)

        scrollbar = ttk.Scrollbar(list_wrap, orient="vertical", command=self.results_list.yview)
        scrollbar.pack(side="right", fill="y")
        self.results_list.configure(yscrollcommand=scrollbar.set)

        actions = ttk.Frame(results_card)
        actions.pack(fill="x", pady=(8, 0))
        ttk.Button(actions, text="השתמש בקישור מסומן", command=self.use_selected_result).pack(side="left")
        ttk.Button(actions, text="העתק קישור מסומן", command=self.copy_selected_result).pack(side="left", padx=(8, 0))

    def _build_settings_tab(self):
        default_card = ttk.LabelFrame(self.settings_tab, text="ברירות מחדל", style="Card.TLabelframe")
        default_card.pack(fill="x", pady=(0, 10))

        path_row = ttk.Frame(default_card)
        path_row.pack(fill="x", pady=(4, 8))
        ttk.Label(path_row, text="תיקיית יעד ברירת מחדל:", width=22).pack(side="left")
        ttk.Entry(path_row, textvariable=self.pref_default_dir_var).pack(side="left", fill="x", expand=True)
        ttk.Button(path_row, text="בחר", command=self.choose_default_dir).pack(side="left", padx=(8, 0))

        mode_row = ttk.Frame(default_card)
        mode_row.pack(fill="x", pady=(0, 6))
        ttk.Label(mode_row, text="מצב ברירת מחדל:", width=22).pack(side="left")
        ttk.Radiobutton(mode_row, text="וידאו", value="video", variable=self.pref_default_mode_var).pack(side="left")
        ttk.Radiobutton(mode_row, text="אודיו", value="audio", variable=self.pref_default_mode_var).pack(side="left", padx=10)

        ttk.Checkbutton(default_card, text="הצג לוג מפורט בזמן אמת", variable=self.verbose_log_var).pack(anchor="w", pady=(2, 2))
        ttk.Button(default_card, text="שמור העדפות", style="Primary.TButton", command=self.save_preferences).pack(anchor="w", pady=(4, 2))

        hints_card = ttk.LabelFrame(self.settings_tab, text="טיפים", style="Card.TLabelframe")
        hints_card.pack(fill="x")
        tips = (
            "• לאצה מיטבית: brew install aria2\n"
            "• תמונת עטיפה באודיו דורשת ffmpeg\n"
            "• חלוקה לחיבורים לא מורידה איכות"
        )
        ttk.Label(hints_card, text=tips, justify="left", background="#FFFFFF").pack(anchor="w")

    def _sync_mode_fields(self):
        is_video = self.mode_var.get() == "video"
        self.video_quality_combo.configure(state="readonly" if is_video else "disabled")
        self.video_format_combo.configure(state="readonly" if is_video else "disabled")
        self.audio_quality_combo.configure(state="disabled" if is_video else "readonly")
        self.audio_format_combo.configure(state="disabled" if is_video else "readonly")

    def _sync_source_fields(self):
        is_playlist = self.source_type_var.get() == "playlist"
        state = "normal" if is_playlist else "disabled"
        for child in self.playlist_opts_row.winfo_children():
            child.configure(state=state)

    def paste_from_clipboard(self):
        try:
            text = self.root.clipboard_get().strip()
            if text:
                self.url_var.set(text)
        except Exception:
            messagebox.showerror("שגיאה", "לא הצלחתי לקרוא מהלוח")

    def choose_output_dir(self):
        selected = filedialog.askdirectory(initialdir=self.output_var.get() or str(Path.home()))
        if selected:
            self.output_var.set(selected)

    def choose_default_dir(self):
        selected = filedialog.askdirectory(initialdir=self.pref_default_dir_var.get() or str(Path.home()))
        if selected:
            self.pref_default_dir_var.set(selected)

    def open_output_folder(self):
        out_dir = self.output_var.get().strip()
        if out_dir and os.path.isdir(out_dir):
            try:
                subprocess.Popen(["open", out_dir])
            except Exception as exc:
                messagebox.showerror("שגיאה", f"לא הצלחתי לפתוח תיקייה: {exc}")

    def append_log(self, text: str):
        self.log.configure(state="normal")
        self.log.insert("end", text + "\n")
        self.log.see("end")
        self.log.configure(state="disabled")

    def set_status(self, text: str):
        self.status_label.configure(text=text)

    def set_progress(self, value: float, label_text: str):
        safe_value = max(0.0, min(100.0, value))
        self.progress.configure(value=safe_value)
        self.progress_label.configure(text=label_text)

    def load_prefs(self):
        prefs = DEFAULT_PREFS.copy()
        if PREFS_PATH.exists():
            try:
                data = json.loads(PREFS_PATH.read_text(encoding="utf-8"))
                if isinstance(data, dict):
                    prefs.update({k: data[k] for k in prefs.keys() if k in data})
            except Exception:
                pass
        return prefs

    def _collect_pref_state(self):
        return {
            "default_output_dir": self.pref_default_dir_var.get().strip() or self.output_var.get().strip(),
            "source_type": self.source_type_var.get(),
            "default_mode": self.pref_default_mode_var.get().strip() or self.mode_var.get().strip(),
            "video_quality": self.video_quality_var.get(),
            "video_container": self.video_container_var.get(),
            "audio_quality": self.audio_quality_var.get(),
            "audio_format": self.audio_format_var.get(),
            "download_archive": bool(self.archive_var.get()),
            "embed_metadata": bool(self.metadata_var.get()),
            "embed_cover_art": bool(self.cover_var.get()),
            "verbose_logs": bool(self.verbose_log_var.get()),
            "use_accelerator": bool(self.use_accel_var.get()),
            "parallel_parts": self.parallel_parts_var.get(),
            "speed_limit_mbps": self.speed_limit_var.get(),
            "separate_playlist_folder": bool(self.separate_playlist_var.get()),
            "keep_exact_title": bool(self.exact_title_var.get()),
        }

    def save_preferences(self):
        self.prefs.update(self._collect_pref_state())
        try:
            PREFS_PATH.write_text(json.dumps(self.prefs, ensure_ascii=False, indent=2), encoding="utf-8")
        except Exception as exc:
            messagebox.showerror("שגיאה", f"לא הצלחתי לשמור העדפות: {exc}")
            return

        self.output_var.set(self.prefs["default_output_dir"])
        self.mode_var.set(self.prefs["default_mode"])
        self._sync_mode_fields()
        self._sync_source_fields()
        self.append_log(f"נשמרו העדפות לקובץ: {PREFS_PATH}")
        messagebox.showinfo("העדפות", "ההעדפות נשמרו בהצלחה")

    def save_preferences_silent(self):
        self.prefs.update(self._collect_pref_state())
        try:
            PREFS_PATH.write_text(json.dumps(self.prefs, ensure_ascii=False, indent=2), encoding="utf-8")
        except Exception:
            pass

    def extract_playlist_id(self, url: str):
        parsed = urlparse(url)
        query = parse_qs(parsed.query)
        if "list" in query and query["list"]:
            return query["list"][0]
        if parsed.path.startswith("/playlist/"):
            return parsed.path.split("/playlist/")[-1].strip("/")
        return None

    def build_playlist_url(self, playlist_id: str):
        return f"https://www.youtube.com/playlist?list={playlist_id}"

    def start_search(self):
        if self.search_process and self.search_process.poll() is None:
            return

        query = self.search_query_var.get().strip()
        if not query:
            messagebox.showerror("שגיאה", "הכנס טקסט לחיפוש")
            return

        if shutil.which("yt-dlp") is None:
            messagebox.showerror("שגיאה", "yt-dlp לא מותקן")
            return

        self.search_btn.configure(state="disabled")
        self.search_status_var.set("מחפש...")
        self.results_list.delete(0, "end")
        self.search_results = []

        thread = threading.Thread(target=self._search_worker, args=(query,), daemon=True)
        thread.start()

    def _search_worker(self, query: str):
        if self.search_playlist_only_var.get():
            search_target = (
                "https://www.youtube.com/results?search_query="
                f"{quote_plus(query)}&sp=EgIQAw%253D%253D"
            )
        else:
            search_target = f"ytsearch20:{query}"

        cmd = [
            "yt-dlp",
            "--flat-playlist",
            "--dump-single-json",
            "--no-warnings",
            "--skip-download",
            search_target,
        ]

        try:
            proc = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                start_new_session=True,
            )
            self.search_process = proc
            stdout, stderr = proc.communicate()
            self.search_process = None
        except Exception as exc:
            self.root.after(0, self._finish_search_error, f"שגיאת חיפוש: {exc}")
            return

        if proc.returncode != 0:
            msg = stderr.strip() or f"שגיאת חיפוש (קוד {proc.returncode})"
            self.root.after(0, self._finish_search_error, msg)
            return

        try:
            data = json.loads(stdout)
        except Exception:
            self.root.after(0, self._finish_search_error, "התקבל פלט חיפוש לא תקין")
            return

        entries = data.get("entries", []) if isinstance(data, dict) else []
        results = []
        for e in entries:
            if not isinstance(e, dict):
                continue
            vid = e.get("id")
            title = e.get("title") or "ללא כותרת"
            channel = e.get("channel") or e.get("uploader") or ""
            if not vid:
                continue
            if self.search_playlist_only_var.get():
                url = f"https://www.youtube.com/playlist?list={vid}"
            else:
                url = f"https://www.youtube.com/watch?v={vid}"
            results.append({"title": title, "channel": channel, "url": url})

        self.root.after(0, self._finish_search_success, results)

    def _finish_search_success(self, results):
        self.search_btn.configure(state="normal")
        self.search_results = results
        self.results_list.delete(0, "end")

        if not results:
            self.search_status_var.set("לא נמצאו תוצאות")
            return

        for item in results:
            channel = f" - {item['channel']}" if item["channel"] else ""
            self.results_list.insert("end", f"{item['title']}{channel}")

        self.search_status_var.set(f"נמצאו {len(results)} תוצאות")

    def _finish_search_error(self, message: str):
        self.search_btn.configure(state="normal")
        self.search_status_var.set("החיפוש נכשל")
        messagebox.showerror("שגיאה", message)

    def _get_selected_result(self):
        selection = self.results_list.curselection()
        if not selection:
            messagebox.showerror("שגיאה", "לא נבחרה תוצאה")
            return None
        idx = selection[0]
        if idx < 0 or idx >= len(self.search_results):
            return None
        return self.search_results[idx]

    def use_selected_result(self):
        item = self._get_selected_result()
        if not item:
            return
        self.url_var.set(item["url"])
        self.source_type_var.set("playlist" if "list=" in item["url"] else "single")
        self._sync_source_fields()
        self.tabs.select(self.download_tab)

    def copy_selected_result(self):
        item = self._get_selected_result()
        if not item:
            return
        self.root.clipboard_clear()
        self.root.clipboard_append(item["url"])
        self.root.update()
        messagebox.showinfo("הועתק", "הקישור הועתק ללוח")

    def start_download(self):
        if self.downloading:
            return

        url = self.url_var.get().strip()
        out_dir = self.output_var.get().strip()
        source_type = self.source_type_var.get()

        if not url:
            messagebox.showerror("שגיאה", "צריך להזין קישור")
            return

        if not out_dir:
            messagebox.showerror("שגיאה", "צריך לבחור תיקיית יעד")
            return

        if source_type == "playlist":
            playlist_id = self.extract_playlist_id(url)
            if not playlist_id:
                messagebox.showerror("שגיאה", "בקשת פלייליסט דורשת קישור עם list=...")
                return
            target_url = self.build_playlist_url(playlist_id)
        else:
            target_url = url

        os.makedirs(out_dir, exist_ok=True)
        self.save_preferences_silent()

        self.downloading = True
        self.cancel_requested = False
        self.total_items = 1 if source_type == "single" else 0
        self.current_item = 1 if source_type == "single" else 0
        self.current_item_percent = 0.0
        self.start_btn.configure(state="disabled")
        self.stop_btn.configure(state="normal")
        self.set_progress(0, "0.0%")
        self.set_status("מוריד...")
        self.append_log("=" * 70)
        self.append_log(f"מתחיל הורדה ({'פלייליסט' if source_type == 'playlist' else 'שיר בודד'})")

        thread = threading.Thread(target=self._download_worker, args=(target_url, out_dir, source_type), daemon=True)
        thread.start()

    def stop_download(self):
        if not self.downloading:
            return

        self.cancel_requested = True
        proc = self.current_process
        if proc and proc.poll() is None:
            self.append_log("נשלחה בקשת עצירה...")
            try:
                os.killpg(proc.pid, signal.SIGTERM)
            except Exception:
                try:
                    proc.terminate()
                except Exception as exc:
                    self.append_log(f"לא הצלחתי לעצור את התהליך: {exc}")

    def _update_overall_progress(self):
        if self.total_items <= 0:
            return

        base = max(0, self.current_item - 1)
        value = ((base + (self.current_item_percent / 100.0)) / self.total_items) * 100.0
        label = f"{value:.1f}%  ({self.current_item}/{self.total_items})"
        self.root.after(0, self.set_progress, value, label)

    def _handle_line(self, line: str):
        item_match = re.search(r"\[download\]\s+Downloading item\s+(\d+)\s+of\s+(\d+)", line)
        if item_match:
            self.current_item = int(item_match.group(1))
            self.total_items = int(item_match.group(2))
            self.current_item_percent = 0.0
            self._update_overall_progress()
            self.root.after(0, self.set_status, f"מוריד פריט {self.current_item}/{self.total_items}")
            return

        percent_match = re.search(r"\[download\]\s+(\d{1,3}(?:\.\d+)?)%", line)
        if percent_match:
            self.current_item_percent = float(percent_match.group(1))
            if self.total_items <= 0:
                self.total_items = 1
                self.current_item = 1
            self._update_overall_progress()
            return

        if line.startswith("[download]") and "has already been downloaded" in line and self.total_items > 0:
            self.current_item_percent = 100.0
            self._update_overall_progress()

        if self.verbose_log_var.get():
            self.root.after(0, self.append_log, line)
        else:
            if line.startswith("ERROR:") or line.startswith("WARNING:"):
                self.root.after(0, self.append_log, line)

    def _output_template(self, out_dir: str, source_type: str):
        title_part = "%(title)s" if self.exact_title_var.get() else "%(playlist_index)03d - %(title)s"
        if source_type == "playlist" and self.separate_playlist_var.get():
            return os.path.join(out_dir, "%(playlist_title)s", f"{title_part}.%(ext)s")
        return os.path.join(out_dir, f"{title_part}.%(ext)s")

    def _download_worker(self, target_url: str, out_dir: str, source_type: str):
        if shutil.which("yt-dlp") is None:
            self.root.after(0, self._finish_with_error, "yt-dlp לא מותקן. הרץ install.command או run.command")
            return

        cmd = [
            "yt-dlp",
            "--newline",
            "--progress",
            "--no-warnings",
            "-o",
            self._output_template(out_dir, source_type),
        ]

        if source_type == "playlist":
            cmd.append("--yes-playlist")
        else:
            cmd.append("--no-playlist")

        if self.archive_var.get():
            cmd.extend(["--download-archive", os.path.join(out_dir, ".download_archive.txt")])

        if self.metadata_var.get():
            cmd.append("--embed-metadata")

        limit_raw = self.speed_limit_var.get().strip() or "0"
        try:
            limit_val = float(limit_raw)
        except ValueError:
            limit_val = 0.0
        if limit_val > 0:
            cmd.extend(["--limit-rate", f"{limit_val}M"])

        if self.use_accel_var.get() and shutil.which("aria2c"):
            parts = self.parallel_parts_var.get().strip()
            if parts not in {"1", "4", "8", "12", "16"}:
                parts = "8"
            aria_args = f"aria2c:-x{parts} -s{parts} -k1M --file-allocation=none"
            cmd.extend(["--downloader", "aria2c", "--downloader-args", aria_args])
        elif self.use_accel_var.get() and not shutil.which("aria2c"):
            self.root.after(0, self.append_log, "WARNING: aria2c לא מותקן. משתמש בהורדה רגילה.")

        mode = self.mode_var.get()
        if mode == "audio":
            if shutil.which("ffmpeg") is None:
                self.root.after(0, self._finish_with_error, "למצב אודיו צריך ffmpeg. התקן עם: brew install ffmpeg")
                return
            cmd.extend([
                "-x",
                "--audio-format",
                self.audio_format_var.get(),
                "--audio-quality",
                AUDIO_QUALITY_TO_FLAG.get(self.audio_quality_var.get(), "0"),
            ])
            if self.cover_var.get():
                cmd.extend(["--write-thumbnail", "--convert-thumbnails", "jpg", "--embed-thumbnail"])
        else:
            quality_key = self.video_quality_var.get()
            cmd.extend(["-f", VIDEO_QUALITY_TO_FORMAT.get(quality_key, VIDEO_QUALITY_TO_FORMAT["1080p"])])
            container = self.video_container_var.get().strip().lower()
            if container and container != "auto":
                cmd.extend(["--merge-output-format", container])

        cmd.append(target_url)

        if self.verbose_log_var.get():
            self.root.after(0, self.append_log, "פקודה: " + " ".join(cmd))

        try:
            proc = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1,
                start_new_session=True,
            )
            self.current_process = proc
        except Exception as exc:
            self.root.after(0, self._finish_with_error, f"שגיאה בהרצת yt-dlp: {exc}")
            return

        assert proc.stdout is not None
        for line in proc.stdout:
            if self.cancel_requested:
                break
            line = line.rstrip("\n")
            if line:
                self._handle_line(line)

        if self.cancel_requested and proc.poll() is None:
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except Exception:
                pass

        return_code = proc.wait()
        self.current_process = None

        if self.cancel_requested:
            self.root.after(0, self._finish_cancelled)
            return

        if return_code == 0:
            self.root.after(0, self._finish_success)
        else:
            self.root.after(0, self._finish_with_error, f"ההורדה נכשלה (קוד {return_code})")

    def _finish_success(self):
        self.downloading = False
        self.start_btn.configure(state="normal")
        self.stop_btn.configure(state="disabled")
        self.set_progress(100.0, "100.0%")
        self.set_status("הסתיים בהצלחה")
        self.append_log("הורדה הסתיימה בהצלחה")

    def _finish_cancelled(self):
        self.downloading = False
        self.start_btn.configure(state="normal")
        self.stop_btn.configure(state="disabled")
        self.set_status("נעצר")
        self.append_log("ההורדה נעצרה על ידי המשתמש")

    def _finish_with_error(self, message: str):
        self.downloading = False
        self.start_btn.configure(state="normal")
        self.stop_btn.configure(state="disabled")
        self.set_status("נכשל")
        self.append_log(message)
        messagebox.showerror("שגיאה", message)


def main():
    root = tk.Tk()
    DownloaderApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
