"""
firebase_manager.py  —  VIVA CAFÉ POS
════════════════════════════════════════════════════════════
Firestore schema
────────────────────────────────────────────────────────────
  products/{id}
      name, price, emoji, category, active, created

  stock/{productName}            ← keyed by name for O(1) lookup
      product_name, category, quantity, min_alert, last_updated

  users/{uid}/profile/info
      uid, email, displayName, role, createdAt, lastLogin

  users/{uid}/sales/{saleId}
      date, timestamp, uid, user, items[], total, nb_items
════════════════════════════════════════════════════════════
Design notes
  • save_sale() uses a BATCH WRITE → sale doc + every stock
    decrement commit atomically (all-or-nothing).
  • firestore.Increment(-qty) updates stock WITHOUT a prior read
    → no race condition when two cashiers sell simultaneously.
  • get_stock_map() returns {name: qty} dict used on product cards.
"""

import datetime, os

try:
    import firebase_admin
    from firebase_admin import credentials, firestore
    FIREBASE_AVAILABLE = True
except ImportError:
    FIREBASE_AVAILABLE = False

# ─────────────────────────────────────────────
DEFAULT_PRODUCTS = [
    {"name": "Café Crème",      "price":  6.00, "emoji": "☕", "category": "BOISSONS CHAUDES"},
    {"name": "Café Allongé",    "price":  6.00, "emoji": "☕", "category": "BOISSONS CHAUDES"},
    {"name": "Café Capsule",    "price": 10.00, "emoji": "☕", "category": "BOISSONS CHAUDES"},
    {"name": "Capotchino",      "price":  6.00, "emoji": "☕", "category": "BOISSONS CHAUDES"},
    {"name": "Café Chocolaté",  "price":  7.00, "emoji": "🍫", "category": "BOISSONS CHAUDES"},
    {"name": "Lait Vervien",    "price":  7.00, "emoji": "🍵", "category": "BOISSONS CHAUDES"},
    {"name": "Lait Nescafé",    "price":  7.00, "emoji": "🥛", "category": "BOISSONS CHAUDES"},
    {"name": "Thé Noir",        "price":  7.00, "emoji": "🍵", "category": "BOISSONS CHAUDES"},
    {"name": "Lait Lipton",     "price":  7.00, "emoji": "🍵", "category": "BOISSONS CHAUDES"},
    {"name": "Eau Minérale",    "price":  2.00, "emoji": "💧", "category": "BOISSONS FROIDS"},
    {"name": "Eau Grande",      "price":  8.00, "emoji": "💧", "category": "BOISSONS FROIDS"},
    {"name": "Coca Cola",       "price": 12.00, "emoji": "🥤", "category": "BOISSONS FROIDS"},
    {"name": "Pepsi",           "price": 10.00, "emoji": "🥤", "category": "BOISSONS FROIDS"},
    {"name": "Sprite",          "price": 10.00, "emoji": "🥤", "category": "BOISSONS FROIDS"},
    {"name": "Fanta",           "price": 10.00, "emoji": "🥤", "category": "BOISSONS FROIDS"},
    {"name": "Schweppes",       "price": 12.00, "emoji": "🥤", "category": "BOISSONS FROIDS"},
    {"name": "Hawai",           "price":  8.00, "emoji": "🧃", "category": "BOISSONS FROIDS"},
    {"name": "Petit dej Complet","price": 25.00, "emoji": "🍳", "category": "PETIT DEJ"},
    {"name": "Petit dej Khli3", "price": 25.00, "emoji": "🥚", "category": "PETIT DEJ"},
    {"name": "Petit dej Beldi", "price": 15.00, "emoji": "🫓", "category": "PETIT DEJ"},
    {"name": "Biscuits",        "price":  3.00, "emoji": "🍪", "category": "PETIT DEJ"},
    {"name": "1/5 Pain",        "price":  6.00, "emoji": "🍞", "category": "PETIT DEJ"},
    {"name": "1/5 GM",          "price":  6.00, "emoji": "🥐", "category": "PETIT DEJ"},
    {"name": "Croissant",       "price":  5.00, "emoji": "🥐", "category": "PETIT DEJ"},
    {"name": "Pain Toast",      "price":  4.00, "emoji": "🍞", "category": "PETIT DEJ"},
    {"name": "Jus Orange",      "price": 15.00, "emoji": "🍊", "category": "LES JUS"},
    {"name": "Jus Pomme",       "price": 15.00, "emoji": "🍎", "category": "LES JUS"},
    {"name": "Jus Ananas",      "price": 18.00, "emoji": "🍍", "category": "LES JUS"},
    {"name": "Jus Avocat",      "price": 20.00, "emoji": "🥑", "category": "LES JUS"},
    {"name": "Jus Fraise",      "price": 18.00, "emoji": "🍓", "category": "LES JUS"},
    {"name": "Jus Mangue",      "price": 18.00, "emoji": "🥭", "category": "LES JUS"},
    {"name": "Jus Citron",      "price": 12.00, "emoji": "🍋", "category": "LES JUS"},
    {"name": "Smoothie Mix",    "price": 22.00, "emoji": "🥤", "category": "LES JUS"},
]

_INITIAL_STOCK = 100
_MIN_ALERT     = 10


# ════════════════════════════════════════════
class FirebaseManager:

    def __init__(self, service_account_path: str = "serviceAccountKey.json"):
        self.online       = False
        self.db           = None
        self._local_sales: list[dict] = []

        if not FIREBASE_AVAILABLE:
            print("[DB] firebase-admin not installed → offline mode"); return
        if not os.path.exists(service_account_path):
            print(f"[DB] '{service_account_path}' not found → offline mode"); return

        try:
            if not firebase_admin._apps:
                firebase_admin.initialize_app(credentials.Certificate(service_account_path))
            self.db     = firestore.client()
            self.online = True
            print("[DB] OK Firestore connected")
            self._seed_if_empty()
        except Exception as exc:
            print(f"[DB] Init error: {exc}")

    # ─────────────────────────────────────────
    #  PRODUCTS
    # ─────────────────────────────────────────
    def get_products(self) -> list[dict]:
        """Load all active products from Firestore."""
        if not self.online:
            return DEFAULT_PRODUCTS
        try:
            rows = [{"id": d.id, **d.to_dict()}
                    for d in self.db.collection("products")
                                    .where("active", "==", True)
                                    .stream()]
            print(f"[DB] Loaded {len(rows)} products from Firestore")
            return rows if rows else DEFAULT_PRODUCTS
        except Exception as exc:
            print(f"[DB] get_products error: {exc}")
            return DEFAULT_PRODUCTS

    def _seed_if_empty(self):
        """Write default products + stock docs on first run.
        Also repairs missing stock docs if products already exist."""
        try:
            now = datetime.datetime.utcnow()
            has_products = bool(list(self.db.collection("products").limit(1).stream()))

            if not has_products:
                # ── First run: seed products + stock ──
                print("[DB] First run — seeding products + stock…")
                batch = self.db.batch()
                for p in DEFAULT_PRODUCTS:
                    batch.set(self.db.collection("products").document(),
                              {**p, "active": True, "created": now})
                    batch.set(self.db.collection("stock").document(p["name"]),
                              {"product_name": p["name"], "category": p["category"],
                               "quantity": _INITIAL_STOCK, "min_alert": _MIN_ALERT,
                               "last_updated": now})
                batch.commit()
                print(f"[DB] Seeded {len(DEFAULT_PRODUCTS)} products + stock")
            else:
                # ── Products exist — ensure every product has a stock doc ──
                self._repair_missing_stock(now)

        except Exception as exc:
            print(f"[DB] Seed error: {exc}")

    def _repair_missing_stock(self, now=None):
        """Create stock docs for any product that is missing one."""
        if not self.online:
            return
        try:
            now = now or datetime.datetime.utcnow()
            existing = {d.id for d in self.db.collection("stock").stream()}
            missing  = [p for p in DEFAULT_PRODUCTS if p["name"] not in existing]
            if not missing:
                return
            print(f"[DB] Repairing {len(missing)} missing stock docs…")
            batch = self.db.batch()
            for p in missing:
                batch.set(self.db.collection("stock").document(p["name"]),
                          {"product_name": p["name"], "category": p["category"],
                           "quantity": _INITIAL_STOCK, "min_alert": _MIN_ALERT,
                           "last_updated": now})
            batch.commit()
            print(f"[DB] Stock repair done ({len(missing)} docs created)")
        except Exception as exc:
            print(f"[DB] _repair_missing_stock error: {exc}")

    # ─────────────────────────────────────────
    #  STOCK
    # ─────────────────────────────────────────
    def get_stock(self) -> list[dict]:
        if not self.online: return []
        try:
            return sorted(
                [{"id": d.id, **d.to_dict()} for d in self.db.collection("stock").stream()],
                key=lambda x: x.get("product_name", ""))
        except Exception as exc:
            print(f"[DB] get_stock error: {exc}"); return []

    def get_stock_map(self) -> dict:
        """Returns {product_name: quantity} for O(1) card-level stock display."""
        if not self.online: return {}
        try:
            return {d.id: d.to_dict().get("quantity", 0)
                    for d in self.db.collection("stock").stream()}
        except Exception as exc:
            print(f"[DB] get_stock_map error: {exc}"); return {}

    def set_stock(self, product_name: str, quantity: int,
                  min_alert: int = _MIN_ALERT) -> bool:
        if not self.online: return False
        try:
            self.db.collection("stock").document(product_name).set(
                {"product_name": product_name, "quantity": quantity,
                 "min_alert": min_alert,
                 "last_updated": firestore.SERVER_TIMESTAMP}, merge=True)
            return True
        except Exception as exc:
            print(f"[DB] set_stock error: {exc}"); return False

    def get_low_stock_alerts(self) -> list[dict]:
        if not self.online: return []
        try:
            out = []
            for d in self.db.collection("stock").stream():
                row = d.to_dict()
                if row.get("quantity", 0) <= row.get("min_alert", _MIN_ALERT):
                    out.append(row)
            return out
        except Exception as exc:
            print(f"[DB] low_stock error: {exc}"); return []

    # ─────────────────────────────────────────
    #  SALES  —  atomic batch: sale + stock
    # ─────────────────────────────────────────
    def save_sale(self, uid: str, display_name: str,
                  items: list[dict], total: float) -> dict:
        """
        ATOMIC BATCH:
          1. Write sale doc to  users/{uid}/sales/{new_id}
          2. Decrement stock for each item using Increment(-qty)
             (no read required → race-condition free)

        Returns {"ok": True, "doc_id": "..."}  or  {"ok": False, "error": "..."}
        """
        now    = datetime.datetime.utcnow()
        record = {
            "date":      now.strftime("%d/%m/%Y %H:%M"),
            "timestamp": now,
            "uid":       uid,
            "user":      display_name,
            "items":     items,
            "total":     total,
            "nb_items":  sum(i["qty"] for i in items),
        }
        self._local_sales.append(record)   # always cache locally

        if not self.online:
            return {"ok": True, "doc_id": None}

        try:
            batch    = self.db.batch()
            sale_ref = self._user_ref(uid).collection("sales").document()

            # 1 — save sale
            batch.set(sale_ref, record)

            # 2 — decrement stock atomically for each line item
            # set+merge instead of update → works even if stock doc is missing
            for item in items:
                stock_ref = self.db.collection("stock").document(item["name"])
                batch.set(stock_ref, {
                    "product_name": item["name"],
                    "quantity":     firestore.Increment(-item["qty"]),
                    "last_updated": firestore.SERVER_TIMESTAMP,
                }, merge=True)

            batch.commit()

            print(f"[DB] OK Sale committed → users/{uid}/sales/{sale_ref.id}")
            for it in items:
                print(f"[DB]    {it['name']}  qty={it['qty']}  stock ↓{it['qty']}")

            return {"ok": True, "doc_id": sale_ref.id}
        except Exception as exc:
            print(f"[DB] save_sale error: {exc}")
            return {"ok": False, "error": str(exc)}

    def get_my_sales(self, uid: str, limit: int = 200) -> list[dict]:
        if not self.online:
            return list(reversed(self._local_sales))
        try:
            docs = (self._user_ref(uid).collection("sales")
                       .order_by("timestamp", direction=firestore.Query.DESCENDING)
                       .limit(limit).stream())
            return [{"id": d.id, **d.to_dict()} for d in docs]
        except Exception as exc:
            print(f"[DB] get_my_sales error: {exc}")
            return list(reversed(self._local_sales))

    def get_all_sales(self, limit: int = 500) -> list[dict]:
        """Admin only — aggregate all users' sales."""
        if not self.online:
            return list(reversed(self._local_sales))
        try:
            all_sales = []
            for u in self.db.collection("users").stream():
                for d in (self.db.collection("users").document(u.id)
                                  .collection("sales")
                                  .order_by("timestamp",
                                            direction=firestore.Query.DESCENDING)
                                  .limit(limit).stream()):
                    all_sales.append({"id": d.id, **d.to_dict()})
            all_sales.sort(
                key=lambda x: x.get("timestamp", datetime.datetime.min),
                reverse=True)
            return all_sales[:limit]
        except Exception as exc:
            print(f"[DB] get_all_sales error: {exc}"); return []

    # ─────────────────────────────────────────
    #  USER PROFILE
    # ─────────────────────────────────────────
    def save_user_profile(self, uid: str, email: str,
                           display_name: str, role: str = "serveur"):
        if not self.online: return
        try:
            ref = self._user_ref(uid).collection("profile").document("info")
            now = datetime.datetime.utcnow()
            if ref.get().exists:
                ref.update({"lastLogin": now, "displayName": display_name})
            else:
                ref.set({"uid": uid, "email": email, "displayName": display_name,
                         "role": role, "createdAt": now, "lastLogin": now})
        except Exception as exc:
            print(f"[DB] save_user_profile error: {exc}")

    def get_user_profile(self, uid: str) -> dict:
        if not self.online: return {}
        try:
            doc = (self._user_ref(uid).collection("profile")
                       .document("info").get())
            return doc.to_dict() if doc.exists else {}
        except Exception as exc:
            print(f"[DB] get_user_profile error: {exc}"); return {}

    # ─────────────────────────────────────────
    #  STORE SETTINGS  ←  settings/store
    # ─────────────────────────────────────────
    _SETTINGS_DEFAULTS = {
        "store_name":   "SmartPOS Maroc",
        "footer_text":  "Merci de votre visite !",
        "logo_initials": "SP",
        "accent_color":  "#533483",
    }

    def get_settings(self) -> dict:
        """Return store settings from Firestore, or defaults if offline."""
        base = dict(self._SETTINGS_DEFAULTS)
        if not self.online:
            return base
        try:
            doc = self.db.collection("settings").document("store").get()
            if doc.exists:
                base.update(doc.to_dict())
            return base
        except Exception as exc:
            print(f"[DB] get_settings error: {exc}")
            return base

    def save_settings(self, data: dict) -> bool:
        """Persist store settings to Firestore settings/store."""
        if not self.online:
            return False
        try:
            self.db.collection("settings").document("store").set(
                {**self._SETTINGS_DEFAULTS, **data,
                 "updated_at": firestore.SERVER_TIMESTAMP},
                merge=True)
            print(f"[DB] OK Settings saved: {data}")
            return True
        except Exception as exc:
            print(f"[DB] save_settings error: {exc}")
            return False

    # ─────────────────────────────────────────
    #  SERVEURS  (PIN-based login, no Firebase Auth)
    # ─────────────────────────────────────────
    def get_serveur_by_pin(self, pin: str) -> dict | None:
        """Return serveur dict if PIN matches, else None."""
        if not self.online:
            return None
        try:
            doc = self.db.collection("serveurs").document(pin).get()
            return doc.to_dict() if doc.exists else None
        except Exception as exc:
            print(f"[DB] get_serveur_by_pin error: {exc}")
            return None

    def save_serveur(self, name: str, pin: str) -> bool:
        if not self.online:
            return False
        try:
            self.db.collection("serveurs").document(pin).set({
                "name": name.strip(),
                "pin":  pin,
                "role": "serveur",
                "created": datetime.datetime.utcnow(),
            })
            return True
        except Exception as exc:
            print(f"[DB] save_serveur error: {exc}")
            return False

    def delete_serveur(self, pin: str) -> bool:
        if not self.online:
            return False
        try:
            self.db.collection("serveurs").document(pin).delete()
            return True
        except Exception as exc:
            print(f"[DB] delete_serveur error: {exc}")
            return False

    def get_all_serveurs(self) -> list[dict]:
        if not self.online:
            return []
        try:
            return sorted(
                [d.to_dict() for d in self.db.collection("serveurs").stream()],
                key=lambda x: x.get("name", ""))
        except Exception as exc:
            print(f"[DB] get_all_serveurs error: {exc}")
            return []

    # ─────────────────────────────────────────
    #  HELPERS
    # ─────────────────────────────────────────
    def _user_ref(self, uid: str):
        return self.db.collection("users").document(uid)

    def status(self) -> str:
        return "Firestore OK" if self.online else "Hors-ligne"
