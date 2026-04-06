"""
dashboard.py  —  VIVA CAFÉ POS
════════════════════════════════════════════════════════════
Live sales dashboard powered by Firestore.

Layout
──────
  Row 1 │ 5 × KPI cards  (Revenue, Orders, Items, Avg, Best)
  Row 2 │ Line chart (hourly revenue)  +  H-Bar chart (by category)
  Row 3 │ Top-5 products podium        +  Recent orders table

All charts drawn on tk.Canvas — no extra libraries required.
Auto-refreshes every 60 seconds.  Manual refresh button.
════════════════════════════════════════════════════════════
"""

import tkinter as tk
from tkinter import ttk
import datetime
import threading
import math

try:
    from settings_window import settings, draw_logo
except ImportError:
    settings = None
    draw_logo = None

# ──────────────────────────────────────────────
#  PALETTE  (matches pos_pro_firebase theme)
# ──────────────────────────────────────────────
BG       = "#1a1a2e"
PANEL    = "#16213e"
CARD     = "#0f3460"
CARD2    = "#0d2d55"
PURPLE   = "#533483"
PURPLELT = "#6a4c9c"
ACCENT   = "#e94560"
GREEN    = "#2ecc71"
GREEN2   = "#27ae60"
ORANGE   = "#e67e22"
TEAL     = "#00b4d8"
GOLD     = "#f0a500"
BLUE     = "#1a6ca8"
TEXT_W   = "#f0f0f0"
TEXT_G   = "#8899aa"
TEXT_D   = "#445566"

CAT_COLORS = {
    "BOISSONS CHAUDES": "#e74c3c",
    "BOISSONS FROIDS":  "#3498db",
    "PETIT DEJ":        "#f39c12",
    "LES JUS":          "#2ecc71",
}
HOUR_LINE   = TEAL
HOUR_FILL   = "#00b4d820"


# ══════════════════════════════════════════════
#  DATA  HELPERS
# ══════════════════════════════════════════════
def _today_str() -> str:
    return datetime.date.today().strftime("%d/%m/%Y")

def _filter_today(sales: list[dict]) -> list[dict]:
    today = _today_str()
    return [s for s in sales if s.get("date", "").startswith(today)]

def _hour(sale: dict) -> int:
    """Extract hour (0-23) from sale['date'] string 'dd/mm/yyyy HH:MM'."""
    try:
        return int(sale["date"].split(" ")[1].split(":")[0])
    except Exception:
        return 0

def _category_of_item(name: str, products: list[dict]) -> str:
    for p in products:
        if p["name"] == name:
            return p.get("category", "Autre")
    return "Autre"

def compute_stats(sales: list[dict], products: list[dict]) -> dict:
    """Return all KPIs and chart data from a list of today's sales."""
    if not sales:
        return {
            "revenue": 0, "orders": 0, "items": 0,
            "avg": 0, "best_product": "—", "best_revenue": 0,
            "hourly": {h: 0.0 for h in range(6, 23)},
            "by_category": {},
            "top_products": [],
            "recent": [],
        }

    revenue  = sum(s.get("total", 0) for s in sales)
    orders   = len(sales)
    items    = sum(s.get("nb_items", 0) for s in sales)
    avg      = revenue / orders if orders else 0

    # Hourly revenue (06:00 – 22:00)
    hourly: dict[int, float] = {h: 0.0 for h in range(6, 23)}
    for s in sales:
        h = _hour(s)
        if h in hourly:
            hourly[h] += s.get("total", 0)

    # Per-product revenue
    prod_rev: dict[str, float] = {}
    cat_rev:  dict[str, float] = {}
    for s in sales:
        for it in s.get("items", []):
            name = it["name"]
            rev  = it["price"] * it["qty"]
            prod_rev[name] = prod_rev.get(name, 0) + rev
            cat  = _category_of_item(name, products)
            cat_rev[cat]   = cat_rev.get(cat, 0) + rev

    best_product = max(prod_rev, key=prod_rev.get) if prod_rev else "—"
    top5 = sorted(prod_rev.items(), key=lambda x: x[1], reverse=True)[:5]

    return {
        "revenue":      revenue,
        "orders":       orders,
        "items":        items,
        "avg":          avg,
        "best_product": best_product,
        "best_revenue": prod_rev.get(best_product, 0),
        "hourly":       hourly,
        "by_category":  cat_rev,
        "top_products": top5,
        "recent":       sorted(sales,
                               key=lambda x: x.get("date", ""),
                               reverse=True)[:8],
    }


# ══════════════════════════════════════════════
#  REUSABLE CANVAS CHART HELPERS
# ══════════════════════════════════════════════
def draw_line_chart(canvas: tk.Canvas, hourly: dict[int, float],
                    W: int, H: int):
    """Draw a filled area line chart of hourly revenue on `canvas`."""
    canvas.delete("all")
    PAD_L, PAD_R, PAD_T, PAD_B = 54, 14, 20, 36

    hours  = sorted(hourly.keys())
    values = [hourly[h] for h in hours]
    max_v  = max(values) if max(values) > 0 else 1

    cw = W - PAD_L - PAD_R
    ch = H - PAD_T - PAD_B
    n  = len(hours)

    def px(i):  return PAD_L + i * cw / (n - 1) if n > 1 else PAD_L + cw / 2
    def py(v):  return PAD_T + ch - (v / max_v) * ch

    # Grid lines
    for i in range(5):
        y     = PAD_T + i * ch / 4
        label = f"{max_v * (1 - i/4):.0f}"
        canvas.create_line(PAD_L, y, W - PAD_R, y,
                           fill=TEXT_D, dash=(3, 4), width=1)
        canvas.create_text(PAD_L - 4, y, text=label,
                           font=("Segoe UI", 7), fill=TEXT_G, anchor="e")

    # Filled polygon
    pts = [(px(0), H - PAD_B)]
    for i, h in enumerate(hours):
        pts.append((px(i), py(hourly[h])))
    pts.append((px(n - 1), H - PAD_B))
    canvas.create_polygon(pts, fill=HOUR_FILL, outline="")

    # Line
    line_pts = [(px(i), py(hourly[h])) for i, h in enumerate(hours)]
    if len(line_pts) > 1:
        canvas.create_line(line_pts, fill=TEAL, width=2, smooth=True)

    # Dots + x-labels
    for i, h in enumerate(hours):
        x, y = px(i), py(hourly[h])
        canvas.create_oval(x-3, y-3, x+3, y+3,
                           fill=TEAL, outline=CARD)
        if i % 2 == 0:
            canvas.create_text(x, H - PAD_B + 10, text=f"{h:02d}h",
                               font=("Segoe UI", 7), fill=TEXT_G)

    # Zero line
    canvas.create_line(PAD_L, H - PAD_B, W - PAD_R, H - PAD_B,
                       fill=TEXT_D, width=1)
    canvas.create_line(PAD_L, PAD_T, PAD_L, H - PAD_B,
                       fill=TEXT_D, width=1)


def draw_bar_chart(canvas: tk.Canvas, by_category: dict[str, float],
                   W: int, H: int):
    """Draw horizontal bar chart of revenue by category."""
    canvas.delete("all")
    if not by_category:
        canvas.create_text(W // 2, H // 2, text="Aucune donnée",
                           font=("Segoe UI", 11), fill=TEXT_G)
        return

    PAD_L, PAD_R, PAD_T, PAD_B = 150, 80, 16, 16
    cats  = list(by_category.keys())
    vals  = [by_category[c] for c in cats]
    max_v = max(vals) if max(vals) > 0 else 1
    bw    = (H - PAD_T - PAD_B) / len(cats)
    bar_h = max(8, bw * 0.55)
    bar_w = W - PAD_L - PAD_R

    for i, (cat, val) in enumerate(zip(cats, vals)):
        y_ctr = PAD_T + i * bw + bw / 2
        y1    = y_ctr - bar_h / 2
        y2    = y_ctr + bar_h / 2
        blen  = (val / max_v) * bar_w
        col   = CAT_COLORS.get(cat, PURPLE)

        # Background track
        canvas.create_rectangle(PAD_L, y1, PAD_L + bar_w, y2,
                                 fill=CARD2, outline="")
        # Filled bar
        canvas.create_rectangle(PAD_L, y1, PAD_L + blen, y2,
                                 fill=col, outline="")
        # Category label
        canvas.create_text(PAD_L - 8, y_ctr,
                           text=cat.replace("BOISSONS ", ""),
                           font=("Segoe UI", 8, "bold"),
                           fill=TEXT_W, anchor="e")
        # Value label
        canvas.create_text(PAD_L + blen + 6, y_ctr,
                           text=f"{val:.0f} DH",
                           font=("Segoe UI", 8, "bold"),
                           fill=col, anchor="w")


# ══════════════════════════════════════════════
#  KPI  CARD  WIDGET
# ══════════════════════════════════════════════
class KPICard(tk.Frame):
    def __init__(self, parent, icon, title, value_str,
                 sub="", accent=TEAL, wide=False, **kw):
        super().__init__(parent, bg=CARD, **kw)
        self.configure(
            highlightthickness=2,
            highlightbackground=accent)

        tk.Label(self, text=icon,
                 font=("Segoe UI Emoji", 22),
                 bg=CARD, fg=accent).pack(pady=(14, 0))

        tk.Label(self, text=value_str,
                 font=("Segoe UI", 20, "bold"),
                 bg=CARD, fg=TEXT_W).pack()

        tk.Label(self, text=title,
                 font=("Segoe UI", 9, "bold"),
                 bg=CARD, fg=accent).pack()

        if sub:
            tk.Label(self, text=sub,
                     font=("Segoe UI", 8),
                     bg=CARD, fg=TEXT_G,
                     wraplength=140, justify="center").pack(pady=(2, 12))
        else:
            tk.Frame(self, bg=CARD, height=12).pack()

    def update_value(self, value_str: str, sub: str = ""):
        """Update displayed value without rebuilding widget."""
        for w in self.winfo_children():
            if isinstance(w, tk.Label):
                cfg = w.cget("font")
                if "20" in str(cfg):
                    w.config(text=value_str)
                    break


# ══════════════════════════════════════════════
#  DASHBOARD SCREEN
# ══════════════════════════════════════════════
class DashboardScreen(tk.Frame):
    """
    Full-window dashboard.
    Call with:
        dash = DashboardScreen(root, user, db_instance, on_back_callback)
        dash.pack(fill="both", expand=True)
    """

    REFRESH_MS = 60_000   # auto-refresh every 60 s

    def __init__(self, master, user, db, on_back):
        super().__init__(master, bg=BG)
        self.user    = user
        self.db      = db
        self.on_back = on_back

        self._products: list[dict] = []
        self._stats:    dict       = compute_stats([], [])
        self._after_id             = None

        self._build()
        self._fetch()   # initial data load

    # ── Build UI skeleton ──────────────────────
    def _build(self):
        self._build_topbar()
        self._build_kpis()
        self._build_charts()
        self._build_bottom()

    # ── Top bar ───────────────────────────────
    def _build_topbar(self):
        bar = tk.Frame(self, bg=PANEL, height=52)
        bar.pack(fill="x"); bar.pack_propagate(False)

        tk.Label(bar, text="📊",
                 font=("Segoe UI Emoji", 18),
                 bg=PANEL, fg=GOLD).pack(side="left", padx=(14, 4))

        store = settings.store_name if settings else "SmartPOS Maroc"
        self.title_lbl = tk.Label(bar,
                                   text=f"{store}  —  Dashboard",
                                   font=("Segoe UI", 14, "bold"),
                                   bg=PANEL, fg=GOLD)
        self.title_lbl.pack(side="left")
        if settings:
            settings.register(lambda: self.title_lbl.config(
                text=f"{settings.store_name}  —  Dashboard"
            ) if self.title_lbl.winfo_exists() else None)

        self.date_lbl = tk.Label(bar,
                                  text=f"Aujourd'hui  {_today_str()}",
                                  font=("Segoe UI", 10),
                                  bg=PANEL, fg=TEXT_G)
        self.date_lbl.pack(side="left", padx=20)

        # Back button
        tk.Button(bar, text="← Retour au POS", command=self.on_back,
                  bg=PURPLE, fg=TEXT_W, font=("Segoe UI", 10, "bold"),
                  relief="flat", bd=0, cursor="hand2", padx=12, pady=8,
                  activebackground=PURPLELT
                  ).pack(side="right", padx=8, pady=8)

        # Refresh
        self.refresh_btn = tk.Button(
            bar, text="🔄 Actualiser", command=self._fetch,
            bg=BLUE, fg=TEXT_W, font=("Segoe UI", 10, "bold"),
            relief="flat", bd=0, cursor="hand2", padx=10, pady=8,
            activebackground="#1558a0")
        self.refresh_btn.pack(side="right", padx=4, pady=8)

        # Last updated label
        self.updated_lbl = tk.Label(bar, text="",
                                     font=("Segoe UI", 8),
                                     bg=PANEL, fg=TEXT_G)
        self.updated_lbl.pack(side="right", padx=10)

        # DB status dot
        self.db_lbl = tk.Label(bar, text="",
                                font=("Segoe UI", 8, "bold"),
                                bg=PANEL)
        self.db_lbl.pack(side="right", padx=6)
        self._update_db_badge()

    def _update_db_badge(self):
        if self.db.online:
            self.db_lbl.config(text="🟢 Firestore", fg=GREEN)
        else:
            self.db_lbl.config(text="🔴 Hors-ligne", fg=ACCENT)

    # ── KPI Cards row ─────────────────────────
    def _build_kpis(self):
        row = tk.Frame(self, bg=BG)
        row.pack(fill="x", padx=14, pady=(10, 6))

        self.kpi_revenue = KPICard(row, "💰", "Chiffre d'Affaires",
                                    "0.00 DH", accent=GOLD)
        self.kpi_orders  = KPICard(row, "🧾", "Commandes",
                                    "0",       accent=TEAL)
        self.kpi_items   = KPICard(row, "📦", "Articles Vendus",
                                    "0",       accent=GREEN)
        self.kpi_avg     = KPICard(row, "📈", "Panier Moyen",
                                    "0.00 DH", accent=ORANGE)
        self.kpi_best    = KPICard(row, "⭐", "Meilleur Produit",
                                    "—",       accent=PURPLE, wide=True)

        for card in [self.kpi_revenue, self.kpi_orders,
                     self.kpi_items, self.kpi_avg, self.kpi_best]:
            card.pack(side="left", fill="both", expand=True, padx=4)

    def _update_kpis(self, s: dict):
        self._replace_kpi(self.kpi_revenue,
                           "💰", "Chiffre d'Affaires",
                           f"{s['revenue']:.2f} DH",
                           f"sur {s['orders']} commandes", GOLD)
        self._replace_kpi(self.kpi_orders,
                           "🧾", "Commandes",
                           str(s["orders"]), "aujourd'hui", TEAL)
        self._replace_kpi(self.kpi_items,
                           "📦", "Articles Vendus",
                           str(s["items"]), "unités", GREEN)
        self._replace_kpi(self.kpi_avg,
                           "📈", "Panier Moyen",
                           f"{s['avg']:.2f} DH",
                           "par commande", ORANGE)
        best_rev = f"{s['best_revenue']:.2f} DH" if s["best_revenue"] else ""
        self._replace_kpi(self.kpi_best,
                           "⭐", "Meilleur Produit",
                           s["best_product"][:20],
                           best_rev, PURPLE)

    def _replace_kpi(self, card: KPICard, icon, title, value, sub, accent):
        for w in card.winfo_children():
            w.destroy()
        card.configure(highlightbackground=accent)
        tk.Label(card, text=icon, font=("Segoe UI Emoji", 22),
                 bg=CARD, fg=accent).pack(pady=(14, 0))
        tk.Label(card, text=value, font=("Segoe UI", 18, "bold"),
                 bg=CARD, fg=TEXT_W).pack()
        tk.Label(card, text=title, font=("Segoe UI", 9, "bold"),
                 bg=CARD, fg=accent).pack()
        if sub:
            tk.Label(card, text=sub, font=("Segoe UI", 8),
                     bg=CARD, fg=TEXT_G,
                     wraplength=150, justify="center").pack(pady=(2, 12))
        else:
            tk.Frame(card, bg=CARD, height=12).pack()

    # ── Charts row ────────────────────────────
    def _build_charts(self):
        row = tk.Frame(self, bg=BG)
        row.pack(fill="both", expand=True, padx=14, pady=4)
        row.columnconfigure(0, weight=3)
        row.columnconfigure(1, weight=2)
        row.rowconfigure(0, weight=1)

        # Left: line chart
        left = tk.Frame(row, bg=CARD,
                        highlightthickness=1,
                        highlightbackground=TEXT_D)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 6))

        hdr_l = tk.Frame(left, bg=CARD2)
        hdr_l.pack(fill="x")
        tk.Label(hdr_l, text="📈  Ventes par Heure (DH)",
                 font=("Segoe UI", 10, "bold"),
                 bg=CARD2, fg=TEAL).pack(side="left", padx=10, pady=6)
        tk.Label(hdr_l, text="Aujourd'hui",
                 font=("Segoe UI", 8), bg=CARD2, fg=TEXT_G
                 ).pack(side="right", padx=10)

        self.line_canvas = tk.Canvas(left, bg=CARD,
                                      highlightthickness=0)
        self.line_canvas.pack(fill="both", expand=True, padx=6, pady=6)

        # Right: bar chart
        right = tk.Frame(row, bg=CARD,
                         highlightthickness=1,
                         highlightbackground=TEXT_D)
        right.grid(row=0, column=1, sticky="nsew")

        hdr_r = tk.Frame(right, bg=CARD2)
        hdr_r.pack(fill="x")
        tk.Label(hdr_r, text="📊  Ventes par Catégorie (DH)",
                 font=("Segoe UI", 10, "bold"),
                 bg=CARD2, fg=ORANGE).pack(side="left", padx=10, pady=6)

        self.bar_canvas = tk.Canvas(right, bg=CARD,
                                     highlightthickness=0)
        self.bar_canvas.pack(fill="both", expand=True, padx=6, pady=6)

        # Bind resize so charts redraw when window changes size
        self.line_canvas.bind("<Configure>", self._on_resize)
        self.bar_canvas.bind("<Configure>",  self._on_resize)

    def _on_resize(self, event=None):
        self._draw_charts()

    def _draw_charts(self):
        s = self._stats
        lc = self.line_canvas
        bc = self.bar_canvas
        lc.update_idletasks()
        bc.update_idletasks()

        W_l = lc.winfo_width()  or 500
        H_l = lc.winfo_height() or 200
        W_b = bc.winfo_width()  or 320
        H_b = bc.winfo_height() or 200

        draw_line_chart(lc, s["hourly"], W_l, H_l)
        draw_bar_chart(bc, s["by_category"], W_b, H_b)

    # ── Bottom row ────────────────────────────
    def _build_bottom(self):
        row = tk.Frame(self, bg=BG)
        row.pack(fill="both", expand=True, padx=14, pady=(4, 12))
        row.columnconfigure(0, weight=1)
        row.columnconfigure(1, weight=2)
        row.rowconfigure(0, weight=1)   # FIX 9: allow vertical expansion

        # Left: top-5 products podium
        left = tk.Frame(row, bg=CARD,
                        highlightthickness=1,
                        highlightbackground=TEXT_D)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 6))

        tk.Label(left, text="🏆  Top 5 Produits du Jour",
                 font=("Segoe UI", 10, "bold"),
                 bg=CARD2, fg=GOLD).pack(fill="x", padx=10, pady=6)

        self.top_frame = tk.Frame(left, bg=CARD)
        self.top_frame.pack(fill="both", expand=True, padx=8, pady=4)

        # Right: recent orders
        right = tk.Frame(row, bg=CARD,
                         highlightthickness=1,
                         highlightbackground=TEXT_D)
        right.grid(row=0, column=1, sticky="nsew")

        tk.Label(right, text="📋  Dernières Commandes",
                 font=("Segoe UI", 10, "bold"),
                 bg=CARD2, fg=TEAL).pack(fill="x", padx=10, pady=6)

        self._build_orders_table(right)

    def _build_orders_table(self, parent):
        tbl = tk.Frame(parent, bg=CARD)
        tbl.pack(fill="both", expand=True, padx=4, pady=4)

        style = ttk.Style()
        style.theme_use("clam")
        style.configure("D.Treeview",
                         background=CARD, fieldbackground=CARD,
                         foreground=TEXT_W, rowheight=24,
                         font=("Segoe UI", 9))
        style.configure("D.Treeview.Heading",
                         background=CARD2, foreground=TEXT_G,
                         font=("Segoe UI", 9, "bold"), relief="flat")
        style.map("D.Treeview",
                  background=[("selected", PURPLELT)])

        cols = ("time", "user", "items", "total")
        self.orders_tree = ttk.Treeview(
            tbl, columns=cols, show="headings",
            style="D.Treeview", height=6)

        for c, lbl, w in [
            ("time",  "Heure",       80),
            ("user",  "Serveur",    130),
            ("items", "Articles",    70),
            ("total", "Total (DH)", 100),
        ]:
            self.orders_tree.heading(c, text=lbl)
            self.orders_tree.column(c, width=w, anchor="center")

        sb = tk.Scrollbar(tbl, orient="vertical",
                           command=self.orders_tree.yview,
                           bg=CARD, troughcolor=CARD2)
        self.orders_tree.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.orders_tree.pack(fill="both", expand=True)

    # ── Populate bottom section ────────────────
    def _update_top_products(self, top5: list[tuple]):
        for w in self.top_frame.winfo_children():
            w.destroy()

        medals = ["🥇", "🥈", "🥉", "4️⃣", "5️⃣"]
        colors  = [GOLD, "#aab4be", "#cd7f32", TEXT_G, TEXT_G]

        if not top5:
            tk.Label(self.top_frame, text="Aucune vente aujourd'hui",
                     font=("Segoe UI", 10), bg=CARD,
                     fg=TEXT_G).pack(pady=20)
            return

        max_rev = top5[0][1] if top5 else 1

        for i, (name, rev) in enumerate(top5):
            row = tk.Frame(self.top_frame, bg=CARD)
            row.pack(fill="x", pady=3)

            # Medal + name
            tk.Label(row, text=medals[i],
                     font=("Segoe UI Emoji", 14),
                     bg=CARD, fg=colors[i], width=3).pack(side="left")
            tk.Label(row, text=name[:22],
                     font=("Segoe UI", 9, "bold"),
                     bg=CARD, fg=TEXT_W, anchor="w").pack(side="left", fill="x",
                                                            expand=True)
            tk.Label(row, text=f"{rev:.0f} DH",
                     font=("Segoe UI", 9, "bold"),
                     bg=CARD, fg=colors[i]).pack(side="right", padx=6)

            # Mini bar
            bar_frame = tk.Frame(self.top_frame, bg=CARD, height=4)
            bar_frame.pack(fill="x", padx=4, pady=(0, 2))
            ratio = rev / max_rev
            bar_frame.update_idletasks()
            w_total = bar_frame.winfo_width() or 200
            tk.Frame(bar_frame, bg=colors[i],
                     height=4, width=int(w_total * ratio)).place(x=0, y=0)

    def _update_orders_table(self, recent: list[dict]):
        for row in self.orders_tree.get_children():
            self.orders_tree.delete(row)
        for s in recent:
            time_str = s.get("date", "—").split(" ")[-1]
            self.orders_tree.insert("", "end", values=(
                time_str,
                s.get("user", "—")[:14],
                s.get("nb_items", "?"),
                f"{s.get('total', 0):.2f}",
            ))

    # ── Async data fetch ──────────────────────
    def _fetch(self):
        """Load data from Firestore in a background thread."""
        # Cancel pending auto-refresh
        if self._after_id:
            self.after_cancel(self._after_id)

        self.refresh_btn.config(state="disabled", text="⏳ Chargement…")
        self.updated_lbl.config(text="Chargement…", fg=GOLD)

        def _work():
            # Fetch products (for category mapping)
            products = self.db.get_products()

            # Fetch sales — admin sees all, serveur sees own
            if self.user.role == "admin":
                all_sales = self.db.get_all_sales(limit=1000)
            else:
                all_sales = self.db.get_my_sales(self.user.uid, limit=500)

            today_sales = _filter_today(all_sales)
            stats = compute_stats(today_sales, products)

            self.after(0, lambda: self._render(stats, products))

        threading.Thread(target=_work, daemon=True).start()

    def _render(self, stats: dict, products: list):
        """Apply fetched data to all widgets (main thread)."""
        self._stats    = stats
        self._products = products

        self._update_db_badge()
        self._update_kpis(stats)
        self._draw_charts()
        self._update_top_products(stats["top_products"])
        self._update_orders_table(stats["recent"])

        now = datetime.datetime.now().strftime("%H:%M:%S")
        self.updated_lbl.config(
            text=f"Mis à jour à {now}", fg=TEXT_G)
        self.refresh_btn.config(state="normal", text="🔄 Actualiser")

        # Schedule next auto-refresh
        self._after_id = self.after(self.REFRESH_MS, self._fetch)

    def destroy(self):
        if self._after_id:
            self.after_cancel(self._after_id)
        super().destroy()


# ══════════════════════════════════════════════
#  STANDALONE DEMO  (run dashboard.py directly)
# ══════════════════════════════════════════════
if __name__ == "__main__":
    import json, os, sys
    sys.path.insert(0, os.path.dirname(__file__))

    from auth_manager     import AuthManager
    from firebase_manager import FirebaseManager

    _CFG_FILE = "firebase_config.json"
    _CFG = {}
    if os.path.exists(_CFG_FILE):
        with open(_CFG_FILE) as f:
            _CFG = json.load(f)

    _auth = AuthManager(_CFG.get("web_api_key", ""))
    _db   = FirebaseManager(_CFG.get("service_account", "serviceAccountKey.json"))

    class _FakeUser:
        display_name = "Demo"
        email        = "demo@vivacafe.ma"
        uid          = "demo_uid"
        role         = "admin"

    root = tk.Tk()
    root.title("Dashboard — VIVA CAFÉ POS")
    root.configure(bg=BG)
    root.geometry("1180x730")

    dash = DashboardScreen(root, _FakeUser(), _db, root.destroy)
    dash.pack(fill="both", expand=True)
    root.mainloop()
