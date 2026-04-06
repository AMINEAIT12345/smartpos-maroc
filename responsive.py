"""
responsive.py  —  SmartPOS Maroc
════════════════════════════════════════════════════════════
Responsive design engine for tkinter.

Breakpoints
  mobile   < 768 px wide
  tablet   768 – 1100 px
  desktop  > 1100 px

Usage
  from responsive import R, TouchBtn, animate_slide, pulse

  rp = R(window_width, window_height)
  btn = TouchBtn(parent, text="OK", command=fn, rp=rp)
════════════════════════════════════════════════════════════
"""

import tkinter as tk

# ── Palette (imported by all screens) ────────────────────
BG      = "#1a1a2e"
PANEL   = "#16213e"
CARD    = "#0f3460"
CARD2   = "#0d2d55"
PURPLE  = "#533483"
PURPLT  = "#6a4c9c"
ACCENT  = "#e94560"
GREEN   = "#2ecc71"
GREEN2  = "#219a52"
ORANGE  = "#e67e22"
TEAL    = "#00b4d8"
GOLD    = "#f0a500"
BLUE    = "#1a6ca8"
TEXT_W  = "#f0f0f0"
TEXT_G  = "#8899aa"
TEXT_D  = "#445566"
STOCK_OK   = "#2ecc71"
STOCK_LOW  = "#e67e22"
STOCK_ZERO = "#e94560"


# ══════════════════════════════════════════════════════════
#  RESPONSIVE PROPERTIES
# ══════════════════════════════════════════════════════════
class R:
    """
    Compute all layout values from current (width, height).
    Re-create whenever the window is resized.

        rp = R(w, h)
        if rp.is_mobile: ...
    """

    def __init__(self, width: int, height: int):
        self.W = max(width,  320)
        self.H = max(height, 480)

        # ── Size class ──────────────────────────────────
        if   self.W < 768:  self.size = "mobile"
        elif self.W < 1100: self.size = "tablet"
        else:               self.size = "desktop"

        self.is_mobile  = self.size == "mobile"
        self.is_tablet  = self.size == "tablet"
        self.is_desktop = self.size == "desktop"
        self.is_small   = self.size in ("mobile", "tablet")

        s = self.W / 1180   # scale factor  (1.0 at 1180 px)

        # ── Grid columns ────────────────────────────────
        self.cols = {"mobile": 2, "tablet": 3, "desktop": 4}[self.size]

        # ── Typography ──────────────────────────────────
        def fs(base): return max(base - 2, int(base * s))

        self.f_xs  = ("Segoe UI", max(8,  fs(9)),  )
        self.f_sm  = ("Segoe UI", max(9,  fs(10)), )
        self.f_md  = ("Segoe UI", max(10, fs(12)), )
        self.f_lg  = ("Segoe UI", max(12, fs(14)), "bold")
        self.f_xl  = ("Segoe UI", max(14, fs(17)), "bold")
        self.f_2xl = ("Segoe UI", max(18, fs(22)), "bold")
        self.f_em  = ("Segoe UI Emoji", max(20, int(28 * s)))
        self.f_em_lg = ("Segoe UI Emoji", max(26, int(36 * s)))

        # ── Touch targets ───────────────────────────────
        # Mobile / tablet: minimum 48 px height for comfortable touch
        self.btn_py  = 16 if self.is_small else max(8, int(10 * s))
        self.btn_px  = 18 if self.is_small else max(10, int(12 * s))
        self.tab_py  = 14 if self.is_small else 9
        self.tab_px  = 18 if self.is_small else 12

        # ── Spacing ─────────────────────────────────────
        self.pad_xs = 4  if self.is_desktop else 6
        self.pad_sm = 6  if self.is_desktop else 10
        self.pad_md = 10 if self.is_desktop else 14
        self.pad_lg = 14 if self.is_desktop else 20

        # ── Panel / topbar dimensions ────────────────────
        self.topbar_h  = 56 if self.is_desktop else 64
        self.panel_w   = 0  if self.is_small   else 310
        self.order_bar = 70 if self.is_small   else 0   # floating order pill h

        # ── Card internals ───────────────────────────────
        self.card_ipadx = 6 if self.is_desktop else 10
        self.card_ipady = 4 if self.is_desktop else 8

    def font(self, size: int, bold: bool = False) -> tuple:
        """Return a font tuple scaled from desktop base size."""
        actual = max(size - 2, int(size * self.W / 1180))
        return ("Segoe UI", actual, "bold") if bold else ("Segoe UI", actual)

    def emoji(self, size: int) -> tuple:
        actual = max(size - 4, int(size * self.W / 1180))
        return ("Segoe UI Emoji", actual)


# ══════════════════════════════════════════════════════════
#  TOUCH BUTTON
# ══════════════════════════════════════════════════════════
class TouchBtn(tk.Button):
    """
    A button with:
     • Minimum touch-target size enforced via rp.btn_py
     • Press animation (darkens background on click)
     • Hover highlight
     • Ripple-style flash on press

    Usage:
        b = TouchBtn(parent, text="Ajouter", command=fn,
                     bg=GREEN, fg=TEXT_W, rp=rp)
        b.pack(...)
    """

    def __init__(self, parent, text, command, bg=PURPLE,
                 fg=TEXT_W, rp: R = None, font_=None,
                 px=None, py=None, **kw):

        _rp  = rp or R(1180, 720)
        _py  = py if py is not None else _rp.btn_py
        _px  = px if px is not None else _rp.btn_px
        _f   = font_ or _rp.f_md

        self._bg       = bg
        self._bg_press = _darken(bg, 0.75)
        self._bg_hover = _darken(bg, 0.88)

        super().__init__(
            parent, text=text, command=command,
            bg=bg, fg=fg, font=_f,
            relief="flat", bd=0, cursor="hand2",
            activebackground=self._bg_press,
            activeforeground=fg,
            padx=_px, pady=_py, **kw)

        self.bind("<Enter>",        self._hover_on,   add="+")
        self.bind("<Leave>",        self._hover_off,  add="+")
        self.bind("<ButtonPress>",  self._press,      add="+")
        self.bind("<ButtonRelease>",self._release,    add="+")

    def _hover_on(self,  _): self.config(bg=self._bg_hover)
    def _hover_off(self, _): self.config(bg=self._bg)
    def _press(self,     _): self.config(bg=self._bg_press)
    def _release(self,   _): self.config(bg=self._bg_hover)


# ══════════════════════════════════════════════════════════
#  ANIMATIONS
# ══════════════════════════════════════════════════════════
def animate_slide(widget, *, from_y: int, to_y: int,
                  steps: int = 14, ms: int = 12,
                  on_done=None):
    """
    Smooth slide animation using place().
    Widget must already be placed (place manager).
    """
    delta = (to_y - from_y) / steps
    current = [float(from_y)]

    def _step(remaining):
        if remaining <= 0:
            widget.place_configure(y=to_y)
            if on_done: on_done()
            return
        current[0] += delta
        widget.place_configure(y=int(current[0]))
        widget.after(ms, lambda: _step(remaining - 1))

    _step(steps)


def pulse_widget(widget, color1: str, color2: str,
                 attr: str = "bg", ms: int = 80, cycles: int = 2):
    """Flash a widget between two colours (e.g. on successful add-to-cart)."""
    seq = ([color2, color1] * cycles) + [color1]
    def _step(i):
        if i >= len(seq): return
        try:
            widget.config(**{attr: seq[i]})
            widget.after(ms, lambda: _step(i + 1))
        except tk.TclError:
            pass
    _step(0)


def fade_in(widget, steps: int = 8, ms: int = 20):
    """Simulate fade-in by progressively revealing (pack) after delays."""
    widget.pack_forget()
    def _show(): widget.pack(fill="both", expand=True)
    widget.after(ms * steps, _show)


# ══════════════════════════════════════════════════════════
#  SCROLLABLE FRAME
# ══════════════════════════════════════════════════════════
class ScrollFrame(tk.Frame):
    """
    A vertically scrollable container.
    Place children inside  self.inner .
    Supports mouse-wheel on all platforms.
    """
    def __init__(self, parent, bg=BG, **kw):
        super().__init__(parent, bg=bg, **kw)

        self._canvas = tk.Canvas(self, bg=bg, highlightthickness=0)
        self._sb     = tk.Scrollbar(self, orient="vertical",
                                    command=self._canvas.yview,
                                    bg=bg, troughcolor=CARD)
        self._canvas.configure(yscrollcommand=self._sb.set)

        self._sb.pack(side="right", fill="y")
        self._canvas.pack(side="left", fill="both", expand=True)

        self.inner = tk.Frame(self._canvas, bg=bg)
        self._win  = self._canvas.create_window(
            0, 0, anchor="nw", window=self.inner)

        self.inner.bind("<Configure>",  self._on_inner)
        self._canvas.bind("<Configure>",self._on_canvas)
        self._bind_wheel()

    def _on_inner(self, _):
        self._canvas.configure(scrollregion=self._canvas.bbox("all"))

    def _on_canvas(self, e):
        self._canvas.itemconfig(self._win, width=e.width)

    def _bind_wheel(self):
        def _scroll(e):
            self._canvas.yview_scroll(
                int(-1 * (e.delta / 120)), "units")
        # Windows / Mac
        self._canvas.bind_all("<MouseWheel>", _scroll)
        # Linux
        self._canvas.bind_all("<Button-4>",
            lambda e: self._canvas.yview_scroll(-1, "units"))
        self._canvas.bind_all("<Button-5>",
            lambda e: self._canvas.yview_scroll(1, "units"))


# ══════════════════════════════════════════════════════════
#  HORIZONTAL SCROLL TABS
# ══════════════════════════════════════════════════════════
class HScrollTabs(tk.Frame):
    """
    Category tabs with emoji icons, colored accents, and active underline.
    Scrolls horizontally on mobile.  Calls on_select(category_str).
    """

    # Per-category icon + accent color
    CAT_META = {
        "BOISSONS CHAUDES": ("☕", "#e74c3c"),
        "BOISSONS FROIDS":  ("🧊", "#3498db"),
        "PETIT DEJ":        ("🥐", "#f39c12"),
        "LES JUS":          ("🍊", "#2ecc71"),
    }
    _DEFAULT = ("🍽", PURPLE)

    def __init__(self, parent, categories: list[str],
                 on_select, rp: R, bg=PANEL, **kw):
        super().__init__(parent, bg=bg, **kw)
        self._rp     = rp
        self._on_sel = on_select
        self._btns:  dict[str, tk.Button] = {}
        self._unders: dict[str, tk.Frame]  = {}

        canvas = tk.Canvas(self, bg=bg, highlightthickness=0,
                           height=rp.tab_py * 2 + 34)
        canvas.pack(fill="x")

        inner = tk.Frame(canvas, bg=bg)
        canvas.create_window(0, 0, anchor="nw", window=inner)

        for cat in categories:
            icon, accent = self.CAT_META.get(cat, self._DEFAULT)
            short = cat.replace("BOISSONS ", "").replace("\n", " ")
            label = f"{icon}  {short}"

            wrap = tk.Frame(inner, bg=bg)
            wrap.pack(side="left", padx=3, pady=5)

            b = tk.Button(wrap, text=label,
                          font=rp.f_md,
                          bg=CARD, fg=TEXT_G,
                          relief="flat", bd=0,
                          cursor="hand2",
                          padx=rp.tab_px, pady=rp.tab_py,
                          command=lambda c=cat: on_select(c),
                          activebackground=_darken(accent, 0.75),
                          activeforeground=TEXT_W)
            b.pack(fill="x")

            # colored underline bar (visible when active)
            under = tk.Frame(wrap, bg=accent, height=3)
            under.pack(fill="x")
            under.lower()   # hide initially

            self._btns[cat]   = b
            self._unders[cat] = (under, accent)

        inner.bind("<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all")))

    def select(self, cat: str):
        for c, b in self._btns.items():
            _, accent = self.CAT_META.get(c, self._DEFAULT)
            under, _ = self._unders[c]
            if c == cat:
                b.config(bg=_darken(accent, 0.35), fg=TEXT_W,
                         font=(*self._rp.f_md[:2], "bold"))
                under.lift()
            else:
                b.config(bg=CARD, fg=TEXT_G,
                         font=self._rp.f_md)
                under.lower()


# ══════════════════════════════════════════════════════════
#  HELPERS
# ══════════════════════════════════════════════════════════
def _darken(hex_color: str, factor: float) -> str:
    """Return a darker shade of a hex colour."""
    try:
        h = hex_color.lstrip("#")
        r, g, b = (int(h[i:i+2], 16) for i in (0, 2, 4))
        return "#{:02x}{:02x}{:02x}".format(
            int(r * factor), int(g * factor), int(b * factor))
    except Exception:
        return hex_color


def stock_badge_color(qty: int) -> str:
    if qty <= 0:  return STOCK_ZERO
    if qty <= 10: return STOCK_LOW
    return STOCK_OK


def make_entry(parent, var, show="", font_=None, bg=CARD) -> tk.Entry:
    e = tk.Entry(parent, textvariable=var, show=show,
                 font=font_ or ("Segoe UI", 13),
                 bg=bg, fg=TEXT_W, insertbackground=TEXT_W,
                 relief="flat", bd=0)
    return e
