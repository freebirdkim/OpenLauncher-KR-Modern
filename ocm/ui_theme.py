"""OpenLauncher's themes and widgets: plain tkinter / ttk (no extra packages).

The modern edition has three colour palettes (see THEMES): "navy" is the default dark-navy look with blue
accents, "charcoal" is the classic dark look (red accents) and "light" is a light theme. The palette is kept
in the module-level C dict that the windows read, and the choice is stored in config.json ("ui_theme").
tkinter is imported in a try block so palette / theme logic stays testable on machines without Tk.
"""
import ctypes
import sys

try:  # headless test environments have no Tk library; palettes and helpers still work
    import tkinter as tk
    from tkinter import font as tkfont
    from tkinter import ttk
except Exception:  # noqa: BLE001
    tk = None
    tkfont = None
    ttk = None

DEFAULT_THEME = "navy"
THEMES = [  # key, English label (shown through tr())
    ("navy", "Dark Navy"),
    ("charcoal", "Dark Charcoal (classic)"),
    ("light", "Light"),
]
THEME_KEYS = tuple(k for k, _ in THEMES)

# Modern v2 point colours (Settings > Appearance swatches). The first one is the default: blue #3b82f6.
ACCENTS = [  # key, English label (shown through tr()), base colour
    ("blue", "Blue", "#3b82f6"),
    ("orange", "Orange", "#f97316"),
    ("red", "Red", "#ef4444"),
    ("gold", "Gold", "#f59e0b"),
    ("cyan", "Cyan", "#06b6d4"),
    ("emerald", "Emerald", "#10b981"),
    ("purple", "Purple", "#8b5cf6"),
    ("pink", "Pink", "#ec4899"),
    ("charcoal", "Charcoal", "#64748b"),
    ("lightblue", "Light Blue", "#60a5fa"),
    ("lightgreen", "Light Green", "#4ade80"),
    ("teal", "Teal", "#14b8a6"),
]
ACCENT_KEYS = tuple(k for k, _, _ in ACCENTS)
DEFAULT_ACCENT = "blue"

PALETTES = {
    # modern default: deep navy surfaces + blue accent
    "navy": {
        "bg": "#0a1322", "side": "#070e1a", "card": "#101d33", "card2": "#172946", "border": "#1f3458",
        "text": "#e9f1fc", "muted": "#8ea3c2", "faint": "#5f7596",
        "accent": "#3b82f6", "accent_hi": "#60a5fa", "accent_lo": "#2563eb",
        "ok": "#3ad08b", "warn": "#f6b04a", "bad": "#ff5f6d",
        "log": "#060c16", "log_text": "#cfdcf2",
        "nav_hover": "#0f1d34", "nav_on": "#14294a", "btn_hover": "#1e3254",
        "check_border": "#3c5a86", "check_dis_border": "#22385c", "check_dis_on": "#1c3355",
        "toggle_off": "#2a4269", "toggle_knob": "#ffffff", "on_accent": "#ffffff",
    },
    # the classic OpenLauncher dark theme (red accent)
    "charcoal": {
        "bg": "#121214", "side": "#0c0c0e", "card": "#1b1b1f", "card2": "#232328", "border": "#2c2c33",
        "text": "#ececf1", "muted": "#9b9ba7", "faint": "#6b6b76",
        "accent": "#e1323f", "accent_hi": "#f2505c", "accent_lo": "#a8222d",
        "ok": "#38c983", "warn": "#f0a33a", "bad": "#ef4b56",
        "log": "#0e0e10", "log_text": "#d6d6dd",
        "nav_hover": "#17171b", "nav_on": "#1d1d22", "btn_hover": "#2e2e35",
        "check_border": "#4a4a54", "check_dis_border": "#33333a", "check_dis_on": "#5a2a2f",
        "toggle_off": "#3a3a42", "toggle_knob": "#ffffff", "on_accent": "#ffffff",
    },
    # light theme (blue accent)
    "light": {
        "bg": "#f2f5fa", "side": "#e4e9f2", "card": "#ffffff", "card2": "#eef2f8", "border": "#cfd8e6",
        "text": "#14213a", "muted": "#54647e", "faint": "#8291a8",
        "accent": "#2f6bff", "accent_hi": "#1f5af0", "accent_lo": "#1845c2",
        "ok": "#128a55", "warn": "#a86800", "bad": "#d0263a",
        "log": "#ffffff", "log_text": "#14213a",
        "nav_hover": "#d6dfee", "nav_on": "#c9d8f0", "btn_hover": "#dde5f2",
        "check_border": "#94a4bd", "check_dis_border": "#c3cede", "check_dis_on": "#a9c0ff",
        "toggle_off": "#b9c6da", "toggle_knob": "#ffffff", "on_accent": "#ffffff",
    },
}

C = dict(PALETTES[DEFAULT_THEME])
_THEME = DEFAULT_THEME
_ACCENT = DEFAULT_ACCENT


# ------------------------------------------------------------------ accents (point colours)
def _parse_hex(hex_color):
    """'#rrggbb' (or '#rgb') -> (r, g, b); the default accent blue for anything else."""
    h = (hex_color or "").strip().lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    if len(h) != 6 or any(c not in "0123456789abcdefABCDEF" for c in h):
        h = "3b82f6"
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def normalize_hex(hex_color):
    """'#rgB' / '3b82f6' -> '#3b82f6'; anything broken falls back to the default accent blue."""
    r, g, b = _parse_hex(hex_color)
    return "#%02x%02x%02x" % (r, g, b)


def normalize_accent(value):
    """Accent key ('orange'), its English label ('Orange') or its colour ('#f97316') -> key; default 'blue'."""
    v = (value or "").strip().lower()
    if not v:
        return DEFAULT_ACCENT
    for key, label, hexv in ACCENTS:
        if v == key or v == hexv.lower() or v == label.lower():
            return key
    return DEFAULT_ACCENT


def accent_label(key):
    """English label of an accent key ('Blue', 'Orange', ...)."""
    key = normalize_accent(key)
    return next((label for k, label, _ in ACCENTS if k == key), "Blue")


def accent_hex(key):
    """'#rrggbb' of an accent key, label or colour."""
    key = normalize_accent(key)
    return next((hexv for k, _, hexv in ACCENTS if k == key), ACCENTS[0][2])


def _mix_hex(color, other, amount):
    r, g, b = _parse_hex(color)
    r2, g2, b2 = _parse_hex(other)

    def mix(a, b_):
        return max(0, min(255, int(round(a * (1 - amount) + b_ * amount))))
    return "#%02x%02x%02x" % (mix(r, r2), mix(g, g2), mix(b, b2))


def _luminance(hex_color):
    r, g, b = (v / 255.0 for v in _parse_hex(hex_color))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def accent_colors(hex_color):
    """(base, hover/hi, pressed/lo, text-on-accent) for a point colour; light colours get dark text."""
    base = normalize_hex(hex_color)
    hi = _mix_hex(base, "#ffffff", 0.22)
    lo = _mix_hex(base, "#000000", 0.26)
    on = "#0a1322" if _luminance(base) > 0.60 else "#ffffff"
    return base, hi, lo, on


def current_accent():
    return _ACCENT


def apply_accent(accent):
    """Switch the point colour in place (C['accent'], accent_hi, accent_lo, on_accent). Returns the key."""
    global _ACCENT
    _ACCENT = normalize_accent(accent)
    base, hi, lo, on = accent_colors(accent_hex(_ACCENT))
    C["accent"], C["accent_hi"], C["accent_lo"], C["on_accent"] = base, hi, lo, on
    return _ACCENT


# ------------------------------------------------------------------ themes
def normalize_theme(name):
    """A known theme key ('navy', 'charcoal', 'light'); anything else falls back to the default."""
    key = (name or "").strip().lower()
    return key if key in PALETTES else DEFAULT_THEME


def theme_label(name):
    """English label of a theme key ('Dark Navy', ...)."""
    key = normalize_theme(name)
    return dict(THEMES)[key]


def current_theme():
    return _THEME


def set_theme(name, accent=None):
    """Switch the active palette (updates C in place, so every ui.C[...] lookup follows) and its point colour.
    accent=None keeps the current accent; pass a key like 'orange' (or '#f97316') to change it. Returns the key."""
    global _THEME
    key = normalize_theme(name)
    _THEME = key
    C.clear()
    C.update(PALETTES[key])
    apply_accent(_ACCENT if accent is None else accent)
    return key


def next_theme(name):
    """The theme after this one (navy -> charcoal -> light -> navy)."""
    order = list(THEME_KEYS)
    return order[(order.index(normalize_theme(name)) + 1) % len(order)]


def palette(name=None):
    return dict(PALETTES[normalize_theme(_THEME if name is None else name)])


def toggle_colors(on, enabled=True):
    """(track, knob) colours of the toggle switch for its state and whether it can be clicked."""
    if not enabled:
        return (PALETTES[_THEME]["check_dis_on"] if on else PALETTES[_THEME]["card2"]), C["faint"]
    return (C["accent"] if on else C["toggle_off"]), C["toggle_knob"]


# ------------------------------------------------------------------ fonts
def fonts(root, lang="en"):
    # Korean text: Malgun Gothic first in every theme/language (Windows ships it; it has Latin glyphs too)
    fam = next((m for m in ("Malgun Gothic", "Segoe UI") if m in tkfont.families(root)), "TkDefaultFont")
    mono = next((m for m in (("D2Coding", "Malgun Gothic", "Cascadia Mono", "Consolas", "Courier New")
                             if lang == "ko-KR" else
                             ("Malgun Gothic", "Cascadia Mono", "Consolas", "Courier New"))
                 if m in tkfont.families(root)), "TkFixedFont")
    return {
        "body": (fam, 10), "small": (fam, 9), "bold": (fam, 10, "bold"), "title": (fam, 17, "bold"),
        "h2": (fam, 11, "bold"), "stat": (fam, 14, "bold"), "big": (fam, 13, "bold"), "mono": (mono, 9),
        "brand": (fam, 14, "bold"), "banner": (fam, 24, "bold"), "run": (fam, 14, "bold"),
        "eyebrow": (fam, 8, "bold"), "link": (fam, 9, "underline"), "title2": (fam, 20, "bold"),
    }


def dark_titlebar(win, dark=True):
    """Windows 10/11: ask DWM for a dark title bar (no effect elsewhere, and never for the light theme)."""
    if sys.platform != "win32":
        return
    try:
        win.update_idletasks()
        hwnd = ctypes.windll.user32.GetParent(win.winfo_id())
        on = ctypes.c_int(1 if dark else 0)
        for attr in (20, 19):   # DWMWA_USE_IMMERSIVE_DARK_MODE (20; 19 on early Windows 10 builds)
            if ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, attr, ctypes.byref(on), ctypes.sizeof(on)) == 0:
                break
    except Exception:  # noqa: BLE001 - purely cosmetic
        pass


def _checkbox_images(root):
    """16x16 checkbox images drawn pixel by pixel (no image library): off, on (accent + white tick), greyed."""
    def box(fill, border, tick=None):
        img = tk.PhotoImage(master=root, width=20, height=16)          # 4 px transparent gap before the label
        for y in range(1, 15):
            row = []
            for x in range(1, 15):
                edge = x in (1, 14) or y in (1, 14)
                row.append(border if edge else fill)
            img.put("{" + " ".join(row) + "}", to=(1, y))
        if tick:
            pts = [(4, 8), (5, 9), (6, 10), (7, 11), (8, 10), (9, 9), (10, 8), (11, 7), (12, 6)]
            for x, y in pts:
                for dx, dy in ((0, 0), (0, -1), (1, 0)):
                    img.put(tick, to=(x + dx, y + dy))
        return img
    imgs = {
        "off": box(C["card2"], C["check_border"]),
        "on": box(C["accent"], C["accent"], C["on_accent"]),
        "off_dis": box(C["card"], C["check_dis_border"]),
        "on_dis": box(C["check_dis_on"], C["check_dis_on"], C["muted"]),
    }
    root._ocm_checkbox_imgs = imgs        # keep references
    return imgs


def apply(root, lang="en", theme=None, accent=None):
    """Apply a palette (default: the active / navy one) and its point colour, plus the ttk styles to `root`.
    Returns the font dict."""
    set_theme(theme if theme is not None else _THEME, accent if accent is not None else _ACCENT)
    f = fonts(root, lang)
    root.configure(bg=C["bg"])
    st = ttk.Style(root)
    st.theme_use("clam")
    st.configure(".", background=C["bg"], foreground=C["text"], font=f["body"], bordercolor=C["border"],
                 lightcolor=C["border"], darkcolor=C["border"], troughcolor=C["card"], focuscolor=C["accent"],
                 selectbackground=C["accent"], selectforeground=C["on_accent"], fieldbackground=C["card2"],
                 insertcolor=C["text"])
    # frames / labels
    for name, bg in (("TFrame", C["bg"]), ("Side.TFrame", C["side"]), ("Card.TFrame", C["card"])):
        st.configure(name, background=bg)
    for name, bg, fg, fnt in (("TLabel", C["bg"], C["text"], f["body"]),
                              ("Muted.TLabel", C["bg"], C["muted"], f["small"]),
                              ("Title.TLabel", C["bg"], C["text"], f["title"]),
                              ("Side.TLabel", C["side"], C["text"], f["brand"]),
                              ("SideMuted.TLabel", C["side"], C["faint"], f["small"]),
                              ("SideBold.TLabel", C["side"], C["muted"], f["bold"]),
                              ("SideLink.TLabel", C["side"], C["text"], f["small"]),
                              ("SideLinkHover.TLabel", C["side"], C["accent_hi"], f["small"]),
                              ("SideNote.TLabel", C["side"], C["faint"], (f["small"][0], 8)),
                              ("Card.TLabel", C["card"], C["text"], f["body"]),
                              ("CardBold.TLabel", C["card"], C["text"], f["bold"]),
                              ("CardH.TLabel", C["card"], C["text"], f["h2"]),
                              ("CardMuted.TLabel", C["card"], C["muted"], f["small"]),
                              ("Banner.TLabel", C["card"], C["text"], f["banner"]),
                              ("Stat.TLabel", C["card"], C["text"], f["stat"]),
                              ("StatOk.TLabel", C["card"], C["ok"], f["small"]),
                              ("StatWarn.TLabel", C["card"], C["warn"], f["small"]),
                              ("StatBad.TLabel", C["card"], C["bad"], f["small"]),
                              ("Eyebrow.TLabel", C["card"], C["faint"], f["eyebrow"]),
                              ("FieldLabel.TLabel", C["card"], C["muted"], f["small"]),
                              ("Link.TLabel", C["card"], C["accent_hi"], f["link"]),
                              ("LinkMuted.TLabel", C["card"], C["muted"], f["small"]),
                              ("Big.TLabel", C["card"], C["text"], f["title2"]),
                              ("Val.TLabel", C["card"], C["text"], f["bold"]),
                              ("WarnVal.TLabel", C["card"], C["warn"], f["bold"]),
                              ("Card2Muted.TLabel", C["card2"], C["muted"], f["small"]),
                              ("Card2Value.TLabel", C["card2"], C["text"], f["bold"])):
        st.configure(name, background=bg, foreground=fg, font=fnt)
    st.configure("Card2.TFrame", background=C["card2"])
    # buttons
    st.configure("TButton", background=C["card2"], foreground=C["text"], borderwidth=0, focusthickness=0,
                 padding=(12, 6), relief="flat")
    st.map("TButton", background=[("disabled", C["card"]), ("pressed", C["border"]), ("active", C["btn_hover"])],
           foreground=[("disabled", C["faint"])])
    for name, fnt, pad in (("Accent.TButton", f["bold"], (16, 8)), ("Hero.TButton", f["big"], (26, 14)),
                           ("Run.TButton", f["run"], (34, 16))):
        st.configure(name, background=C["accent"], foreground=C["on_accent"], font=fnt, padding=pad)
        st.map(name, background=[("disabled", C["accent_lo"]), ("pressed", C["accent_lo"]),
                                 ("active", C["accent_hi"])],
               foreground=[("disabled", C["muted"])])
    st.configure("Ghost.TButton", background=C["card"], foreground=C["muted"], padding=(10, 5))
    st.map("Ghost.TButton", background=[("active", C["card2"]), ("pressed", C["border"])],
           foreground=[("active", C["text"]), ("disabled", C["faint"])])
    # System page: memory chips (unselected / selected accent)
    st.configure("Chip.TButton", background=C["card2"], foreground=C["text"], font=f["small"], padding=(14, 6))
    st.map("Chip.TButton", background=[("active", C["btn_hover"]), ("pressed", C["border"])])
    st.configure("ChipOn.TButton", background=C["accent"], foreground=C["on_accent"], font=f["bold"],
                 padding=(14, 6))
    st.map("ChipOn.TButton", background=[("active", C["accent_hi"]), ("pressed", C["accent_lo"])],
           foreground=[("active", C["on_accent"])])
    # classic wide nav buttons (kept for callers that use them)
    st.configure("Nav.TButton", background=C["side"], foreground=C["muted"], anchor="w", padding=(18, 9),
                 font=f["body"])
    st.map("Nav.TButton", background=[("active", C["nav_hover"])], foreground=[("active", C["text"])])
    st.configure("NavOn.TButton", background=C["nav_on"], foreground=C["text"], anchor="w", padding=(18, 9),
                 font=f["bold"])
    st.map("NavOn.TButton", background=[("active", C["nav_on"])])
    # slim icon sidebar buttons: symbol over the label, centred
    st.configure("SlimNav.TButton", background=C["side"], foreground=C["muted"], anchor="center",
                 padding=(4, 10), font=f["small"], justify="center")
    st.map("SlimNav.TButton", background=[("active", C["nav_hover"])], foreground=[("active", C["text"])])
    st.configure("SlimNavOn.TButton", background=C["nav_on"], foreground=C["text"], anchor="center",
                 padding=(4, 10), font=f["bold"], justify="center")
    st.map("SlimNavOn.TButton", background=[("active", C["nav_on"])])
    # inputs
    st.configure("TEntry", fieldbackground=C["card2"], foreground=C["text"], bordercolor=C["border"],
                 lightcolor=C["card2"], darkcolor=C["card2"], padding=(6, 5))
    st.map("TEntry", bordercolor=[("focus", C["accent"])], lightcolor=[("focus", C["accent"])])
    st.configure("TCombobox", fieldbackground=C["card2"], background=C["card2"], foreground=C["text"],
                 arrowcolor=C["muted"], bordercolor=C["border"], lightcolor=C["card2"], darkcolor=C["card2"],
                 padding=(6, 5))
    st.map("TCombobox", background=[("readonly", C["card2"]), ("active", C["border"])],
           arrowcolor=[("active", C["text"])], fieldbackground=[("readonly", C["card2"])],
           foreground=[("readonly", C["text"])], selectbackground=[("readonly", C["card2"])],
           selectforeground=[("readonly", C["text"])], bordercolor=[("focus", C["accent"])])
    root.option_add("*TCombobox*Listbox.background", C["card2"])
    root.option_add("*TCombobox*Listbox.foreground", C["text"])
    root.option_add("*TCombobox*Listbox.selectBackground", C["accent"])
    root.option_add("*TCombobox*Listbox.selectForeground", C["on_accent"])
    root.option_add("*TCombobox*Listbox.font", f["body"])
    ci = _checkbox_images(root)
    try:
        st.element_create("ocm.Checkbutton.indicator", "image", ci["off"], ("disabled", "selected", ci["on_dis"]),
                          ("selected", ci["on"]), ("disabled", ci["off_dis"]))
        st.layout("Card.TCheckbutton", [("Checkbutton.padding", {"sticky": "nswe", "children": [
            ("ocm.Checkbutton.indicator", {"side": "left", "sticky": ""}),
            ("Checkbutton.focus", {"side": "left", "sticky": "w", "children": [
                ("Checkbutton.label", {"sticky": "nswe"})]})]})])
    except tk.TclError:
        pass                                   # element already defined (second window): keep the default look
    st.configure("Card.TCheckbutton", background=C["card"], foreground=C["text"], focusthickness=0)
    st.map("Card.TCheckbutton", background=[("active", C["card"])], foreground=[("disabled", C["faint"])])
    # scrollbars + progress
    for o in ("Vertical", "Horizontal"):
        st.configure(f"{o}.TScrollbar", background=C["card2"], troughcolor=C["log"], bordercolor=C["log"],
                     arrowcolor=C["muted"], lightcolor=C["card2"], darkcolor=C["card2"], gripcount=0)
        st.map(f"{o}.TScrollbar", background=[("active", C["border"])])
    st.configure("Busy.Horizontal.TProgressbar", background=C["accent"], troughcolor=C["bg"], bordercolor=C["bg"],
                 lightcolor=C["accent"], darkcolor=C["accent"], thickness=3)
    return f


# ------------------------------------------------------------------ toggle switch
TOGGLE_W, TOGGLE_H = 46, 24      # canvas size of the pill-shaped switch


def toggle_knob_box(on, width=TOGGLE_W, height=TOGGLE_H):
    """Bounding box (x0, y0, x1, y1) of the round knob for the on/off position."""
    d = height - 8               # knob diameter (4 px padding top/bottom)
    x0 = (width - d - 4) if on else 4
    return (x0, 4, x0 + d, 4 + d)


if tk is not None:
    class ToggleSwitch(tk.Canvas):
        """A rounded on/off switch drawn on a small Canvas (no image files): pill track + round knob.

        It flips the attached BooleanVar on click/space, redraws, then calls `command`. set_state(False)
        grays it out and ignores clicks (clean boot greys out the features, labels off greys out on-demand).
        """

        def __init__(self, parent, variable, command=None, bg=None,
                     width=TOGGLE_W, height=TOGGLE_H):
            self.var = variable
            self.command = command
            self._enabled = True
            self._tw, self._th = width, height      # NB: self._w is Tk's widget path name
            super().__init__(parent, width=width, height=height, bg=bg or C["card"], highlightthickness=0,
                             bd=0, cursor="hand2")
            self.bind("<Button-1>", self._clicked)
            self.bind("<space>", self._clicked)
            self._draw()

        def _draw(self):
            self.delete("all")
            on, en = bool(self.var.get()), self._enabled
            track, knob = toggle_colors(on, en)
            w, h = self._tw, self._th
            r = h // 2
            pad = 1
            self.create_oval(pad, pad, 2 * r - pad, h - pad, fill=track, outline=track)
            self.create_oval(w - 2 * r + pad, pad, w - pad, h - pad, fill=track, outline=track)
            self.create_rectangle(r, pad, w - r, h - pad, fill=track, outline=track)
            x0, y0, x1, y1 = toggle_knob_box(on, w, h)
            self.create_oval(x0, y0, x1, y1, fill=knob, outline=knob)

        def _clicked(self, _event=None):
            if self._enabled:
                self.var.set(not self.var.get())
                self._draw()
                if self.command:
                    self.command()
            return "break"

        def invoke(self):
            """Toggle as if clicked (still ignored when disabled). Returns the new BooleanVar value."""
            self._clicked()
            return bool(self.var.get())

        def set_state(self, enabled):
            """Enable or gray out the switch."""
            self._enabled = bool(enabled)
            try:
                self.configure(cursor="hand2" if self._enabled else "arrow")
            except tk.TclError:
                pass
            self._draw()

        def refresh(self):
            self._draw()

        @property
        def enabled(self):
            return self._enabled
else:  # pragma: no cover - placeholder so the name exists without tkinter (headless tests)
    class ToggleSwitch:  # noqa: D401
        """Placeholder when tkinter is unavailable; constructing it is an error."""

        def __init__(self, *args, **kwargs):
            raise RuntimeError("ToggleSwitch needs tkinter")


if tk is not None:
    class GaugeBar(tk.Canvas):
        """A rounded usage bar (blue accent by default): a filled part over a card2 trough.

        set(percent) changes the fill; the width follows the widget's <Configure> event so the bar fills the
        column it is packed into."""

        def __init__(self, parent, percent=0, height=8, color=None, bg=None):
            self._pct = max(0.0, min(100.0, float(percent or 0)))
            self._h = max(4, int(height))
            self._color = color
            super().__init__(parent, height=self._h, bg=bg or C["card"], highlightthickness=0, bd=0)
            self.bind("<Configure>", lambda _e: self._draw())
            self._draw()

        def set(self, percent):
            self._pct = max(0.0, min(100.0, float(percent or 0)))
            self._draw()

        def set_color(self, color):
            self._color = color
            self._draw()

        @property
        def percent(self):
            return self._pct

        def _draw(self):
            self.delete("all")
            w = self.winfo_width() if self.winfo_width() > 1 else 240
            h = self._h
            r = h // 2
            trough = C["card2"]
            self.create_oval(0, 0, h, h, fill=trough, outline=trough)
            self.create_oval(w - h, 0, w, h, fill=trough, outline=trough)
            self.create_rectangle(r, 0, w - r, h, fill=trough, outline=trough)
            fw = int(w * self._pct / 100.0)
            if fw > 0:
                fw = max(fw, h)
                col = self._color or C["accent"]
                self.create_oval(0, 0, h, h, fill=col, outline=col)
                self.create_oval(fw - h, 0, fw, h, fill=col, outline=col)
                self.create_rectangle(r, 0, max(r, fw - r), h, fill=col, outline=col)

    class Swatch(tk.Canvas):
        """A point colour swatch: a rounded colour chip, ringed with the accent when selected, with a tick."""

        def __init__(self, parent, color, selected=False, command=None, bg=None, width=36, height=26):
            self.color = color
            self.selected = bool(selected)
            self.command = command
            self._sw, self._sh = width, height
            super().__init__(parent, width=width, height=height, bg=bg or C["card"], highlightthickness=0,
                             bd=0, cursor="hand2")
            self.bind("<Button-1>", self._clicked)
            self._draw()

        def set_selected(self, selected):
            self.selected = bool(selected)
            self._draw()

        def _clicked(self, _event=None):
            if self.command:
                self.command(self.color)
            return "break"

        def _draw(self):
            self.delete("all")
            w, h = self._sw, self._sh
            if self.selected:
                ring = C["accent_hi"]
                self.create_rectangle(0, 0, w - 1, h - 1, outline=ring, width=2)
                x0, y0, x1, y1 = 5, 4, w - 5, h - 4
            else:
                self.create_rectangle(0, 0, w - 1, h - 1, outline=C["border"], width=1)
                x0, y0, x1, y1 = 3, 3, w - 3, h - 3
            self.create_rectangle(x0, y0, x1, y1, fill=self.color, outline=self.color)
            if self.selected:
                _, _, _, on = accent_colors(self.color)
                self.create_text((x0 + x1) // 2, (y0 + y1) // 2, text="\u2713", fill=on,
                                 font=("TkDefaultFont", 9, "bold"))
else:  # pragma: no cover - placeholders when tkinter is unavailable
    class GaugeBar:  # noqa: D401
        """Placeholder when tkinter is unavailable."""

        def __init__(self, *args, **kwargs):
            raise RuntimeError("GaugeBar needs tkinter")

    class Swatch:  # noqa: D401
        """Placeholder when tkinter is unavailable."""

        def __init__(self, *args, **kwargs):
            raise RuntimeError("Swatch needs tkinter")


# ------------------------------------------------------------------ layout helpers
_SCROLLERS = []   # (canvas, inner) of every scrollable page, for the mouse wheel


def _wheel(event):
    """Mouse wheel anywhere on a scrollable page scrolls that page (when it's taller than the window)."""
    w = str(event.widget)
    for canvas, inner in _SCROLLERS:
        if (w == str(canvas) or w.startswith(str(inner))) and canvas.winfo_ismapped():
            if inner.winfo_reqheight() > canvas.winfo_height():
                canvas.yview_scroll(int(-event.delta / 120) or (-1 if event.delta > 0 else 1), "units")
            return "break"
    return None


def scrollable(parent):
    """A page that scrolls when it doesn't fit (short laptop screens). Returns the frame to build into; pack
    `frame.outer`. The scrollbar only shows while the content is taller than the window, and the content fills the
    window's height otherwise, so pages lay out exactly as before on a big screen."""
    outer = ttk.Frame(parent)
    canvas = tk.Canvas(outer, bg=C["bg"], highlightthickness=0, bd=0)
    bar = ttk.Scrollbar(outer, orient="vertical", command=canvas.yview)
    inner = ttk.Frame(canvas)
    win = canvas.create_window(0, 0, window=inner, anchor="nw")
    canvas.configure(yscrollcommand=bar.set)
    canvas.pack(side="left", fill="both", expand=True)

    def layout(_=None):
        need, have = inner.winfo_reqheight(), canvas.winfo_height()
        canvas.itemconfigure(win, width=canvas.winfo_width(), height=max(need, have))
        canvas.configure(scrollregion=(0, 0, canvas.winfo_width(), max(need, have)))
        if need > have > 1:
            if not bar.winfo_ismapped():
                bar.pack(side="right", fill="y", padx=(6, 0))
        else:
            if bar.winfo_ismapped():
                bar.pack_forget()
            canvas.yview_moveto(0)

    canvas.bind("<Configure>", layout)
    inner.bind("<Configure>", layout)
    if not _SCROLLERS:
        root = parent.winfo_toplevel()
        root.bind_all("<MouseWheel>", _wheel, add="+")
        # a closed dropdown under the pointer scrolls the page instead of changing its value by accident
        root.bind_class("TCombobox", "<MouseWheel>", _wheel)
    _SCROLLERS.append((canvas, inner))
    inner.outer = outer
    return inner


def card(parent, padding=16):
    """A flat card: a 1-px border around a padded surface. Returns the inner frame."""
    outer = tk.Frame(parent, bg=C["border"], highlightthickness=0, bd=0)
    inner = ttk.Frame(outer, style="Card.TFrame", padding=padding)
    inner.pack(fill="both", expand=True, padx=1, pady=1)
    inner.outer = outer
    return inner
