"""
tray.py — YVR Easy Type system tray + settings window
"""

import os
import sys
import threading
import tkinter as tk
import pystray
from PIL import Image, ImageDraw
import psutil


def _load_icon(enabled=True):
    """Load icon.ico if exists, else draw Y icon on the fly."""
    ico_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "assets", "icon.ico")
    try:
        if os.path.exists(ico_path):
            img = Image.open(ico_path).convert("RGBA").resize((64, 64))
            if not enabled:
                # Grey out when paused
                r, g, b, a = img.split()
                grey = img.convert("L").convert("RGBA")
                return grey
            return img
    except Exception:
        pass
    # Fallback: draw Y
    img  = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    fill = (99, 102, 241) if enabled else (107, 114, 128)
    draw.ellipse([0, 0, 63, 63], fill=fill)
    draw.line([10, 10, 32, 32], fill="white", width=8)
    draw.line([54, 10, 32, 32], fill="white", width=8)
    draw.line([32, 32, 32, 56], fill="white", width=8)
    return img


def get_running_apps():
    apps = set()
    for p in psutil.process_iter(['name']):
        try:
            n = p.info['name']
            if n and n.lower().endswith('.exe'):
                apps.add(n.lower())
        except Exception:
            pass
    return sorted(apps)


class TrayIcon:
    def __init__(self, config, hook):
        self.config = config
        self.hook   = hook
        self._icon  = None
        self._win   = None

    def run(self):
        self._icon = pystray.Icon(
            "YVR Easy Type",
            icon=_load_icon(self.config.get("enabled", True)),
            title="YVR Easy Type",
            menu=self._build_menu()
        )
        self._icon.run()

    def _build_menu(self):
        enabled = self.config.get("enabled", True)
        silent  = self.config.get("silent_mode", False)
        count   = self.config.get("corrections_count", 0)
        return pystray.Menu(
            pystray.MenuItem(f"YVR Easy Type — {count} corrections", self._open_settings, default=True),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem(f"{'✅ Active' if enabled else '⏸ Paused'}", self._toggle_enabled),
            pystray.MenuItem(f"{'🔇 Silent ON' if silent else '🔊 Silent OFF'}", self._toggle_silent),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("⚙  Settings", self._open_settings),
            pystray.MenuItem("✖  Quit", self._quit),
        )

    def _refresh_tray(self):
        self._icon.icon = _load_icon(self.config.get("enabled", True))
        self._icon.menu = self._build_menu()

    def _toggle_enabled(self, *_):
        self.config.toggle("enabled")
        self._refresh_tray()

    def _toggle_silent(self, *_):
        self.config.toggle("silent_mode")
        self._refresh_tray()

    def _open_settings(self, *_):
        if self._win and self._win.winfo_exists():
            self._win.lift(); self._win.focus_force(); return
        threading.Thread(target=self._build_settings, daemon=True).start()

    def _build_settings(self):
        BG    = "#1e1e2e"
        BG2   = "#313244"
        ACCENT= "#cba6f7"
        TEXT  = "#cdd6f4"
        SUB   = "#a6adc8"
        GREEN = "#a6e3a1"
        BLUE  = "#89b4fa"
        F     = ("Segoe UI", 10)
        FB    = ("Segoe UI", 10, "bold")
        FTITLE= ("Segoe UI", 15, "bold")
        FSUB  = ("Segoe UI", 9)

        root = tk.Tk()
        self._win = root
        root.title("YVR Easy Type — Settings")
        root.geometry("520x700")
        root.resizable(False, True)
        root.configure(bg=BG)

        # ── Set window icon ──────────────────────────────────
        ico_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "assets", "icon.ico")
        if os.path.exists(ico_path):
            try: root.iconbitmap(ico_path)
            except Exception: pass

        # ── Use grid layout: row0=header, row1=scroll, row2=save ─
        root.grid_rowconfigure(0, weight=0)   # header — fixed
        root.grid_rowconfigure(1, weight=1)   # scroll area — expands
        root.grid_rowconfigure(2, weight=0)   # save button — fixed
        root.grid_columnconfigure(0, weight=1)
        root.grid_columnconfigure(1, weight=0)

        # ── Row 0: Header ─────────────────────────────────────
        hdr = tk.Frame(root, bg="#181825", pady=14)
        hdr.grid(row=0, column=0, columnspan=2, sticky="ew")
        tk.Label(hdr, text="  ⌨  YVR Easy Type", font=FTITLE, bg="#181825", fg=ACCENT).pack(side="left")
        count = self.config.get("corrections_count", 0)
        tk.Label(hdr, text=f"✅ {count} corrections  ", font=FSUB, bg="#181825", fg=GREEN).pack(side="right")

        # ── Row 1: Scrollable canvas + scrollbar ──────────────
        scroll_canvas = tk.Canvas(root, bg=BG, highlightthickness=0)
        scrollbar     = tk.Scrollbar(root, orient="vertical", command=scroll_canvas.yview)
        scroll_canvas.configure(yscrollcommand=scrollbar.set)
        scroll_canvas.grid(row=1, column=0, sticky="nsew")
        scrollbar.grid(row=1, column=1, sticky="ns")

        # ── Row 2: Save button (always visible at bottom) ─────
        def save():
            eng_key = LABEL_TO_KEY.get(engine_var.get(), "languagetool")
            self.config.set("enabled",        enabled_var.get())
            self.config.set("silent_mode",    silent_var.get())
            self.config.set("spell_check",    spell_var.get())
            self.config.set("grammar_check",  grammar_var.get())
            self.config.set("engine",         eng_key)
            self.config.set("gemini_key",     gemini_key_e.get().strip())
            self.config.set("gemini_model",   gemini_model_var.get())
            self.config.set("ollama_url",     ollama_url_e.get().strip())
            self.config.set("ollama_model",   ollama_model_e.get().strip())
            self.config.set("lmstudio_url",   lms_url_e.get().strip())
            self.config.set("lmstudio_model", lms_model_e.get().strip())
            self.config.set("lang",           LANG_LABEL_TO_CODE.get(lang_var.get(), "en"))
            self.config.set("skip_apps",      [a for a, v in app_vars.items() if v.get()])
            self._refresh_tray()
            save_btn.config(text="✅  Saved!", bg="#1e7e34")
            root.after(1800, lambda: save_btn.config(text="💾  Save Settings", bg="#6366f1"))

        save_btn = tk.Button(root, text="💾  Save Settings", command=save,
                             bg="#6366f1", fg="white", font=FB,
                             relief="flat", padx=20, pady=10, cursor="hand2")
        save_btn.grid(row=2, column=0, columnspan=2, sticky="ew", padx=20, pady=(4, 14))

        # Inner frame — all content goes here
        cf = tk.Frame(scroll_canvas, bg=BG)
        cf_window = scroll_canvas.create_window((0, 0), window=cf, anchor="nw")

        def _on_cf_configure(e):
            scroll_canvas.configure(scrollregion=scroll_canvas.bbox("all"))
        cf.bind("<Configure>", _on_cf_configure)

        # Make canvas width follow window width
        def _on_canvas_configure(e):
            scroll_canvas.itemconfig(cf_window, width=e.width)
        scroll_canvas.bind("<Configure>", _on_canvas_configure)

        # Mousewheel scroll
        def _on_mousewheel(e):
            scroll_canvas.yview_scroll(-1 * (e.delta // 120), "units")
        scroll_canvas.bind("<MouseWheel>", _on_mousewheel)
        cf.bind("<MouseWheel>", _on_mousewheel)

        # ── Helper builders (all pack into cf) ───────────────
        def sep():
            tk.Frame(cf, bg=BG2, height=1).pack(fill="x", padx=20, pady=4)

        def section(t):
            tk.Label(cf, text=t, bg=BG, fg=BLUE, font=FB).pack(anchor="w", padx=20, pady=(8,2))

        def toggle_row(label, var, desc=""):
            row = tk.Frame(cf, bg=BG2, pady=6, padx=12)
            row.pack(fill="x", padx=20, pady=2)
            row.bind("<MouseWheel>", _on_mousewheel)
            tk.Checkbutton(row, text=f"  {label}", variable=var, bg=BG2, fg=TEXT,
                           selectcolor=BG, activebackground=BG2, font=FB).pack(side="left")
            if desc:
                tk.Label(row, text=desc, bg=BG2, fg=SUB, font=FSUB).pack(side="right")

        def lbl(text):
            tk.Label(cf, text=text, bg=BG, fg=SUB, font=FSUB).pack(anchor="w", padx=20, pady=(4,1))

        def entry_field(default, show=None):
            e = tk.Entry(cf, bg=BG2, fg=TEXT, insertbackground=TEXT,
                         font=F, relief="flat", show=show or "")
            e.insert(0, default)
            e.pack(fill="x", padx=20, ipady=5, pady=(0,4))
            return e

        def dropdown(var, options):
            m = tk.OptionMenu(cf, var, *options)
            m.config(bg=BG2, fg=TEXT, activebackground="#45475a",
                     font=F, relief="flat", highlightthickness=0)
            m["menu"].config(bg=BG2, fg=TEXT, font=F)
            m.pack(fill="x", padx=20, pady=(0,4))
            return m

        # ── Toggles ──────────────────────────────────────────
        tk.Frame(cf, bg=BG, height=4).pack()
        section("General")
        enabled_var = tk.BooleanVar(value=self.config.get("enabled", True))
        silent_var  = tk.BooleanVar(value=self.config.get("silent_mode", False))
        toggle_row("YVR Easy Type Enabled", enabled_var, "master switch")
        toggle_row("Silent Mode",           silent_var,  "no notifications")

        sep()
        section("Corrections")
        spell_var   = tk.BooleanVar(value=self.config.get("spell_check", True))
        grammar_var = tk.BooleanVar(value=self.config.get("grammar_check", True))
        toggle_row("Spell Check",   spell_var,   "instant, on every word")
        toggle_row("Grammar Check", grammar_var, "on punctuation (.,?)")

        sep()
        section("AI Engine")

        ENGINE_LABELS = {
            "languagetool": "🌐 LanguageTool — free, no key needed",
            "gemini":       "⚡ Google Gemini — best quality, free tier",
            "ollama":       "🖥  Ollama — local, fully private",
            "lmstudio":     "🖥  LM Studio — local, fully private",
        }
        LABEL_TO_KEY = {v: k for k, v in ENGINE_LABELS.items()}

        cur_engine    = self.config.get("engine", "languagetool")
        cur_label     = ENGINE_LABELS.get(cur_engine, ENGINE_LABELS["languagetool"])
        engine_var    = tk.StringVar(value=cur_label)

        lbl("Engine")
        dropdown(engine_var, list(ENGINE_LABELS.values()))

        # Dynamic engine fields (inside cf so they scroll naturally)
        dyn = tk.Frame(cf, bg=BG)
        dyn.pack(fill="x")

        # Gemini
        gf = tk.Frame(dyn, bg=BG)
        tk.Label(gf, text="API Key", bg=BG, fg=SUB, font=FSUB).pack(anchor="w", padx=20)
        gemini_key_e = tk.Entry(gf, bg=BG2, fg=TEXT, insertbackground=TEXT,
                                 font=F, relief="flat", show="•")
        gemini_key_e.insert(0, self.config.get("gemini_key", ""))
        gemini_key_e.pack(fill="x", padx=20, ipady=5, pady=(0,4))

        tk.Label(gf, text="Model", bg=BG, fg=SUB, font=FSUB).pack(anchor="w", padx=20)
        GEMINI_MODELS = ["gemini-2.0-flash", "gemini-1.5-flash", "gemini-1.5-flash-8b", "gemini-1.5-pro"]
        gemini_model_var = tk.StringVar(value=self.config.get("gemini_model", "gemini-2.0-flash"))
        gm = tk.OptionMenu(gf, gemini_model_var, *GEMINI_MODELS)
        gm.config(bg=BG2, fg=TEXT, activebackground="#45475a", font=F, relief="flat", highlightthickness=0)
        gm["menu"].config(bg=BG2, fg=TEXT, font=F)
        gm.pack(fill="x", padx=20, pady=(0,6))

        # Ollama
        of = tk.Frame(dyn, bg=BG)
        tk.Label(of, text="Ollama URL", bg=BG, fg=SUB, font=FSUB).pack(anchor="w", padx=20)
        ollama_url_e = tk.Entry(of, bg=BG2, fg=TEXT, insertbackground=TEXT, font=F, relief="flat")
        ollama_url_e.insert(0, self.config.get("ollama_url", "http://localhost:11434"))
        ollama_url_e.pack(fill="x", padx=20, ipady=5, pady=(0,4))
        tk.Label(of, text="Model  (e.g. mistral, llama3, phi3)", bg=BG, fg=SUB, font=FSUB).pack(anchor="w", padx=20)
        ollama_model_e = tk.Entry(of, bg=BG2, fg=TEXT, insertbackground=TEXT, font=F, relief="flat")
        ollama_model_e.insert(0, self.config.get("ollama_model", "mistral"))
        ollama_model_e.pack(fill="x", padx=20, ipady=5, pady=(0,6))

        # LM Studio
        lf = tk.Frame(dyn, bg=BG)
        tk.Label(lf, text="LM Studio URL", bg=BG, fg=SUB, font=FSUB).pack(anchor="w", padx=20)
        lms_url_e = tk.Entry(lf, bg=BG2, fg=TEXT, insertbackground=TEXT, font=F, relief="flat")
        lms_url_e.insert(0, self.config.get("lmstudio_url", "http://localhost:1234"))
        lms_url_e.pack(fill="x", padx=20, ipady=5, pady=(0,4))
        tk.Label(lf, text="Model  (leave blank for auto)", bg=BG, fg=SUB, font=FSUB).pack(anchor="w", padx=20)
        lms_model_e = tk.Entry(lf, bg=BG2, fg=TEXT, insertbackground=TEXT, font=F, relief="flat")
        lms_model_e.insert(0, self.config.get("lmstudio_model", ""))
        lms_model_e.pack(fill="x", padx=20, ipady=5, pady=(0,6))

        def show_engine(*_):
            key = LABEL_TO_KEY.get(engine_var.get(), "languagetool")
            gf.pack_forget(); of.pack_forget(); lf.pack_forget()
            if key == "gemini":     gf.pack(fill="x")
            elif key == "ollama":   of.pack(fill="x")
            elif key == "lmstudio": lf.pack(fill="x")

        engine_var.trace("w", show_engine)
        show_engine()

        sep()
        section("Language")
        LANGS = {
            "en":"🇬🇧 English","it":"🇮🇹 Italian","es":"🇪🇸 Spanish","fr":"🇫🇷 French",
            "de":"🇩🇪 German","pt":"🇧🇷 Portuguese","ru":"🇷🇺 Russian","nl":"🇳🇱 Dutch",
            "pl":"🇵🇱 Polish","ar":"🇸🇦 Arabic","tr":"🇹🇷 Turkish","uk":"🇺🇦 Ukrainian",
            "zh":"🇨🇳 Chinese","ja":"🇯🇵 Japanese","ko":"🇰🇷 Korean",
        }
        LANG_LABEL_TO_CODE = {v: k for k, v in LANGS.items()}
        cur_lang_label = LANGS.get(self.config.get("lang", "en"), "🇬🇧 English")
        lang_var = tk.StringVar(value=cur_lang_label)
        lbl("Language")
        dropdown(lang_var, list(LANGS.values()))

        sep()
        section("Skip Apps  (checked = YVR stays silent)")
        outer  = tk.Frame(cf, bg=BG2)
        outer.pack(fill="x", padx=20)
        apps_canvas = tk.Canvas(outer, bg=BG2, height=110, highlightthickness=0)
        apps_sb     = tk.Scrollbar(outer, orient="vertical", command=apps_canvas.yview)
        inner  = tk.Frame(apps_canvas, bg=BG2)
        inner.bind("<Configure>", lambda e: apps_canvas.configure(scrollregion=apps_canvas.bbox("all")))
        apps_canvas.create_window((0, 0), window=inner, anchor="nw")
        apps_canvas.configure(yscrollcommand=apps_sb.set)
        apps_canvas.pack(side="left", fill="both", expand=True)
        apps_sb.pack(side="right", fill="y")
        apps_canvas.bind("<MouseWheel>", lambda e: apps_canvas.yview_scroll(-1*(e.delta//120), "units"))

        current_skip = [s.lower() for s in self.config.get("skip_apps", [])]
        app_vars = {}
        for i, app in enumerate(get_running_apps()):
            var = tk.BooleanVar(value=(app in current_skip))
            app_vars[app] = var
            cell = tk.Frame(inner, bg=BG2)
            cell.grid(row=i//2, column=i%2, sticky="w", padx=4, pady=1)
            tk.Checkbutton(cell, text=f" {app}", variable=var, bg=BG2, fg=TEXT,
                           selectcolor=BG, activebackground=BG2, font=FSUB).pack(side="left")

        tk.Frame(cf, bg=BG, height=8).pack()  # bottom padding

        root.protocol("WM_DELETE_WINDOW", root.destroy)
        root.mainloop()
        self._win = None

    def _quit(self, *_):
        self._icon.stop()
