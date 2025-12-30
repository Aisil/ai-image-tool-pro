import tkinter as tk
from tkinter import messagebox, filedialog
import customtkinter as ctk
import webbrowser
from PIL import Image
import os
import logging
import queue
import threading
import configparser
import config
import logic

# --- LOGGING SETUP ---
class QueueHandler(logging.Handler):
    def __init__(self, q): super().__init__(); self.q = q
    def emit(self, record): self.q.put(self.format(record))

log_q = queue.Queue()
root_logger = logging.getLogger()
root_logger.setLevel(logging.INFO)
for h in root_logger.handlers[:]: root_logger.removeHandler(h)
root_logger.addHandler(QueueHandler(log_q))

# --- UI COMPONENTS ---
class ToolTip:
    def __init__(self, widget, text):
        self.widget = widget
        self.text = text
        self.tooltip_window = None
        self.widget.bind("<Enter>", self.show)
        self.widget.bind("<Leave>", self.hide)

    def show(self, event=None):
        x, y, _, _ = self.widget.bbox("insert")
        x += self.widget.winfo_rootx() + 25
        y += self.widget.winfo_rooty() + 20
        self.tooltip_window = tk.Toplevel(self.widget)
        self.tooltip_window.wm_overrideredirect(True)
        self.tooltip_window.wm_geometry(f"+{x}+{y}")
        label = tk.Label(self.tooltip_window, text=self.text, justify='left',
                         background=config.C_TOOLTIP_BG, foreground=config.C_TOOLTIP_FG,
                         relief='solid', borderwidth=1, padx=10, pady=5, font=("Segoe UI", 10))
        label.pack()

    def hide(self, event=None):
        if self.tooltip_window:
            self.tooltip_window.destroy()
            self.tooltip_window = None

class SidebarButton(ctk.CTkFrame):
    def __init__(self, master, text, icon_char, command, **kwargs):
        super().__init__(master, fg_color="transparent", corner_radius=8, height=45, **kwargs)
        self.command = command
        self.is_active = False
        
        # 1. Fixed Icon Container
        self.icon_frame = ctk.CTkFrame(self, fg_color="transparent", width=45, height=45)
        self.icon_frame.pack(side="left", fill="y")
        self.icon_frame.pack_propagate(False) # Force size
        
        self.icon_lbl = ctk.CTkLabel(self.icon_frame, text=icon_char, font=("Segoe UI", 20), text_color=config.C_TEXT_SEC)
        self.icon_lbl.place(relx=0.3, rely=0.5, anchor="w")
        
        # 2. Text Label
        self.text_lbl = ctk.CTkLabel(self, text=text, font=config.FONT_BODY, text_color=config.C_TEXT_SEC, anchor="w")
        self.text_lbl.pack(side="left", fill="x", expand=True, padx=(0, 10))
        
        # Bind events to all elements to ensure clickability
        for w in [self, self.icon_frame, self.icon_lbl, self.text_lbl]:
            w.bind("<Button-1>", lambda e: self.command())
            w.bind("<Enter>", self.on_enter)
            w.bind("<Leave>", self.on_leave)

    def configure(self, **kwargs):
        if 'text_color' in kwargs:
            tc = kwargs.pop('text_color')
            self.icon_lbl.configure(text_color=tc)
            self.text_lbl.configure(text_color=tc)
        
        if 'fg_color' in kwargs:
            fg = kwargs['fg_color']
            self.is_active = (fg == config.C_ACCENT)
            super().configure(fg_color=fg)
            
        if kwargs:
            super().configure(**kwargs)

    def on_enter(self, event):
        if not self.is_active:
            super().configure(fg_color=config.C_CARD)

    def on_leave(self, event):
        if not self.is_active:
            super().configure(fg_color="transparent")

class InfoCard(ctk.CTkFrame):
    def __init__(self, master, title, **kwargs):
        super().__init__(master, fg_color=config.C_CARD, corner_radius=12, border_width=1, border_color=config.C_BORDER, **kwargs)
        self.lbl = ctk.CTkLabel(self, text=title, font=config.FONT_HEADER, text_color=config.C_TEXT_MAIN)
        self.lbl.pack(anchor="w", padx=20, pady=(15, 10))

class HelpButton(ctk.CTkLabel):
    def __init__(self, master, text, **kwargs):
        super().__init__(master, text=" (?)", text_color=config.C_TEXT_SEC, cursor="hand2", font=config.FONT_SMALL, **kwargs)
        ToolTip(self, text)

# --- MAIN APP ---
class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        ctk.set_appearance_mode("Dark")
        ctk.set_default_color_theme("dark-blue")
        
        self.title(config.T('app_title'))
        self.geometry("1200x800")
        self.configure(fg_color=config.C_BG_MAIN)
        
        self.cfg = configparser.ConfigParser()
        
        # Init Vars
        self.vars = {
            'mode': ctk.StringVar(value='1'),
            'prov': ctk.StringVar(value='anthropic'),
            'model': ctk.StringVar(),
            'src': ctk.StringVar(value="in_folder"),
            'title': ctk.BooleanVar(value=True),
            'desc': ctk.BooleanVar(value=True),
            'alt': ctk.BooleanVar(value=True),
            'fmt': ctk.StringVar(value="csv"),
            'vpn': ctk.BooleanVar(value=False),
            'xray': ctk.StringVar(),
            'conf': ctk.StringVar()
        }
        
        self.load_config()
        self.current_frame = None
        self.setup_ui()
        self.after(100, self.check_log)

    def load_config(self):
        try: self.cfg.read(config.CONFIG_FILE, encoding='utf-8')
        except:
            try: self.cfg.read(config.CONFIG_FILE, encoding='cp1251')
            except: pass
        if 'API' not in self.cfg: self.cfg['API'] = {}
        if 'VPN' not in self.cfg: self.cfg['VPN'] = {'enabled': 'False'}
        self.vars['vpn'].set(self.cfg['VPN'].get('enabled')=='True')
        self.vars['xray'].set(self.cfg['VPN'].get('exe', ''))
        self.vars['conf'].set(self.cfg['VPN'].get('conf', ''))

    def save_config(self):
        self.cfg['VPN']['exe'] = self.vars['xray'].get()
        self.cfg['VPN']['conf'] = self.vars['conf'].get()
        self.cfg['VPN']['enabled'] = str(self.vars['vpn'].get())
        if hasattr(self, 'ent_grok'):
            self.cfg['API']['grok_key'] = self.ent_grok.get()
            self.cfg['API']['anth_key'] = self.ent_anth.get()
            self.cfg['API']['openai_key'] = self.ent_oai.get()
            self.cfg['API']['gemini_key'] = self.ent_gemini.get()
        with open(config.CONFIG_FILE, 'w', encoding='utf-8') as f: self.cfg.write(f)

    # --- UI SETUP ---
    # --- UI SETUP ---
    def setup_ui(self):
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # Sidebar
        self.sidebar = ctk.CTkFrame(self, width=240, corner_radius=0, fg_color=config.C_SIDEBAR)
        self.sidebar.grid(row=0, column=0, sticky="nsew")
        self.create_sidebar()

        # Main Area
        self.main_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.main_frame.grid(row=0, column=1, sticky="nsew", padx=30, pady=30)
        
        self.frames = {}
        self.create_frames()
        self.nav_click(self.show_seo, config.T('nav_seo'))

    def create_sidebar(self):
        # Clear existing
        for widget in self.sidebar.winfo_children(): widget.destroy()

        logo = ctk.CTkLabel(self.sidebar, text=config.T('sidebar_title'), font=config.FONT_LOGO, text_color="white")
        logo.pack(pady=(40, 5), padx=20, anchor="w")
        sub = ctk.CTkLabel(self.sidebar, text=config.T('sidebar_sub'), font=config.FONT_SMALL, text_color=config.C_TEXT_SEC)
        sub.pack(pady=(0, 30), padx=22, anchor="w")

        self.btns = {}
        # Map internal keys to commands
        self.nav_items = {
            'convert': (config.T('nav_convert'), "🖼️", self.show_convert),
            'seo':     (config.T('nav_seo'), "✨", self.show_seo),
            'tools':   (config.T('nav_tools'), "🛠️", self.show_tools),
            'vpn':     (config.T('nav_vpn'), "🛡️", self.show_vpn),
            'settings':(config.T('nav_settings'), "⚙️", self.show_settings),
            'contacts':(config.T('nav_contacts'), "📞", self.show_contacts),
            'support': (config.T('nav_support'), "💸", self.show_support),
            'about':   (config.T('nav_about'), "ℹ️", self.show_about),
            'logs':    (config.T('nav_logs'), "📝", self.show_logs)
        }
        
        for k, (txt, icon, cmd) in self.nav_items.items():
            btn = SidebarButton(self.sidebar, txt, icon, lambda c=cmd, t=txt: self.nav_click(c, t))
            btn.pack(fill="x", padx=10, pady=4)
            self.btns[txt] = btn # Keeping text key for now to compatible with nav_click logic
        
        self.vpn_indic = ctk.CTkLabel(self.sidebar, text=config.T('vpn_off'), text_color="gray", font=config.FONT_SMALL)
        self.vpn_indic.pack(side="bottom", pady=(10, 20))

        self.lang_switch = ctk.CTkSegmentedButton(self.sidebar, values=['ru', 'en'], command=self.save_lang_sidebar)
        self.lang_switch.pack(side="bottom", pady=(0, 10), padx=20)
        self.lang_switch.set(config.LANG)

    def nav_click(self, cmd, name):
        for b in self.btns.values(): b.configure(fg_color="transparent", text_color=config.C_TEXT_SEC)
        if name in self.btns: self.btns[name].configure(fg_color=config.C_ACCENT, text_color="white")
        cmd()

    def switch_frame(self, fname):
        if self.current_frame: self.current_frame.pack_forget()
        self.current_frame = self.frames[fname]
        self.current_frame.pack(fill="both", expand=True)
        self.current_frame_name = fname # Track current frame

    def refresh_ui(self):
        # Save State
        ctx_text = ""
        try: ctx_text = self.txt_ctx.get("1.0", "end")
        except: pass
        
        # Save Entries to Config (Memory)
        if hasattr(self, 'ent_grok'):
            self.cfg['API']['grok_key'] = self.ent_grok.get()
            self.cfg['API']['anth_key'] = self.ent_anth.get()
            self.cfg['API']['openai_key'] = self.ent_oai.get()
            self.cfg['API']['gemini_key'] = self.ent_gemini.get()

        # Rebuild
        self.title(config.T('app_title'))
        self.create_sidebar()
        
        for f in self.frames.values(): f.destroy()
        self.frames = {}
        self.create_frames()
        
        # Restore State
        try: 
            if ctx_text.strip(): 
                self.txt_ctx.delete("1.0", "end")
                self.txt_ctx.insert("1.0", ctx_text)
        except: pass
        
        # Restore Active Navigation
        curr = getattr(self, 'current_frame_name', 'seo')
        # Find localized name for current frame to highlight button
        # This is a bit tricky because nav_click takes the localized name.
        # We need to find the localized name corresponding to 'curr' (key).
        # We stored nav_items: 'convert': (Txt, Icon, Cmd)
        
        target_txt = self.nav_items.get(curr, self.nav_items['seo'])[0]
        target_cmd = self.nav_items.get(curr, self.nav_items['seo'])[2]
        
        self.nav_click(target_cmd, target_txt)

    # --- NAVIGATION HANDLERS ---
    def show_convert(self): self.switch_frame("convert")
    def show_seo(self): self.switch_frame("seo")
    def show_tools(self): self.switch_frame("tools")
    def show_vpn(self): self.switch_frame("vpn")
    def show_settings(self): self.switch_frame("settings")
    def show_contacts(self): self.switch_frame("contacts")
    def show_about(self): self.switch_frame("about")
    def show_support(self): self.switch_frame("support")
    def show_logs(self): self.switch_frame("logs")

    def refresh_files(self):
        try: self.combo_files.configure(values=sorted(os.listdir(config.OUTPUT_FOLDER)))
        except: pass

    # --- UPDATER ---
    def update_models(self):
        prov = self.vars['prov'].get()
        models = config.load_models().get(prov, {})
        vals = list(models.values())
        self.combo_model.configure(values=vals)
        if vals: self.combo_model.set(vals[0])

    # --- FRAMES GENERATION ---
    def create_frames(self):
        # 1. SEO
        f_seo = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        f_seo.columnconfigure(0, weight=1, uniform="g"); f_seo.columnconfigure(1, weight=2, uniform="g"); f_seo.rowconfigure(0, weight=1)
        
        card_l = InfoCard(f_seo, config.T('card_gen_params'))
        card_l.grid(row=0, column=0, sticky="nsew", padx=(0, 15))
        
        # Source
        row_src_h = ctk.CTkFrame(card_l, fg_color="transparent"); row_src_h.pack(fill='x', padx=20, pady=(5,0))
        ctk.CTkLabel(row_src_h, text=config.T('src_label'), font=config.FONT_BODY, text_color=config.C_TEXT_SEC).pack(side='left')
        HelpButton(row_src_h, config.T('src_help')).pack(side='left')
        
        ctk.CTkRadioButton(card_l, text=config.T('rb_in_folder'), variable=self.vars['src'], value="in_folder", font=config.FONT_BODY, fg_color=config.C_ACCENT).pack(anchor="w", padx=20, pady=5)
        ctk.CTkRadioButton(card_l, text=config.T('rb_select_file'), variable=self.vars['src'], value="select_file", font=config.FONT_BODY, fg_color=config.C_ACCENT).pack(anchor="w", padx=20, pady=5)
        self.combo_files = ctk.CTkComboBox(card_l, values=[], width=200, fg_color=config.C_BG_MAIN, button_color=config.C_BORDER)
        self.combo_files.pack(fill="x", padx=20, pady=(5,0))
        ctk.CTkButton(card_l, text=config.T('btn_refresh'), command=self.refresh_files, fg_color="transparent", border_width=1, border_color=config.C_BORDER, text_color=config.C_TEXT_SEC).pack(fill="x", padx=20, pady=5)

        row_prov_h = ctk.CTkFrame(card_l, fg_color="transparent"); row_prov_h.pack(fill='x', padx=20, pady=(15, 0))
        ctk.CTkLabel(row_prov_h, text=config.T('prov_label'), font=config.FONT_BODY, text_color=config.C_TEXT_SEC).pack(side='left')
        HelpButton(row_prov_h, config.T('prov_help')).pack(side='left')

        row_prov = ctk.CTkFrame(card_l, fg_color="transparent")
        row_prov.pack(fill="x", padx=20)
        
        # Use Grid for providers to ensure visibility
        row_prov.columnconfigure(0, weight=1)
        row_prov.columnconfigure(1, weight=1)
        
        ctk.CTkRadioButton(row_prov, text="Claude", variable=self.vars['prov'], value="anthropic", command=self.update_models, fg_color=config.C_ACCENT).grid(row=0, column=0, sticky="w", pady=2)
        ctk.CTkRadioButton(row_prov, text="Grok", variable=self.vars['prov'], value="grok", command=self.update_models, fg_color=config.C_ACCENT).grid(row=0, column=1, sticky="w", pady=2)
        ctk.CTkRadioButton(row_prov, text="ChatGPT", variable=self.vars['prov'], value="openai", command=self.update_models, fg_color=config.C_ACCENT).grid(row=1, column=0, sticky="w", pady=2)
        ctk.CTkRadioButton(row_prov, text="Gemini", variable=self.vars['prov'], value="gemini", command=self.update_models, fg_color=config.C_ACCENT).grid(row=1, column=1, sticky="w", pady=2)
        
        row_mod_h = ctk.CTkFrame(card_l, fg_color="transparent"); row_mod_h.pack(fill='x', padx=20, pady=(10, 5))
        ctk.CTkLabel(row_mod_h, text=config.T('model_label'), font=config.FONT_BODY, text_color=config.C_TEXT_SEC).pack(side='left')
        HelpButton(row_mod_h, config.T('model_help')).pack(side='left')

        self.combo_model = ctk.CTkOptionMenu(card_l, variable=self.vars['model'], values=[], fg_color=config.C_ACCENT, button_color=config.C_ACCENT, button_hover_color=config.C_ACCENT_HOVER)
        self.combo_model.pack(fill="x", padx=20, pady=5)
        self.update_models() # Инит моделей

        # Checkboxes
        row_chk_h = ctk.CTkFrame(card_l, fg_color="transparent"); row_chk_h.pack(fill='x', padx=20, pady=(20,0))
        ctk.CTkLabel(row_chk_h, text=config.T('parts_label'), font=config.FONT_BODY, text_color=config.C_TEXT_SEC).pack(side='left')
        HelpButton(row_chk_h, config.T('parts_help')).pack(side='left')

        ctk.CTkCheckBox(card_l, text="Title", variable=self.vars['title'], fg_color=config.C_ACCENT, hover_color=config.C_ACCENT_HOVER).pack(anchor="w", padx=20, pady=5)
        ctk.CTkCheckBox(card_l, text="Description", variable=self.vars['desc'], fg_color=config.C_ACCENT, hover_color=config.C_ACCENT_HOVER).pack(anchor="w", padx=20, pady=5)
        ctk.CTkCheckBox(card_l, text="Alt Attribute", variable=self.vars['alt'], fg_color=config.C_ACCENT, hover_color=config.C_ACCENT_HOVER).pack(anchor="w", padx=20, pady=5)
        
        # Format
        row_fmt_h = ctk.CTkFrame(card_l, fg_color="transparent"); row_fmt_h.pack(fill='x', padx=20, pady=(20, 5))
        ctk.CTkLabel(row_fmt_h, text=config.T('fmt_label'), font=config.FONT_BODY, text_color=config.C_TEXT_SEC).pack(side='left')
        HelpButton(row_fmt_h, config.T('fmt_help')).pack(side='left')

        ctk.CTkOptionMenu(card_l, variable=self.vars['fmt'], values=["csv", "docx"], fg_color=config.C_ACCENT, button_color=config.C_ACCENT, button_hover_color=config.C_ACCENT_HOVER).pack(fill="x", padx=20, pady=5)
        
        # Right Side (Input & Action)
        card_r = InfoCard(f_seo, config.T('card_context'))
        card_r.grid(row=0, column=1, sticky="nsew", padx=(15, 0))
        
        row_ctx_h = ctk.CTkFrame(card_r, fg_color="transparent"); row_ctx_h.pack(fill='x', padx=20, pady=(5, 5))
        ctk.CTkLabel(row_ctx_h, text=config.T('ctx_label'), font=config.FONT_BODY, text_color=config.C_TEXT_SEC).pack(side='left')
        HelpButton(row_ctx_h, config.T('ctx_help')).pack(side='left')
        self.txt_ctx = ctk.CTkTextbox(card_r, font=config.FONT_BODY)
        self.txt_ctx.pack(fill="both", expand=True, padx=20, pady=5)
        
        try:
            if config.CONTEXT_FILE.exists():
                with open(config.CONTEXT_FILE, 'r', encoding='utf-8') as f: self.txt_ctx.insert("1.0", f.read())
        except: pass
        
        ctk.CTkButton(card_r, text=config.T('btn_run_seo'), font=config.FONT_BOLD, height=50, fg_color=config.C_ACCENT, hover_color=config.C_ACCENT_HOVER, command=self.start_seo_gen).pack(fill="x", padx=20, pady=20)
        
        self.frames["seo"] = f_seo
        
        # 2. CONVERT
        f_conv = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        f_conv.columnconfigure(0, weight=1); f_conv.columnconfigure(1, weight=1); f_conv.columnconfigure(2, weight=1)
        
        r, c = 0, 0
        for k, v in config.PROCESSING_MODES.items():
            if v['type'] not in ['process', 'rename']: continue
            btn = ctk.CTkButton(f_conv, text=f"{config.T(v['name'])}\n{config.T(v['info'])}", font=config.FONT_BODY, height=100, corner_radius=12, fg_color=config.C_CARD, hover_color=config.C_ACCENT, border_width=1, border_color=config.C_BORDER, command=lambda k=k: self.run_convert(k))
            btn.grid(row=r, column=c, padx=10, pady=10, sticky="nsew")
            c += 1
            if c > 2: c=0; r+=1
        
        self.frames["convert"] = f_conv
        
        # 3. SETTINGS
        f_set = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        card_s = InfoCard(f_set, config.T('card_api'))
        card_s.pack(fill="x", anchor="n")
        
        row_grok_h = ctk.CTkFrame(card_s, fg_color="transparent"); row_grok_h.pack(fill='x', padx=20, pady=(10,0))
        ctk.CTkLabel(row_grok_h, text="Grok API Key", text_color=config.C_TEXT_SEC).pack(side='left')
        HelpButton(row_grok_h, config.T('key_grok_help')).pack(side='left')

        self.ent_grok = ctk.CTkEntry(card_s, show="*", width=400)
        self.ent_grok.pack(anchor="w", padx=20, pady=5)
        if 'API' in self.cfg: self.ent_grok.insert(0, self.cfg['API'].get('grok_key', ''))
        
        row_anth_h = ctk.CTkFrame(card_s, fg_color="transparent"); row_anth_h.pack(fill='x', padx=20, pady=(10,0))
        ctk.CTkLabel(row_anth_h, text="Anthropic API Key", text_color=config.C_TEXT_SEC).pack(side='left')
        HelpButton(row_anth_h, config.T('key_anth_help')).pack(side='left')

        self.ent_anth = ctk.CTkEntry(card_s, show="*", width=400)
        self.ent_anth.pack(anchor="w", padx=20, pady=5)
        if 'API' in self.cfg: self.ent_anth.insert(0, self.cfg['API'].get('anth_key', ''))

        row_oai_h = ctk.CTkFrame(card_s, fg_color="transparent"); row_oai_h.pack(fill='x', padx=20, pady=(10,0))
        ctk.CTkLabel(row_oai_h, text="OpenAI API Key", text_color=config.C_TEXT_SEC).pack(side='left')
        HelpButton(row_oai_h, config.T('key_oai_help')).pack(side='left')

        self.ent_oai = ctk.CTkEntry(card_s, show="*", width=400)
        self.ent_oai.pack(anchor="w", padx=20, pady=5)
        if 'API' in self.cfg: self.ent_oai.insert(0, self.cfg['API'].get('openai_key', ''))

        row_gem_h = ctk.CTkFrame(card_s, fg_color="transparent"); row_gem_h.pack(fill='x', padx=20, pady=(10,0))
        ctk.CTkLabel(row_gem_h, text="Google Gemini API Key", text_color=config.C_TEXT_SEC).pack(side='left')
        HelpButton(row_gem_h, config.T('key_gem_help')).pack(side='left')

        self.ent_gemini = ctk.CTkEntry(card_s, show="*", width=400)
        self.ent_gemini.pack(anchor="w", padx=20, pady=5)
        if 'API' in self.cfg: self.ent_gemini.insert(0, self.cfg['API'].get('gemini_key', ''))
        
        ctk.CTkButton(card_s, text=config.T('btn_save'), command=self.save_config, fg_color=config.C_ACCENT, width=150).pack(anchor="w", padx=20, pady=20)

        # New Card: Add Model
        card_m = InfoCard(f_set, config.T('card_add_model'))
        card_m.pack(fill="x", anchor="n", pady=(20, 0))
        
        ctk.CTkLabel(card_m, text=config.T('add_prov_label'), text_color=config.C_TEXT_SEC).pack(anchor="w", padx=20, pady=(10,0))
        self.combo_add_prov = ctk.CTkComboBox(card_m, values=['anthropic', 'grok', 'openai', 'gemini'], width=200)
        self.combo_add_prov.pack(anchor="w", padx=20, pady=5)
        
        ctk.CTkLabel(card_m, text=config.T('add_id_label'), text_color=config.C_TEXT_SEC).pack(anchor="w", padx=20, pady=(10,0))
        self.ent_add_id = ctk.CTkEntry(card_m, width=400)
        self.ent_add_id.pack(anchor="w", padx=20, pady=5)
        
        ctk.CTkLabel(card_m, text=config.T('add_name_label'), text_color=config.C_TEXT_SEC).pack(anchor="w", padx=20, pady=(10,0))
        self.ent_add_name = ctk.CTkEntry(card_m, width=400)
        self.ent_add_name.pack(anchor="w", padx=20, pady=5)
        
        ctk.CTkButton(card_m, text=config.T('btn_add'), command=self.add_custom_model, fg_color=config.C_ACCENT, width=150).pack(anchor="w", padx=20, pady=20)
        
        self.frames["settings"] = f_set

        # 4. VPN
        f_vpn = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        card_v = InfoCard(f_vpn, config.T('card_vpn'))
        card_v.pack(fill="x", anchor="n")
        
        row_vpn_h = ctk.CTkFrame(card_v, fg_color="transparent"); row_vpn_h.pack(fill='x', padx=20, pady=(20, 0))
        ctk.CTkCheckBox(row_vpn_h, text=config.T('cb_use_vpn'), variable=self.vars['vpn'], onvalue=True, offvalue=False).pack(side='left')
        HelpButton(row_vpn_h, config.T('vpn_help')).pack(side='left')
        
        row_xray_h = ctk.CTkFrame(card_v, fg_color="transparent"); row_xray_h.pack(fill='x', padx=20, pady=(10, 0))
        ctk.CTkLabel(row_xray_h, text=config.T('path_xray'), text_color=config.C_TEXT_SEC).pack(side='left')
        HelpButton(row_xray_h, config.T('path_xray')).pack(side='left')

        r_exe = ctk.CTkFrame(card_v, fg_color="transparent"); r_exe.pack(fill='x', padx=20, pady=5)
        ctk.CTkEntry(r_exe, textvariable=self.vars['xray']).pack(side="left", fill="x", expand=True)
        ctk.CTkButton(r_exe, text="...", width=40, command=lambda: self.browse_file('xray')).pack(side="left", padx=5)
        
        row_conf_h = ctk.CTkFrame(card_v, fg_color="transparent"); row_conf_h.pack(fill='x', padx=20, pady=(10, 0))
        ctk.CTkLabel(row_conf_h, text=config.T('path_conf'), text_color=config.C_TEXT_SEC).pack(side='left')
        HelpButton(row_conf_h, config.T('path_conf')).pack(side='left')

        r_conf = ctk.CTkFrame(card_v, fg_color="transparent"); r_conf.pack(fill='x', padx=20, pady=5)
        ctk.CTkEntry(r_conf, textvariable=self.vars['conf']).pack(side="left", fill="x", expand=True)
        ctk.CTkButton(r_conf, text="...", width=40, command=lambda: self.browse_file('conf')).pack(side="left", padx=5)
        
        ctk.CTkButton(card_v, text=config.T('btn_save_vpn'), command=self.save_config, fg_color=config.C_ACCENT).pack(anchor="w", padx=20, pady=20)
        
        self.frames["vpn"] = f_vpn

        # 5. TOOLS
        f_tools = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        
        # Card 1: Actions
        card_t = InfoCard(f_tools, config.T('card_tools'))
        card_t.pack(fill="x", pady=(0, 20))
        
        ctk.CTkButton(card_t, text=config.T('btn_collage'), command=lambda: self.run_convert('11'), height=40, fg_color=config.C_CARD, border_width=1).pack(fill="x", padx=20, pady=10)
        ctk.CTkButton(card_t, text=config.T('btn_translit'), command=lambda: self.run_convert('12'), height=40, fg_color=config.C_CARD, border_width=1).pack(fill="x", padx=20, pady=10)

        # Card 2: Rename
        card_r = InfoCard(f_tools, config.T('card_rename'))
        card_r.pack(fill="x")
        
        row_ren_h = ctk.CTkFrame(card_r, fg_color="transparent"); row_ren_h.pack(fill='x', padx=20, pady=(10,0))
        ctk.CTkLabel(row_ren_h, text=config.T('ren_templ_label'), text_color=config.C_TEXT_SEC).pack(side='left')
        HelpButton(row_ren_h, config.T('ren_help')).pack(side='left')
        self.ent_rename = ctk.CTkEntry(card_r, placeholder_text="img")
        self.ent_rename.pack(fill="x", padx=20, pady=5)
        
        ctk.CTkButton(card_r, text=config.T('btn_rename'), command=self.run_rename_custom, height=40, fg_color=config.C_ACCENT).pack(fill="x", padx=20, pady=20)
        
        self.frames["tools"] = f_tools
        
        # 6. CONTACTS
        f_cont = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        card_c = InfoCard(f_cont, config.T('card_contacts'))
        card_c.pack(fill="x", anchor="n")
        
        # Load Icons
        try:
            icon_tg = ctk.CTkImage(light_image=Image.open(config.SCRIPT_DIR / "icon" / "telegramicon.png"), size=(24, 24))
            icon_mail = ctk.CTkImage(light_image=Image.open(config.SCRIPT_DIR / "icon" / "GmailIcon.png"), size=(24, 24))
        except Exception as e:
            logging.error(f"Failed to load contact icons: {e}")
            icon_tg = None
            icon_mail = None

        row_tg = ctk.CTkFrame(card_c, fg_color="transparent")
        row_tg.pack(fill="x", padx=20, pady=20)
        
        ctk.CTkLabel(row_tg, text=config.T('lbl_telegram'), font=config.FONT_BOLD, text_color=config.C_TEXT_SEC).pack(side="left", padx=(0, 10))
        
        btn_tg = ctk.CTkButton(row_tg, text=" @djaisil", image=icon_tg, compound="left", font=config.FONT_HEADER, 
                               fg_color="transparent", hover_color=config.C_CARD, 
                               text_color=config.C_ACCENT, width=0,
                               command=lambda: webbrowser.open("https://t.me/djaisil"))
        btn_tg.pack(side="left")

        row_mail = ctk.CTkFrame(card_c, fg_color="transparent")
        row_mail.pack(fill="x", padx=20, pady=5)
        
        ctk.CTkLabel(row_mail, text=config.T('lbl_email'), font=config.FONT_BOLD, text_color=config.C_TEXT_SEC).pack(side="left", padx=(0, 36))
        
        btn_mail = ctk.CTkButton(row_mail, text=" Fixitptk@gmail.com", image=icon_mail, compound="left", font=config.FONT_HEADER, 
                               fg_color="transparent", hover_color=config.C_CARD, 
                               text_color=config.C_ACCENT, width=0,
                               command=lambda: webbrowser.open("mailto:Fixitptk@gmail.com"))
        btn_mail.pack(side="left")
        
        self.frames["contacts"] = f_cont

        # 7. ABOUT
        f_about = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        card_ab = InfoCard(f_about, config.T('card_about'))
        card_ab.pack(fill="x", anchor="n")
        
        lbl_ab = ctk.CTkLabel(card_ab, text=config.T('about_text'), font=config.FONT_BODY, justify="left", text_color=config.C_TEXT_MAIN)
        lbl_ab.pack(fill="x", padx=20, pady=20)
        
        self.frames["about"] = f_about
        
        # 8. SUPPORT
        f_supp = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        card_supp = InfoCard(f_supp, config.T('card_support'))
        card_supp.pack(fill="x", anchor="n")
        
        row_usdt = ctk.CTkFrame(card_supp, fg_color="transparent")
        row_usdt.pack(fill="x", padx=20, pady=20)
        
        ctk.CTkLabel(row_usdt, text=config.T('lbl_usdt'), font=config.FONT_BOLD, text_color=config.C_TEXT_SEC).pack(anchor="w", pady=(0, 5))
        
        wallet_addr = "TY6oDgrygzDnziKGkRJPpx3h9erA35q3U6"
        entry_usdt = ctk.CTkEntry(row_usdt, width=300)
        entry_usdt.pack(side="left", fill="x", expand=True, padx=(0, 10))
        entry_usdt.insert(0, wallet_addr)
        entry_usdt.configure(state="readonly")
        
        def copy_usdt():
            self.clipboard_clear()
            self.clipboard_append(wallet_addr)
            messagebox.showinfo("Info", config.T('msg_copied'))

        ctk.CTkButton(row_usdt, text=config.T('btn_copy'), command=copy_usdt, fg_color=config.C_ACCENT, width=100).pack(side="left")

        self.frames["support"] = f_supp

        # 9. LOGS
        f_logs = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        self.txt_log = ctk.CTkTextbox(f_logs, font=("Consolas", 12))
        self.txt_log.pack(fill="both", expand=True)
        self.frames["logs"] = f_logs

    def browse_file(self, t):
        f = filedialog.askopenfilename(filetypes=[("Executable", "*.exe")] if t=='xray' else [("Config", "*.json")])
        if f: self.vars[t].set(f)

    def check_log(self):
        while not log_q.empty():
            msg = log_q.get()
            self.txt_log.insert("end", msg + "\n")
            self.txt_log.see("end")
        self.after(500, self.check_log)

    def save_lang_sidebar(self, value):
        if 'SETTINGS' not in self.cfg: self.cfg['SETTINGS'] = {}
        self.cfg['SETTINGS']['lang'] = value
        config.LANG = value # Update global instantly
        with open(config.CONFIG_FILE, 'w', encoding='utf-8') as f: self.cfg.write(f)
        self.refresh_ui()

    def add_custom_model(self):
        prov = self.combo_add_prov.get()
        mid = self.ent_add_id.get().strip()
        name = self.ent_add_name.get().strip()
        
        if not mid or not name:
            messagebox.showerror("Error", config.T('err_fields'))
            return
            
        config.save_custom_model(prov, mid, name)
        messagebox.showinfo("Success", config.T('msg_model_added'))
        self.update_models()
        self.ent_add_id.delete(0, 'end')
        self.ent_add_name.delete(0, 'end')

    # --- RUNNERS ---
    def run_convert(self, mode_key, base_name='img'):
        threading.Thread(target=logic.worker_dispatcher, args=(mode_key,), kwargs={'base_name': base_name}).start()

    def run_rename_custom(self):
        name = self.ent_rename.get().strip()
        if not name: name = "img"
        self.run_convert('9', base_name=name)

    def start_seo_gen(self):
        ctx = self.txt_ctx.get("1.0", "end").strip()
        with open(config.CONTEXT_FILE, 'w', encoding='utf-8') as f: f.write(ctx)
        
        k_grok = self.ent_grok.get().strip()
        k_anth = self.ent_anth.get().strip()
        k_oai = self.ent_oai.get().strip()
        k_gemini = self.ent_gemini.get().strip()
        prov = self.vars['prov'].get()
        
        key = ""
        if prov == 'grok': key = k_grok
        elif prov == 'anthropic': key = k_anth
        elif prov == 'openai': key = k_oai
        elif prov == 'gemini': key = k_gemini
        
        if not key:
            messagebox.showerror("Error", config.T('err_no_key'))
            return
            
        # VPN Start
        if self.vars['vpn'].get():
            ok, msg = config.vpn_manager.start(self.vars['xray'].get(), self.vars['conf'].get())
            self.vpn_indic.configure(text=f"● {msg}", text_color="#4ade80" if ok else "#f87171")
            if not ok: logging.error(f"VPN Error: {msg}")
        else:
            config.vpn_manager.stop()
            self.vpn_indic.configure(text="● VPN Off", text_color="gray")

        extra = {
            'file': self.combo_files.get(),
            'fmt': self.vars['fmt'].get(),
            'fields': {'title': self.vars['title'].get(), 'desc': self.vars['desc'].get(), 'alt': self.vars['alt'].get()}
        }
        
        # Выбираем модель
        chosen_model_friendly = self.vars['model'].get()
        # Ищем ключ модели по значению, либо берем дефолт
        model_api = ""
        providers_dict = config.load_models().get(prov, {})
        for k, v in providers_dict.items():
            if v == chosen_model_friendly:
                model_api = k
                break
        if not model_api: 
            # Fallback
            if prov=='anthropic': model_api = 'claude-3-5-sonnet-latest'
            elif prov=='grok': model_api = 'grok-2-latest'
            elif prov=='openai': model_api = 'gpt-4o-mini'
            else: model_api = list(config.DEFAULT_MODELS.get(prov, {}).keys())[0] if config.DEFAULT_MODELS.get(prov) else ''

        threading.Thread(target=logic.worker_dispatcher, args=('10',), kwargs={
            'article_ctx': ctx, 'key': key, 'prov': prov, 'model': model_api,
            'config_obj': self.cfg, 'seo_source': self.vars['src'].get(), 'extra': extra
        }, daemon=True).start()
