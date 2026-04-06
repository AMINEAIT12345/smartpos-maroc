"""
web_server.py  --  SmartPOS Maroc  Web Edition
Runs a local web server accessible from any phone/tablet on the same Wi-Fi.

Start:   python web_server.py
Open on phone: http://<PC_IP>:5000
"""

import sys, os, json, socket, tempfile
sys.path.insert(0, os.path.dirname(__file__))

from flask import (Flask, jsonify, request,
                   render_template, session, send_from_directory)
from firebase_manager import FirebaseManager
from auth_manager     import AuthManager

# ── Credentials: env vars (Render) or local files ────
_SA_ENV     = os.environ.get("FIREBASE_SERVICE_ACCOUNT")   # full JSON string
_APIKEY_ENV = os.environ.get("FIREBASE_WEB_API_KEY")

if _SA_ENV:
    # Production (Render): write service account JSON to a temp file
    _tmp = tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False)
    json.dump(json.loads(_SA_ENV), _tmp)
    _tmp.close()
    _sa_path    = _tmp.name
    _web_api_key = _APIKEY_ENV or ""
else:
    # Local: read from firebase_config.json
    _CFG_FILE = os.path.join(os.path.dirname(__file__), "firebase_config.json")
    with open(_CFG_FILE, encoding="utf-8") as f:
        _CFG = json.load(f)
    _sa_path     = os.path.join(os.path.dirname(__file__),
                                _CFG.get("service_account", "serviceAccountKey.json"))
    _web_api_key = _APIKEY_ENV or _CFG.get("web_api_key", "")

db       = FirebaseManager(_sa_path)
auth_mgr = AuthManager(_web_api_key)

# ── Flask app ─────────────────────────────────
app = Flask(__name__,
            template_folder="templates",
            static_folder="static")
app.secret_key = "smartpos-maroc-web-2026"

IMAGES_DIR = os.path.join(os.path.dirname(__file__), "images", "products")


# ── Static: serve product images ──────────────
@app.route("/images/products/<path:filename>")
def product_image(filename):
    return send_from_directory(IMAGES_DIR, filename)


# ── Pages ─────────────────────────────────────
@app.route("/")
def index():
    return render_template("pos.html")


# ══ API ═══════════════════════════════════════

@app.route("/api/products")
def api_products():
    return jsonify(db.get_products())


@app.route("/api/stock")
def api_stock():
    return jsonify(db.get_stock_map())


@app.route("/api/login/pin", methods=["POST"])
def api_login_pin():
    pin  = request.json.get("pin", "").strip()
    data = db.get_serveur_by_pin(pin)
    if data:
        session["user"] = {
            "name": data["name"], "pin": pin,
            "role": "serveur", "uid": f"srv_{pin}",
        }
        return jsonify({"ok": True, "name": data["name"], "role": "serveur"})
    return jsonify({"ok": False, "error": "Code PIN incorrect."})


@app.route("/api/login/admin", methods=["POST"])
def api_login_admin():
    email    = request.json.get("email", "").strip()
    password = request.json.get("password", "").strip()
    res      = auth_mgr.sign_in(email, password)
    if res:
        profile = db.get_user_profile(res.uid)
        role    = profile.get("role", "serveur")
        session["user"] = {
            "name": res.display_name, "email": email,
            "role": role, "uid": res.uid,
        }
        return jsonify({"ok": True, "name": res.display_name, "role": role})
    return jsonify({"ok": False, "error": res.error})


@app.route("/api/register/serveur", methods=["POST"])
def api_register_serveur():
    name = request.json.get("name", "").strip()
    pin  = request.json.get("pin",  "").strip()
    if not name:
        return jsonify({"ok": False, "error": "Entrez votre nom."})
    if not pin.isdigit() or not (4 <= len(pin) <= 6):
        return jsonify({"ok": False, "error": "PIN : 4 a 6 chiffres."})
    existing = db.get_serveur_by_pin(pin)
    if existing:
        return jsonify({"ok": False,
                        "error": f"PIN deja utilise par {existing['name']}."})
    ok = db.save_serveur(name, pin)
    if ok:
        session["user"] = {
            "name": name, "pin": pin,
            "role": "serveur", "uid": f"srv_{pin}",
        }
        return jsonify({"ok": True, "name": name, "role": "serveur"})
    return jsonify({"ok": False, "error": "Erreur. Reessayez."})


@app.route("/api/sale", methods=["POST"])
def api_sale():
    if "user" not in session:
        return jsonify({"ok": False, "error": "Non connecte."})
    u      = session["user"]
    data   = request.json
    result = db.save_sale(u["uid"], u["name"],
                          data["items"], data["total"])
    return jsonify(result)


@app.route("/api/serveurs")
def api_serveurs():
    if session.get("user", {}).get("role") != "admin":
        return jsonify([])
    return jsonify(db.get_all_serveurs())


@app.route("/api/serveurs/delete", methods=["POST"])
def api_delete_serveur():
    if session.get("user", {}).get("role") != "admin":
        return jsonify({"ok": False})
    pin = request.json.get("pin", "")
    ok  = db.delete_serveur(pin)
    return jsonify({"ok": ok})


@app.route("/api/logout", methods=["POST"])
def api_logout():
    session.clear()
    return jsonify({"ok": True})


@app.route("/api/me")
def api_me():
    u = session.get("user")
    if u:
        return jsonify({"ok": True, **u})
    return jsonify({"ok": False})


# ── Main ──────────────────────────────────────
def get_local_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"


if __name__ == "__main__":
    ip = get_local_ip()
    print("=" * 50)
    print("  SmartPOS Maroc - Web Server")
    print("=" * 50)
    print(f"  PC      : http://localhost:5000")
    print(f"  Phone   : http://{ip}:5000")
    print(f"  Tablet  : http://{ip}:5000")
    print("=" * 50)
    print("  Connect your phone/tablet to the same Wi-Fi")
    print("  Press Ctrl+C to stop the server")
    print("=" * 50)
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)
