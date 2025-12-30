import os
import sys
import json
import subprocess
import atexit
from pathlib import Path
import translations
import configparser

# --- ДИЗАЙН КОНФИГУРАЦИЯ (INDIGO THEME) ---
C_BG_MAIN = "#09090b"
C_SIDEBAR = "#101012"
C_CARD = "#18181b"
C_ACCENT = "#4f46e5"
C_ACCENT_HOVER = "#4338ca"
C_TEXT_MAIN = "#ffffff"
C_TEXT_SEC = "#a1a1aa"
C_BORDER = "#27272a"
C_TOOLTIP_BG = "#27272a"
C_TOOLTIP_FG = "#e4e4e7"

FONT_LOGO = ("Segoe UI", 22, "bold")
FONT_HEADER = ("Segoe UI", 16, "bold")
FONT_BODY = ("Segoe UI", 13)
FONT_SMALL = ("Segoe UI", 11)
FONT_BOLD = ("Segoe UI", 13, "bold")

# --- LANGUAGE SETUP ---
LANG = 'ru'
def load_lang():
    global LANG
    cfg = configparser.ConfigParser()
    try: cfg.read(SCRIPT_DIR / "config.ini", encoding='utf-8')
    except: pass
    if 'SETTINGS' in cfg and 'lang' in cfg['SETTINGS']:
        LANG = cfg['SETTINGS']['lang']

def T(key):
    return translations.TRANSLATIONS.get(LANG, {}).get(key, translations.TRANSLATIONS['ru'].get(key, key))

# --- ПУТИ И КОНСТАНТЫ ---
if getattr(sys, 'frozen', False):
    SCRIPT_DIR = Path(os.path.dirname(sys.executable))
else:
    SCRIPT_DIR = Path(os.path.dirname(os.path.abspath(__file__)))

INPUT_FOLDER = SCRIPT_DIR / "in"
OUTPUT_FOLDER = SCRIPT_DIR / "out"
CLAUDE_FOLDER = OUTPUT_FOLDER / "claude"
OLD_FOLDER = SCRIPT_DIR / "old"
LOG_FILE = SCRIPT_DIR / "convert_log.txt"
CONFIG_FILE = SCRIPT_DIR / "config.ini"
CONTEXT_FILE = SCRIPT_DIR / "last_context.txt"
IMAGE_EXTENSIONS = {'.png', '.jpg', '.jpeg', '.gif', '.bmp', '.webp', '.tiff', '.tif'}
FIXED_COLLAGE_NAME = "ai_collage"

# --- DATA STRUCTURES ---
PROCESSING_MODES = {
    '1': {'type': 'process', 'width': 1920, 'name': 'mode_1_name', 'info': 'mode_1_info'},
    '2': {'type': 'process', 'width': 1366, 'name': 'mode_2_name', 'info': 'mode_2_info'},
    '3': {'type': 'process', 'width': 1000, 'name': 'mode_3_name', 'info': 'mode_3_info'},
    '4': {'type': 'process', 'width': 768, 'name': 'mode_4_name', 'info': 'mode_4_info'},
    '5': {'type': 'process', 'width': 375, 'name': 'mode_5_name', 'info': 'mode_5_info'},
    '6': {'type': 'process', 'width': 0, 'name': 'mode_6_name', 'info': 'mode_6_info'},
    '7': {'type': 'process', 'name': 'mode_7_name', 'info': 'mode_7_info'},
    '8': {'type': 'process', 'width': 640, 'height': 480, 'name': 'mode_8_name', 'info': 'mode_8_info', 'subfolder': 'claude'},
    '9': {'type': 'rename', 'name': 'mode_9_name', 'info': 'mode_9_info'},
    '10': {'type': 'metadata', 'name': 'mode_10_name', 'info': 'mode_10_info'},
    '11': {'type': 'collage', 'name': 'mode_11_name', 'info': 'mode_11_info'},
    '12': {'type': 'translit', 'name': 'mode_12_name', 'info': 'mode_12_info'}
}

AI_PROVIDERS = {
    'grok': {
        'name': 'Grok (xAI)', 
        'config_section': 'MODELS_GROK', 
        'endpoint': 'https://api.x.ai/v1/chat/completions', 
        'headers': {'Authorization': 'Bearer {api_key}', 'Content-Type': 'application/json'}, 
        'response_extractor': lambda r: r.json().get('choices', [{}])[0].get('message', {}).get('content', '').strip()
    },
    'anthropic': {
        'name': 'Claude (Anthropic)', 
        'config_section': 'MODELS_ANTHROPIC', 
        'endpoint': 'https://api.anthropic.com/v1/messages', 
        'headers': {'x-api-key': '{api_key}', 'anthropic-version': '2023-06-01', 'Content-Type': 'application/json'}, 
        'response_extractor': lambda r: r.json().get('content', [{}])[0].get('text', '').strip()
    },
    'openai': {
        'name': 'ChatGPT (OpenAI)',
        'config_section': 'MODELS_OPENAI',
        'endpoint': 'https://api.openai.com/v1/chat/completions',
        'headers': {'Authorization': 'Bearer {api_key}', 'Content-Type': 'application/json'},
        'response_extractor': lambda r: r.json().get('choices', [{}])[0].get('message', {}).get('content', '').strip()
    },
    'gemini': {
        'name': 'Gemini (Google)',
        'config_section': 'MODELS_GEMINI',
        'endpoint': 'https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}',
        'headers': {'Content-Type': 'application/json'},
        'response_extractor': lambda r: r.json().get('candidates', [{}])[0].get('content', {}).get('parts', [{}])[0].get('text', '').strip()
    }
}

DEFAULT_MODELS = {
    'anthropic': {
        'claude-3-5-sonnet-latest': 'Claude 3.5 Sonnet (Balanced) [$3/$15]',
        'claude-3-5-haiku-latest': 'Claude 3.5 Haiku (Fast) [$1/$5]',
        'claude-3-opus-20240229': 'Claude 3 Opus (Powerful) [$15/$75]'
    },
    'grok': {
        'grok-2-latest': 'Grok 2 (Reasoning)',
        'grok-2-mini': 'Grok 2 Mini (Fast)',
        'grok-beta': 'Grok Beta (Legacy)'
    },
    'openai': {
        'gpt-4o': 'GPT-4o (Omni) [$2.5/$10]',
        'gpt-4o-mini': 'GPT-4o Mini (Fast) [$0.15/$0.6]',
        'o1': 'o1 (Reasoning) [$15/$60]',
        'o1-mini': 'o1 Mini (Reasoning Fast) [$3/$12]'
    },
    'gemini': {
        'gemini-1.5-pro': 'Gemini 1.5 Pro (Powerful)',
        'gemini-1.5-flash': 'Gemini 1.5 Flash (Fast)',
        'gemini-2.0-flash-exp': 'Gemini 2.0 Flash Exp (New)'
    }
}

MODELS_FILE = SCRIPT_DIR / "models.json"

def load_models():
    # Deep copy to avoid mutating defaults
    models = {k: v.copy() for k, v in DEFAULT_MODELS.items()}
    if MODELS_FILE.exists():
        try:
            with open(MODELS_FILE, 'r', encoding='utf-8') as f:
                custom = json.load(f)
                for prov, mods in custom.items():
                    if prov in models:
                        models[prov].update(mods)
                    else:
                        models[prov] = mods
        except Exception:
            pass
    return models

def save_custom_model(provider, model_id, name):
    custom = {}
    if MODELS_FILE.exists():
        try:
            with open(MODELS_FILE, 'r', encoding='utf-8') as f:
                custom = json.load(f)
        except: pass
    
    if provider not in custom: custom[provider] = {}
    custom[provider][model_id] = name
    
    with open(MODELS_FILE, 'w', encoding='utf-8') as f:
        json.dump(custom, f, ensure_ascii=False, indent=2)

TRANSLIT_MAP = {
    'а': 'a', 'б': 'b', 'в': 'v', 'г': 'g', 'д': 'd', 'е': 'e', 'ё': 'yo', 'ж': 'zh', 'з': 'z', 'и': 'i', 'й': 'y', 
    'к': 'k', 'л': 'l', 'м': 'm', 'н': 'n', 'о': 'o', 'п': 'p', 'р': 'r', 'с': 's', 'т': 't', 'у': 'u', 'ф': 'f', 
    'х': 'kh', 'ц': 'ts', 'ч': 'ch', 'ш': 'sh', 'щ': 'shch', 'ъ': '', 'ы': 'y', 'ь': '', 'э': 'e', 'ю': 'yu', 
    'я': 'ya', ' ': '_', '—': '-', '–': '-'
}

# --- VPN MANAGER ---
class VPNManager:
    def __init__(self):
        self.process = None
        self.proxy_port = 10808
        self.is_running = False

    def parse_port_from_config(self, config_path):
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                conf = json.load(f)
                for inbound in conf.get('inbounds', []):
                    if inbound.get('protocol') == 'socks': return inbound.get('port', 10808)
        except: pass
        return 10808

    def start(self, exe, conf):
        if self.is_running: return True, "VPN уже активен"
        if not exe or not os.path.exists(exe): return False, "Нет xray.exe"
        if not conf or not os.path.exists(conf): return False, "Нет конфига"
        try:
            self.proxy_port = self.parse_port_from_config(conf)
            si = subprocess.STARTUPINFO()
            si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
            self.process = subprocess.Popen([exe, "-config", conf], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, startupinfo=si)
            self.is_running = True
            return True, f"VPN Active (:{self.proxy_port})"
        except Exception as e: return False, str(e)

    def stop(self):
        if self.process:
            try: self.process.terminate()
            except: pass
            self.process = None
        self.is_running = False

    def get_proxy_dict(self):
        if self.is_running:
            p = f'socks5://127.0.0.1:{self.proxy_port}'
            return {'http': p, 'https': p}
        return None

vpn_manager = VPNManager()
atexit.register(vpn_manager.stop)

load_lang()
