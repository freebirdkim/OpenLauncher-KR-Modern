#!/usr/bin/env python3
"""OpenLauncher (Open CAFD Map): set your paths, build the definitions, start E-Sys with labels, or open
the BimmerCode Backup Editor. Start it with OpenLauncher.bat (or: pythonw openlauncher.py)."""
import glob
import json
import os
import queue
import subprocess
import sys
import threading
import time
import tkinter as tk
import webbrowser
from tkinter import filedialog, messagebox, ttk
from tkinter import font as tkfont

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(ROOT, "ocm"))
import config  # noqa: E402
import esys  # noqa: E402
import esys_profiles  # noqa: E402
from esys_targets import CHASSIS_SERIES, CHASSIS_TARGET, SERIES_CHASSIS, explain  # noqa: E402
import pipeline  # noqa: E402
import updater  # noqa: E402
import appicon  # noqa: E402
import shortcuts  # noqa: E402
import system_info  # noqa: E402
import ui_theme as ui  # noqa: E402
from ui_language import translator  # noqa: E402

UI_LANGUAGES = {"en": "English", "ko-KR": "한국어", "zh-CN": "简体中文"}

# System page > E-Sys memory chips: (key, English label, MB; None = custom box)
MEMORY_CHIPS = (
    ("default", "Default", 0),
    ("1024", "1 GB", 1024),
    ("2048", "2 GB", 2048),
    ("3072", "3 GB", 3072),
    ("4096", "4 GB", 4096),
    ("custom", "Custom", None),
)

FIELDS = [  # key, label, kind, help
    ("ui_language", "OpenLauncher language", "uilang", "save settings and restart OpenLauncher to switch languages"),
    ("esys_dir", "E-Sys folder", "dir", "contains E-Sys.bat, jre\\ and lib\\"),
    ("psdzdata_dir", "psdzdata folder", "dir", "empty = the one E-Sys is set up with"),
    ("series", "Main series", "series",
     "Your car's main series (F030 for an F82). Value labels and their option codes are worked out for it; names "
     "don't depend on it. Not the E-Sys target: see the lookup below"),
    ("context", "Reference vehicle", "context", "shortens value labels to what matters for this vehicle class"),
    ("esys_ui_scale", "E-Sys UI scale", "uiscale", "try 1 if E-Sys's window gets drawn over itself on a scaled display"),
    ("esys_language", "E-Sys language", "esyslang", "E-Sys's menus and messages, for E-Sys started by OpenLauncher"),
    ("workspace", "Workspace", "dir", "DB, decrypted cache, definitions, logs (never committed)"),
    ("bimmercode_backups_dir", "BimmerCode backups", "dir", "optional: folder with your .cod (iOS) or .dat (Android) backups"),
    ("cheat_sheets_dir", "Cheat sheets", "dir", "optional: FDL cheat-sheet XMLs (imported locally only)"),
    ("ista_db", "ISTA DiagDocDb", "file", "optional: decrypted DiagDocDb .sqlite (option-code titles)"),
]


# Main series codes used in CAFD/FP metadata. The Settings field also accepts other codes.
MAIN_SERIES = (
    "G001", "G005", "G007", "G008", "G011", "G015", "G020", "G029", "G030", "G038", "G042", "G060",
    "G070", "J029", "U006", "F001", "F010", "F015", "F020", "F025", "F030", "F040", "F045", "F056",
    "I001", "I020",
)


def series_label(code, translate=str):
    """'F030' -> 'F030   F30 F31 F32 F33 F34 F35 F36 F80 F82 F83' (chassis from data\\fa, issue #15). Chassis codes
    read the same in every language, so translate isn't needed (kept for callers that pass it)."""
    chassis = SERIES_CHASSIS.get(code)
    return f"{code}   {' '.join(chassis)}" if chassis else code


def series_code(text):
    """'F030   F30 F31 ...' -> 'F030' (or whatever code was typed)."""
    return (text or "").strip().split(" ")[0].upper()


PAGES = {  # key: (nav button, title, subtitle)
    "home": ("⌂\nHome", "Home", "Start E-Sys, build definitions, stay up to date"),
    "settings": ("⚙\nSettings", "Settings", "Paths and options"),
    "system": ("🖥\nSystem", "System", "This PC and E-Sys memory"),
    "activity": ("≡\nActivity", "Activity", "Everything OpenLauncher did this session"),
}
BUILD_QUESTION_BODY = (  # the two paragraphs of the Build definitions question (translated line by line)
    "• BimmerCode Backup Editor: when you open it or import backups, it builds definitions for only the CAFDs in "
    "your backups, usually in under a minute.\n\n"
    "A full build reads every CAFD in your psdzdata for one main series and can take half an hour or more. It's "
    "only needed for the command-line search tools.")
VERSION = "v" + config.app_version() if config.app_version() else ""   # '' for a source checkout
pythonw = esys.pythonw


def _cfg_snapshot(cfg):
    """Stable text of config.json values, to tell whether a field actually changed."""
    return json.dumps(cfg, sort_keys=True, ensure_ascii=False, default=str)


class OpenLauncher(tk.Tk):
    def __init__(self):
        super().__init__()
        self.cfg = config.load()
        self.tr = translator(self.cfg.get("ui_language"))
        self.title(self.tr(f"OpenLauncher {VERSION} - Open CAFD Map".replace("  ", " ")))
        appicon.apply(self)
        # 1160x820 where it fits; on a smaller screen, as big as the screen allows (the pages scroll)
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        self.geometry(f"{min(1160, sw - 40)}x{min(820, sh - 90)}")
        self.minsize(min(1000, sw - 40), min(560, sh - 90))
        self.f = ui.apply(self, self.cfg.get("ui_language"), self.cfg.get("ui_theme"),
                          self.cfg.get("ui_accent"))
        self._run_language = self.cfg.get("ui_language")
        self.vars = {}
        self.busy = False
        self.q = queue.Queue()
        self.sys_snapshot = None          # last system_info.snapshot() shown on the System page
        self.sys_loading = False
        self._esys_default_xmx = 0        # -Xmx of E-Sys's own launch recipe, in MB (informational)
        self._network_row_widgets = []
        self._build()
        ui.dark_titlebar(self, dark=ui.current_theme() != "light")
        self.refresh_status()
        self.show_page("home")
        self.after(100, self._drain)
        self.after(800, lambda: self.check_updates(silent=True))
        self.after(1200, lambda: self.check_launcher(silent=True))
        self.after(1400, self.refresh_system_info)
        self.after(1500, self.refresh_definitions)

    # ---------------------------------------------------------------- layout
    def _build(self):
        C = ui.C
        # slim icon sidebar -------------------------------------------------------
        side = ttk.Frame(self, style="Side.TFrame", width=92)
        side.pack(side="left", fill="y")
        side.pack_propagate(False)
        brand = ttk.Frame(side, style="Side.TFrame", padding=(0, 18, 0, 12))
        brand.pack(fill="x")
        try:
            small = os.path.join(ROOT, "assets", "openlauncher-40.png")     # pre-scaled, anti-aliased
            self._logo = tk.PhotoImage(file=small) if os.path.exists(small) else tk.PhotoImage(file=appicon.PNG).subsample(8)
            tk.Label(brand, image=self._logo, bg=C["side"], bd=0).pack()
        except tk.TclError:
            pass
        self.nav = {}
        for key, (text, _, _) in PAGES.items():
            b = ttk.Button(side, text=self.tr(text), style="SlimNav.TButton", command=lambda k=key: self.show_page(k))
            b.pack(fill="x", padx=6, pady=2)
            self.nav[key] = b
        foot = ttk.Frame(side, style="Side.TFrame", padding=(4, 8))
        foot.pack(side="bottom", fill="x")
        ttk.Button(foot, text=self.tr("◐\nTheme"), style="SlimNav.TButton", command=self.cycle_theme).pack(fill="x")
        ttk.Label(foot, text=self.tr(VERSION or "source checkout"), style="SideMuted.TLabel",
                  anchor="center").pack(fill="x", pady=(6, 0))
        ttk.Label(foot, text=self.tr("Modern v2.1"), style="SideMuted.TLabel",
                  anchor="center").pack(fill="x")
        tk.Frame(self, bg=C["border"], width=1).pack(side="left", fill="y")

        # main area ---------------------------------------------------------------
        main = ttk.Frame(self, padding=(24, 16, 24, 14))
        main.pack(side="left", fill="both", expand=True)
        head = ttk.Frame(main)
        head.pack(fill="x")
        titles = ttk.Frame(head)
        titles.pack(side="left")
        self.page_title = tk.StringVar()
        ttk.Label(titles, textvariable=self.page_title, style="Title.TLabel").pack(anchor="w")
        self.page_sub = tk.StringVar()
        ttk.Label(titles, textvariable=self.page_sub, style="Muted.TLabel").pack(anchor="w")
        # top header icon bar: update check, refresh, workspace folder, usage guide
        bar = ttk.Frame(head)
        bar.pack(side="right", anchor="n")
        for text, cmd in (("⇩  Check updates", self.update_clicked),
                          ("↻  Refresh", self.refresh_clicked),
                          ("▦  Workspace", lambda: self.open_dir(config.paths().workspace)),
                          ("?  Help", self.open_usage)):
            ttk.Button(bar, text=self.tr(text), style="Ghost.TButton", command=cmd).pack(side="left", padx=(6, 0))
        slot = tk.Frame(main, bg=ui.C["bg"], height=3)     # fixed-height slot: the bar shows only while busy
        slot.pack(fill="x", pady=(10, 12))
        slot.pack_propagate(False)
        self.progress = ttk.Progressbar(slot, mode="indeterminate", style="Busy.Horizontal.TProgressbar")
        self._progress_on = False
        # Home and Settings scroll when the window is too short for them (small laptop screens); Activity's log
        # scrolls on its own
        body = {k: (ttk.Frame(main) if k == "activity" else ui.scrollable(main)) for k in PAGES}
        self.pages = {k: getattr(f, "outer", f) for k, f in body.items()}
        self._build_activity(body["activity"])     # first: the other pages write to the log
        self._build_settings(body["settings"])
        self._build_system(body["system"])
        self._build_home(body["home"])

    def show_page(self, key):
        for k, p in self.pages.items():
            p.pack_forget()
            self.nav[k].configure(style="SlimNavOn.TButton" if k == key else "SlimNav.TButton")
        self.pages[key].pack(fill="both", expand=True)
        _, title, sub = PAGES[key]
        self.page_title.set(self.tr(title))
        self.page_sub.set(self.tr(sub))
        if key == "system" and self.sys_snapshot is None and not self.sys_loading:
            self.after(50, self.refresh_system_info)

    def _build_home(self, page):
        # E-Sys version banner ---------------------------------------------------
        hero = ui.card(page, padding=(24, 20))
        hero.outer.pack(fill="x")
        left = ttk.Frame(hero, style="Card.TFrame")
        left.pack(side="left", fill="x", expand=True)
        ttk.Label(left, text=self.tr("E-Sys version"), style="CardMuted.TLabel").pack(anchor="w")
        self.banner_ver = tk.StringVar()
        ttk.Label(left, textvariable=self.banner_ver, style="Banner.TLabel").pack(anchor="w", pady=(2, 2))
        self.banner_sub = tk.StringVar()
        ttk.Label(left, textvariable=self.banner_sub, style="CardMuted.TLabel").pack(anchor="w")
        self.esys_info = tk.StringVar()
        ttk.Label(left, textvariable=self.esys_info, style="CardMuted.TLabel").pack(anchor="w", pady=(4, 0))
        right = ttk.Frame(hero, style="Card.TFrame")
        right.pack(side="right", anchor="n")
        self.btn_esys = ttk.Button(right, text=self.tr("▶  Start"), style="Run.TButton", command=self.start_esys)
        self.btn_esys.pack(anchor="e")
        sw = ttk.Frame(right, style="Card.TFrame")
        sw.pack(anchor="e", pady=(12, 0))
        self.profile_var = tk.StringVar()
        self.profile_box = ttk.Combobox(sw, textvariable=self.profile_var, state="readonly", width=18, values=[])
        self.profile_box.pack(side="left")
        self.profile_box.bind("<<ComboboxSelected>>", lambda _e: self.switch_profile(self.profile_var.get()))
        ttk.Button(sw, text=self.tr("+ Add E-Sys"), style="Ghost.TButton",
                   command=self.add_esys_profile).pack(side="left", padx=(6, 0))

        # launch option toggle switches -------------------------------------------
        opt = ui.card(page, padding=(20, 14))
        opt.outer.pack(fill="x", pady=(14, 0))
        hdr = ttk.Frame(opt, style="Card.TFrame")
        hdr.pack(fill="x")
        ttk.Label(hdr, text=self.tr("Launch options"), style="CardH.TLabel").pack(side="left")
        self.opt_summary = ttk.Label(hdr, style="CardMuted.TLabel")
        self.opt_summary.pack(side="left", padx=12)
        ttk.Button(hdr, text=self.tr("Turn all features on"), style="Ghost.TButton",
                   command=self._all_options_on).pack(side="right")
        grid = ttk.Frame(opt, style="Card.TFrame")
        grid.pack(fill="x", pady=(10, 0))
        self.opt_vars = {k: tk.BooleanVar(value=esys.option(self.cfg, k)) for k in esys.HOME_TOGGLES}
        self.toggles = {}
        for i, key in enumerate(esys.HOME_TOGGLES):
            grid.columnconfigure(i % 3, weight=1, uniform="toggle")
            cell = ttk.Frame(grid, style="Card.TFrame")
            cell.grid(row=i // 3, column=i % 3, sticky="w", padx=(0, 16), pady=4)
            ts = ui.ToggleSwitch(cell, self.opt_vars[key], command=lambda k=key: self._set_option(k),
                                 bg=ui.C["card"])
            ts.pack(side="left")
            lbl = ttk.Label(cell, text=self.tr(esys.OPTION_LABELS[key]), style="Card.TLabel", cursor="hand2")
            lbl.pack(side="left", padx=(8, 0))
            lbl.bind("<Button-1>", lambda _e, k=key: self.toggles[k].invoke())
            self.toggles[key] = ts

        # 3 x 2 status cards ------------------------------------------------------
        stats = ttk.Frame(page)
        stats.pack(fill="x", pady=(14, 0))
        for i in range(3):
            stats.columnconfigure(i, weight=1, uniform="stat")
        self.stat = {}
        for i, (key, title) in enumerate((("psdz", "PSDZDATA"), ("defs", "E-Sys names"), ("db", "Backup editor"))):
            c = ui.card(stats, padding=(16, 12))
            c.outer.grid(row=0, column=i, sticky="nsew", padx=(0 if i == 0 else 7, 0 if i == 2 else 7))
            ttk.Label(c, text=self.tr(title), style="CardMuted.TLabel").pack(anchor="w")
            v, d = tk.StringVar(), tk.StringVar()
            ttk.Label(c, textvariable=v, style="Stat.TLabel").pack(anchor="w", pady=(2, 0))
            dl = ttk.Label(c, textvariable=d, style="StatOk.TLabel")
            dl.pack(anchor="w")
            self.stat[key] = (v, d, dl)

        # row 2: BimmerCode | Definitions | Launcher update -------------------------
        c = ui.card(stats, padding=(16, 12))
        c.outer.grid(row=1, column=0, sticky="nsew", padx=(0, 7), pady=(12, 0))
        ttk.Label(c, text=self.tr("BimmerCode"), style="CardMuted.TLabel").pack(anchor="w")
        self.bc_title = tk.StringVar(value=self.tr("Edit backups safely"))
        ttk.Label(c, textvariable=self.bc_title, style="Stat.TLabel").pack(anchor="w", pady=(2, 0))
        ttk.Label(c, text=self.tr("Originals are never modified"), style="CardMuted.TLabel").pack(anchor="w")
        ttk.Button(c, text=self.tr("Open backup editor"), style="Ghost.TButton",
                   command=self.start_bc).pack(anchor="w", pady=(8, 0))

        d = ui.card(stats, padding=(16, 12))
        d.outer.grid(row=1, column=1, sticky="nsew", padx=7, pady=(12, 0))
        ttk.Label(d, text=self.tr("Definitions"), style="CardMuted.TLabel").pack(anchor="w")
        self.defs_ver = tk.StringVar()
        ttk.Label(d, textvariable=self.defs_ver, style="Stat.TLabel").pack(anchor="w", pady=(2, 0))
        self.update_state = "check"
        self.update_label = tk.StringVar()
        ttk.Label(d, textvariable=self.update_label, style="CardMuted.TLabel").pack(anchor="w")
        ur = ttk.Frame(d, style="Card.TFrame")
        ur.pack(anchor="w", pady=(8, 0))
        self.btn_update = ttk.Button(ur, text=self.tr("Check for updates"), width=18, command=self.update_clicked)
        self.btn_update.pack(side="left")
        br = ttk.Frame(d, style="Card.TFrame")
        br.pack(anchor="w", pady=(6, 0))
        self.btns = []
        for text, step in (("Build definitions", "build"), ("Apply names", "names"),
                           ("Check contributions", "check")):
            w = ttk.Button(br, text=self.tr(text), style="Ghost.TButton", command=lambda s=step: self.run_step(s))
            w.pack(side="left", padx=(0, 6))
            self.btns.append(w)
        self.show_versions(None)

        u = ui.card(stats, padding=(16, 12))
        u.outer.grid(row=1, column=2, sticky="nsew", padx=(7, 0), pady=(12, 0))
        ttk.Label(u, text=self.tr("Launcher update"), style="CardMuted.TLabel").pack(anchor="w")
        self.launcher_ver = tk.StringVar()
        ttk.Label(u, textvariable=self.launcher_ver, style="Stat.TLabel").pack(anchor="w", pady=(2, 0))
        lr = ttk.Frame(u, style="Card.TFrame")
        lr.pack(anchor="w", pady=(8, 0))
        self.btn_launcher = ttk.Button(lr, text=self.tr("Check for launcher update"), width=18,
                                       command=self.launcher_clicked)
        self.btn_launcher.pack(side="left")
        # git clones only: move to origin/main even with local edits/commits (they are saved first)
        self.btn_force = ttk.Button(lr, text=self.tr("Force update"), style="Ghost.TButton",
                                    command=self.force_launcher_update)
        if updater.is_git_clone():
            self.btn_force.pack(side="left", padx=(6, 0))
        self.launcher_state = "check"
        self.launcher_new = None
        self.launcher_label = tk.StringVar()
        ttk.Label(u, textvariable=self.launcher_label, style="CardMuted.TLabel", wraplength=250,
                  justify="left").pack(anchor="w", pady=(6, 0))
        sr = ttk.Frame(u, style="Card.TFrame")
        sr.pack(anchor="w", pady=(6, 0))
        if updater.is_preview():
            self.btn_stable = ttk.Button(sr, text=self.tr("Back to stable"), style="Ghost.TButton",
                                         command=self.back_to_stable)
            note = "You're on the v3 preview"
        else:
            self.btn_stable = ttk.Button(sr, text=self.tr("Try the preview"), style="Ghost.TButton",
                                         command=self.try_preview)
            note = "Test the next v3 version early; Back to stable returns any time"
        self.btn_stable.pack(anchor="w")
        ttk.Label(u, text=self.tr(note), style="CardMuted.TLabel", wraplength=240, justify="left").pack(
            anchor="w", pady=(4, 0))
        self.set_launcher_state("check")

        # folders + latest activity ------------------------------------------------
        fo = ui.card(page, padding=(16, 10))
        fo.outer.pack(fill="x", pady=(14, 0))
        for text, cmd in (("Workspace", lambda: self.open_dir(config.paths().workspace)),
                          ("Names", lambda: self.open_dir(config.NAMES)),
                          ("Logs", lambda: self.open_dir(config.paths().logs)),
                          ("Desktop shortcut", self.make_shortcut)):
            ttk.Button(fo, text=self.tr(text), style="Ghost.TButton", command=cmd).pack(side="left", padx=(0, 6))
        # latest log line, shortened to the space left of the folder buttons (full text: Activity page)
        self.last_line = tk.StringVar(value=self.tr("Ready."))
        self._last_full = "Ready."
        self._last_font = tkfont.Font(font=self.f["small"])
        self._last_box = ttk.Frame(fo, style="Card.TFrame")
        self._last_box.pack(side="left", fill="x", expand=True, padx=(12, 0))
        last = ttk.Label(self._last_box, textvariable=self.last_line, style="CardMuted.TLabel", cursor="hand2",
                         anchor="e")
        last.pack(fill="x")
        last.bind("<Button-1>", lambda e: self.show_page("activity"))
        self._last_box.bind("<Configure>", lambda e: self._fit_last())
        self._sync_options()

    def _all_options_on(self):
        for k, v in self.opt_vars.items():
            self.cfg[k] = k != "launch_clean"
            v.set(self.cfg[k])
        config.save(self.cfg)
        self._sync_options()
        self.write(self.tr("Launch options: all features on (from the next E-Sys start)"))

    def _set_option(self, key):
        self.cfg[key] = bool(self.opt_vars[key].get())
        config.save(self.cfg)
        self._sync_options()
        self.write(self.tr(f"Launch option: {self.tr(esys.OPTION_LABELS[key])} "
                           f"{'on' if self.cfg[key] else 'off'} (from the next E-Sys start)"))

    def _sync_options(self):
        """Clean boot greys out the features; labels off greys out 'on demand'. Toggles, summary + Start follow."""
        state = {k: bool(v.get()) for k, v in self.opt_vars.items()}
        clean = state["launch_clean"]
        for key in esys.HOME_TOGGLES:
            self.toggles[key].set_state(not esys.option_disabled(state, key))
        off = esys.options_off(state)
        if clean:
            self.opt_summary.configure(text=self.tr("Clean boot: E-Sys.bat as it is, no OpenLauncher features"),
                                       style="StatWarn.TLabel")
        elif off:
            self.opt_summary.configure(text=self.tr("Off: ") + ", ".join(map(self.tr, off)), style="StatWarn.TLabel")
        else:
            self.opt_summary.configure(text=self.tr("All features on"), style="CardMuted.TLabel")
        self.btn_esys.configure(text=self.tr("▶  Start (clean boot)" if clean else "▶  Start"))

    def _field_cell(self, parent, row, col, label, pad=(0, 16), pady=(0, 10)):
        """Settings form field cell: small label above where the input goes, in a two-column grid."""
        cell = ttk.Frame(parent, style="Card.TFrame")
        cell.grid(row=row, column=col, sticky="ew", padx=pad, pady=pady)
        ttk.Label(cell, text=self.tr(label), style="FieldLabel.TLabel").pack(anchor="w", pady=(0, 3))
        return cell

    def _path_box(self, parent, key, kind):
        """Entry + Browse button for a folder/file setting; leaving the entry (or Enter) saves it."""
        box = ttk.Frame(parent, style="Card.TFrame")
        v = tk.StringVar(value=str(self.cfg.get(key) or ""))
        if key in self.vars:
            v = self.vars[key]
            v.set(str(self.cfg.get(key) or ""))
        else:
            self.vars[key] = v
        entry = ttk.Entry(box, textvariable=v)
        entry.pack(side="left", fill="x", expand=True)
        ttk.Button(box, text=self.tr("Browse"), style="Ghost.TButton",
                   command=lambda k=key, t=kind: self.browse(k, t)).pack(side="left", padx=(6, 0))
        entry.bind("<FocusOut>", lambda _e, k=key: self._field_commit(k), add="+")
        entry.bind("<Return>", lambda _e, k=key: self._field_commit(k), add="+")
        return box

    def _build_settings(self, page):
        C = ui.C
        self.adv_vars = {}
        self.adv_toggles = {}
        # ------------------------------------------------------------------ E-SYS card
        es = ui.card(page, padding=(22, 16))
        es.outer.pack(fill="x")
        ttk.Label(es, text="E-SYS", style="Eyebrow.TLabel").pack(anchor="w", pady=(0, 8))
        form = ttk.Frame(es, style="Card.TFrame")
        form.pack(fill="x")
        form.columnconfigure(0, weight=1, uniform="esyscol")
        form.columnconfigure(1, weight=1, uniform="esyscol")

        # row 0: E-Sys language | Window scale
        v = self.vars["esys_language"] = tk.StringVar(
            value=self.tr(esys.esys_language_label(self.cfg.get("esys_language"))))
        cell = self._field_cell(form, 0, 0, "E-Sys language")
        w = ttk.Combobox(cell, textvariable=v, values=[self.tr(lbl) for _, lbl in esys.ESYS_LANGUAGES],
                         state="readonly")
        w.pack(fill="x")
        w.bind("<<ComboboxSelected>>", lambda _e: self._auto_save())

        v = self.vars["esys_ui_scale"] = tk.StringVar(
            value=self.tr(esys.ui_scale_label(self.cfg.get("esys_ui_scale"))))
        cell = self._field_cell(form, 0, 1, "Window scale", pad=(0, 0))
        w = ttk.Combobox(cell, textvariable=v, values=[self.tr(lbl) for _, lbl in esys.UI_SCALES])
        w.pack(fill="x")
        w.bind("<<ComboboxSelected>>", lambda _e: self._auto_save())
        w.bind("<FocusOut>", lambda _e: self._auto_save(), add="+")
        w.bind("<Return>", lambda _e: self._auto_save(), add="+")

        # row 1: E-Sys folder | psdzdata folder
        cell = self._field_cell(form, 1, 0, "E-Sys folder")
        self._path_box(cell, "esys_dir", "dir").pack(fill="x")
        cell = self._field_cell(form, 1, 1, "psdzdata folder", pad=(0, 0))
        self._path_box(cell, "psdzdata_dir", "dir").pack(fill="x")

        # row 2: Main series | Reference vehicle
        contexts = ["none"] + sorted(os.path.basename(p)
                                     for p in glob.glob(os.path.join(config.DATA, "contexts", "*.xml")))
        v = self.vars["series"] = tk.StringVar(value=series_label(self.cfg.get("series") or "G020"))
        cell = self._field_cell(form, 2, 0, "Main series", pady=(0, 0))
        w = ttk.Combobox(cell, textvariable=v, values=[series_label(c) for c in MAIN_SERIES], height=16)
        w.pack(fill="x")
        w.bind("<<ComboboxSelected>>", lambda _e: self._auto_save())
        w.bind("<FocusOut>", lambda _e: self._auto_save(), add="+")
        w.bind("<Return>", lambda _e: self._auto_save(), add="+")

        v = self.vars["context"] = tk.StringVar(value=str(self.cfg.get("context") or "none"))
        cell = self._field_cell(form, 2, 1, "Reference vehicle", pad=(0, 0), pady=(0, 0))
        w = ttk.Combobox(cell, textvariable=v, values=contexts, state="readonly")
        w.pack(fill="x")
        w.bind("<<ComboboxSelected>>", lambda _e: self._auto_save())

        # ------------------------------------------------------------------ 4 folder cards (one row)
        folders = ttk.Frame(page)
        folders.pack(fill="x", pady=(14, 0))
        for i in range(4):
            folders.columnconfigure(i, weight=1, uniform="folder")
        self.folder_cards = {}
        folder_defs = (
            ("workspace", "Workspace", "dir", "Not set: the default workspace folder is used"),
            ("bimmercode_backups_dir", "BimmerCode backups", "dir", "Not set"),
            ("cheat_sheets_dir", "Cheat sheets", "dir", "Not set"),
            ("ista_db", "ISTA DiagDocDb", "file", "Not set: the shipped option titles are used"),
        )
        for i, (key, title, kind, unset_text) in enumerate(folder_defs):
            c = ui.card(folders, padding=(14, 12))
            c.outer.grid(row=0, column=i, sticky="nsew", padx=(0 if i == 0 else 5, 0 if i == 3 else 5))
            head = ttk.Frame(c, style="Card.TFrame")
            head.pack(fill="x")
            ttk.Label(head, text=self.tr(title), style="CardBold.TLabel").pack(side="left")
            dot = ttk.Label(head, text="●", style="CardMuted.TLabel")
            dot.pack(side="right")
            if key not in self.vars:
                self.vars[key] = tk.StringVar(value=str(self.cfg.get(key) or ""))
            path_lbl = ttk.Label(c, text="", style="CardMuted.TLabel", wraplength=180, justify="left")
            path_lbl.pack(anchor="w", fill="x", pady=(4, 2))
            link = ttk.Label(c, text="", style="Link.TLabel", cursor="hand2")
            link.pack(anchor="w")
            link.bind("<Button-1>", lambda _e, k=key, t=kind: self.browse(k, t))
            self.folder_cards[key] = {"dot": dot, "path": path_lbl, "link": link, "unset": unset_text}
            if key == "ista_db":
                self.ista_status = path_lbl
                self.vars[key].trace_add("write", lambda *_: self._refresh_folder_cards())

        # ------------------------------------------------------------------ Appearance | Chassis lookup
        cols = ttk.Frame(page)
        cols.pack(fill="x", pady=(14, 0))
        cols.columnconfigure(0, weight=1, uniform="twocol")
        cols.columnconfigure(1, weight=1, uniform="twocol")

        ap = ui.card(cols, padding=(18, 14))
        ap.outer.grid(row=0, column=0, sticky="nsew", padx=(0, 6))
        ttk.Label(ap, text="APPEARANCE", style="Eyebrow.TLabel").pack(anchor="w")
        ttk.Label(ap, text=self.tr("Appearance"), style="CardH.TLabel").pack(anchor="w", pady=(2, 8))
        ttk.Label(ap, text=self.tr("Point color"), style="FieldLabel.TLabel").pack(anchor="w", pady=(0, 5))
        sw_wrap = ttk.Frame(ap, style="Card.TFrame")
        sw_wrap.pack(anchor="w")
        self.swatches = {}
        selected_key = ui.normalize_accent(self.cfg.get("ui_accent"))
        for i, (key, label, hexv) in enumerate(ui.ACCENTS):
            sw = ui.Swatch(sw_wrap, hexv, selected=(key == selected_key),
                           command=lambda h, k=key: self._pick_accent(k), bg=C["card"])
            sw.grid(row=i // 6, column=i % 6, padx=(0, 6), pady=(0, 6))
            self.swatches[key] = sw
        self.accent_name = tk.StringVar(value=self.tr(ui.accent_label(selected_key)))
        ttk.Label(ap, textvariable=self.accent_name, style="CardMuted.TLabel").pack(anchor="w", pady=(2, 10))
        looks = ttk.Frame(ap, style="Card.TFrame")
        looks.pack(fill="x")
        c1 = ttk.Frame(looks, style="Card.TFrame")
        c1.pack(side="left", fill="x", expand=True, padx=(0, 10))
        ttk.Label(c1, text=self.tr("UI language"), style="FieldLabel.TLabel").pack(anchor="w", pady=(0, 3))
        v = self.vars["ui_language"] = tk.StringVar(
            value=UI_LANGUAGES.get(self.cfg.get("ui_language"), UI_LANGUAGES["ko-KR"]))
        w = ttk.Combobox(c1, textvariable=v, values=list(UI_LANGUAGES.values()), state="readonly")
        w.pack(fill="x")
        w.bind("<<ComboboxSelected>>", lambda _e: self._language_choice())
        c2 = ttk.Frame(looks, style="Card.TFrame")
        c2.pack(side="left", fill="x", expand=True)
        ttk.Label(c2, text=self.tr("Theme"), style="FieldLabel.TLabel").pack(anchor="w", pady=(0, 3))
        self.theme_var = tk.StringVar(value=self.tr(ui.theme_label(self.cfg.get("ui_theme"))))
        w = ttk.Combobox(c2, textvariable=self.theme_var, state="readonly",
                         values=[self.tr(ui.theme_label(k)) for k in ui.THEME_KEYS])
        w.pack(fill="x")
        w.bind("<<ComboboxSelected>>", lambda _e: self._theme_choice())

        cl = ui.card(cols, padding=(18, 14))
        cl.outer.grid(row=0, column=1, sticky="nsew", padx=(6, 0))
        ttk.Label(cl, text="CHASSIS LOOKUP", style="Eyebrow.TLabel").pack(anchor="w")
        ttk.Label(cl, text=self.tr("Chassis lookup"), style="CardH.TLabel").pack(anchor="w", pady=(2, 8))
        ttk.Label(cl, text=self.tr("Chassis code"), style="FieldLabel.TLabel").pack(anchor="w", pady=(0, 3))
        self.chassis_var = tk.StringVar(value=self._default_chassis())
        chassis_box = ttk.Combobox(cl, textvariable=self.chassis_var, values=list(CHASSIS_TARGET),
                                   state="readonly", width=14)
        chassis_box.pack(anchor="w", pady=(0, 8))
        chassis_box.bind("<<ComboboxSelected>>", lambda _e: self._chassis_lookup())
        look_box = tk.Frame(cl, bg=C["border"])
        look_box.pack(fill="x", pady=(2, 0))
        look_in = ttk.Frame(look_box, style="Card2.TFrame", padding=(12, 10))
        look_in.pack(fill="both", expand=True, padx=1, pady=1)
        r1 = ttk.Frame(look_in, style="Card2.TFrame")
        r1.pack(fill="x")
        ttk.Label(r1, text=self.tr("E-Sys connection target"), style="Card2Muted.TLabel").pack(side="left")
        self.chassis_target_var = tk.StringVar(value="–")
        ttk.Label(r1, textvariable=self.chassis_target_var, style="Card2Value.TLabel").pack(side="right")
        r2 = ttk.Frame(look_in, style="Card2.TFrame")
        r2.pack(fill="x", pady=(6, 0))
        ttk.Label(r2, text=self.tr("Main series"), style="Card2Muted.TLabel").pack(side="left")
        self.chassis_series_var = tk.StringVar(value="–")
        ttk.Label(r2, textvariable=self.chassis_series_var, style="Card2Value.TLabel").pack(side="right")

        # ------------------------------------------------------------------ Cheat key storage info (v2.1)
        ck = ui.card(page, padding=(20, 14))
        ck.outer.pack(fill="x", pady=(14, 0))
        ck_left = ttk.Frame(ck, style="Card.TFrame")
        ck_left.pack(side="left", fill="x", expand=True)
        ttk.Label(ck_left, text="CHEAT KEYS", style="Eyebrow.TLabel").pack(anchor="w")
        ttk.Label(ck_left, text=self.tr("Cheat key storage info (start / end / mask)"),
                  style="CardH.TLabel").pack(anchor="w", pady=(2, 4))
        ttk.Label(ck_left, text=self.tr("Show [group=3000, start=2, end=2, mask=00000010b] in FDL editor comments. "
                                        "Applies after E-Sys restarts."),
                  style="CardMuted.TLabel", wraplength=620, justify="left").pack(anchor="w")
        ck_right = ttk.Frame(ck, style="Card.TFrame")
        ck_right.pack(side="right", anchor="n", padx=(16, 0))
        self.storage_info_var = tk.BooleanVar(value=config.show_storage_info(self.cfg))
        self.adv_vars["show_storage_info"] = self.storage_info_var
        ck_toggle = ui.ToggleSwitch(ck_right, self.storage_info_var,
                                    command=lambda: self._advanced_toggled("show_storage_info"), bg=C["card"])
        ck_toggle.pack(side="right")
        self.adv_toggles["show_storage_info"] = ck_toggle

        # ------------------------------------------------------------------ Advanced (toggles + auto-save note)
        adv = ui.card(page, padding=(20, 14))
        adv.outer.pack(fill="x", pady=(14, 0))
        head = ttk.Frame(adv, style="Card.TFrame")
        head.pack(fill="x")
        left = ttk.Frame(head, style="Card.TFrame")
        left.pack(side="left")
        ttk.Label(left, text="ADVANCED", style="Eyebrow.TLabel").pack(anchor="w")
        ttk.Label(left, text=self.tr("Advanced"), style="CardH.TLabel").pack(anchor="w", pady=(2, 0))
        right = ttk.Frame(head, style="Card.TFrame")
        right.pack(side="right", anchor="n", pady=(2, 0))
        ttk.Label(right, text="●", style="StatOk.TLabel").pack(side="left")
        self.autosave_var = tk.StringVar(value=self.tr("Saved automatically to config.json"))
        ttk.Label(right, textvariable=self.autosave_var, style="CardMuted.TLabel").pack(side="left", padx=(4, 0))
        self.autosave_time = tk.StringVar(value="")
        ttk.Label(right, textvariable=self.autosave_time, style="CardMuted.TLabel").pack(side="left", padx=(4, 0))
        grid = ttk.Frame(adv, style="Card.TFrame")
        grid.pack(fill="x", pady=(10, 0))
        adv_defs = (
            ("export_all_versions", "Export every CAFD version"),
            ("try_untested_esys", "Try anyway (untested E-Sys)"),
            ("auto_update_defs", "Update automatically (definitions · names data only)"),
            ("close_on_launch", "Close when E-Sys starts"),
        )
        for i, (key, label) in enumerate(adv_defs):
            grid.columnconfigure(i % 2, weight=1, uniform="adv")
            var = tk.BooleanVar(value=bool(self.cfg.get(key)))
            self.adv_vars[key] = var
            cell = ttk.Frame(grid, style="Card.TFrame")
            cell.grid(row=i // 2, column=i % 2, sticky="w", padx=(0, 16), pady=4)
            ts = ui.ToggleSwitch(cell, var, command=lambda k=key: self._advanced_toggled(k), bg=C["card"])
            ts.pack(side="left")
            lbl = ttk.Label(cell, text=self.tr(label), style="Card.TLabel", cursor="hand2")
            lbl.pack(side="left", padx=(8, 0))
            lbl.bind("<Button-1>", lambda _e, k=key: self.adv_toggles[k].invoke())
            self.adv_toggles[key] = ts
        self.all_versions = self.adv_vars["export_all_versions"]
        self.try_untested = self.adv_vars["try_untested_esys"]
        self.auto_update_var = self.adv_vars["auto_update_defs"]
        self.close_on_launch_var = self.adv_vars["close_on_launch"]

        # ------------------------------------------------------------------ Shortcuts (kept from v1)
        sc = ui.card(page, padding=(20, 14))
        sc.outer.pack(fill="x", pady=(14, 0))
        ttk.Label(sc, text="SHORTCUTS", style="Eyebrow.TLabel").pack(anchor="w")
        ttk.Label(sc, text=self.tr("Shortcuts"), style="CardH.TLabel").pack(anchor="w", pady=(2, 4))
        ttk.Label(sc, text=self.tr("Create shortcuts that point to OpenLauncher.bat"),
                  style="CardMuted.TLabel").pack(anchor="w", pady=(0, 8))
        row = ttk.Frame(sc, style="Card.TFrame")
        row.pack(anchor="w")
        ttk.Button(row, text=self.tr("Create desktop shortcut"),
                   command=self.make_desktop_shortcut).pack(side="left")
        ttk.Button(row, text=self.tr("Create Start menu shortcut"),
                   command=self.make_start_menu_shortcut).pack(side="left", padx=(10, 0))

        self._refresh_folder_cards()
        self._chassis_lookup()

    # ------------------------------------------------------------------ settings actions (auto-save)
    def _mark_autosave(self):
        """Right side of the Advanced card: the dot is always green; add the time of the last save."""
        self.autosave_time.set("· " + time.strftime("%H:%M:%S"))

    def _auto_save(self):
        """Dropdown / entry changed: write config.json now (the Advanced card's green dot note says so)."""
        self.save(quiet=True)
        self._mark_autosave()
        self.write(self.tr("Saved automatically to config.json"))

    def _field_commit(self, key=None):
        """A settings entry lost focus / got Enter: save it if it actually changed."""
        before = _cfg_snapshot(self.cfg)
        self.save(quiet=True)
        if _cfg_snapshot(self.cfg) != before or key is None:
            self._mark_autosave()
            self.write(self.tr("Saved automatically to config.json"))

    def _advanced_toggled(self, key):
        self.cfg[key] = bool(self.adv_vars[key].get())
        config.save(self.cfg)
        self.cfg = config.load()
        self._mark_autosave()
        self.write(self.tr("Saved automatically to config.json"))

    def _pick_accent(self, key):
        """Appearance swatch clicked: save ui_accent right away, then offer a restart so it applies."""
        key = ui.normalize_accent(key)
        if key == ui.normalize_accent(self.cfg.get("ui_accent")):
            return
        self.cfg["ui_accent"] = key
        config.save(self.cfg)
        self.cfg = config.load()
        self.accent_name.set(self.tr(ui.accent_label(key)))
        for k, sw in self.swatches.items():
            sw.set_selected(k == key)
        self._mark_autosave()
        self.write(self.tr("Point color: {name}").format(name=self.tr(ui.accent_label(key))))
        self._theme_changed()

    def _theme_choice(self):
        self.save(quiet=True)
        self._mark_autosave()
        self._theme_changed()

    def _language_choice(self):
        self.save(quiet=True)
        self._mark_autosave()
        if (self.cfg.get("ui_language") or "") != (self._run_language or ""):
            if messagebox.askyesno(self.tr("Language"),
                                   self.tr("Language changed. Restart OpenLauncher now to switch languages?")):
                self.restart()
            else:
                self.write(self.tr("Restart OpenLauncher to switch languages."))

    def _default_chassis(self):
        """A chassis that belongs to the current main series, so the lookup shows something useful.

        'G030' -> 'G30' first (the chassis the series is named after, e.g. BMW G30 -> S15A / G030), then any other
        chassis of that series from psdzdata's tables."""
        series = (self.cfg.get("series") or "").upper()
        preferred = f"{series[0]}{int(series[1:])}" if len(series) > 1 and series[1:].isdigit() else series
        if preferred in CHASSIS_TARGET and CHASSIS_SERIES.get(preferred) == series:
            return preferred
        for ch in CHASSIS_TARGET:
            if CHASSIS_SERIES.get(ch) == series:
                return ch
        return ""

    def _chassis_lookup(self):
        ch = (self.chassis_var.get() or "").strip()
        self.chassis_target_var.set(CHASSIS_TARGET.get(ch, "–") or "–")
        self.chassis_series_var.set(CHASSIS_SERIES.get(ch, "–") or "–")

    def _refresh_folder_cards(self):
        """Folder cards: green dot + path when set, gray dot + 'Not set' + Choose when empty."""
        if not getattr(self, "folder_cards", None):
            return
        for key, parts in self.folder_cards.items():
            raw = (self.vars[key].get() or "").strip() if key in self.vars else ""
            dot, path, link = parts["dot"], parts["path"], parts["link"]
            if key == "workspace":
                shown = raw or config.Paths(self.cfg).workspace
                path.configure(text=shown, style="StatOk.TLabel")
                dot.configure(style="StatOk.TLabel")
                link.configure(text=self.tr("Change"))
                continue
            if key == "ista_db" and raw:
                level, text = config.ista_db_status(raw)
                if level == "ok":
                    path.configure(text=raw, style="StatOk.TLabel")
                    dot.configure(style="StatOk.TLabel")
                else:
                    path.configure(text=self.tr(text), style="StatBad.TLabel")
                    dot.configure(style="StatBad.TLabel")
                link.configure(text=self.tr("Change"))
                continue
            if raw:
                path.configure(text=raw, style="StatOk.TLabel")
                dot.configure(style="StatOk.TLabel")
                link.configure(text=self.tr("Change"))
            else:
                path.configure(text=self.tr(parts["unset"]), style="CardMuted.TLabel")
                dot.configure(style="CardMuted.TLabel")
                link.configure(text=self.tr("Choose"))

    # ------------------------------------------------------------------ System page
    def _status_card(self, parent, col, title, glyph):
        c = ui.card(parent, padding=(16, 12))
        c.outer.grid(row=0, column=col, sticky="nsew", padx=(0 if col == 0 else 6, 0 if col == 2 else 6))
        head = ttk.Frame(c, style="Card.TFrame")
        head.pack(fill="x")
        ttk.Label(head, text=glyph, style="CardMuted.TLabel").pack(side="left")
        dot = ttk.Label(head, text="●", style="CardMuted.TLabel")
        dot.pack(side="right")
        ttk.Label(c, text=self.tr(title), style="CardBold.TLabel").pack(anchor="w", pady=(4, 0))
        value = tk.StringVar(value="…")
        value_lbl = ttk.Label(c, textvariable=value, style="Card.TLabel", wraplength=270, justify="left")
        value_lbl.pack(anchor="w", pady=(2, 0))
        detail = tk.StringVar(value="")
        ttk.Label(c, textvariable=detail, style="CardMuted.TLabel", wraplength=270, justify="left").pack(anchor="w")
        extra = tk.StringVar(value="")
        ttk.Label(c, textvariable=extra, style="CardMuted.TLabel", wraplength=270, justify="left").pack(anchor="w")
        return {"card": c, "dot": dot, "value": value, "value_lbl": value_lbl, "detail": detail, "extra": extra}

    def _build_system(self, page):
        C = ui.C
        # ------------------------------------------------------------------ OS banner
        osb = ui.card(page, padding=(22, 16))
        osb.outer.pack(fill="x")
        left = ttk.Frame(osb, style="Card.TFrame")
        left.pack(side="left", fill="x", expand=True)
        ttk.Label(left, text="WINDOWS", style="Eyebrow.TLabel").pack(anchor="w")
        self.sys_os_name = tk.StringVar(value="…")
        ttk.Label(left, textvariable=self.sys_os_name, style="Big.TLabel").pack(anchor="w", pady=(2, 2))
        self.sys_os_sub = tk.StringVar(value="")
        ttk.Label(left, textvariable=self.sys_os_sub, style="CardMuted.TLabel").pack(anchor="w")
        right = ttk.Frame(osb, style="Card.TFrame")
        right.pack(side="right", anchor="n")
        self.sys_read_note = tk.StringVar(value=self.tr("Reading..."))
        ttk.Label(right, textvariable=self.sys_read_note, style="CardMuted.TLabel").pack(anchor="e")
        link = ttk.Label(right, text=self.tr("↻ Refresh"), style="Link.TLabel", cursor="hand2")
        link.pack(anchor="e", pady=(6, 0))
        link.bind("<Button-1>", lambda _e: self.refresh_system_info())
        self.sys_refresh_link = link

        # ------------------------------------------------------------------ 3 status cards (1x3)
        cards = ttk.Frame(page)
        cards.pack(fill="x", pady=(14, 0))
        for i in range(3):
            cards.columnconfigure(i, weight=1, uniform="sys3")
        self.sys_cards = {
            "cpu": self._status_card(cards, 0, "CPU", "▣"),
            "memory": self._status_card(cards, 1, "Memory", "▦"),
            "vehicle": self._status_card(cards, 2, "Vehicle link (ENET)", "⇄"),
        }
        self.sys_mem_bar = ui.GaugeBar(self.sys_cards["memory"]["card"], percent=0, height=8, bg=C["card"])
        self.sys_mem_bar.pack(fill="x", pady=(8, 0))

        # ------------------------------------------------------------------ Storage
        st = ui.card(page, padding=(20, 14))
        st.outer.pack(fill="x", pady=(14, 0))
        sh = ttk.Frame(st, style="Card.TFrame")
        sh.pack(fill="x")
        sl = ttk.Frame(sh, style="Card.TFrame")
        sl.pack(side="left")
        ttk.Label(sl, text="STORAGE", style="Eyebrow.TLabel").pack(anchor="w")
        ttk.Label(sl, text=self.tr("Storage"), style="CardH.TLabel").pack(anchor="w", pady=(2, 0))
        self.sys_storage_note = tk.StringVar(value="")
        ttk.Label(sh, textvariable=self.sys_storage_note, style="CardMuted.TLabel").pack(side="left", padx=(16, 8),
                                                                                      pady=(10, 0))
        self.storage_list = ttk.Frame(st, style="Card.TFrame")
        self.storage_list.pack(fill="x", pady=(10, 0))
        self.storage_gauges = []

        # ------------------------------------------------------------------ Network
        nt = ui.card(page, padding=(20, 14))
        nt.outer.pack(fill="x", pady=(14, 0))
        ttk.Label(nt, text="NETWORK", style="Eyebrow.TLabel").pack(anchor="w")
        ttk.Label(nt, text=self.tr("Network"), style="CardH.TLabel").pack(anchor="w", pady=(2, 8))
        self.network_table = ttk.Frame(nt, style="Card.TFrame")
        self.network_table.pack(fill="x")
        self._network_cols = (("Adapter", 6, "w"), ("MAC", 3, "w"), ("IP", 2, "e"), ("Gateway", 2, "e"),
                              ("Status", 2, "e"))
        for ci, (title, wgt, anchor) in enumerate(self._network_cols):
            self.network_table.columnconfigure(ci, weight=wgt, uniform="netcol")
            ttk.Label(self.network_table, text=self.tr(title), style="Eyebrow.TLabel", anchor=anchor).grid(
                row=0, column=ci, sticky="ew", padx=(0, 10), pady=(0, 4))
        ttk.Label(nt, text=self.tr("Adapters that are not connected are hidden"),
                  style="CardMuted.TLabel").pack(anchor="w", pady=(6, 0))

        # ------------------------------------------------------------------ E-Sys memory (-Xmx)
        mm = ui.card(page, padding=(20, 16))
        mm.outer.pack(fill="x", pady=(14, 0))
        ttk.Label(mm, text="E-SYS MEMORY", style="Eyebrow.TLabel").pack(anchor="w")
        ttk.Label(mm, text=self.tr("E-Sys memory"), style="CardH.TLabel").pack(anchor="w", pady=(2, 2))
        ttk.Label(mm, text=self.tr("The most memory E-Sys (Java) may use · applies from the next E-Sys start"),
                  style="CardMuted.TLabel").pack(anchor="w", pady=(0, 10))
        chips = ttk.Frame(mm, style="Card.TFrame")
        chips.pack(fill="x")
        self.mem_chips = {}
        self._mem_selected = self._memory_chip_from_cfg()
        for key, label, mb in MEMORY_CHIPS:
            text = self.tr(label) if label in ("Default", "Custom") else label
            b = ttk.Button(chips, text=text, style="ChipOn.TButton" if key == self._mem_selected else "Chip.TButton",
                           command=lambda k=key: self._pick_memory_chip(k))
            b.pack(side="left", padx=(0, 6))
            self.mem_chips[key] = b
        self.btn_mem_apply = ttk.Button(chips, text=self.tr("Apply"), style="Accent.TButton",
                                        command=self.apply_memory_setting)
        self.btn_mem_apply.pack(side="right")
        self.mem_unit_var = tk.StringVar(value="MB")
        ttk.Combobox(chips, textvariable=self.mem_unit_var, values=["MB", "GB"], width=4,
                     state="readonly").pack(side="right", padx=(0, 6))
        self.mem_entry_var = tk.StringVar(value="")
        self.mem_entry = ttk.Entry(chips, textvariable=self.mem_entry_var, width=9)
        self.mem_entry.pack(side="right", padx=(16, 4))

        scale_head = ttk.Frame(mm, style="Card.TFrame")
        scale_head.pack(fill="x", pady=(12, 2))
        self.mem_min_var = tk.StringVar(value="256 MB")
        ttk.Label(scale_head, textvariable=self.mem_min_var, style="CardMuted.TLabel").pack(side="left")
        self.mem_max_var = tk.StringVar(value="")
        ttk.Label(scale_head, textvariable=self.mem_max_var, style="CardMuted.TLabel").pack(side="right")
        self.mem_bar = tk.Canvas(mm, height=22, bg=C["card"], highlightthickness=0, bd=0)
        self.mem_bar.pack(fill="x")
        self.mem_bar.bind("<Configure>", lambda _e: self._draw_mem_bar())
        self.mem_rec_var = tk.StringVar(value="")
        ttk.Label(mm, textvariable=self.mem_rec_var, style="StatOk.TLabel").pack(anchor="w", pady=(4, 0))
        self.mem_now_var = tk.StringVar(value="")
        ttk.Label(mm, textvariable=self.mem_now_var, style="Card.TLabel").pack(anchor="w", pady=(4, 0))
        self.mem_run_var = tk.StringVar(value="")
        ttk.Label(mm, textvariable=self.mem_run_var, style="CardMuted.TLabel").pack(anchor="w", pady=(2, 0))
        self.mem_default_var = tk.StringVar(value="")
        ttk.Label(mm, textvariable=self.mem_default_var, style="CardMuted.TLabel").pack(anchor="w", pady=(2, 0))
        self.mem_pending_var = tk.StringVar(value="")
        ttk.Label(mm, textvariable=self.mem_pending_var, style="CardMuted.TLabel").pack(anchor="w", pady=(6, 0))
        self.mem_msg_var = tk.StringVar(value="")
        self.mem_msg_lbl = ttk.Label(mm, textvariable=self.mem_msg_var, style="CardMuted.TLabel",
                                     wraplength=760, justify="left")
        self.mem_msg_lbl.pack(anchor="w", pady=(2, 0))

        self._refresh_memory_labels()

    def _memory_chip_from_cfg(self):
        mb = config.esys_memory_mb(self.cfg)
        if mb <= 0:
            return "default"
        for key, _label, value in MEMORY_CHIPS:
            if value == mb:
                return key
        return "custom"

    def _pick_memory_chip(self, key):
        self._mem_selected = key
        for k, b in self.mem_chips.items():
            b.configure(style="ChipOn.TButton" if k == key else "Chip.TButton")
        if key == "custom":
            self.mem_entry.focus_set()
            self.mem_pending_var.set("")
            return
        mb = next((v for k, _l, v in MEMORY_CHIPS if k == key), 0)
        self.mem_entry_var.set("" if mb == 0 else (str(mb // 1024) if mb % 1024 == 0 else str(mb)))
        if mb == 0:
            self.mem_pending_var.set(self.tr("Next: E-Sys default"))
        else:
            self.mem_pending_var.set(self.tr("Next: {text} (-Xmx{mb}m)").format(
                text=system_info.memory_label(mb), mb=mb))

    def _mem_error(self, text):
        self.mem_msg_var.set(text)
        self.mem_msg_lbl.configure(style="StatBad.TLabel")

    def apply_memory_setting(self):
        """System page > E-Sys memory > Apply: validate, save to config.json (esys_memory_mb), refresh labels."""
        key = self._mem_selected
        if key == "custom":
            mb = system_info.parse_memory_value(self.mem_entry_var.get(), self.mem_unit_var.get())
            if mb is None:
                self._mem_error(self.tr("Enter a number (for example 1536)"))
                return
        else:
            mb = next((v for k, _l, v in MEMORY_CHIPS if k == key), 0)
        total = (self.sys_snapshot or {}).get("total_bytes") or 0
        ok, reason = system_info.validate_memory_mb(mb, total)
        if not ok:
            if "{gb}" in reason:
                text = self.tr(reason).format(gb=system_info.memory_label(system_info.max_memory_mb(total)))
            else:
                text = self.tr(reason)
            self._mem_error(text)
            return
        self.cfg["esys_memory_mb"] = mb
        config.save(self.cfg)
        self.cfg = config.load()
        self._mark_autosave()
        self._refresh_memory_labels()
        if mb == 0:
            msg = self.tr("E-Sys memory set to the default — applies from the next E-Sys start")
        else:
            msg = self.tr("E-Sys memory set to {text} (-Xmx{mb}m) — applies from the next E-Sys start").format(
                text=system_info.memory_label(mb), mb=mb)
        self.mem_msg_var.set(msg)
        self.mem_msg_lbl.configure(style="StatOk.TLabel")
        self.write(msg)

    def _refresh_memory_labels(self):
        total = (self.sys_snapshot or {}).get("total_bytes") or 0
        max_mb = system_info.max_memory_mb(total)
        rec_mb = system_info.recommend_memory_mb(total)
        try:
            self._esys_default_xmx = esys.default_xmx_mb(self.cfg.get("esys_dir") or "")
        except Exception:  # noqa: BLE001 - informational only
            self._esys_default_xmx = 0
        if max_mb:
            self.mem_max_var.set(self.tr("At most {gb} (half of this PC's memory)").format(
                gb=system_info.memory_label(max_mb)))
            self.mem_rec_var.set(self.tr("Recommended for this PC: {gb}").format(
                gb=system_info.memory_label(rec_mb)))
        else:
            self.mem_max_var.set("")
            self.mem_rec_var.set("")
        mb = config.esys_memory_mb(self.cfg)
        if mb > 0:
            self.mem_now_var.set(self.tr("Now: {text} (-Xmx{mb}m)").format(
                text=system_info.memory_label(mb), mb=mb))
        elif self._esys_default_xmx:
            self.mem_now_var.set(self.tr("Now: E-Sys default ({gb})").format(
                gb=system_info.memory_label(self._esys_default_xmx)))
        else:
            self.mem_now_var.set(self.tr("Now: E-Sys default"))
        if self._esys_default_xmx:
            self.mem_default_var.set(self.tr("Default = the setting inside E-Sys ({gb})").format(
                gb=system_info.memory_label(self._esys_default_xmx)))
        else:
            self.mem_default_var.set(self.tr("Default = the setting inside E-Sys"))
        running = bool((self.sys_snapshot or {}).get("esys_running"))
        self.mem_run_var.set(self.tr("E-Sys now: running") if running else self.tr("E-Sys now: not running"))
        self._draw_mem_bar()

    def _draw_mem_bar(self):
        cv = self.mem_bar
        cv.delete("all")
        C = ui.C
        total = (self.sys_snapshot or {}).get("total_bytes") or 0
        max_mb = system_info.max_memory_mb(total)
        rec_mb = system_info.recommend_memory_mb(total)
        w = cv.winfo_width() if cv.winfo_width() > 1 else 480
        h = 22
        y0, y1 = 7, 15
        cv.create_rectangle(0, y0, w, y1, fill=C["card2"], outline=C["card2"])
        if not max_mb:
            return
        shown = config.esys_memory_mb(self.cfg) or self._esys_default_xmx
        frac = max(0.0, min(1.0, shown / float(max_mb))) if shown else 0.0
        fw = int(w * frac)
        if fw > 0:
            fw = max(fw, 8)
            cv.create_rectangle(0, y0, fw, y1, fill=C["accent"], outline=C["accent"])
        if rec_mb:
            x = int(w * min(1.0, rec_mb / float(max_mb)))
            cv.create_line(x, 1, x, h - 1, fill=C["ok"], width=2)

    def refresh_system_info(self):
        """Read this PC's OS / CPU / memory / storage / network in a background thread (the window stays alive)."""
        if self.sys_loading:
            return
        self.sys_loading = True
        self.sys_read_note.set(self.tr("Reading..."))

        def work():
            try:
                snap = system_info.snapshot()
                try:
                    snap["esys_running"] = esys_running()
                except Exception:  # noqa: BLE001
                    snap["esys_running"] = False
            except Exception:  # noqa: BLE001
                snap = None
            self.q.put(lambda: self._apply_system_snapshot(snap))
        threading.Thread(target=work, daemon=True).start()

    def _apply_system_snapshot(self, snap):
        self.sys_loading = False
        if not snap:
            self.sys_read_note.set(self.tr("Could not read this PC's information"))
            return
        self.sys_snapshot = snap
        o = snap.get("os") or {}
        self.sys_os_name.set(o.get("name") or "PC")
        parts = []
        if o.get("build"):
            parts.append(self.tr("Build {build}").format(build=o["build"]))
        if o.get("host"):
            parts.append(o["host"])
        self.sys_os_sub.set(" · ".join(parts))
        self.sys_read_note.set(self.tr("Read at {time}").format(time=snap.get("read_at") or o.get("read_at") or ""))

        c = snap.get("cpu") or {}
        card = self.sys_cards["cpu"]
        card["value"].set(c.get("name") or "-")
        card["detail"].set(self.tr("Cores: {c} · Threads: {t}").format(c=c.get("cores") or 0, t=c.get("threads") or 0))
        card["extra"].set(self.tr("Board: {b}").format(b=c["board"]) if c.get("board") else "")
        card["dot"].configure(style="StatOk.TLabel" if c.get("name") else "CardMuted.TLabel")

        m = snap.get("memory") or {}
        card = self.sys_cards["memory"]
        total, used = m.get("total") or 0, m.get("used") or 0
        card["value"].set("{used} / {total}".format(used=system_info.gb_text(used, 2),
                                                    total=system_info.gb_text(total, 2)))
        card["detail"].set(self.tr("{pct}% in use").format(pct=m.get("percent") or 0))
        self.sys_mem_bar.set(m.get("percent") or 0)
        card["dot"].configure(style="StatOk.TLabel" if total else "CardMuted.TLabel")

        card = self.sys_cards["vehicle"]
        veh = snap.get("vehicle")
        if veh:
            card["value"].set(veh.get("ip") or "")
            card["value_lbl"].configure(style="WarnVal.TLabel")
            card["detail"].set(self.tr("Cable connected"))
            card["extra"].set(veh.get("description") or veh.get("name") or "")
            card["dot"].configure(style="StatWarn.TLabel")
        else:
            card["value"].set(self.tr("Not connected"))
            card["value_lbl"].configure(style="CardMuted.TLabel")
            card["detail"].set(self.tr("No 169.254.x.x link-local address"))
            card["extra"].set("")
            card["dot"].configure(style="CardMuted.TLabel")

        disks = (snap.get("storage") or {}).get("disks") or []
        self._fill_storage(disks)
        self.sys_storage_note.set(self.tr("Found automatically · {n}").format(n=len(disks)))
        self._fill_network(snap.get("network") or [])
        self._refresh_memory_labels()

    def _fill_storage(self, disks):
        for child in self.storage_list.winfo_children():
            child.destroy()
        self.storage_gauges = []
        C = ui.C
        if not disks:
            ttk.Label(self.storage_list, text=self.tr("No storage information"),
                      style="CardMuted.TLabel").pack(anchor="w")
            return
        healthy_text = {"healthy": "Healthy", "warning": "Warning", "unhealthy": "Unhealthy"}
        kind_text = {"nvme": "NVMe SSD", "ssd": "SSD", "hdd": "HDD", "disk": "Disk"}
        for disk in disks:
            card = ui.card(self.storage_list, padding=(14, 10))
            card.outer.pack(fill="x", pady=(0, 8))
            head = ttk.Frame(card, style="Card.TFrame")
            head.pack(fill="x")
            ttk.Label(head, text="▤", style="CardMuted.TLabel").pack(side="left", padx=(0, 8))
            ttk.Label(head, text=disk.get("model") or "Disk", style="CardBold.TLabel").pack(side="left")
            h = disk.get("healthy") or "unknown"
            hstyle = {"healthy": "StatOk.TLabel", "warning": "StatWarn.TLabel",
                      "unhealthy": "StatBad.TLabel"}.get(h, "CardMuted.TLabel")
            ttk.Label(head, text=self.tr(healthy_text.get(h, "Unknown")), style=hstyle).pack(side="right")
            tags = ttk.Frame(card, style="Card.TFrame")
            tags.pack(fill="x", pady=(5, 0))
            kind = disk.get("kind") or "disk"
            kind_lbl = (self.tr("USB drive") if kind == "usb"
                        else (self.tr("Disk") if kind == "disk" else kind_text.get(kind, "Disk")))
            tk.Label(tags, text=kind_lbl, bg=C["card2"], fg=C["accent_hi"], font=self.f["small"],
                     padx=7, pady=1, bd=0).pack(side="left")
            if disk.get("size"):
                tk.Label(tags, text=system_info.gb_text(disk["size"], 1), bg=C["card2"], fg=C["muted"],
                         font=self.f["small"], padx=7, pady=1, bd=0).pack(side="left", padx=(6, 0))
            if any(v.get("system") for v in disk.get("volumes") or []):
                tk.Label(tags, text=self.tr("System disk"), bg=C["card2"], fg=C["muted"], font=self.f["small"],
                         padx=7, pady=1, bd=0).pack(side="left", padx=(6, 0))
            for vol in disk.get("volumes") or []:
                row = ttk.Frame(card, style="Card.TFrame")
                row.pack(fill="x", pady=(8, 0))
                ttk.Label(row, text=vol.get("letter") or "", style="CardBold.TLabel").pack(side="left")
                if vol.get("label"):
                    ttk.Label(row, text=vol["label"], style="CardMuted.TLabel").pack(side="left", padx=(8, 0))
                ttk.Label(row, text=self.tr("free {free} of {total} · {pct}%").format(
                    free=system_info.gb_text(vol.get("free") or 0, 1),
                    total=system_info.gb_text(vol.get("size") or 0, 1), pct=vol.get("percent") or 0),
                    style="CardMuted.TLabel").pack(side="right")
                bar = ui.GaugeBar(card, percent=vol.get("percent") or 0, height=8, bg=C["card"])
                bar.pack(fill="x", pady=(5, 2))
                self.storage_gauges.append(bar)

    def _fill_network(self, adapters):
        for w in self._network_row_widgets:
            w.destroy()
        self._network_row_widgets = []
        if not adapters:
            lbl = ttk.Label(self.network_table, text=self.tr("No connected adapters"), style="CardMuted.TLabel")
            lbl.grid(row=1, column=0, columnspan=5, sticky="w", pady=(2, 0))
            self._network_row_widgets.append(lbl)
            return
        for i, a in enumerate(adapters):
            r = 1 + i
            kind = a.get("kind")
            is_vehicle = kind == "vehicle"
            status_style = "StatWarn.TLabel" if is_vehicle else "StatOk.TLabel"
            status_text = self.tr("Vehicle link") if is_vehicle else self.tr("Internet")
            ip_style = "WarnVal.TLabel" if is_vehicle else "Val.TLabel"
            name, desc = a.get("name") or "", a.get("description") or ""
            display = desc or name
            if desc and name and name != desc:
                display = f"{desc} ({name})"
            if len(display) > 48:
                display = desc or name                                       # keep the table column readable
            w1 = ttk.Label(self.network_table, text=display, style="Card.TLabel", anchor="w")
            w1.grid(row=r, column=0, sticky="ew", padx=(0, 10), pady=(3, 3))
            w2 = ttk.Label(self.network_table, text=a.get("mac") or "-", style="CardMuted.TLabel", anchor="w")
            w2.grid(row=r, column=1, sticky="ew", padx=(0, 10))
            w3 = ttk.Label(self.network_table, text=a.get("ip") or "-", style=ip_style, anchor="e")
            w3.grid(row=r, column=2, sticky="ew", padx=(0, 10))
            w4 = ttk.Label(self.network_table, text=a.get("gateway") or "-", style="CardMuted.TLabel", anchor="e")
            w4.grid(row=r, column=3, sticky="ew", padx=(0, 10))
            w5 = ttk.Label(self.network_table, text=status_text, style=status_style, anchor="e")
            w5.grid(row=r, column=4, sticky="ew")
            self._network_row_widgets.extend([w1, w2, w3, w4, w5])

    def _build_activity(self, page):
        bar = ttk.Frame(page)
        bar.pack(fill="x", pady=(0, 8))
        ttk.Button(bar, text=self.tr("Open logs folder"), style="Ghost.TButton",
                   command=lambda: self.open_dir(config.paths().logs)).pack(side="right")
        ttk.Button(bar, text=self.tr("Clear"), style="Ghost.TButton",
                   command=lambda: self.log.delete("1.0", "end")).pack(side="right", padx=6)
        box = tk.Frame(page, bg=ui.C["border"])
        box.pack(fill="both", expand=True)
        inner = tk.Frame(box, bg=ui.C["log"])
        inner.pack(fill="both", expand=True, padx=1, pady=1)
        self.log = tk.Text(inner, wrap="none", bg=ui.C["log"], fg=ui.C["log_text"], insertbackground=ui.C["text"],
                           selectbackground=ui.C["accent"], relief="flat", bd=0, padx=12, pady=10,
                           font=self.f["mono"])
        self.log.tag_configure("err", foreground=ui.C["bad"])
        self.log.tag_configure("head", foreground=ui.C["accent_hi"])
        self.log.tag_configure("ok", foreground=ui.C["ok"])
        vs = ttk.Scrollbar(inner, orient="vertical", command=self.log.yview)
        hs = ttk.Scrollbar(inner, orient="horizontal", command=self.log.xview)
        self.log.configure(yscrollcommand=vs.set, xscrollcommand=hs.set)
        self.log.grid(row=0, column=0, sticky="nsew")
        vs.grid(row=0, column=1, sticky="ns")
        hs.grid(row=1, column=0, sticky="ew")
        inner.rowconfigure(0, weight=1)
        inner.columnconfigure(0, weight=1)

    # ---------------------------------------------------------------- settings
    def _ista_status(self):
        self._refresh_folder_cards()

    def browse(self, key, kind):
        cur = self.vars[key].get()
        if kind == "dir":
            p = filedialog.askdirectory(initialdir=cur or None)
        else:
            p = filedialog.askopenfilename(initialdir=os.path.dirname(cur) if cur else None,
                                           filetypes=[("SQLite", "*.sqlite *.db"), (self.tr("All"), "*.*")])
        if p:
            self.vars[key].set(os.path.normpath(p))
            self._field_commit(key)

    def save(self, quiet=False):
        old_theme = ui.normalize_theme(self.cfg.get("ui_theme"))
        for key, *_ in FIELDS:
            self.cfg[key] = self.vars[key].get().strip()
        self.cfg["series"] = series_code(self.cfg["series"]) or "G020"
        lang_name = self.vars["ui_language"].get()
        self.cfg["ui_language"] = next((code for code, name in UI_LANGUAGES.items() if name == lang_name),
                                       self.cfg.get("ui_language") or "ko-KR")
        self.cfg["ui_theme"] = self._theme_from_label(self.theme_var.get())
        self.cfg["ui_accent"] = ui.normalize_accent(self.cfg.get("ui_accent"))
        scales = {self.tr(label): value for value, label in esys.UI_SCALES}
        self.cfg["esys_ui_scale"] = scales.get(self.cfg["esys_ui_scale"], esys.ui_scale_value(self.cfg["esys_ui_scale"]))
        languages = {self.tr(label): value for value, label in esys.ESYS_LANGUAGES}
        self.cfg["esys_language"] = languages.get(self.cfg["esys_language"],
                                                  esys.esys_language_value(self.cfg["esys_language"]))
        self.cfg["export_all_versions"] = self.all_versions.get()
        self.cfg["try_untested_esys"] = self.try_untested.get()
        self.cfg["auto_update_defs"] = self.auto_update_var.get()
        self.cfg["close_on_launch"] = self.close_on_launch_var.get()
        self.cfg["show_storage_info"] = self.storage_info_var.get()
        # keep the multi-version list in step: a folder typed into "E-Sys folder" is added as a profile
        esys_profiles.ensure(self.cfg)
        config.save(self.cfg)
        self.cfg = config.load()
        self.vars["workspace"].set(self.cfg["workspace"])
        self.vars["series"].set(series_label(self.cfg["series"]))
        self.vars["esys_ui_scale"].set(self.tr(esys.ui_scale_label(self.cfg["esys_ui_scale"])))
        self.vars["esys_language"].set(self.tr(esys.esys_language_label(self.cfg["esys_language"])))
        self._refresh_folder_cards()
        self.refresh_status()
        if not quiet:
            self.write(self.tr("Settings saved to config.json"))
            bad = config.ista_db_problem(self.cfg.get("ista_db"))
            if bad:
                self.write(self.tr(f"ISTA DiagDocDb: {bad}. Builds use the shipped option titles instead."))
                messagebox.showwarning(
                    "ISTA DiagDocDb",
                    self.tr(f"This file can't be used as the ISTA DiagDocDb:\n{self.cfg['ista_db']}\n\n{bad}.\n\n"
                    "It's optional: Build definitions uses the option titles that ship with Open CAFD Map "
                    "instead. Clear the field if you don't have a decrypted copy."))
            self._theme_changed(old_theme)

    def _set_stat(self, key, value, detail, level="ok"):
        v, d, dl = self.stat[key]
        v.set(self.tr(value))
        d.set(self.tr(detail))
        dl.configure(style={"ok": "StatOk.TLabel", "warn": "StatWarn.TLabel", "bad": "StatBad.TLabel",
                            "muted": "CardMuted.TLabel"}[level])

    # ---------------------------------------------------------------- multi-version E-Sys, theme, header actions
    def refresh_status(self):
        P = config.Paths(self.cfg)
        d = self.cfg.get("esys_dir") or ""
        esys_ok = os.path.exists(os.path.join(d, "lib", "esysGui.jar"))
        psdz_ok = bool(P.psdzdata) and os.path.isdir(os.path.join(P.psdzdata, "swe", "cafd"))
        n_defs = len(glob.glob(os.path.join(P.generated, "CAFD_*.xml")))
        ver = esys.esys_version(d) if esys_ok else ""
        # E-Sys versions: esys_profiles in step with esys_dir (migrates a legacy config.json with only esys_dir)
        profs = esys_profiles.ensure(self.cfg)
        active = esys_profiles.active(self.cfg)
        self.profile_box.configure(values=[p["name"] for p in profs])
        self.profile_var.set(active["name"] if active else "")
        if esys_ok and ver:
            self.banner_ver.set(f"E-Sys {ver}")
        elif esys_ok:
            self.banner_ver.set(self.tr("E-Sys version unknown"))
        elif d:
            self.banner_ver.set(self.tr("E-Sys not found"))
        else:
            self.banner_ver.set(self.tr("Set the E-Sys folder"))
        self.banner_sub.set(f"{active['name']}  ·  {d}" if active else d)
        self.esys_info.set(self.tr("Main series: {series}").format(series=self.cfg.get("series", "")))
        self._set_stat("psdz", "Ready" if psdz_ok else "Not found",
                       (P.psdzdata or "-") if psdz_ok else "Check the psdzdata folder", "ok" if psdz_ok else "bad")
        # E-Sys names: definitions are optional (built on demand when E-Sys opens a CAFD), so 0 isn't a problem
        if n_defs:
            self._set_stat("defs", f"{n_defs:,} CAFDs", "Others built on demand", "ok")
        else:
            self._set_stat("defs", "On demand", "Built as you open CAFDs", "ok")
        # the Backup Editor builds its own definitions from your backups' CAFD versions (bc_tool.ensure_defs)
        bc_cache = os.path.join(P.workspace, "cafd_cache", "backups")
        if os.path.exists(os.path.join(P.workspace, "cafd_defs_backups.sqlite")):
            n_cache = len(glob.glob(os.path.join(bc_cache, "cafd_*.xml.gz")))
            self._set_stat("db", "Ready", f"{n_cache:,} CAFD versions from your backups" if n_cache
                           else "Definitions built", "ok")
        else:
            self._set_stat("db", "On demand", "Built when you open it", "ok")

    def switch_profile(self, name):
        """Banner dropdown: make the picked E-Sys folder the active one (config.json esys_dir)."""
        prof = esys_profiles.select(self.cfg, name)
        if not prof:
            self.refresh_status()
            return
        config.save(self.cfg)
        self.refresh_status()
        self.write(self.tr("E-Sys folder switched: {name} ({dir})").format(name=prof["name"], dir=prof["dir"]))

    def add_esys_profile(self):
        """Banner '+ Add E-Sys': pick an E-Sys folder, detect its version for the name, add and activate it."""
        d = filedialog.askdirectory(title=self.tr("Add E-Sys folder"))
        if not d:
            return
        d = os.path.normpath(d)
        looks_ok = os.path.exists(os.path.join(d, "E-Sys.bat")) or os.path.exists(os.path.join(d, "lib", "esysGui.jar"))
        if not looks_ok and not messagebox.askyesno(
                self.tr("Add E-Sys folder"),
                self.tr("That folder doesn't look like an E-Sys folder (E-Sys.bat and lib\\esysGui.jar not found). "
                        "Add it anyway?")):
            return
        prof, created = esys_profiles.add(self.cfg, d, detect=esys.esys_version)
        esys_profiles.select(self.cfg, prof["dir"])
        config.save(self.cfg)
        self.refresh_status()
        if created:
            self.write(self.tr("E-Sys profile added: {name}").format(name=prof["name"]))
        else:
            self.write(self.tr("E-Sys profile already added: {name}").format(name=prof["name"]))

    def _theme_labels(self):
        """{translated theme label: key} for the Settings theme dropdown."""
        return {self.tr(ui.theme_label(k)): k for k in ui.THEME_KEYS}

    def _theme_from_label(self, text):
        return self._theme_labels().get(text, ui.normalize_theme(self.cfg.get("ui_theme")))

    def _theme_changed(self, old=None):
        """After saving: when the saved theme / point colour differs from the running one, offer a restart."""
        new = ui.normalize_theme(self.cfg.get("ui_theme"))
        new_acc = ui.normalize_accent(self.cfg.get("ui_accent"))
        theme_diff = new != ui.current_theme()
        accent_diff = new_acc != ui.current_accent()
        if not (theme_diff or accent_diff):
            return
        if accent_diff and not theme_diff:
            title = self.tr("Appearance")
            question = self.tr("Appearance saved. Restart OpenLauncher now to apply it?")
            note = self.tr("Restart OpenLauncher to apply the new look.")
        else:
            title = self.tr("Theme")
            question = self.tr("Theme saved. Restart OpenLauncher now to apply it?")
            note = self.tr("Restart OpenLauncher to apply the new theme.")
        if messagebox.askyesno(title, question):
            self.restart()
        else:
            self.write(note)

    def cycle_theme(self):
        """Sidebar theme button: next palette (navy -> charcoal -> light -> navy), saved like the Settings choice."""
        old = ui.normalize_theme(self.cfg.get("ui_theme"))
        new = ui.next_theme(old)
        self.cfg["ui_theme"] = new
        config.save(self.cfg)
        self.theme_var.set(self.tr(ui.theme_label(new)))
        self._theme_changed(old)

    def refresh_clicked(self):
        """Header icon bar: re-read paths / versions / status (and the System page's PC data)."""
        self.refresh_status()
        self.refresh_system_info()
        self.write(self.tr("Status refreshed."))

    def open_usage(self):
        """Header icon bar: open the usage guide (사용법_읽어주세요.txt) with the system's default app."""
        for name in ("사용법_읽어주세요.txt", "README.md"):
            p = os.path.join(ROOT, name)
            if os.path.exists(p):
                try:
                    startfile = getattr(os, "startfile", None)
                    if startfile:
                        startfile(p)
                    else:
                        webbrowser.open("file://" + p)
                except Exception as e:  # noqa: BLE001
                    messagebox.showerror(self.tr("Help"), str(e))
                return
        messagebox.showinfo(self.tr("Help"),
                            self.tr("Usage guide not found: {path}").format(path=os.path.join(ROOT, "사용법_읽어주세요.txt")))

    # ---------------------------------------------------------------- definition updates
    def show_versions(self, available):
        cur = updater.installed().get("version", "0")
        self.defs_ver.set(cur)
        if available and available != cur:
            self.update_label.set(self.tr("Available: v{ver}").format(ver=available))
        else:
            self.update_label.set(self.tr("Definitions up to date"))

    def set_update_state(self, state, available=None):
        self.update_state = state
        self.btn_update.configure(text=self.tr({"check": "Check for updates", "available": "Update now",
                                        "current": "Definitions up to date", "busy": "Working..."}[state]))
        self.btn_update.state(["disabled"] if state == "busy" else ["!disabled"])
        self.show_versions(available)

    def update_clicked(self):
        if self.update_state == "available":
            self.do_update()
        else:  # "check" and "current" both (re)check
            self.check_updates()

    def check_updates(self, silent=False):
        if self.busy:
            return
        self.save(quiet=True)
        self.set_update_state("busy")

        def work():
            try:
                cur, new, avail = updater.check(self.cfg)
                self.q.put(lambda: self.set_update_state("available" if avail else "current", new))
                if avail and config.auto_update_defs(self.cfg):
                    self.q.put(lambda: self.after(150, self._auto_update_defs))
                if not silent:
                    self.q.put(f"Definitions: installed {cur}, available {new}" + (" - update available" if avail else ""))
            except updater.UpdateError as e:
                self.q.put(lambda: self.set_update_state("check"))
                if not silent:
                    self.q.put(f"Update check: {e}")
        threading.Thread(target=work, daemon=True).start()

    def _auto_update_defs(self):
        """Settings > Advanced > Update automatically: definitions / names data only; never the launcher (the Korean
        edition's launcher_blocker still keeps an English launcher from overwriting it)."""
        if self.busy or self.update_state != "available":
            return
        self.write(self.tr("Auto-update: definitions and names data"))
        self.do_update()

    def refresh_definitions(self):
        """First start after a launcher or definitions update (setup, Update launcher, git pull): apply the installed
        names to the definitions you already have, so nobody has to remember Apply names."""
        if self.busy or not pipeline.needs_refresh():
            return
        self._lock(True)
        self.write("Your definitions were made by another OpenLauncher or definitions version: applying the "
                   "installed names to them (Start E-Sys is available again when this is done)")

        def work():
            try:
                pipeline.refresh(self.q.put)
            except pipeline.StepFailed as e:
                self.q.put(f"FAILED: {e} (press Apply names to retry)")
            except Exception as e:  # noqa: BLE001
                self.q.put(f"FAILED: {type(e).__name__}: {e} (press Apply names to retry)")
            self.q.put(None)
        threading.Thread(target=work, daemon=True).start()

    def do_update(self):
        if self.busy:
            return
        changed = updater.local_changes()
        if changed and not messagebox.askyesno(
                self.tr("Update definitions"), self.tr(f"You changed or added {len(changed)} file(s) in names/definitions/data "
                                      f"(e.g. {changed[0]}).\nThey will be backed up to workspace\\backups and "
                                      "replaced by the published versions. Continue?")):
            return
        self._lock(True)
        self.set_update_state("busy")

        def work():
            try:
                if updater.update(self.cfg, self.q.put):
                    # definitions are never remade by themselves: without this they keep the names they were
                    # first made with (issue #7), also the ones E-Sys made on demand without a full build
                    pipeline.refresh(self.q.put)
                self.q.put(lambda: self.set_update_state("current", updater.installed().get("version")))
            except (updater.UpdateError, pipeline.StepFailed) as e:
                self.q.put(f"UPDATE FAILED: {e}")
                self.q.put(lambda: self.set_update_state("check"))
            except Exception as e:  # noqa: BLE001
                self.q.put(f"UPDATE FAILED: {type(e).__name__}: {e}")
                self.q.put(lambda: self.set_update_state("check"))
            self.q.put(None)
        threading.Thread(target=work, daemon=True).start()

    # ---------------------------------------------------------------- launcher updates
    def set_launcher_state(self, state, available=None, git=None):
        why = updater.launcher_blocker(self.cfg)
        if why:
            state = "blocked"
        self.launcher_state = state
        if state == "available":
            self.launcher_new = available       # what "Update launcher" installs (a preview needs its tag)
        self.btn_launcher.configure(text=self.tr({"check": "Check for launcher update", "available": "Update launcher",
                                          "current": "Launcher up to date", "busy": "Working...",
                                          "blocked": "Launcher updates off"}[state]))
        self.btn_launcher.state(["disabled"] if state in ("busy", "blocked") else ["!disabled"])
        self.btn_force.state(["disabled"] if state in ("busy", "blocked") else ["!disabled"])
        self.btn_stable.state(["disabled"] if state in ("busy", "blocked") else ["!disabled"])
        if updater.is_git_clone():
            g = git or {}
            self.launcher_ver.set(self.tr("git clone"))
            text = self.tr("Installed launcher: git clone") + (f", {g['branch']} @ {g['head']}" if g else "")
            if g:
                text += f"     origin/{g['target']} @ {g['latest']}" + (self.tr(" ({n} new commit(s))").replace("{n}", str(g["behind"])) if g["behind"] else "")
                local = [f"{g['dirty']} edited file(s)"] * bool(g["dirty"]) + [f"{g['ahead']} local commit(s)"] * bool(g["ahead"])
                if local:
                    text += f"     local: {', '.join(local)}"
        else:
            cur = updater.launcher_installed()
            self.launcher_ver.set(("v" + cur) if cur else self.tr("source checkout"))
            text = (self.tr("Installed launcher: {ver}").format(ver=("v" + cur) if cur else self.tr("source checkout"))
                    + ("     " + self.tr("Available: v{ver}").format(ver=available) if available and state == "available" else ""))
        self.launcher_label.set(text + (f"     ({self.tr(why)})" if why else ""))

    def launcher_clicked(self):
        if self.launcher_state == "available":
            self.do_launcher_update()
        else:
            self.check_launcher()

    def check_launcher(self, silent=False):
        if updater.launcher_blocker(self.cfg):
            return
        self.set_launcher_state("busy")

        def work():
            try:
                if updater.is_git_clone():
                    g = updater.git_state()
                    avail = g["behind"] > 0
                    self.q.put(lambda: self.set_launcher_state("available" if avail else "current", git=g))
                    if not silent or avail:
                        self.q.put(f"Launcher (git clone): {g['branch']} @ {g['head']}, "
                                   f"origin/{g['target']} @ {g['latest']}"
                                   + (f" - {g['behind']} new commit(s) (Updates > Update launcher)" if avail else ""))
                    return
                cur, new, avail = updater.launcher_check()
                self.q.put(lambda: self.set_launcher_state("available" if avail else "current", new))
                if not silent or avail:
                    self.q.put(f"Launcher: installed v{cur}, newest v{new}"
                               + (" - update available (Updates > Update launcher)" if avail else ""))
            except (updater.UpdateError, OSError, subprocess.SubprocessError) as e:
                self.q.put(lambda: self.set_launcher_state("check"))
                if not silent:
                    self.q.put(f"Launcher update check: {e}")
        threading.Thread(target=work, daemon=True).start()

    def _launcher_update_allowed(self, title):
        if self.busy:
            messagebox.showinfo(self.tr(title), self.tr("Wait for the current task to finish first."))
            return False
        if esys_running():
            messagebox.showwarning(self.tr(title), self.tr("Close E-Sys first: it runs Open CAFD Map's files from this "
                                          "install, and the update replaces them."))
            return False
        return True

    def _git_update(self, force, target=None):
        """Pull (or force-move, or switch to target) the clone in the background, then restart OpenLauncher on the
        new code."""
        self.busy = True
        self.set_launcher_state("busy")

        def work():
            try:
                if updater.git_update(force, self.q.put, target=target):
                    self.q.put("Restarting OpenLauncher on the updated code...")
                    self.q.put(self.restart)
                    return
                self.q.put(lambda: self.set_launcher_state("current"))
            except (updater.UpdateError, OSError, subprocess.SubprocessError) as e:
                self.q.put(f"LAUNCHER UPDATE FAILED: {e}")
                if not force:
                    self.q.put("If the clone has local edits or commits, Force update saves them and updates anyway.")
                self.q.put(lambda: self.set_launcher_state("check"))
            self.q.put(None)
        threading.Thread(target=work, daemon=True).start()

    def restart(self):
        subprocess.Popen([pythonw(), os.path.join(ROOT, "openlauncher.py")], cwd=ROOT)
        self.after(200, self.destroy)

    def force_launcher_update(self):
        if not self._launcher_update_allowed("Force update"):
            return
        if not messagebox.askyesno(
                self.tr("Force update"), self.tr(f"This moves the git clone in\n{ROOT}\nto origin/{updater.git_target()}, even if you changed files "
                                "or made commits. Nothing is lost:\n\n"
                                "  - uncommitted changes are saved to a git stash (git stash list)\n"
                                "  - local commits are saved to a branch named openlauncher-backup-<time>\n\n"
                                "Your workspace and config.json are not touched. Force update now?")):
            return
        self._git_update(force=True)

    def do_launcher_update(self):
        if not self._launcher_update_allowed("Update launcher"):
            return
        if updater.is_git_clone():
            self._git_update(force=False)
            return
        new = self.launcher_new
        self._install_release("Update launcher", f"OpenLauncher v{new}" if new else "the latest release",
                              "Update now?", version=new)

    def _install_release(self, title, what, question, version=None, extra=""):
        """Confirm, back up edited shared files, then run setup for this folder (latest release, or version)."""
        changed = updater.local_changes()
        note = (f"\n\nYou changed or added {len(changed)} file(s) in names/definitions/data (e.g. {changed[0]}); "
                "setup replaces those folders, so they are backed up to workspace\\backups first." if changed else "")
        if not messagebox.askyesno(
                self.tr(title), f"OpenLauncher closes and {what} is installed into\n{ROOT}\n"
                       "Your workspace and settings are kept. OpenLauncher starts again when it's done."
                       + extra + note + "\n\n" + question):
            return
        try:
            if changed:
                bdir = updater.backup_local_changes(changed, "launcher-update")
                self.write(f"Backed up {len(changed)} edited file(s) to {bdir}")
            updater.launcher_update(self.cfg, self.write, version=version)
        except (updater.UpdateError, OSError) as e:
            messagebox.showerror(self.tr(title), str(e))
            return
        self.after(300, self.destroy)

    def try_preview(self):
        """Updates > Try the preview (stable v3 installs): the newest v3 pre-release if it's newer than this
        version, or the v3-testing branch in a git clone."""
        title = "Try the preview"
        if not self._launcher_update_allowed(title):
            return
        back = "\n\nTo come back: Updates > Back to stable (installs the newest stable release)."
        if updater.is_git_clone():
            if messagebox.askyesno(
                    self.tr(title), f"This switches the git clone in\n{ROOT}\nto the {updater.PREVIEW_BRANCH} branch (v3 "
                           "preview) and restarts OpenLauncher. Uncommitted changes are saved to a git stash and local "
                           "commits to a backup branch first. Your workspace and config.json are not touched."
                           + back + "\n\nSwitch now?"):
                self._git_update(force=True, target=updater.PREVIEW_BRANCH)
            return
        self.set_launcher_state("busy")

        def work():
            try:
                ver = updater.preview_latest()
            except updater.UpdateError as e:
                self.q.put(f"Looking for the preview: {e}")
                self.q.put(lambda: self.set_launcher_state("check"))
                return
            self.q.put(lambda: self.set_launcher_state("check"))
            cur = updater.launcher_installed()
            if not ver or (cur and updater.vtuple(ver) <= updater.vtuple(cur)):
                self.q.put(lambda: messagebox.showinfo(self.tr(title), "There's no preview newer than this version right now. "
                                                              "Check again later."))
                return
            self.q.put(lambda: self._install_release(title, f"the OpenLauncher v{ver} preview",
                                                     "Install the preview now?", version=ver, extra=back))
        threading.Thread(target=work, daemon=True).start()

    def back_to_stable(self):
        """Updates > Back to stable (v3 preview only): the newest v3 release (the newest v2 one before v3.0.0), or
        the main branch in a clone."""
        title = "Back to stable"
        if not self._launcher_update_allowed(title):
            return
        if updater.is_git_clone():
            if messagebox.askyesno(
                    self.tr(title), self.tr(f"This switches the git clone in\n{ROOT}\nback to the {updater.GIT_BRANCH} branch (stable "
                           "launcher) and restarts OpenLauncher. Uncommitted changes are saved to a git stash and local "
                           "commits to a backup branch first. Your workspace and config.json are not touched."
                           "\n\nSwitch now?")):
                self._git_update(force=True, target=updater.GIT_BRANCH)
            return
        self.set_launcher_state("busy")

        def work():
            try:
                ver = updater.stable_target()
            except updater.UpdateError as e:
                self.q.put(f"Looking for the stable release: {e}")
                self.q.put(lambda: self.set_launcher_state("check"))
                return
            self.q.put(lambda: self.set_launcher_state("check"))
            if not ver:
                self.q.put(lambda: messagebox.showinfo(self.tr(title), "No stable release was found. Check again later."))
                return
            self.q.put(lambda: self._install_release(title, f"OpenLauncher v{ver}", "Go back to stable now?",
                                                     version=ver))
        threading.Thread(target=work, daemon=True).start()

    # ---------------------------------------------------------------- actions
    def _lock(self, busy):
        """Mark a background task as running (or finished): the task buttons and Start E-Sys follow."""
        self.busy = busy
        for w in self.btns + [self.btn_esys]:
            w.state(["disabled" if busy else "!disabled"])

    def write(self, line):
        up = line.lstrip().upper()
        tag = ("err" if up.startswith(("FAILED", "UPDATE FAILED", "LAUNCHER UPDATE FAILED", "ERROR")) else
               "head" if line.startswith("==") else
               "ok" if up.startswith(("DONE", "E-SYS STARTED", "SETTINGS SAVED", "SHORTCUT CREATED")) else None)
        self.log.insert("end", line + "\n", (tag,) if tag else ())
        self.log.see("end")
        if line.strip():
            self._last_full = line.strip()
            self._fit_last()

    def _fit_last(self):
        """Middle-ellipsis the latest log line to the width it has (paths keep their start and end)."""
        text, width = self._last_full, self._last_box.winfo_width() - 4
        if width <= 20 or self._last_font.measure(text) <= width:
            self.last_line.set(text)
            return
        lo, hi = 0, len(text)
        while lo < hi:                          # longest head+tail that fits around the ellipsis
            mid = (lo + hi + 1) // 2
            cand = text[:mid // 2] + " … " + text[len(text) - (mid - mid // 2):]
            if self._last_font.measure(cand) <= width:
                lo = mid
            else:
                hi = mid - 1
        self.last_line.set(text[:lo // 2] + " … " + text[len(text) - (lo - lo // 2):] if lo else "…")

    def _drain(self):
        if self.busy != self._progress_on:        # thin red bar under the title while something runs
            self._progress_on = self.busy
            if self.busy:
                self.progress.pack(fill="both", expand=True)
                self.progress.start(12)
            else:
                self.progress.stop()
                self.progress.pack_forget()
        try:
            while True:
                item = self.q.get_nowait()
                if callable(item):           # UI change requested by a worker thread
                    item()
                elif item is None:               # a background task finished
                    self._lock(False)
                    self.refresh_status()
                else:
                    self.write(item)
        except queue.Empty:
            pass
        self.after(100, self._drain)

    def _build_question(self):
        _, titles = config.ista_db_status(self.cfg.get("ista_db"))
        on_demand = esys.option(self.cfg, "launch_labels") and esys.option(self.cfg, "launch_on_demand")
        head, esys_line = (("You don't need a full build anymore.",
                            "\u2022 E-Sys: OpenLauncher names each CAFD the first time you open it.")
                           if on_demand else
                           ("The Backup Editor doesn't need a full build anymore.",
                            "\u2022 E-Sys: Build labels on demand is off in Launch options, so E-Sys only shows names "
                            "for CAFDs a full build has built. Turn it on and you don't need this."))
        return (f"{self.tr(head)}\n\n{self.tr(esys_line)}\n"
                f"{self.tr(BUILD_QUESTION_BODY)}\n\n"
                f"{self.tr('Option titles: {titles}.').format(titles=self.tr(titles))}\n\n{self.tr('Run a full build anyway?')}")

    def run_step(self, step):
        if self.busy:
            return
        self.save(quiet=True)
        if step == "build" and not esys_ready(self.cfg):
            messagebox.showerror("E-Sys", self.tr("Set the E-Sys folder first (it is used to decrypt your psdzdata)."))
            return
        if step == "build" and not messagebox.askyesno(self.tr("Build definitions"), self.tr(self._build_question()), icon="question"):
            return
        self._lock(True)

        def work():
            try:
                if step == "check":
                    pipeline.check(self.q.put)
                else:
                    pipeline.build(self.q.put, full=(step == "build"))
            except (pipeline.StepFailed, SystemExit) as e:
                self.q.put(f"FAILED: {e}")
            except Exception as e:  # noqa: BLE001
                self.q.put(f"FAILED: {type(e).__name__}: {e}")
            self.q.put(None)
        threading.Thread(target=work, daemon=True).start()

    def _close_after_launch(self):
        """Settings > Advanced > Close when E-Sys starts: close OpenLauncher after E-Sys started successfully."""
        if not config.close_on_launch(self.cfg):
            return
        self.write(self.tr("E-Sys started: closing OpenLauncher"))
        self.after(400, self.destroy)

    def start_esys(self):
        self.save(quiet=True)
        if esys_running() and not messagebox.askyesno(
                self.tr("E-Sys is already running"), self.tr("An E-Sys window is already open. Two E-Sys instances can conflict "
                                            "(PsdZ). Start another one anyway?")):
            return
        try:
            esys.check_esys(self.cfg)
        except SystemExit as e:
            messagebox.showerror(self.tr("Start E-Sys"), self.tr(str(e)))
            return
        cfg = dict(self.cfg)
        if esys.option(cfg, "launch_clean"):      # troubleshooting: E-Sys.bat as is, nothing from OpenLauncher
            try:
                pr = esys.launch_clean(cfg)
            except SystemExit as e:
                messagebox.showerror(self.tr("Start E-Sys (clean boot)"), self.tr(str(e)))
                return
            self.write(f"E-Sys started with a clean boot: {os.path.join(cfg['esys_dir'], 'E-Sys.bat')} as it is "
                       f"(pid {pr.pid}), without OpenLauncher's features. Turn Clean boot off in Launch options "
                       "for labels and tools.")
            self._close_after_launch()
            return
        self.btn_esys.state(["disabled"])

        def work():
            try:
                esys.check_java(cfg["esys_dir"], cfg, self.q.put)   # Java 15+: downloads the standalone Nashorn once
                if esys.option(cfg, "launch_labels"):
                    esys.prepare(cfg, self.q.put)       # FA->FP mapping for option-code labels (first start only)
                d = cfg["esys_dir"]
                spec = esys.launch_spec(d)
                self.q.put(f"E-Sys {esys.esys_version(d) or '(unknown version)'}, Java {esys.java_major(d) or '?'}; "
                           f"launch recipe: {spec['source']}")
                pr = esys.launch(cfg)
                self.q.put(f"E-Sys started with Open CAFD Map (pid {pr.pid}). Labels apply when you open a CAFD; "
                           f"one without a definition yet is labelled within seconds. "
                           f"Logs: {config.Paths(cfg).logs} (esys.log, agent.log)")
                self.q.put(lambda: self.btn_esys.state(["!disabled"]))
                self.q.put(lambda: self._close_after_launch())
                # E-Sys that dies while starting: say so here, with the reason from esys.log. Exit code 0 is a
                # normal close (the user closed E-Sys); a failed start exits non-zero (bootstrap.js uses 3).
                for _ in range(90):
                    if pr.poll() is not None:
                        if pr.returncode == 0:
                            self.q.put("E-Sys closed.")
                            break
                        self.q.put(f"E-Sys stopped during startup (exit {pr.returncode}). Last lines of esys.log:")
                        for line in esys.log_tail(cfg):
                            self.q.put("    " + line)
                        break
                    time.sleep(1)
            except SystemExit as e:
                self.q.put(f"FAILED: {e}")
            except Exception as e:  # noqa: BLE001
                self.q.put(f"FAILED: {type(e).__name__}: {e}")
            self.q.put(lambda: self.btn_esys.state(["!disabled"]))
        threading.Thread(target=work, daemon=True).start()

    def start_bc(self):
        self.save(quiet=True)
        subprocess.Popen([pythonw(), os.path.join(ROOT, "ocm", "bc_gui.py")], cwd=ROOT)
        self.write(self.tr("BimmerCode Backup Editor started."))

    def make_shortcut(self):
        """OpenLauncher.lnk on the desktop, with the OpenLauncher icon (a .bat can't have one)."""
        ps = ("$d=[Environment]::GetFolderPath('Desktop'); $s=(New-Object -ComObject WScript.Shell)"
              ".CreateShortcut((Join-Path $d 'OpenLauncher.lnk')); $s.TargetPath=$env:OCM_T; "
              "$s.Arguments='\"'+$env:OCM_A+'\"'; $s.WorkingDirectory=$env:OCM_W; $s.IconLocation=$env:OCM_I; "
              "$s.Description='OpenLauncher - Open CAFD Map'; $s.Save(); Write-Output (Join-Path $d 'OpenLauncher.lnk')")
        env = dict(os.environ, OCM_T=pythonw(), OCM_A=os.path.join(ROOT, "openlauncher.py"), OCM_W=ROOT,
                   OCM_I=appicon.ICO)
        r = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", ps], env=env,
                           capture_output=True, text=True, creationflags=esys.NO_WINDOW)
        if r.returncode == 0:
            self.write(self.tr(f"Shortcut created: {r.stdout.strip()}"))
        else:
            messagebox.showerror(self.tr("Desktop shortcut"), r.stderr.strip() or self.tr("could not create the shortcut"))

    def _bat_shortcut(self, folder, title):
        """Desktop / Start menu shortcut that points at OpenLauncher.bat (shortcuts.py + PowerShell)."""
        target = os.path.join(ROOT, "OpenLauncher.bat")
        icon = appicon.ICO if os.path.exists(appicon.ICO) else ""
        env = shortcuts.build_env(folder, target, ROOT, icon=icon, base=os.environ)
        try:
            r = subprocess.run(shortcuts.command(), env=env, capture_output=True, text=True,
                               creationflags=esys.NO_WINDOW)
        except OSError as e:
            messagebox.showerror(self.tr(title), str(e) or self.tr("could not create the shortcut"))
            return
        if r.returncode == 0:
            self.write(self.tr("Shortcut created: {path}").format(path=r.stdout.strip()))
        else:
            messagebox.showerror(self.tr(title), r.stderr.strip() or self.tr("could not create the shortcut"))

    def make_desktop_shortcut(self):
        self._bat_shortcut("Desktop", "Desktop shortcut")

    def make_start_menu_shortcut(self):
        self._bat_shortcut("Programs", "Start menu shortcut")

    def open_dir(self, path):
        os.makedirs(path, exist_ok=True)
        os.startfile(path)


def esys_ready(cfg):
    return os.path.exists(os.path.join(cfg.get("esys_dir") or "", "jre", "bin", "java.exe"))


def esys_running():
    try:
        out = subprocess.run(["tasklist", "/V", "/FO", "CSV", "/NH", "/FI", "IMAGENAME eq javaw.exe"],
                             capture_output=True, text=True, creationflags=esys.NO_WINDOW, timeout=15).stdout
        return "E-Sys" in out
    except Exception:  # noqa: BLE001
        return False


if __name__ == "__main__":
    appicon.set_app_id()
    OpenLauncher().mainloop()
