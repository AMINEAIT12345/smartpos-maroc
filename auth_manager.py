"""
auth_manager.py  —  VIVA CAFÉ POS
════════════════════════════════════════════════════════════
Firebase Authentication via REST API  (email + password)
────────────────────────────────────────────────────────────
Why REST and not firebase-admin?
  firebase-admin is server-side only. To sign users in as
  themselves (not as admin), the Firebase Auth REST API is
  the correct approach for Python desktop apps.

Endpoints used
  Sign-up  → identitytoolkit.googleapis.com/v1/accounts:signUp
  Sign-in  → identitytoolkit.googleapis.com/v1/accounts:signInWithPassword
  Refresh  → securetoken.googleapis.com/v1/token
  Profile  → identitytoolkit.googleapis.com/v1/accounts:lookup

Session persisted in  session.json  (refresh token only — safe).
════════════════════════════════════════════════════════════
"""

from __future__ import annotations
import json, os, datetime

try:
    import requests
    REQUESTS_OK = True
except ImportError:
    REQUESTS_OK = False

SESSION_FILE = "session.json"
_IDP  = "https://identitytoolkit.googleapis.com/v1/accounts"
_STKN = "https://securetoken.googleapis.com/v1/token"


# ─────────────────────────────────────────────────────────
class AuthResult:
    """Returned by every auth operation."""
    def __init__(self, ok=False, uid="", email="", display_name="",
                 id_token="", refresh_token="", role="serveur", error=""):
        self.ok            = ok
        self.uid           = uid
        self.email         = email
        self.display_name  = display_name or email.split("@")[0]
        self.id_token      = id_token
        self.refresh_token = refresh_token
        self.role          = role          # "admin" | "serveur"
        self.error         = error

    def __bool__(self): return self.ok


# ─────────────────────────────────────────────────────────
class AuthManager:
    """
    Client-side Firebase Auth manager.

    Quick start:
        auth = AuthManager("YOUR_WEB_API_KEY")
        res  = auth.sign_in("barista@viva.ma", "secret123")
        if res:
            print(res.uid, res.display_name, res.role)
    """

    def __init__(self, api_key: str):
        self.api_key      = api_key.strip()
        self.current_user = None   # AuthResult or None
        self._ok          = REQUESTS_OK and bool(self.api_key)
        if not REQUESTS_OK:
            print("[Auth] 'requests' not installed → offline auth")
        elif not self.api_key:
            print("[Auth] No API key → offline auth")

    # ══ PUBLIC ════════════════════════════════════════════

    def sign_up(self, email: str, password: str,
                display_name: str = "", role: str = "serveur") -> AuthResult:
        """Register a new user and store their profile in session."""
        if not self._ok:
            return AuthResult(error="Auth non disponible (offline)")
        if len(password) < 6:
            return AuthResult(
                error="Mot de passe trop court (minimum 6 caractères).")

        res = self._rest(f"{_IDP}:signUp",
                         {"email": email, "password": password,
                          "returnSecureToken": True})
        if not res.ok:
            return res

        # Set display name on Firebase Auth profile
        if display_name:
            self._set_display_name(res.id_token, display_name)
            res.display_name = display_name

        res.role          = role
        self.current_user = res
        self._save_session(res)
        print(f"[Auth] OK Signed up: {email}  uid={res.uid}")
        return res

    def sign_in(self, email: str, password: str) -> AuthResult:
        """Sign in with email + password."""
        if not self._ok:
            return AuthResult(error="Auth non disponible (offline)")

        res = self._rest(f"{_IDP}:signInWithPassword",
                         {"email": email, "password": password,
                          "returnSecureToken": True})
        if res.ok:
            self.current_user = res
            self._save_session(res)
            print(f"[Auth] OK Signed in: {email}  uid={res.uid}")
        return res

    def logout(self):
        """Clear current session (local only — tokens expire server-side)."""
        self.current_user = None
        try:
            if os.path.exists(SESSION_FILE):
                os.remove(SESSION_FILE)
        except OSError:
            pass
        print("[Auth] User logged out.")

    def restore_session(self) -> "AuthResult | None":
        """
        Attempt to restore a previous login from session.json.
        Uses stored refresh_token to get a fresh id_token.
        Returns AuthResult on success, None otherwise.
        """
        if not self._ok or not os.path.exists(SESSION_FILE):
            return None
        try:
            with open(SESSION_FILE) as f:
                data = json.load(f)
            rt = data.get("refresh_token", "")
            if not rt:
                return None
            return self._use_refresh_token(rt, data)
        except Exception as e:
            print(f"[Auth] restore_session error: {e}")
            return None

    @property
    def is_logged_in(self) -> bool:
        return self.current_user is not None

    # ══ PRIVATE ═══════════════════════════════════════════

    def _use_refresh_token(self, rt: str, cached: dict) -> "AuthResult | None":
        try:
            r = requests.post(
                f"{_STKN}?key={self.api_key}",
                json={"grant_type": "refresh_token", "refresh_token": rt},
                timeout=8)
            d = r.json()
            if "id_token" not in d:
                print("[Auth] Token refresh failed:", d)
                return None
            id_token = d["id_token"]
            info = self._get_user_info(id_token)
            res = AuthResult(
                ok=True,
                uid=d.get("user_id", cached.get("uid", "")),
                email=info.get("email", cached.get("email", "")),
                display_name=info.get("displayName",
                                      cached.get("display_name", "")),
                id_token=id_token,
                refresh_token=d.get("refresh_token", rt),
                role=cached.get("role", "serveur"),
            )
            self.current_user = res
            self._save_session(res)
            return res
        except Exception as e:
            print(f"[Auth] _use_refresh_token error: {e}")
            return None

    def _rest(self, url: str, payload: dict) -> AuthResult:
        try:
            r = requests.post(f"{url}?key={self.api_key}",
                              json=payload, timeout=8)
            d = r.json()
            if "error" in d:
                raw = d["error"].get("message", "ERREUR")
                return AuthResult(error=self._translate(raw))
            return AuthResult(
                ok=True,
                uid=d.get("localId", ""),
                email=d.get("email", ""),
                display_name=d.get("displayName", ""),
                id_token=d.get("idToken", ""),
                refresh_token=d.get("refreshToken", ""),
            )
        except requests.exceptions.ConnectionError:
            return AuthResult(error="Pas de connexion Internet.")
        except requests.exceptions.Timeout:
            return AuthResult(error="Délai expiré. Réessayez.")
        except Exception as e:
            return AuthResult(error=str(e))

    def _set_display_name(self, id_token: str, name: str):
        try:
            requests.post(
                f"{_IDP}:update?key={self.api_key}",
                json={"idToken": id_token, "displayName": name,
                      "returnSecureToken": False},
                timeout=6)
        except Exception:
            pass

    def _get_user_info(self, id_token: str) -> dict:
        try:
            r = requests.post(
                f"{_IDP}:lookup?key={self.api_key}",
                json={"idToken": id_token}, timeout=6)
            users = r.json().get("users", [])
            return users[0] if users else {}
        except Exception:
            return {}

    def _save_session(self, res: AuthResult):
        try:
            with open(SESSION_FILE, "w") as f:
                json.dump({
                    "refresh_token": res.refresh_token,
                    "email":         res.email,
                    "uid":           res.uid,
                    "display_name":  res.display_name,
                    "role":          res.role,
                    "saved_at":      datetime.datetime.now().isoformat(),
                }, f, indent=2)
        except Exception as e:
            print(f"[Auth] _save_session error: {e}")

    @staticmethod
    def _translate(msg: str) -> str:
        MAP = {
            "EMAIL_NOT_FOUND":            "Aucun compte avec cet email.",
            "INVALID_PASSWORD":           "Mot de passe incorrect.",
            "INVALID_LOGIN_CREDENTIALS":  "Email ou mot de passe incorrect.",
            "INVALID_EMAIL":              "Format d'email invalide.",
            "EMAIL_EXISTS":               "Cet email est déjà utilisé.",
            "WEAK_PASSWORD":              "Mot de passe trop faible (≥ 6 chars).",
            "USER_DISABLED":              "Ce compte est désactivé.",
            "TOO_MANY_ATTEMPTS_TRY_LATER":"Trop de tentatives. Patientez.",
            "OPERATION_NOT_ALLOWED":      "Connexion email/password non activée\n"
                                          "→ Firebase Console > Authentication > Sign-in method",
        }
        for k, v in MAP.items():
            if k in msg:
                return v
        return msg
