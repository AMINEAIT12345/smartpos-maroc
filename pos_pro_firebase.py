"""
pos_pro_firebase.py  —  SmartPOS Maroc  v5
Fully responsive — mobile, tablet, desktop.
Install:  pip install firebase-admin requests
Run:      python pos_pro_firebase.py
"""

import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import datetime, threading, json, os

try:
    from PIL import Image, ImageTk, ImageDraw, ImageFilter
    PIL_OK = True
except ImportError:
    PIL_OK = False

from auth_manager     import AuthManager
from firebase_manager import FirebaseManager
from dashboard        import DashboardScreen
from settings_window  import SettingsWindow, settings, draw_logo
from responsive       import (R, TouchBtn, HScrollTabs,
                               animate_slide,
                               BG, PANEL, CARD, CARD2, PURPLE, PURPLT,
                               ACCENT, GREEN, GREEN2, ORANGE, TEAL,
                               GOLD, BLUE, TEXT_W, TEXT_G,
                               stock_badge_color)

# ── CONFIG ────────────────────────────────────
_CFG_FILE = "firebase_config.json"
if not os.path.exists(_CFG_FILE):
    with open(_CFG_FILE,"w") as f:
        json.dump({"web_api_key":"PASTE_YOUR_WEB_API_KEY_HERE",
                   "service_account":"serviceAccountKey.json"},f,indent=2)
with open(_CFG_FILE) as f: _CFG = json.load(f)

auth = AuthManager(_CFG.get("web_api_key",""))
db   = FirebaseManager(_CFG.get("service_account","serviceAccountKey.json"))
threading.Thread(target=lambda: settings.load(db.get_settings()),daemon=True).start()

CATEGORIES = ["BOISSONS CHAUDES","BOISSONS FROIDS","PETIT DEJ","LES JUS"]

def mkbtn(parent,text,cmd,bg=PURPLE,fg=TEXT_W,font_=None,px=10,py=8,**kw):
    return tk.Button(parent,text=text,command=cmd,bg=bg,fg=fg,
        font=font_ or ("Segoe UI",10,"bold"),relief="flat",bd=0,cursor="hand2",
        activebackground=PURPLT,activeforeground=fg,padx=px,pady=py,**kw)

def mkfield(parent,label,var,show="",hint="",rp=None):
    f_lbl=rp.f_sm if rp else ("Segoe UI",9)
    f_ent=rp.font(13) if rp else ("Segoe UI",13)
    f_hint=rp.f_xs if rp else ("Segoe UI",8)
    ipad=12 if (rp and rp.is_small) else 9
    tk.Label(parent,text=label,font=f_lbl,bg=PANEL,fg=TEXT_G,anchor="w").pack(fill="x",padx=40,pady=(10,0))
    e=tk.Entry(parent,textvariable=var,show=show,font=f_ent,bg=CARD,fg=TEXT_W,
               insertbackground=TEXT_W,relief="flat",bd=0)
    e.pack(fill="x",padx=40,ipady=ipad)
    tk.Frame(parent,bg=PURPLE,height=2).pack(fill="x",padx=40)
    if hint: tk.Label(parent,text=hint,font=f_hint,bg=PANEL,fg="#445566").pack(anchor="w",padx=42)
    return e


# ══════════════════════════════════════════════
class LoginScreen(tk.Frame):
    """
    Dual-mode login:
      • Serveur → PIN keypad  (no email needed)
      • Admin   → email + password
    """
    def __init__(self, master, on_login, on_signup):
        super().__init__(master, bg=BG)
        self.on_login  = on_login
        self.on_signup = on_signup
        self._mode     = "serveur"   # "serveur" | "admin"
        self._pin      = ""
        self.after(10, self._do_build)

    # ── build / rebuild ───────────────────────
    def _do_build(self):
        rp = R(self.winfo_width() or 1000, self.winfo_height() or 640)
        for w in self.winfo_children(): w.destroy()
        self._rp = rp
        if rp.is_desktop:
            self._build_desktop(rp)
        else:
            self._build_mobile(rp)

    def _build_desktop(self, rp):
        # ── Left banner ──
        left = tk.Frame(self, bg=PURPLE, width=320)
        left.pack(side="left", fill="y"); left.pack_propagate(False)
        self._banner(left, rp)

        # ── Right content ──
        right = tk.Frame(self, bg=BG)
        right.pack(side="left", fill="both", expand=True)

        # mode selector tabs at top
        tabs = tk.Frame(right, bg=BG)
        tabs.pack(pady=(30, 0))
        self._tab_srv = tk.Button(tabs, text="👨‍🍳  Serveur",
            font=rp.font(12, True), relief="flat", bd=0, cursor="hand2",
            padx=24, pady=10, command=lambda: self._switch("serveur"))
        self._tab_srv.pack(side="left", padx=4)
        self._tab_adm = tk.Button(tabs, text="🛡  Admin",
            font=rp.font(12, True), relief="flat", bd=0, cursor="hand2",
            padx=24, pady=10, command=lambda: self._switch("admin"))
        self._tab_adm.pack(side="left", padx=4)

        # card that swaps content
        card_h = 480 if self._mode == "serveur" else 440
        self._card = tk.Frame(right, bg=PANEL,
                               highlightthickness=1,
                               highlightbackground=PURPLE)
        self._card.place(relx=.5, rely=.52, anchor="center",
                         width=380, height=card_h)
        self._update_tabs()
        self._render_card(rp)

    def _build_mobile(self, rp):
        hdr = tk.Frame(self, bg=PURPLE); hdr.pack(fill="x")
        cv  = tk.Canvas(hdr, width=64, height=64, bg=PURPLE, highlightthickness=0)
        cv.pack(side="left", padx=12, pady=8)
        draw_logo(cv, settings.logo_initials, settings.accent_color, W=64, H=64, bg=PURPLE)
        tk.Label(hdr, text=settings.store_name,
                 font=rp.font(15, True), bg=PURPLE, fg=TEXT_W).pack(side="left")

        # mode tabs
        tabs = tk.Frame(self, bg=BG); tabs.pack(fill="x", pady=(8, 0))
        self._tab_srv = tk.Button(tabs, text="👨‍🍳 Serveur",
            font=rp.f_md, relief="flat", bd=0, cursor="hand2",
            padx=16, pady=8, command=lambda: self._switch("serveur"))
        self._tab_srv.pack(side="left", expand=True, fill="x", padx=4)
        self._tab_adm = tk.Button(tabs, text="🛡 Admin",
            font=rp.f_md, relief="flat", bd=0, cursor="hand2",
            padx=16, pady=8, command=lambda: self._switch("admin"))
        self._tab_adm.pack(side="left", expand=True, fill="x", padx=4)

        self._card = tk.Frame(self, bg=PANEL)
        self._card.pack(fill="both", expand=True, padx=16, pady=12)
        self._update_tabs()
        self._render_card(rp)

    def _banner(self, p, rp):
        tk.Frame(p, bg=PURPLE, height=36).pack()
        cv = tk.Canvas(p, width=100, height=100, bg=PURPLE, highlightthickness=0)
        cv.pack()
        draw_logo(cv, settings.logo_initials, settings.accent_color, W=100, H=100, bg=PURPLE)
        lbl = tk.Label(p, text=settings.store_name, font=rp.font(17, True),
                       bg=PURPLE, fg=TEXT_W, justify="center", wraplength=270)
        lbl.pack(pady=(10, 2))
        settings.register(lambda: lbl.config(text=settings.store_name) if lbl.winfo_exists() else None)
        tk.Label(p, text="Système de Caisse\nProfessionnel",
                 font=rp.f_sm, bg=PURPLE, fg="#d0c0f0", justify="center").pack(pady=4)
        tk.Frame(p, bg=PURPLE, height=14).pack()
        tk.Label(p, text=db.status(), font=rp.f_xs, bg=PURPLE,
                 fg=GREEN if db.online else ACCENT).pack()

    # ── tab highlight ─────────────────────────
    def _update_tabs(self):
        for btn, mode, color in [
            (self._tab_srv, "serveur", TEAL),
            (self._tab_adm, "admin",   PURPLE),
        ]:
            active = self._mode == mode
            btn.config(bg=color if active else CARD,
                       fg=BG   if active else TEXT_G)

    def _switch(self, mode):
        if self._mode == mode: return
        self._mode = mode
        self._pin  = ""
        self._update_tabs()
        self._render_card(self._rp)

    # ── card content ──────────────────────────
    def _render_card(self, rp):
        for w in self._card.winfo_children(): w.destroy()
        if self._mode == "serveur":
            self._build_pin_panel(self._card, rp)
        else:
            self._build_admin_panel(self._card, rp)

    # ── SERVEUR: PIN keypad ───────────────────
    def _build_pin_panel(self, card, rp):
        tk.Label(card, text="👨‍🍳  Connexion Serveur",
                 font=rp.font(15, True), bg=PANEL, fg=TEXT_W).pack(pady=(22, 2))
        tk.Label(card, text="Entrez votre code PIN",
                 font=rp.f_sm, bg=PANEL, fg=TEXT_G).pack(pady=(0, 14))

        # PIN dots display
        dot_frame = tk.Frame(card, bg=CARD, highlightthickness=1,
                             highlightbackground=PURPLE)
        dot_frame.pack(padx=36, fill="x", ipady=10)
        self._dot_lbl = tk.Label(dot_frame, text="",
                                  font=("Segoe UI", 22, "bold"),
                                  bg=CARD, fg=TEAL)
        self._dot_lbl.pack()
        self._err_pin = tk.Label(card, text="", font=rp.f_sm,
                                  bg=PANEL, fg=ACCENT, wraplength=300)
        self._err_pin.pack(pady=(6, 2))

        # Keypad grid
        pad = tk.Frame(card, bg=PANEL)
        pad.pack(pady=(8, 16))

        KEYS = [
            ["1","2","3"],
            ["4","5","6"],
            ["7","8","9"],
            ["⌫","0","OK"],
        ]
        for row_keys in KEYS:
            row = tk.Frame(pad, bg=PANEL)
            row.pack()
            for key in row_keys:
                if key == "OK":
                    bg, fg = GREEN, BG
                elif key == "⌫":
                    bg, fg = ACCENT, TEXT_W
                else:
                    bg, fg = CARD, TEXT_W
                btn = tk.Button(row, text=key,
                                font=rp.font(16, True),
                                bg=bg, fg=fg, width=4,
                                relief="flat", bd=0, cursor="hand2",
                                activebackground=PURPLE,
                                padx=8, pady=10,
                                command=lambda k=key: self._pin_key(k))
                btn.pack(side="left", padx=4, pady=3)

        # also allow physical keyboard
        self.master.bind("<Key>",    self._physical_key)
        self.master.bind("<Return>", lambda _: self._pin_key("OK"))

        # ── Self-register shortcut ──────────────
        tk.Frame(card, bg="#2a2a4a", height=1).pack(fill="x", padx=30, pady=(4, 8))
        btn_row = tk.Frame(card, bg=PANEL)
        btn_row.pack(fill="x", padx=36, pady=(0, 12))
        TouchBtn(btn_row, "✨  Créer mon compte",
                 self._open_self_register,
                 bg=TEAL, fg=BG, rp=rp,
                 font_=rp.f_sm, py=6).pack(side="left", fill="x", expand=True, padx=(0, 4))
        TouchBtn(btn_row, "👥  Admin",
                 self._open_add_serveur,
                 bg=CARD, fg=TEXT_G, rp=rp,
                 font_=rp.f_sm, py=6).pack(side="left")

    def _physical_key(self, event):
        if self._mode != "serveur": return
        if event.char.isdigit():   self._pin_key(event.char)
        elif event.keysym == "BackSpace": self._pin_key("⌫")

    def _pin_key(self, key):
        if key == "⌫":
            self._pin = self._pin[:-1]
        elif key == "OK":
            self._do_pin_login()
            return
        elif len(self._pin) < 6:
            self._pin += key
        self._dot_lbl.config(text="●" * len(self._pin))
        self._err_pin.config(text="")

    def _do_pin_login(self):
        if not self._pin:
            self._err_pin.config(text="Entrez votre PIN."); return
        self._err_pin.config(text="Vérification…", fg=TEXT_G)

        def _check():
            data = db.get_serveur_by_pin(self._pin)
            self.after(0, lambda: self._pin_result(data))

        threading.Thread(target=_check, daemon=True).start()

    def _pin_result(self, data):
        if data:
            from auth_manager import AuthResult
            res = AuthResult(
                ok=True,
                uid=f"srv_{self._pin}",
                email=f"{data['name'].lower().replace(' ','.')}@serveur.local",
                display_name=data["name"],
                id_token="",
                refresh_token="",
                role="serveur",
            )
            self._pin = ""
            self._dot_lbl.config(text="")
            self.on_login(res)
        else:
            self._err_pin.config(text="Code PIN incorrect.", fg=ACCENT)
            self._pin = ""
            self._dot_lbl.config(text="")

    # ── Serveur self-registration (no admin needed) ──────
    def _open_self_register(self):
        popup = tk.Toplevel(self)
        popup.title("Créer mon compte Serveur")
        popup.configure(bg=PANEL)
        popup.resizable(False, False)
        sw, sh = popup.winfo_screenwidth(), popup.winfo_screenheight()
        popup.geometry(f"360x320+{(sw-360)//2}+{(sh-320)//2}")
        popup.grab_set()

        rp = self._rp
        tk.Label(popup, text="👨‍🍳  Nouveau Serveur",
                 font=rp.font(14, True), bg=PANEL, fg=TEXT_W).pack(pady=(20, 4))
        tk.Label(popup, text="Choisissez votre nom et code PIN",
                 font=rp.f_xs, bg=PANEL, fg=TEXT_G).pack(pady=(0, 10))

        name_v   = tk.StringVar()
        pin_v    = tk.StringVar()
        pin2_v   = tk.StringVar()

        for label, var, show in [
            ("Nom (Prénom)", name_v,  ""),
            ("Code PIN (4–6 chiffres)", pin_v,  "●"),
            ("Confirmer le PIN",        pin2_v, "●"),
        ]:
            tk.Label(popup, text=label, font=rp.f_xs,
                     bg=PANEL, fg=TEXT_G, anchor="w").pack(fill="x", padx=28, pady=(8,0))
            e = tk.Entry(popup, textvariable=var, show=show,
                         font=rp.f_md, bg=CARD, fg=TEXT_W,
                         insertbackground=TEXT_W, relief="flat", bd=0)
            e.pack(fill="x", padx=28, ipady=7)
            tk.Frame(popup, bg=TEAL, height=2).pack(fill="x", padx=28)

        err = tk.Label(popup, text="", font=rp.f_xs, bg=PANEL, fg=ACCENT)
        err.pack(pady=(8, 0))

        def _save():
            name = name_v.get().strip()
            pin  = pin_v.get().strip()
            pin2 = pin2_v.get().strip()
            if not name:
                err.config(text="Entrez votre nom."); return
            if not pin.isdigit() or not (4 <= len(pin) <= 6):
                err.config(text="PIN : 4 à 6 chiffres."); return
            if pin != pin2:
                err.config(text="Les PINs ne correspondent pas."); return
            err.config(text="Enregistrement…", fg=GOLD)

            def _do():
                # check PIN not already taken
                existing = db.get_serveur_by_pin(pin)
                if existing:
                    popup.after(0, lambda: err.config(
                        text=f"PIN déjà utilisé par {existing['name']}.", fg=ACCENT))
                    return
                ok = db.save_serveur(name, pin)
                def _done():
                    if ok:
                        popup.destroy()
                        # auto-login the new serveur
                        from auth_manager import AuthResult
                        res = AuthResult(
                            ok=True,
                            uid=f"srv_{pin}",
                            email=f"{name.lower().replace(' ','.')}@serveur.local",
                            display_name=name,
                            id_token="", refresh_token="",
                            role="serveur",
                        )
                        self.on_login(res)
                    else:
                        err.config(text="Erreur de connexion. Réessayez.", fg=ACCENT)
                popup.after(0, _done)
            threading.Thread(target=_do, daemon=True).start()

        btn_row = tk.Frame(popup, bg=PANEL)
        btn_row.pack(fill="x", padx=28, pady=(8, 14))
        TouchBtn(btn_row, "✅  Créer mon compte", _save,
                 bg=TEAL, fg=BG, rp=rp, py=8).pack(
                 side="left", fill="x", expand=True, padx=(0, 4))
        TouchBtn(btn_row, "Annuler", popup.destroy,
                 bg=CARD, rp=rp, py=8).pack(side="left")

    # ── Add-serveur shortcut (asks admin password first) ──
    def _open_add_serveur(self):
        """Opens a small popup: admin verifies password, then ServeursWindow opens."""
        popup = tk.Toplevel(self)
        popup.title("Accès Admin")
        popup.configure(bg=PANEL)
        popup.resizable(False, False)
        sw, sh = popup.winfo_screenwidth(), popup.winfo_screenheight()
        popup.geometry(f"340x240+{(sw-340)//2}+{(sh-240)//2}")
        popup.grab_set()

        rp = self._rp
        tk.Label(popup, text="🛡  Accès Administrateur",
                 font=rp.font(13, True), bg=PANEL, fg=TEXT_W).pack(pady=(20, 4))
        tk.Label(popup, text="Email et mot de passe admin requis",
                 font=rp.f_xs, bg=PANEL, fg=TEXT_G).pack()

        email_v = tk.StringVar()
        pass_v  = tk.StringVar()
        for label, var, show in [("Email", email_v, ""), ("Mot de passe", pass_v, "●")]:
            tk.Label(popup, text=label, font=rp.f_xs, bg=PANEL, fg=TEXT_G, anchor="w").pack(
                fill="x", padx=28, pady=(8, 0))
            e = tk.Entry(popup, textvariable=var, show=show,
                         font=rp.f_md, bg=CARD, fg=TEXT_W,
                         insertbackground=TEXT_W, relief="flat", bd=0)
            e.pack(fill="x", padx=28, ipady=6)
            tk.Frame(popup, bg=PURPLE, height=2).pack(fill="x", padx=28)

        err = tk.Label(popup, text="", font=rp.f_xs, bg=PANEL, fg=ACCENT)
        err.pack(pady=(6, 0))

        def _verify():
            e_val = email_v.get().strip()
            p_val = pass_v.get().strip()
            if not e_val or not p_val:
                err.config(text="Champs obligatoires."); return
            err.config(text="Vérification…", fg=GOLD)

            def _check():
                res = auth.sign_in(e_val, p_val)
                if res:
                    profile = db.get_user_profile(res.uid)
                    res.role = profile.get("role", res.role)
                def _done():
                    if res and res.role == "admin":
                        popup.destroy()
                        ServeursWindow(self.master, res)
                    elif res:
                        err.config(text="Compte non admin.", fg=ACCENT)
                    else:
                        err.config(text=res.error, fg=ACCENT)
                popup.after(0, _done)
            threading.Thread(target=_check, daemon=True).start()

        btn_row = tk.Frame(popup, bg=PANEL)
        btn_row.pack(fill="x", padx=28, pady=(4, 12))
        TouchBtn(btn_row, "Confirmer", _verify, bg=PURPLE, rp=rp, py=7).pack(
                 side="left", fill="x", expand=True, padx=(0, 4))
        TouchBtn(btn_row, "Annuler", popup.destroy, bg=CARD, rp=rp, py=7).pack(
                 side="left", fill="x", expand=True)

    # ── ADMIN: email + password ───────────────
    def _build_admin_panel(self, card, rp):
        tk.Label(card, text="🛡  Connexion Admin",
                 font=rp.font(15, True), bg=PANEL, fg=TEXT_W).pack(pady=(22, 2))
        tk.Label(card, text="Accès administrateur",
                 font=rp.f_sm, bg=PANEL, fg=TEXT_G).pack(pady=(0, 8))
        self.email_v = tk.StringVar()
        self.pass_v  = tk.StringVar()
        mkfield(card, "Email",       self.email_v, rp=rp)
        pw = mkfield(card, "Mot de Passe", self.pass_v, show="●", rp=rp)
        pw.bind("<Return>", lambda _: self._admin_login())
        self.err_admin = tk.Label(card, text="", font=rp.f_sm,
                                   bg=PANEL, fg=ACCENT, wraplength=320)
        self.err_admin.pack(pady=(10, 2))
        self.login_btn = TouchBtn(card, "🔓  SE CONNECTER",
                                   self._admin_login, bg=PURPLE,
                                   font_=rp.font(13, True), rp=rp)
        self.login_btn.pack(fill="x", padx=40, pady=(4, 8))
        div = tk.Frame(card, bg=PANEL); div.pack(fill="x", padx=40)
        tk.Frame(div, bg=PURPLE, height=1).pack(side="left", fill="x", expand=True)
        tk.Label(div, text="  ou  ", font=rp.f_xs, bg=PANEL, fg=TEXT_G).pack(side="left")
        tk.Frame(div, bg=PURPLE, height=1).pack(side="left", fill="x", expand=True)
        TouchBtn(card, "✨  CRÉER UN COMPTE", self.on_signup,
                 bg=CARD, font_=rp.font(11, True), rp=rp).pack(
                 fill="x", padx=40, pady=(8, 0))

    def _admin_login(self):
        e = self.email_v.get().strip()
        p = self.pass_v.get().strip()
        if not e or not p:
            self.err_admin.config(text="Remplissez tous les champs."); return
        self.err_admin.config(text="Connexion…", fg=TEXT_G)
        self.login_btn.config(state="disabled", text="Connexion…")
        def _w():
            res = auth.sign_in(e, p)
            if res:
                # fetch stored role from Firestore (sign_in returns "serveur" by default)
                profile = db.get_user_profile(res.uid)
                stored_role = profile.get("role", "")
                if stored_role:
                    res.role = stored_role
            self.after(0, lambda: self._admin_done(res))
        threading.Thread(target=_w, daemon=True).start()

    def _admin_done(self, res):
        self.login_btn.config(state="normal", text="🔓  SE CONNECTER")
        if res:
            threading.Thread(target=db.save_user_profile,
                args=(res.uid, res.email, res.display_name, res.role),
                daemon=True).start()
            self.on_login(res)
        else:
            self.err_admin.config(text=f"⚠  {res.error}", fg=ACCENT)
            self.pass_v.set("")


# ══════════════════════════════════════════════
class SignupScreen(tk.Frame):
    def __init__(self,master,on_login,on_back):
        super().__init__(master,bg=BG)
        self.on_login=on_login; self.on_back=on_back
        self.after(10,self._build)

    def _build(self):
        rp=R(self.winfo_width() or 900,self.winfo_height() or 600)
        for w in self.winfo_children(): w.destroy()
        if rp.is_desktop:
            left=tk.Frame(self,bg=TEAL,width=340); left.pack(side="left",fill="y"); left.pack_propagate(False)
            tk.Frame(left,bg=TEAL,height=60).pack()
            tk.Label(left,text="✨",font=("Segoe UI Emoji",56),bg=TEAL,fg=TEXT_W).pack()
            tk.Label(left,text="NOUVEAU\nCOMPTE",font=rp.font(22,True),bg=TEAL,fg=TEXT_W,justify="center").pack(pady=8)
            right=tk.Frame(self,bg=BG); right.pack(side="left",fill="both",expand=True)
            card=tk.Frame(right,bg=PANEL,highlightthickness=1,highlightbackground=TEAL)
            card.place(relx=.5,rely=.5,anchor="center",width=420,height=580)
        else:
            tk.Frame(self,bg=TEAL,height=60).pack(fill="x")
            tk.Label(self,text="✨  Nouveau Compte",font=rp.font(15,True),bg=BG,fg=TEXT_W).pack(pady=10)
            card=tk.Frame(self,bg=PANEL); card.pack(fill="both",expand=True,padx=16,pady=8)
        self._form(card,rp)

    def _form(self,card,rp):
        tk.Label(card,text="👤  Créer un Compte",font=rp.font(17,True),bg=PANEL,fg=TEXT_W).pack(pady=(20,4))
        self.name_v=tk.StringVar(); self.email_v=tk.StringVar()
        self.pass_v=tk.StringVar(); self.conf_v=tk.StringVar()
        self.role_v=tk.StringVar(value="serveur")
        mkfield(card,"Nom complet",self.name_v,rp=rp)
        mkfield(card,"Email",self.email_v,rp=rp)
        mkfield(card,"Mot de Passe",self.pass_v,show="●",hint="Min. 6 caractères",rp=rp)
        mkfield(card,"Confirmer",self.conf_v,show="●",rp=rp)
        rr=tk.Frame(card,bg=PANEL); rr.pack(fill="x",padx=40,pady=(10,0))
        tk.Label(rr,text="Rôle :",font=rp.f_sm,bg=PANEL,fg=TEXT_G).pack(side="left")
        for v,l in [("serveur","👨‍🍳 Serveur"),("admin","🛡 Admin")]:
            tk.Radiobutton(rr,text=l,variable=self.role_v,value=v,font=rp.f_sm,
                bg=PANEL,fg=TEXT_W,selectcolor=CARD,activebackground=PANEL,activeforeground=TEXT_W).pack(side="left",padx=10)
        self.err_lbl=tk.Label(card,text="",font=rp.f_sm,bg=PANEL,fg=ACCENT,wraplength=370); self.err_lbl.pack(pady=(10,2))
        self.sbtn=TouchBtn(card,"✅  CRÉER MON COMPTE",self._signup,bg=TEAL,font_=rp.font(13,True),rp=rp)
        self.sbtn.pack(fill="x",padx=40,pady=(0,6))
        TouchBtn(card,"← Retour",self.on_back,bg=CARD,font_=rp.f_md,rp=rp).pack(fill="x",padx=40)

    def _signup(self):
        name=self.name_v.get().strip(); email=self.email_v.get().strip()
        pw=self.pass_v.get().strip(); conf=self.conf_v.get().strip()
        if not all([name,email,pw,conf]): self.err_lbl.config(text="⚠  Tous les champs sont obligatoires."); return
        if pw!=conf: self.err_lbl.config(text="⚠  Mots de passe différents."); return
        self.err_lbl.config(text="⏳  Création…",fg=TEXT_G); self.sbtn.config(state="disabled")
        def _w():
            res=auth.sign_up(email,pw,display_name=name,role=self.role_v.get())
            self.after(0,lambda:self._done(res,self.role_v.get()))
        threading.Thread(target=_w,daemon=True).start()

    def _done(self,res,role):
        self.sbtn.config(state="normal")
        if res:
            threading.Thread(target=db.save_user_profile,
                args=(res.uid,res.email,res.display_name,role),daemon=True).start()
            messagebox.showinfo("✅ Compte créé",f"Bienvenue {res.display_name} !")
            self.on_login(res)
        else:
            self.err_lbl.config(text=f"⚠  {res.error}",fg=ACCENT)


# ══════════════════════════════════════════════
#  MAIN POS SCREEN
# ══════════════════════════════════════════════
class POSScreen(tk.Frame):
    def __init__(self,master,user,on_logout):
        super().__init__(master,bg=BG)
        self.user=user; self.on_logout=on_logout
        self.order=[]; self.products=[]; self.stock_map={}
        self.active_cat=CATEGORIES[0]
        self._saving=False; self._sheet_open=False
        self._img_cache={}   # (name, w, h) → ImageTk or None
        self._IMAGES_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "images", "products")
        self._rp=R(1180,720); self._topbar=None
        self._ready=False           # guard: don't resize before first build
        # separate canvas refs for desktop panel vs mobile sheet
        self._ocanvas=None; self._oinner=None   # desktop order panel
        self._sh_ocanvas=None; self._sh_oinner=None  # mobile sheet
        self.bind("<Configure>",self._on_resize)
        self.after(10,self._initial_build)

    def _initial_build(self):
        self._rp=R(self.winfo_width() or 1180,self.winfo_height() or 720)
        self._build_topbar(self._rp)
        self._build_body(self._rp)
        self._load_data_async()
        self._ready=True            # now safe to respond to resize

    def _on_resize(self,e):
        if not self._ready: return          # FIX: ignore before first build
        if e.widget is not self: return
        new=R(e.width,e.height)
        if new.size!=self._rp.size:
            self._rp=new
            for w in list(self.winfo_children()):
                if w is not self._topbar: w.destroy()
            # reset all widget refs that were just destroyed
            self._ocanvas=None; self._oinner=None
            self._sh_ocanvas=None; self._sh_oinner=None
            self._sheet_open=False; self._sheet=None
            self._build_body(new)
            if self.products:
                self._on_loaded(self.products, self.stock_map, show_alerts=False)

    # ── Topbar ─────────────────────────────
    def _build_topbar(self,rp):
        bar=tk.Frame(self,bg=PANEL,height=rp.topbar_h)
        bar.pack(fill="x"); bar.pack_propagate(False)
        self._topbar=bar

        sz=rp.topbar_h-14
        cv=tk.Canvas(bar,width=sz,height=sz,bg=PANEL,highlightthickness=0)
        cv.pack(side="left",padx=(10,4),pady=7)
        draw_logo(cv,settings.logo_initials,settings.accent_color,W=sz,H=sz,bg=PANEL)

        self.store_lbl=tk.Label(bar,text=settings.store_name,font=rp.font(14,True),bg=PANEL,fg=GOLD)
        self.store_lbl.pack(side="left",padx=4)
        settings.register(lambda: self.store_lbl.config(text=settings.store_name) if self.store_lbl.winfo_exists() else None)

        tk.Label(bar,text=db.status(),font=rp.f_xs,bg=PANEL,fg=GREEN if db.online else ACCENT).pack(side="left",padx=6)
        self.load_badge=tk.Label(bar,text="⏳",font=rp.f_xs,bg=PANEL,fg=GOLD)
        self.load_badge.pack(side="left",padx=4)

        is_admin = self.user.role == "admin"
        if is_admin:
            if rp.is_desktop:
                nav = [
                    ("Parametres",  self._show_settings,  "#2c3e50"),
                    ("Stock",       self._show_stock,      ORANGE),
                    ("Rapports",    self._show_report,     BLUE),
                    ("Dashboard",   self._show_dashboard,  PURPLE),
                    ("Serveurs",    self._show_serveurs,   TEAL),
                ]
            else:
                nav = [
                    ("S",  self._show_settings,  "#2c3e50"),
                    ("St", self._show_stock,      ORANGE),
                    ("R",  self._show_report,     BLUE),
                    ("D",  self._show_dashboard,  PURPLE),
                    ("Srv",self._show_serveurs,   TEAL),
                ]
        else:
            # Serveurs: no access to admin tools
            nav = []

        for txt,cmd,col in nav:
            TouchBtn(bar,txt,cmd,bg=col,rp=rp,font_=rp.f_sm,py=max(6,rp.btn_py-4)).pack(side="right",padx=3,pady=8)

        ri="🛡" if self.user.role=="admin" else "👨‍🍳"
        chip=tk.Frame(bar,bg=PURPLE); chip.pack(side="right",padx=6,pady=8)
        name_s=self.user.display_name[:10]+("…" if len(self.user.display_name)>10 else "")
        tk.Label(chip,text=f"{ri} {name_s}",font=rp.f_sm,bg=PURPLE,fg=TEXT_W,padx=8,pady=5).pack(side="left")
        TouchBtn(chip,"🔓",self._logout,bg=ACCENT,rp=rp,font_=rp.f_sm,py=4,px=8).pack(side="left")

        if rp.is_desktop:
            self.clock_lbl=tk.Label(bar,text="",font=rp.f_xs,bg=PANEL,fg=TEXT_G)
            self.clock_lbl.pack(side="left",padx=8)
            self._tick()

    def _tick(self):
        try:
            self.clock_lbl.config(text=datetime.datetime.now().strftime("%d/%m/%Y  %H:%M"))
            self.after(30000,self._tick)
        except Exception: pass

    # ── Body ───────────────────────────────
    def _build_body(self,rp):
        if rp.is_small: self._body_mobile(rp)
        else: self._body_desktop(rp)

    def _body_desktop(self,rp):
        body=tk.Frame(self,bg=BG); body.pack(fill="both",expand=True)
        self._left=tk.Frame(body,bg=BG); self._left.pack(side="left",fill="both",expand=True)
        self._tabs=HScrollTabs(self._left,CATEGORIES,self._select_cat,rp)
        self._tabs.pack(fill="x"); self._tabs.select(self.active_cat)
        self._loading_frame=tk.Frame(self._left,bg=BG); self._loading_frame.pack(fill="both",expand=True)
        tk.Label(self._loading_frame,text="⏳  Chargement…",font=rp.f_xl,bg=BG,fg=GOLD).pack(pady=60)
        self._grid_frame=tk.Frame(self._left,bg=BG)
        right=tk.Frame(body,bg=PANEL,width=rp.panel_w); right.pack(side="right",fill="y"); right.pack_propagate(False)
        self._build_order_panel(right,rp)

    def _body_mobile(self,rp):
        body=tk.Frame(self,bg=BG); body.pack(fill="both",expand=True)
        self._tabs=HScrollTabs(body,CATEGORIES,self._select_cat,rp)
        self._tabs.pack(fill="x"); self._tabs.select(self.active_cat)
        self._loading_frame=tk.Frame(body,bg=BG); self._loading_frame.pack(fill="both",expand=True)
        tk.Label(self._loading_frame,text="⏳",font=("Segoe UI Emoji",40),bg=BG,fg=GOLD).pack(pady=40)
        tk.Label(self._loading_frame,text="Chargement des produits…",font=rp.f_xl,bg=BG,fg=GOLD).pack()
        self._grid_frame=tk.Frame(body,bg=BG)
        # Floating order pill
        pill=tk.Frame(self,bg=PURPLE,height=64); pill.pack(fill="x",side="bottom"); pill.pack_propagate(False)
        self.pill_lbl=tk.Label(pill,text="Commande vide",font=rp.f_md,bg=PURPLE,fg=TEXT_W)
        self.pill_lbl.pack(side="left",padx=16)
        TouchBtn(pill,"Voir  →",self._open_sheet,bg=GOLD,fg=BG,rp=rp,font_=rp.font(13,True),py=12).pack(side="right",padx=12,pady=10)
        self._sheet=None

    def _build_order_panel(self,parent,rp):
        hdr=tk.Frame(parent,bg=PURPLE); hdr.pack(fill="x")
        tk.Label(hdr,text="🧾 Commande",font=rp.f_lg,bg=PURPLE,fg=TEXT_W).pack(side="left",padx=12,pady=10)
        TouchBtn(hdr,"🗑",self._clear_order,bg=ACCENT,rp=rp,font_=rp.f_lg,py=6,px=10).pack(side="right",padx=8,pady=8)
        ch=tk.Frame(parent,bg=CARD2); ch.pack(fill="x")
        for t,anc in [("Article","w"),("Qté","c"),("Prix","e")]:
            tk.Label(ch,text=t,font=rp.f_sm,bg=CARD2,fg=TEXT_G,anchor=anc).pack(
                side="left",padx=(10 if t=="Article" else 2,2),pady=4)
        # FIX: store in _ocanvas/_oinner (desktop panel references)
        self._ocanvas=tk.Canvas(parent,bg=PANEL,highlightthickness=0)
        self._ocanvas.pack(fill="both",expand=True)
        self._oinner=tk.Frame(self._ocanvas,bg=PANEL)
        cw=self._ocanvas.create_window(0,0,anchor="nw",window=self._oinner)
        self._oinner.bind("<Configure>",lambda e:self._ocanvas.configure(scrollregion=self._ocanvas.bbox("all")))
        self._ocanvas.bind("<Configure>",lambda e:self._ocanvas.itemconfig(cw,width=e.width))
        tot=tk.Frame(parent,bg=CARD2); tot.pack(fill="x")
        tk.Label(tot,text="TOTAL :",font=rp.f_lg,bg=CARD2,fg=TEXT_G).pack(side="left",padx=14,pady=10)
        self.total_lbl=tk.Label(tot,text="0.00 DH",font=rp.font(18,True),bg=CARD2,fg=GOLD)
        self.total_lbl.pack(side="right",padx=14)
        self.val_btn=TouchBtn(parent,"✔  VALIDER LA COMMANDE",self._validate_order,bg=GREEN,rp=rp,font_=rp.font(14,True))
        self.val_btn.pack(fill="x",padx=8,pady=8)
        self.save_status=tk.Label(parent,text="",font=rp.f_xs,bg=PANEL,fg=TEXT_G); self.save_status.pack()
        info=tk.Frame(parent,bg=PANEL); info.pack(fill="x",padx=8,pady=(0,8))
        ri="🛡" if self.user.role=="admin" else "👨‍🍳"
        for t in [f"{ri} {self.user.display_name}",f"📧 {self.user.email}"]:
            tk.Label(info,text=t,font=rp.f_xs,bg=PANEL,fg=TEXT_G).pack(anchor="w")

    # ── Mobile slide-up sheet ───────────────
    def _open_sheet(self):
        if self._sheet_open: return
        rp=self._rp; H=self.winfo_height(); W=self.winfo_width()
        sheet=tk.Frame(self,bg=PANEL,highlightthickness=1,highlightbackground=PURPLE)
        sheet.place(x=0,y=H,width=W,height=int(H*0.86))
        self._sheet=sheet; self._sheet_open=True
        # FIX 4: Use CARD2 not solid black (tkinter has no alpha transparency)
        bd=tk.Frame(self,bg=CARD2)
        bd.place(x=0,y=0,width=W,height=int(H*0.14))
        bd.lower(sheet)
        bd.bind("<Button-1>",lambda _:self._close_sheet())
        self._bd=bd
        hdr=tk.Frame(sheet,bg=PURPLE); hdr.pack(fill="x")
        tk.Frame(hdr,bg=PURPLT,width=40,height=4).pack(pady=(8,0))
        tk.Label(hdr,text="🧾  Votre Commande",font=rp.f_xl,bg=PURPLE,fg=TEXT_W).pack(side="left",padx=14,pady=10)
        TouchBtn(hdr,"✕",self._close_sheet,bg=ACCENT,rp=rp,font_=rp.f_xl,py=8,px=12).pack(side="right",padx=10,pady=8)
        TouchBtn(hdr,"🗑",self._clear_order,bg="#6b2737",rp=rp,font_=rp.f_md,py=8,px=10).pack(side="right",padx=4,pady=8)
        ch=tk.Frame(sheet,bg=CARD2); ch.pack(fill="x")
        for t,anc in [("Article","w"),("Qté","c"),("Prix DH","e")]:
            tk.Label(ch,text=t,font=rp.f_md,bg=CARD2,fg=TEXT_G,anchor=anc).pack(
                side="left",padx=(12 if t=="Article" else 4,4),pady=8)
        # FIX 3: Use separate _sh_ocanvas/_sh_oinner for mobile sheet
        self._sh_ocanvas=tk.Canvas(sheet,bg=PANEL,highlightthickness=0)
        self._sh_ocanvas.pack(fill="both",expand=True)
        self._sh_oinner=tk.Frame(self._sh_ocanvas,bg=PANEL)
        cw=self._sh_ocanvas.create_window(0,0,anchor="nw",window=self._sh_oinner)
        self._sh_oinner.bind("<Configure>",lambda e:self._sh_ocanvas.configure(scrollregion=self._sh_ocanvas.bbox("all")))
        self._sh_ocanvas.bind("<Configure>",lambda e:self._sh_ocanvas.itemconfig(cw,width=e.width))
        tot=tk.Frame(sheet,bg=CARD2); tot.pack(fill="x")
        tk.Label(tot,text="TOTAL :",font=rp.f_xl,bg=CARD2,fg=TEXT_G).pack(side="left",padx=14,pady=12)
        self.total_lbl=tk.Label(tot,text="0.00 DH",font=rp.font(20,True),bg=CARD2,fg=GOLD)
        self.total_lbl.pack(side="right",padx=14)
        self.val_btn=TouchBtn(sheet,"✔  VALIDER LA COMMANDE",self._validate_order,bg=GREEN,rp=rp,font_=rp.font(16,True))
        self.val_btn.pack(fill="x",padx=14,pady=14)
        self.save_status=tk.Label(sheet,text="",font=rp.f_sm,bg=PANEL,fg=TEXT_G); self.save_status.pack()
        self._refresh_order()
        animate_slide(sheet,from_y=H,to_y=int(H*0.14))

    def _close_sheet(self):
        if not self._sheet_open: return
        H=self.winfo_height()
        def done():
            try: self._sheet.destroy(); self._bd.destroy()
            except Exception: pass
            # FIX 3: Reset sheet canvas refs so _refresh_order works correctly
            self._sh_ocanvas=None; self._sh_oinner=None
            self._sheet_open=False; self._sheet=None
            # Also reset total_lbl/val_btn/save_status refs (they were inside sheet)
            try: del self.total_lbl
            except AttributeError: pass
            try: del self.val_btn
            except AttributeError: pass
            try: del self.save_status
            except AttributeError: pass
        animate_slide(self._sheet,from_y=int(H*0.14),to_y=H+10,on_done=done)

    # ── Image loader ───────────────────────
    def _load_product_img(self, name: str, w: int, h: int):
        """Return ImageTk for product, or None if PIL unavailable / no file."""
        if not PIL_OK: return None
        key = (name, w, h)
        if key in self._img_cache: return self._img_cache[key]
        normalized = name.lower()
        for ch in (" ", "/", "\\", "'", "é", "è", "ê", "à", "â", "ù", "û", "î", "ô", "ç"):
            repl = {"é":"e","è":"e","ê":"e","à":"a","â":"a","ù":"u","û":"u","î":"i","ô":"o","ç":"c"}.get(ch,"_")
            normalized = normalized.replace(ch, repl)
        for ext in (".jpg", ".jpeg", ".png", ".webp"):
            path = os.path.join(self._IMAGES_DIR, normalized + ext)
            if os.path.exists(path):
                try:
                    img = Image.open(path).convert("RGB")
                    # crop to fill (cover mode)
                    iw, ih = img.size
                    scale = max(w/iw, h/ih)
                    nw, nh = int(iw*scale), int(ih*scale)
                    img = img.resize((nw, nh), Image.LANCZOS)
                    left, top = (nw-w)//2, (nh-h)//2
                    img = img.crop((left, top, left+w, top+h))
                    tk_img = ImageTk.PhotoImage(img)
                    self._img_cache[key] = tk_img
                    return tk_img
                except Exception:
                    pass
        self._img_cache[key] = None
        return None

    # ── Emoji placeholder image ─────────────
    def _make_emoji_img(self, emoji: str, w: int, h: int, bg_hex: str):
        """Create a PIL image with a gradient background + large emoji text."""
        if not PIL_OK: return None
        key = ("__emoji__", emoji, w, h, bg_hex)
        if key in self._img_cache: return self._img_cache[key]
        try:
            r0,g0,b0 = tuple(int(bg_hex.lstrip("#")[i:i+2],16) for i in (0,2,4))
            r1,g1,b1 = min(r0+40,255), min(g0+40,255), min(b0+60,255)
            img = Image.new("RGB", (w, h))
            for y in range(h):
                t = y/h
                pr = int(r0 + (r1-r0)*t); pg = int(g0 + (g1-g0)*t); pb = int(b0 + (b1-b0)*t)
                for x in range(w): img.putpixel((x,y),(pr,pg,pb))
            tk_img = ImageTk.PhotoImage(img)
            self._img_cache[key] = tk_img
            return tk_img
        except Exception:
            self._img_cache[key] = None
            return None

    # ── Grid ───────────────────────────────
    def _render_grid(self):
        rp = self._rp
        for w in self._grid_frame.winfo_children(): w.destroy()
        items = [p for p in self.products if p.get("category") == self.active_cat]
        if not items:
            tk.Label(self._grid_frame, text="Aucun produit", font=rp.f_xl, bg=BG, fg=TEXT_G).pack(pady=40)
            return
        cols = rp.cols
        # card image height scales with column count
        img_h = 110 if rp.is_desktop else 130

        # category accent colors for emoji placeholder backgrounds
        CAT_BG = {
            "BOISSONS CHAUDES": "#3d1a0a",
            "BOISSONS FROIDS":  "#0a1a3d",
            "PETIT DEJ":        "#2d1f00",
            "LES JUS":          "#0a2d10",
        }
        cat_bg = CAT_BG.get(self.active_cat, "#1a1a2e")

        for i, item in enumerate(items):
            r, c = divmod(i, cols)
            qty = self.stock_map.get(item["name"], -1)
            is_out = qty == 0
            border_col = ACCENT if is_out else "#2a2a4a"
            card_bg = "#200a12" if is_out else CARD

            card = tk.Frame(self._grid_frame, bg=card_bg,
                            highlightthickness=2,
                            highlightbackground=border_col,
                            cursor="hand2")
            card.grid(row=r, column=c, padx=rp.pad_sm, pady=rp.pad_sm,
                      sticky="nsew")
            self._grid_frame.columnconfigure(c, weight=1)

            # ── Image / emoji area ──────────────
            img_frame = tk.Frame(card, bg=cat_bg, height=img_h)
            img_frame.pack(fill="x"); img_frame.pack_propagate(False)

            card.update_idletasks()
            card_w = max(120, card.winfo_width() or (rp.W // cols - 20))
            photo = self._load_product_img(item["name"], card_w, img_h)

            if photo:
                img_lbl = tk.Label(img_frame, image=photo, bg=cat_bg)
                img_lbl.image = photo
                img_lbl.pack(fill="both", expand=True)
            else:
                # gradient background + emoji
                grad = self._make_emoji_img(item.get("emoji","🍽"), card_w, img_h, cat_bg)
                if grad:
                    bg_lbl = tk.Label(img_frame, image=grad, bg=cat_bg)
                    bg_lbl.image = grad
                    bg_lbl.place(x=0, y=0, relwidth=1, relheight=1)
                em_size = 42 if rp.is_small else 34
                tk.Label(img_frame, text=item.get("emoji","🍽"),
                         font=("Segoe UI Emoji", em_size),
                         bg=cat_bg, fg=TEXT_W).pack(expand=True)

            # ── Out of stock overlay ────────────
            if is_out:
                ov = tk.Frame(img_frame, bg="#80000080")
                ov.place(relx=0, rely=0, relwidth=1, relheight=1)
                tk.Label(ov, text="RUPTURE", font=rp.font(10, True),
                         bg="#cc0000", fg=TEXT_W).place(relx=0.5, rely=0.5, anchor="center")

            # ── Stock badge (top-right corner) ──
            if qty >= 0 and not is_out:
                badge_col = stock_badge_color(qty)
                badge = tk.Label(img_frame, text=f" {qty} ",
                                 font=rp.f_xs, bg=badge_col, fg=BG,
                                 relief="flat")
                badge.place(relx=1.0, rely=0.0, anchor="ne", x=-4, y=4)

            # ── Info area ───────────────────────
            info = tk.Frame(card, bg=card_bg)
            info.pack(fill="x", padx=6, pady=(6, 2))

            tk.Label(info, text=item["name"],
                     font=rp.font(9, True), bg=card_bg, fg=TEXT_W,
                     wraplength=140, justify="center").pack(fill="x")

            tk.Label(info, text=f"{item['price']:.2f} DH",
                     font=rp.font(12, True), bg=card_bg, fg=GOLD).pack()

            # ── Add button ──────────────────────
            if is_out:
                tk.Label(card, text="Épuisé", font=rp.f_sm,
                         bg=card_bg, fg=ACCENT).pack(pady=(2, 6))
            else:
                btn_frame = tk.Frame(card, bg=card_bg)
                btn_frame.pack(fill="x", padx=6, pady=(4, 8))
                TouchBtn(btn_frame, "＋  Ajouter",
                         lambda it=item: self._add_item(it),
                         bg=GREEN, fg=BG, rp=rp,
                         font_=rp.font(10, True),
                         py=rp.btn_py - 2).pack(fill="x")

    def _select_cat(self,cat):
        self.active_cat=cat; self._tabs.select(cat); self._render_grid()

    def _refresh_order(self):
        # FIX 3: Use the right _oinner — sheet (mobile) or panel (desktop)
        target_inner = self._sh_oinner if self._sheet_open else self._oinner
        if target_inner is None: return
        try:
            for w in target_inner.winfo_children(): w.destroy()
        except Exception: return
        rp=self._rp
        for idx,o in enumerate(self.order):
            bg=PANEL if idx%2==0 else CARD
            row=tk.Frame(target_inner,bg=bg); row.pack(fill="x")
            tk.Label(row,text=o["name"],font=rp.f_md,bg=bg,fg=TEXT_W,anchor="w").pack(
                side="left",padx=10,pady=rp.pad_xs,fill="x",expand=True)
            tk.Label(row,text=str(o["qty"]),font=rp.font(11,True),bg=bg,fg=GOLD,width=4).pack(side="left")
            tk.Label(row,text=f"{o['price']*o['qty']:.2f}",font=rp.font(11,True),bg=bg,fg=TEXT_W,width=7,anchor="e").pack(side="left")
            TouchBtn(row,"＋",lambda it=o:self._add_item(it),bg=GREEN,rp=rp,font_=rp.f_sm,py=8,px=10).pack(side="right",padx=3,pady=4)
            TouchBtn(row,"－",lambda n=o["name"]:self._remove_item(n),bg=ACCENT,rp=rp,font_=rp.f_sm,py=8,px=10).pack(side="right",padx=2,pady=4)
        total=sum(o["price"]*o["qty"] for o in self.order)
        try: self.total_lbl.config(text=f"{total:.2f} DH")
        except (AttributeError, tk.TclError): pass
        try:
            nb=sum(o["qty"] for o in self.order)
            self.pill_lbl.config(text=f"🛒 {nb} article{'s' if nb>1 else ''}  •  {total:.2f} DH" if nb>0 else "Commande vide")
        except (AttributeError, tk.TclError): pass

    def _add_item(self,item):
        for o in self.order:
            if o["name"]==item["name"]: o["qty"]+=1; self._refresh_order(); return
        self.order.append({"name":item["name"],"price":item["price"],"qty":1})
        self._refresh_order()

    def _remove_item(self,name):
        for o in self.order:
            if o["name"]==name:
                o["qty"]-=1
                if o["qty"]<=0: self.order.remove(o)
                break
        self._refresh_order()

    def _clear_order(self):
        if self.order and messagebox.askyesno("Effacer","Effacer toute la commande ?"):
            self.order.clear(); self._refresh_order()
            if self._sheet_open: self._close_sheet()

    def _load_data_async(self):
        def _f():
            p=db.get_products(); s=db.get_stock_map()
            self.after(0,lambda:self._on_loaded(p,s,show_alerts=True))
        threading.Thread(target=_f,daemon=True).start()

    def _on_loaded(self,products,stock_map,show_alerts=False):
        self.products=products; self.stock_map=stock_map
        try: self._loading_frame.pack_forget()
        except Exception: pass
        rp=self._rp
        self._grid_frame.pack(fill="both",expand=True,padx=rp.pad_sm,pady=rp.pad_sm)
        self._render_grid()
        try: self.load_badge.config(text=f"✅ {len(products)} produits",fg=GREEN if db.online else ORANGE)
        except Exception: pass
        # FIX 6+7: Only fetch alerts on initial load, in a background thread
        if show_alerts and db.online:
            def _check_alerts():
                alerts=db.get_low_stock_alerts()
                if alerts:
                    msg="\n".join(f"• {a['product_name']} ({a['quantity']})" for a in alerts[:5])
                    self.after(0,lambda:messagebox.showwarning("⚠ Stock Bas",msg))
            threading.Thread(target=_check_alerts,daemon=True).start()

    def _validate_order(self):
        if not self.order: messagebox.showwarning("Commande vide","Ajoutez des articles."); return
        if self._saving: return
        total=sum(o["price"]*o["qty"] for o in self.order)
        items_snap=[dict(o) for o in self.order]
        self._saving=True
        try:
            if hasattr(self,"val_btn") and self.val_btn.winfo_exists():
                self.val_btn.config(state="disabled",text="⏳  Enregistrement…",bg=GREEN2)
        except tk.TclError: pass
        def _s():
            result=db.save_sale(self.user.uid,self.user.display_name,items_snap,total)
            self.after(0,lambda:self._on_saved(result,items_snap,total))
        threading.Thread(target=_s,daemon=True).start()

    def _on_saved(self,result,items,total):
        self._saving=False
        # FIX 8: safe attribute access with hasattr; consistent button text
        val_text = "✔  VALIDER LA COMMANDE"
        try:
            if hasattr(self, "val_btn") and self.val_btn.winfo_exists():
                self.val_btn.config(state="normal", text=val_text, bg=GREEN)
        except tk.TclError: pass
        try:
            if hasattr(self, "save_status") and self.save_status.winfo_exists():
                did=result.get("doc_id")
                self.save_status.config(
                    text=f"✅ {did[:12]}…" if did else "✅ Local",
                    fg=GREEN if did else ORANGE)
        except tk.TclError: pass
        if result["ok"]:
            for it in items:
                self.stock_map[it["name"]]=max(0,self.stock_map.get(it["name"],0)-it["qty"])
            TicketWindow(self.master,self.user,items,total,result)
            self.order.clear(); self._refresh_order(); self._render_grid()
            if self._sheet_open: self._close_sheet()
        else:
            messagebox.showerror("Erreur Firestore",result.get("error",""))

    def _logout(self):
        if messagebox.askyesno("Déconnexion","Voulez-vous vous déconnecter ?"):
            auth.logout(); self.on_logout()

    def _show_report(self):    ReportWindow(self.master,self.user)
    def _show_stock(self):     StockWindow(self.master,self.user)
    def _show_dashboard(self): self.master._show_dashboard(self.user)
    def _show_settings(self):  SettingsWindow(self.master,db,self.user)
    def _show_serveurs(self):  ServeursWindow(self.master,self.user)


# ══════════════════════════════════════════════
class TicketWindow(tk.Toplevel):
    """Modern receipt/ticket window shown after a successful order validation."""

    def __init__(self, master, user, order, total, save_result):
        super().__init__(master)
        self.title("Ticket de Caisse")
        self.configure(bg=BG)
        self.resizable(False, False)
        sw = self.winfo_screenwidth()
        sh = self.winfo_screenheight()
        W = min(400, sw - 40)
        # auto-height based on items
        H = min(180 + len(order) * 34 + 260, sh - 60)
        self.geometry(f"{W}x{H}+{(sw-W)//2}+{(sh-H)//2}")
        self._build(user, order, total, save_result, W, H)
        self.grab_set()
        self.focus_set()

    def _build(self, user, order, total, sr, W, H):
        now = datetime.datetime.now()
        date_str  = now.strftime("%d/%m/%Y")
        time_str  = now.strftime("%H:%M")
        order_num = now.strftime("%H%M%S")

        # ── Scrollable body ──────────────────────
        outer = tk.Frame(self, bg=BG)
        outer.pack(fill="both", expand=True)

        canvas = tk.Canvas(outer, bg=BG, highlightthickness=0)
        sb = tk.Scrollbar(outer, orient="vertical", command=canvas.yview,
                          bg=BG, troughcolor=CARD)
        canvas.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)

        body = tk.Frame(canvas, bg=BG)
        win_id = canvas.create_window(0, 0, anchor="nw", window=body)
        body.bind("<Configure>", lambda e: canvas.configure(
            scrollregion=canvas.bbox("all")))
        canvas.bind("<Configure>", lambda e: canvas.itemconfig(win_id, width=e.width))

        PX = 28   # horizontal padding

        # ─── HEADER ─────────────────────────────
        hdr = tk.Frame(body, bg=PURPLE)
        hdr.pack(fill="x")

        # Logo circle
        logo_cv = tk.Canvas(hdr, width=56, height=56, bg=PURPLE, highlightthickness=0)
        logo_cv.pack(pady=(14, 4))
        logo_cv.create_oval(4, 4, 52, 52, fill=GOLD, outline="")
        initials = settings.logo_initials if settings else "SP"
        logo_cv.create_text(28, 28, text=initials,
                            font=("Segoe UI", 14, "bold"), fill=PURPLE)

        tk.Label(hdr, text=settings.store_name if settings else "SmartPOS Maroc",
                 font=("Segoe UI", 15, "bold"), bg=PURPLE, fg=TEXT_W).pack()
        tk.Label(hdr, text="TICKET DE CAISSE",
                 font=("Segoe UI", 8), bg=PURPLE, fg="#d0c0f0").pack(pady=(0, 12))

        # ─── META ROW ────────────────────────────
        meta = tk.Frame(body, bg=CARD2)
        meta.pack(fill="x")
        meta.columnconfigure(0, weight=1); meta.columnconfigure(1, weight=1); meta.columnconfigure(2, weight=1)

        for col, (label, val) in enumerate([
            ("N° Ticket", f"#{order_num}"),
            ("Date",      date_str),
            ("Heure",     time_str),
        ]):
            cell = tk.Frame(meta, bg=CARD2)
            cell.grid(row=0, column=col, padx=8, pady=8, sticky="nsew")
            tk.Label(cell, text=label, font=("Segoe UI", 7),
                     bg=CARD2, fg=TEXT_G).pack()
            tk.Label(cell, text=val, font=("Segoe UI", 10, "bold"),
                     bg=CARD2, fg=TEXT_W).pack()

        # ─── CASHIER ─────────────────────────────
        cashier_row = tk.Frame(body, bg=CARD)
        cashier_row.pack(fill="x", pady=(2, 0))
        ri = "Admin" if user.role == "admin" else "Serveur"
        tk.Label(cashier_row, text=f"{ri} :  {user.display_name}",
                 font=("Segoe UI", 9), bg=CARD, fg=TEXT_G,
                 anchor="w").pack(side="left", padx=PX, pady=6)

        # ─── ITEMS HEADER ────────────────────────
        sep = tk.Frame(body, bg=PURPLE, height=2)
        sep.pack(fill="x", padx=PX, pady=(10, 2))

        cols_hdr = tk.Frame(body, bg=BG)
        cols_hdr.pack(fill="x", padx=PX)
        tk.Label(cols_hdr, text="Article", font=("Segoe UI", 8, "bold"),
                 bg=BG, fg=TEXT_G, anchor="w").pack(side="left", fill="x", expand=True)
        tk.Label(cols_hdr, text="Qté", font=("Segoe UI", 8, "bold"),
                 bg=BG, fg=TEXT_G, width=5, anchor="center").pack(side="left")
        tk.Label(cols_hdr, text="Prix DH", font=("Segoe UI", 8, "bold"),
                 bg=BG, fg=TEXT_G, width=9, anchor="e").pack(side="left")

        tk.Frame(body, bg="#2a2a4a", height=1).pack(fill="x", padx=PX, pady=2)

        # ─── ITEMS LIST ──────────────────────────
        subtotal = 0.0
        for idx, o in enumerate(order):
            line_total = o["price"] * o["qty"]
            subtotal  += line_total
            row_bg = PANEL if idx % 2 == 0 else CARD
            row = tk.Frame(body, bg=row_bg)
            row.pack(fill="x", padx=PX)
            tk.Label(row, text=o["name"], font=("Segoe UI", 9),
                     bg=row_bg, fg=TEXT_W, anchor="w").pack(
                     side="left", fill="x", expand=True, pady=5)
            tk.Label(row, text=f"x{o['qty']}", font=("Segoe UI", 9),
                     bg=row_bg, fg=TEAL, width=5, anchor="center").pack(side="left")
            tk.Label(row, text=f"{line_total:.2f}", font=("Segoe UI", 9, "bold"),
                     bg=row_bg, fg=TEXT_W, width=9, anchor="e").pack(side="left", padx=(0,2))

        tk.Frame(body, bg=PURPLE, height=2).pack(fill="x", padx=PX, pady=(6, 0))

        # ─── TOTALS BLOCK ────────────────────────
        tot_frame = tk.Frame(body, bg=CARD)
        tot_frame.pack(fill="x", padx=PX, pady=0)

        nb_items = sum(o["qty"] for o in order)
        for label, value, fg, bold in [
            (f"{nb_items} article(s)", "", TEXT_G, False),
            ("Sous-total", f"{subtotal:.2f} DH", TEXT_W, False),
        ]:
            r = tk.Frame(tot_frame, bg=CARD)
            r.pack(fill="x", pady=1)
            tk.Label(r, text=label, font=("Segoe UI", 9),
                     bg=CARD, fg=fg, anchor="w").pack(side="left", padx=6)
            if value:
                tk.Label(r, text=value, font=("Segoe UI", 9),
                         bg=CARD, fg=fg, anchor="e").pack(side="right", padx=6)

        # Big total
        total_bar = tk.Frame(body, bg=PURPLE)
        total_bar.pack(fill="x", padx=PX, pady=(4, 0))
        tk.Label(total_bar, text="TOTAL",
                 font=("Segoe UI", 13, "bold"),
                 bg=PURPLE, fg=TEXT_W).pack(side="left", padx=14, pady=10)
        tk.Label(total_bar, text=f"{total:.2f} DH",
                 font=("Segoe UI", 16, "bold"),
                 bg=PURPLE, fg=GOLD).pack(side="right", padx=14)

        # ─── STATUS BADGE ────────────────────────
        if sr.get("ok") and sr.get("doc_id"):
            status_text = "Sauvé sur Firebase"
            status_col  = GREEN
        else:
            status_text = "Sauvé localement"
            status_col  = ORANGE

        status_row = tk.Frame(body, bg=BG)
        status_row.pack(pady=(8, 0))
        dot = tk.Label(status_row, text="●", font=("Segoe UI", 10),
                       bg=BG, fg=status_col)
        dot.pack(side="left")
        tk.Label(status_row, text=status_text, font=("Segoe UI", 9),
                 bg=BG, fg=status_col).pack(side="left", padx=4)

        # ─── FOOTER ──────────────────────────────
        tk.Frame(body, bg="#2a2a4a", height=1).pack(fill="x", padx=PX, pady=(10, 4))
        footer_txt = settings.footer_text if settings else "Merci de votre visite !"
        tk.Label(body, text=footer_txt,
                 font=("Segoe UI", 9, "italic"),
                 bg=BG, fg=TEXT_G, justify="center",
                 wraplength=W - 60).pack(pady=(4, 2))
        tk.Label(body, text="SmartPOS Maroc",
                 font=("Segoe UI", 7), bg=BG, fg="#334455").pack(pady=(0, 10))

        # ─── CLOSE BUTTON (fixed at bottom) ──────
        btn_bar = tk.Frame(self, bg=BG)
        btn_bar.pack(fill="x", side="bottom", pady=8, padx=PX)
        TouchBtn(btn_bar, "Fermer",
                 self.destroy, bg=ACCENT,
                 font_=("Segoe UI", 12, "bold"),
                 rp=R(W, H), py=10).pack(fill="x")


# ══════════════════════════════════════════════
class ReportWindow(tk.Toplevel):
    def __init__(self,master,user):
        super().__init__(master); self.user=user
        self.title("📊 Rapports"); self.configure(bg=BG)
        sw=self.winfo_screenwidth(); sh=self.winfo_screenheight()
        w=min(860,int(sw*0.95)); h=min(580,int(sh*0.90))
        self.geometry(f"{w}x{h}+{(sw-w)//2}+{(sh-h)//2}")
        self.scope_v=tk.StringVar(value="all" if user.role=="admin" else "me")
        rp=R(w,h); self._rp=rp; self._build(); self.grab_set(); self._load_async()

    def _build(self):
        rp=self._rp
        hdr=tk.Frame(self,bg=PURPLE); hdr.pack(fill="x")
        tk.Label(hdr,text="📊  Rapports des Ventes",font=rp.f_xl,bg=PURPLE,fg=TEXT_W).pack(side="left",padx=14,pady=10)
        flt=tk.Frame(self,bg=PANEL); flt.pack(fill="x",padx=10,pady=8)
        if self.user.role=="admin":
            for v,l in [("all","Tous"),("me","Mes ventes")]:
                tk.Radiobutton(flt,text=l,variable=self.scope_v,value=v,font=rp.f_sm,
                    bg=PANEL,fg=TEXT_W,selectcolor=CARD,activebackground=PANEL,activeforeground=TEXT_W,
                    command=self._load_async).pack(side="left",padx=8)
        else:
            tk.Label(flt,text=f"👨‍🍳 {self.user.display_name}",font=rp.f_md,bg=PANEL,fg=GOLD).pack(side="left")
        TouchBtn(flt,"🔄 Actualiser",self._load_async,bg=BLUE,rp=rp,py=6).pack(side="right",padx=4)
        tbl=tk.Frame(self,bg=BG); tbl.pack(fill="both",expand=True,padx=10,pady=(0,8))
        s=ttk.Style(); s.theme_use("clam")
        s.configure("R.Treeview",background=CARD,fieldbackground=CARD,foreground=TEXT_W,rowheight=30,font=rp.f_md)
        s.configure("R.Treeview.Heading",background=PURPLE,foreground=TEXT_W,font=rp.f_lg,relief="flat")
        s.map("R.Treeview",background=[("selected",PURPLT)])
        self.tree=ttk.Treeview(tbl,columns=("date","user","items","total","fbid"),show="headings",style="R.Treeview")
        for c,l,w in [("date","Date",160),("user","Utilisateur",140),("items","Articles",80),("total","Total DH",110),("fbid","ID Firestore",200)]:
            self.tree.heading(c,text=l); self.tree.column(c,width=w,anchor="center")
        sb=tk.Scrollbar(tbl,orient="vertical",command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set); sb.pack(side="right",fill="y"); self.tree.pack(fill="both",expand=True)
        bot=tk.Frame(self,bg=PANEL); bot.pack(fill="x",padx=10,pady=6)
        self.total_lbl=tk.Label(bot,text="Total : 0.00 DH",font=rp.f_lg,bg=PANEL,fg=GOLD); self.total_lbl.pack(side="left")
        self.src_lbl=tk.Label(bot,text="",font=rp.f_xs,bg=PANEL,fg=TEXT_G); self.src_lbl.pack(side="left",padx=12)
        TouchBtn(bot,"✖ Fermer",self.destroy,bg=ACCENT,rp=rp,py=6).pack(side="right")

    def _load_async(self):
        self.src_lbl.config(text="⏳ Chargement…",fg=GOLD)
        def _f():
            s=db.get_all_sales() if self.scope_v.get()=="all" and self.user.role=="admin" else db.get_my_sales(self.user.uid)
            self.after(0,lambda:self._populate(s))
        threading.Thread(target=_f,daemon=True).start()

    def _populate(self,sales):
        for r in self.tree.get_children(): self.tree.delete(r)
        g=0.0
        for s in sales:
            nb=sum(i["qty"] for i in s.get("items",[]))
            fid=(s.get("id","")[:22]+"…") if s.get("id") else "local"
            self.tree.insert("","end",values=(s.get("date","—"),s.get("user","—"),nb,f"{s.get('total',0):.2f}",fid))
            g+=s.get("total",0)
        self.total_lbl.config(text=f"Total : {g:.2f} DH")
        self.src_lbl.config(text=f"{'Firestore' if db.online else 'Cache'}  •  {len(sales)} enreg.",fg=GREEN if db.online else ORANGE)


# ══════════════════════════════════════════════
class StockWindow(tk.Toplevel):
    def __init__(self,master,user):
        super().__init__(master); self.user=user
        self.title("📦 Stock"); self.configure(bg=BG)
        sw=self.winfo_screenwidth(); sh=self.winfo_screenheight()
        w=min(740,int(sw*0.95)); h=min(540,int(sh*0.90))
        self.geometry(f"{w}x{h}+{(sw-w)//2}+{(sh-h)//2}")
        rp=R(w,h); self._rp=rp; self._build(); self.grab_set(); self._load_async()

    def _build(self):
        rp=self._rp
        hdr=tk.Frame(self,bg=ORANGE); hdr.pack(fill="x")
        tk.Label(hdr,text="📦  Stock — Firestore",font=rp.f_xl,bg=ORANGE,fg=TEXT_W).pack(side="left",padx=14,pady=10)
        TouchBtn(hdr,"🔄",self._load_async,bg=BLUE,rp=rp,py=8,px=12).pack(side="right",padx=8,pady=8)
        tbl=tk.Frame(self,bg=BG); tbl.pack(fill="both",expand=True,padx=10,pady=8)
        s=ttk.Style()
        s.configure("S.Treeview",background=CARD,fieldbackground=CARD,foreground=TEXT_W,rowheight=30,font=rp.f_md)
        s.configure("S.Treeview.Heading",background=ORANGE,foreground=TEXT_W,font=rp.f_lg,relief="flat")
        s.map("S.Treeview",background=[("selected",PURPLT)])
        self.tree=ttk.Treeview(tbl,columns=("p","c","q","a","s"),show="headings",style="S.Treeview")
        for c,l,w in [("p","Produit",200),("c","Catégorie",160),("q","Quantité",90),("a","Min",80),("s","Statut",130)]:
            self.tree.heading(c,text=l); self.tree.column(c,width=w,anchor="center")
        sb=tk.Scrollbar(tbl,orient="vertical",command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set); sb.pack(side="right",fill="y"); self.tree.pack(fill="both",expand=True)
        bot=tk.Frame(self,bg=PANEL); bot.pack(fill="x",padx=10,pady=6)
        self.stats=tk.Label(bot,text="",font=rp.f_sm,bg=PANEL,fg=TEXT_G); self.stats.pack(side="left")
        if self.user.role=="admin":
            TouchBtn(bot,"✏ Modifier",self._edit,bg=ORANGE,rp=rp,py=6).pack(side="right",padx=4)
        TouchBtn(bot,"✖ Fermer",self.destroy,bg=ACCENT,rp=rp,py=6).pack(side="right",padx=4)

    def _load_async(self):
        def _f():
            s=db.get_stock(); self.after(0,lambda:self._populate(s))
        threading.Thread(target=_f,daemon=True).start()

    def _populate(self,stock):
        for r in self.tree.get_children(): self.tree.delete(r)
        low=ok=zero=0
        for s in stock:
            q=s.get("quantity",0); m=s.get("min_alert",10)
            if q==0: st="🔴 RUPTURE"; zero+=1
            elif q<=m: st="🟠 Bas"; low+=1
            else: st="🟢 OK"; ok+=1
            self.tree.insert("","end",values=(s.get("product_name","?"),s.get("category","—"),q,m,st))
        self.stats.config(text=f"🟢 OK: {ok}   🟠 Bas: {low}   🔴 Rupture: {zero}")

    def _edit(self):
        sel=self.tree.selection()
        if not sel: messagebox.showinfo("Info","Sélectionnez un produit."); return
        prod=self.tree.item(sel[0],"values")[0]
        q=simpledialog.askinteger("Modifier Stock",f"Quantité pour\n'{prod}'",minvalue=0,maxvalue=9999)
        if q is not None:
            def _u():
                if db.set_stock(prod,q): self.after(0,self._load_async)
            threading.Thread(target=_u,daemon=True).start()


# ══════════════════════════════════════════════
class ServeursWindow(tk.Toplevel):
    """Admin panel: create / delete serveur PIN accounts."""

    def __init__(self, master, user):
        super().__init__(master)
        self.user = user
        self.title("Gestion des Serveurs")
        self.configure(bg=BG)
        self.resizable(False, False)
        sw = self.winfo_screenwidth(); sh = self.winfo_screenheight()
        W, H = min(500, sw - 40), min(560, sh - 60)
        self.geometry(f"{W}x{H}+{(sw-W)//2}+{(sh-H)//2}")
        self._rp = R(W, H)
        self._build()
        self.grab_set()
        self._load()

    def _build(self):
        rp = self._rp

        # ── Header ──
        hdr = tk.Frame(self, bg=TEAL); hdr.pack(fill="x")
        tk.Label(hdr, text="👥  Gestion des Serveurs",
                 font=rp.f_xl, bg=TEAL, fg=TEXT_W).pack(side="left", padx=14, pady=10)
        TouchBtn(hdr, "🔄", self._load, bg=BLUE, rp=rp, py=8, px=12).pack(
                 side="right", padx=8, pady=8)

        # ── Serveur list ──
        list_frame = tk.Frame(self, bg=BG)
        list_frame.pack(fill="both", expand=True, padx=10, pady=8)

        style = ttk.Style()
        style.configure("SRV.Treeview",
                        background=CARD, fieldbackground=CARD,
                        foreground=TEXT_W, rowheight=32,
                        font=rp.f_md)
        style.configure("SRV.Treeview.Heading",
                        background=TEAL, foreground=TEXT_W,
                        font=rp.f_lg, relief="flat")
        style.map("SRV.Treeview", background=[("selected", PURPLT)])

        self.tree = ttk.Treeview(list_frame,
                                  columns=("name", "pin"),
                                  show="headings",
                                  style="SRV.Treeview",
                                  height=8)
        self.tree.heading("name", text="Nom du Serveur")
        self.tree.heading("pin",  text="Code PIN")
        self.tree.column("name", width=260, anchor="w")
        self.tree.column("pin",  width=120, anchor="center")

        sb = tk.Scrollbar(list_frame, orient="vertical",
                          command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.tree.pack(fill="both", expand=True)

        # ── Add form ──
        add_frame = tk.Frame(self, bg=PANEL,
                              highlightthickness=1,
                              highlightbackground=TEAL)
        add_frame.pack(fill="x", padx=10, pady=(0, 6))

        tk.Label(add_frame, text="Ajouter un Serveur",
                 font=rp.f_md, bg=PANEL, fg=TEAL).pack(pady=(10, 4))

        fields = tk.Frame(add_frame, bg=PANEL)
        fields.pack(fill="x", padx=14, pady=(0, 8))
        fields.columnconfigure(0, weight=2)
        fields.columnconfigure(1, weight=1)

        self._name_v = tk.StringVar()
        self._pin_v  = tk.StringVar()

        tk.Label(fields, text="Nom", font=rp.f_sm,
                 bg=PANEL, fg=TEXT_G).grid(row=0, column=0, sticky="w")
        tk.Label(fields, text="Code PIN (4-6 chiffres)", font=rp.f_sm,
                 bg=PANEL, fg=TEXT_G).grid(row=0, column=1, sticky="w", padx=(8, 0))

        name_e = tk.Entry(fields, textvariable=self._name_v,
                          font=rp.f_md, bg=CARD, fg=TEXT_W,
                          insertbackground=TEXT_W, relief="flat", bd=0)
        name_e.grid(row=1, column=0, sticky="ew", ipady=8)

        pin_e = tk.Entry(fields, textvariable=self._pin_v,
                         font=rp.f_md, bg=CARD, fg=TEXT_W, show="●",
                         insertbackground=TEXT_W, relief="flat", bd=0, width=10)
        pin_e.grid(row=1, column=1, sticky="ew", ipady=8, padx=(8, 0))
        pin_e.bind("<Return>", lambda _: self._add_serveur())

        # ── Buttons ──
        btn_row = tk.Frame(self, bg=BG)
        btn_row.pack(fill="x", padx=10, pady=(0, 10))

        TouchBtn(btn_row, "＋  Ajouter", self._add_serveur,
                 bg=TEAL, fg=BG, rp=rp, py=8).pack(side="left", padx=(0, 6))
        TouchBtn(btn_row, "🗑  Supprimer", self._delete_serveur,
                 bg=ACCENT, rp=rp, py=8).pack(side="left")
        TouchBtn(btn_row, "✖  Fermer", self.destroy,
                 bg=CARD, rp=rp, py=8).pack(side="right")

        self._status = tk.Label(btn_row, text="", font=rp.f_xs,
                                 bg=BG, fg=GREEN)
        self._status.pack(side="left", padx=12)

    def _load(self):
        def _f():
            data = db.get_all_serveurs()
            self.after(0, lambda: self._populate(data))
        threading.Thread(target=_f, daemon=True).start()

    def _populate(self, serveurs):
        for r in self.tree.get_children(): self.tree.delete(r)
        for s in serveurs:
            masked = "●" * len(s.get("pin", ""))
            self.tree.insert("", "end",
                             values=(s.get("name", "?"), masked),
                             tags=(s.get("pin", ""),))

    def _add_serveur(self):
        name = self._name_v.get().strip()
        pin  = self._pin_v.get().strip()
        if not name:
            self._status.config(text="Entrez un nom.", fg=ACCENT); return
        if not pin.isdigit() or not (4 <= len(pin) <= 6):
            self._status.config(text="PIN : 4 à 6 chiffres.", fg=ACCENT); return
        self._status.config(text="Enregistrement…", fg=GOLD)
        def _f():
            ok = db.save_serveur(name, pin)
            self.after(0, lambda: self._after_add(ok))
        threading.Thread(target=_f, daemon=True).start()

    def _after_add(self, ok):
        if ok:
            self._status.config(text="Serveur ajouté.", fg=GREEN)
            self._name_v.set(""); self._pin_v.set("")
            self._load()
        else:
            self._status.config(text="Erreur Firestore.", fg=ACCENT)

    def _delete_serveur(self):
        sel = self.tree.selection()
        if not sel:
            self._status.config(text="Sélectionnez un serveur.", fg=ACCENT)
            return
        name = self.tree.item(sel[0], "values")[0]
        pin  = self.tree.item(sel[0], "tags")[0]
        if not messagebox.askyesno("Supprimer",
                                   f"Supprimer le serveur «{name}» ?"):
            return
        def _f():
            ok = db.delete_serveur(pin)
            self.after(0, lambda: self._after_del(ok))
        threading.Thread(target=_f, daemon=True).start()

    def _after_del(self, ok):
        if ok:
            self._status.config(text="Serveur supprimé.", fg=GREEN)
            self._load()
        else:
            self._status.config(text="Erreur Firestore.", fg=ACCENT)


# ══════════════════════════════════════════════
class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("SmartPOS Maroc — Système de Caisse")
        self.configure(bg=BG)
        sw=self.winfo_screenwidth(); sh=self.winfo_screenheight()
        w=min(1180,sw); h=min(730,sh)
        self.geometry(f"{w}x{h}+{(sw-w)//2}+{(sh-h)//2}")
        self.minsize(360,600)
        self._frame=None; self._user=None
        self._show_login()
        threading.Thread(target=self._try_restore,daemon=True).start()

    def _try_restore(self):
        res = auth.restore_session()
        if res:
            profile = db.get_user_profile(res.uid)
            if profile.get("role"):
                res.role = profile["role"]
            self.after(0, lambda: self._show_pos(res))

    def _swap(self,frame):
        if self._frame: self._frame.destroy()
        self._frame=frame; frame.pack(fill="both",expand=True)

    def _show_login(self):   self._swap(LoginScreen(self,self._show_pos,self._show_signup))
    def _show_signup(self):  self._swap(SignupScreen(self,self._show_pos,self._show_login))
    def _show_pos(self,user): self._user=user; self._swap(POSScreen(self,user,self._show_login))
    def _show_dashboard(self,user): self._swap(DashboardScreen(self,user,db,on_back=lambda:self._show_pos(user)))


if __name__=="__main__":
    App().mainloop()
