"""
settings_window.py  —  SmartPOS Maroc
════════════════════════════════════════════════════════════
Settings page — lets admin configure:
  • Store name          → shown in topbar, login, tickets
  • Logo initials       → drawn on the canvas logo placeholder
  • Receipt footer text → printed at the bottom of tickets
  • Accent colour       → highlights throughout the UI

All settings persisted to  Firestore  settings/store
and instantly applied across the running app via a
shared  AppSettings  singleton that POSScreen reads.
════════════════════════════════════════════════════════════
"""

import tkinter as tk
from tkinter import colorchooser, messagebox
import threading

# ── Palette (matches main app) ────────────────────────────
BG       = "#1a1a2e"
PANEL    = "#16213e"
CARD     = "#0f3460"
PURPLE   = "#533483"
PURPLELT = "#6a4c9c"
ACCENT   = "#e94560"
GREEN    = "#2ecc71"
GOLD     = "#f0a500"
TEXT_W   = "#f0f0f0"
TEXT_G   = "#8899aa"
TEAL     = "#00b4d8"


# ══════════════════════════════════════════════════════════
#  APP-WIDE SETTINGS SINGLETON
#  Import this from any module to read live settings.
# ══════════════════════════════════════════════════════════
class AppSettings:
    """
    Shared settings object. Populated once at startup from Firestore.
    All UI components read from here; SettingsWindow writes here + DB.

    Usage:
        from settings_window import settings
        print(settings.store_name)
    """
    def __init__(self):
        self.store_name    = "SmartPOS Maroc"
        self.footer_text   = "Merci de votre visite !"
        self.logo_initials = "SP"
        self.accent_color  = PURPLE

        # Callbacks registered by UI components to react to changes
        self._listeners: list = []

    def load(self, data: dict):
        self.store_name    = data.get("store_name",    self.store_name)
        self.footer_text   = data.get("footer_text",   self.footer_text)
        self.logo_initials = data.get("logo_initials", self.logo_initials)
        self.accent_color  = data.get("accent_color",  self.accent_color)
        self._notify()

    def register(self, callback):
        """Register a callable that fires whenever settings change."""
        self._listeners.append(callback)

    def _notify(self):
        for cb in self._listeners:
            try: cb()
            except Exception: pass

    def to_dict(self) -> dict:
        return {
            "store_name":    self.store_name,
            "footer_text":   self.footer_text,
            "logo_initials": self.logo_initials,
            "accent_color":  self.accent_color,
        }


# Global singleton used across the whole app
settings = AppSettings()


# ══════════════════════════════════════════════════════════
#  LOGO CANVAS HELPER  (reusable across screens)
# ══════════════════════════════════════════════════════════
def draw_logo(canvas: tk.Canvas, initials: str, accent: str,
              W: int = 120, H: int = 120, bg: str = CARD):
    """
    Draw a styled logo placeholder on a Canvas.
    Shows initials centred on a gradient-style rounded square.
    """
    canvas.delete("all")
    canvas.configure(bg=bg)

    pad  = 8
    r    = 18   # corner "radius" approximated with overlapping rects+ovals

    # Shadow
    canvas.create_rectangle(pad+4, pad+4, W-pad+4, H-pad+4,
                             fill="#0a0a1a", outline="")
    # Main square (dark bg)
    canvas.create_rectangle(pad, pad, W-pad, H-pad,
                             fill=CARD, outline=accent, width=2)
    # Accent bar top
    canvas.create_rectangle(pad, pad, W-pad, pad+6, fill=accent, outline="")

    # Initials text
    canvas.create_text(W//2, H//2 + 4,
                        text=initials[:3].upper(),
                        font=("Segoe UI", 28, "bold"),
                        fill=TEXT_W)

    # Subtle bottom label
    canvas.create_text(W//2, H - pad - 8,
                        text="LOGO",
                        font=("Segoe UI", 7),
                        fill=TEXT_G)


# ══════════════════════════════════════════════════════════
#  SETTINGS  WINDOW
# ══════════════════════════════════════════════════════════
class SettingsWindow(tk.Toplevel):
    """
    Modal settings window.  Admin-only.

        SettingsWindow(master, db_instance, current_user)
    """

    def __init__(self, master, db, user):
        super().__init__(master)
        self.db   = db
        self.user = user
        self.title("⚙  Paramètres — SmartPOS Maroc")
        self.configure(bg=BG)
        self.resizable(False, False)
        w, h = 680, 620
        self.geometry(f"{w}x{h}+{(self.winfo_screenwidth()-w)//2}+"
                      f"{(self.winfo_screenheight()-h)//2}")
        self.grab_set()
        self._picked_color = settings.accent_color
        self._build()
        self._load_current()

    # ── UI ───────────────────────────────────
    def _build(self):
        # ── Header ───────────────────────────
        hdr = tk.Frame(self, bg=PURPLE, height=52)
        hdr.pack(fill="x"); hdr.pack_propagate(False)
        tk.Label(hdr, text="⚙  Paramètres du Magasin",
                 font=("Segoe UI", 14, "bold"),
                 bg=PURPLE, fg=TEXT_W).pack(side="left", padx=16, pady=12)
        if self.user.role != "admin":
            tk.Label(hdr, text="🔒 Lecture seule",
                     font=("Segoe UI", 9),
                     bg=PURPLE, fg=GOLD).pack(side="right", padx=16)

        # ── Two-column body ───────────────────
        body = tk.Frame(self, bg=BG)
        body.pack(fill="both", expand=True, padx=20, pady=16)

        left  = tk.Frame(body, bg=BG)
        right = tk.Frame(body, bg=BG)
        left.pack(side="left", fill="both", expand=True, padx=(0, 10))
        right.pack(side="right", fill="y", padx=(10, 0))

        # ── Left: form fields ─────────────────
        self._section(left, "🏪  Informations du Magasin")

        # Store name
        self._lbl(left, "Nom du magasin")
        self.name_v = tk.StringVar(value=settings.store_name)
        self._entry(left, self.name_v)
        self._hint(left, "Affiché dans la barre de titre, les tickets et le tableau de bord")

        # Logo initials
        self._lbl(left, "Initiales du logo (2-3 caractères)")
        self.init_v = tk.StringVar(value=settings.logo_initials)
        self.init_v.trace_add("write", lambda *_: self._preview_logo())
        self._entry(left, self.init_v)
        self._hint(left, "Affiché dans le logo placeholder")

        # Footer
        self._section(left, "🧾  Ticket de Caisse")
        self._lbl(left, "Texte de pied de ticket")
        self.footer_v = tk.StringVar(value=settings.footer_text)
        self._entry(left, self.footer_v)
        self._hint(left, "Ex : Merci de votre visite !  •  Wifi: monpass")

        # Accent colour
        self._section(left, "🎨  Couleur Principale")
        color_row = tk.Frame(left, bg=BG)
        color_row.pack(fill="x", pady=(4, 0))

        self.color_preview = tk.Label(
            color_row, text="       ",
            bg=self._picked_color, width=4,
            relief="flat", bd=0)
        self.color_preview.pack(side="left", padx=(0, 10), ipady=8)

        self.color_lbl = tk.Label(
            color_row, text=self._picked_color,
            font=("Courier", 10), bg=BG, fg=TEXT_W)
        self.color_lbl.pack(side="left")

        tk.Button(color_row, text="🎨 Choisir",
                  command=self._pick_color,
                  bg=CARD, fg=TEXT_W,
                  font=("Segoe UI", 9), relief="flat", bd=0,
                  cursor="hand2", padx=10, pady=4
                  ).pack(side="right")
        self._hint(left, "Couleur appliquée aux boutons et accents")

        # ── Right: logo preview ───────────────
        self._section(right, "🖼  Aperçu du Logo")

        logo_box = tk.Frame(right, bg=CARD,
                            highlightthickness=1,
                            highlightbackground=PURPLE,
                            width=200, height=200)
        logo_box.pack(pady=(4, 0))
        logo_box.pack_propagate(False)

        self.logo_canvas = tk.Canvas(logo_box, bg=CARD,
                                      highlightthickness=0,
                                      width=200, height=200)
        self.logo_canvas.pack(fill="both", expand=True)

        tk.Label(right, text="Logo Placeholder",
                 font=("Segoe UI", 8), bg=BG, fg=TEXT_G).pack(pady=(4, 0))
        tk.Label(right,
                 text="Remplacez par votre logo\nen éditant logo.png",
                 font=("Segoe UI", 8), bg=BG, fg=TEXT_G,
                 justify="center").pack()

        # DB status
        db_txt = "🟢 Firestore connecté" if self.db.online else "🔴 Hors-ligne (paramètres locaux)"
        tk.Label(right, text=db_txt,
                 font=("Segoe UI", 8, "bold"), bg=BG,
                 fg=GREEN if self.db.online else ACCENT).pack(pady=(16, 0))

        # App version
        tk.Label(right, text="SmartPOS Maroc  v4.0",
                 font=("Segoe UI", 8), bg=BG, fg=TEXT_G).pack(pady=2)

        # ── Footer buttons ────────────────────
        footer = tk.Frame(self, bg=PANEL)
        footer.pack(fill="x", padx=20, pady=12)

        self.status_lbl = tk.Label(footer, text="",
                                    font=("Segoe UI", 9),
                                    bg=PANEL, fg=TEXT_G)
        self.status_lbl.pack(side="left")

        tk.Button(footer, text="✖  Annuler",
                  command=self.destroy,
                  bg=CARD, fg=TEXT_W,
                  font=("Segoe UI", 10, "bold"),
                  relief="flat", bd=0, cursor="hand2",
                  padx=14, pady=8
                  ).pack(side="right", padx=(6, 0))

        is_admin = self.user.role == "admin"
        self.save_btn = tk.Button(
            footer, text="💾  Enregistrer",
            command=self._save if is_admin else None,
            bg=GREEN if is_admin else CARD,
            fg=TEXT_W,
            font=("Segoe UI", 10, "bold"),
            relief="flat", bd=0,
            cursor="hand2" if is_admin else "arrow",
            padx=14, pady=8,
            state="normal" if is_admin else "disabled")
        self.save_btn.pack(side="right")

    # ── Form helpers ─────────────────────────
    def _section(self, parent, title):
        tk.Frame(parent, bg=BG, height=10).pack()
        tk.Label(parent, text=title,
                 font=("Segoe UI", 10, "bold"),
                 bg=BG, fg=TEAL).pack(anchor="w")
        tk.Frame(parent, bg=TEAL, height=1).pack(fill="x", pady=(2, 6))

    def _lbl(self, parent, text):
        tk.Label(parent, text=text, font=("Segoe UI", 9),
                 bg=BG, fg=TEXT_G, anchor="w").pack(fill="x")

    def _entry(self, parent, var):
        e = tk.Entry(parent, textvariable=var,
                     font=("Segoe UI", 11), bg=CARD, fg=TEXT_W,
                     insertbackground=TEXT_W, relief="flat", bd=0)
        e.pack(fill="x", ipady=8)
        tk.Frame(parent, bg=PURPLE, height=2).pack(fill="x")
        return e

    def _hint(self, parent, text):
        tk.Label(parent, text=text, font=("Segoe UI", 7),
                 bg=BG, fg="#445566", wraplength=300, anchor="w"
                 ).pack(fill="x", pady=(2, 6))

    # ── Logic ────────────────────────────────
    def _load_current(self):
        """Draw initial logo preview."""
        self.after(100, self._preview_logo)

    def _preview_logo(self):
        """Redraw the logo canvas with current initials + colour."""
        initials = self.init_v.get().strip() or "SP"
        draw_logo(self.logo_canvas, initials,
                  self._picked_color, W=200, H=200, bg=CARD)

    def _pick_color(self):
        """Open colour picker and update preview."""
        result = colorchooser.askcolor(
            color=self._picked_color,
            title="Choisir la couleur principale")
        if result and result[1]:
            self._picked_color = result[1]
            self.color_preview.config(bg=self._picked_color)
            self.color_lbl.config(text=self._picked_color)
            self._preview_logo()

    def _save(self):
        name    = self.name_v.get().strip()
        initials = self.init_v.get().strip().upper()[:3]
        footer  = self.footer_v.get().strip()
        color   = self._picked_color

        if not name:
            self.status_lbl.config(text="⚠  Le nom du magasin est requis.", fg=ACCENT)
            return
        if not initials:
            initials = name[:2].upper()

        self.save_btn.config(state="disabled", text="⏳ Enregistrement…")
        self.status_lbl.config(text="Enregistrement sur Firestore…", fg=GOLD)

        data = {"store_name": name, "footer_text": footer,
                "logo_initials": initials, "accent_color": color}

        def _work():
            ok = self.db.save_settings(data)
            self.after(0, lambda: self._on_saved(ok, data))

        threading.Thread(target=_work, daemon=True).start()

    def _on_saved(self, ok: bool, data: dict):
        self.save_btn.config(state="normal", text="💾  Enregistrer")
        if ok:
            # Apply immediately to running app
            settings.load(data)
            self.status_lbl.config(
                text="✅ Paramètres sauvegardés et appliqués !", fg=GREEN)
        else:
            # Still apply locally even if Firestore failed
            settings.load(data)
            self.status_lbl.config(
                text="✅ Appliqué localement (Firestore hors-ligne)", fg=GOLD)
