TRANSLATIONS = {
    'ru': {
        'app_title': 'AI Image Tool Pro v1.0',
        'sidebar_title': 'AI Image Tool',
        'sidebar_sub': 'Pro v1.0',
        
        # Sidebar Buttons
        'nav_convert': 'Конвертация',
        'nav_seo': 'SEO & AI',
        'nav_tools': 'Инструменты',
        'nav_vpn': 'VPN',
        'nav_settings': 'Настройки',
        'nav_logs': 'Логи',
        'nav_contacts': 'Контакты',
        'nav_about': 'О программе',
        'nav_support': 'Поддержать',
        'vpn_off': '● VPN Выкл',
        'vpn_active': 'VPN Активен',
        'vpn_error': 'Ошибка VPN',

        # Support
        'card_support': 'Поддержать разработчика',
        'lbl_usdt': 'USDT (TRC20):',
        'btn_copy': 'Скопировать',
        'msg_copied': 'Скопировано в буфер обмена!',

        # About
        'card_about': 'О программе AI Image Tool',
        'about_text': """Мощный инструмент для обработки изображений и генерации метаданных с помощью ИИ.
        
Возможности:
• Конвертация и ресайз изображений под разные форматы (Web, Laptop, Mobile).
• Генерация метаданных (Title, Description, Alt) через Claude, Grok, GPT, Gemini.
• Создание коллажей и транслитерация имен файлов.
• Поддержка VPN (XRay/v2ray) для обхода блокировок API.
• Локальная работа и гибкая настройка.""",

        # Contacts
        'card_contacts': 'Контакты разработчика',
        'lbl_telegram': 'Telegram:',
        'lbl_email': 'Email:',

        # SEO Frame
        'card_gen_params': 'Параметры генерации',
        'src_label': 'Источник',
        'src_help': "Откуда брать картинки:\n'in': берет все из папки 'in'.\n'Файл': берет готовый коллаж из папки 'out'.",
        'rb_in_folder': "Авто-коллаж (папка 'in')",
        'rb_select_file': "Файл из 'out'",
        'btn_refresh': "⟳ Обновить список",
        'prov_label': 'Сервис ИИ',
        'prov_help': "Выберите сервис ИИ:\nClaude/Grok/GPT/Gemini: Облачные.",
        'model_label': 'Модель',
        'model_help': "Конкретная версия нейросети.",
        'parts_label': 'Составные части',
        'parts_help': "Какие поля генерировать:\nTitle: Заголовок.\nDescription: Описание.\nAlt: Описание картинки.",
        'fmt_label': 'Формат вывода',
        'fmt_help': "В каком виде сохранить результат:\nCSV: Таблица.\nDOCX: Документ Word.",
        
        'card_context': 'Контекст и запуск',
        'ctx_label': 'Текст статьи (для контекста):',
        'ctx_help': "Вставьте сюда текст статьи для контекста.",
        'btn_run_seo': "🚀 ЗАПУСТИТЬ ГЕНЕРАЦИЮ",

        # Settings
        'card_api': 'API Keys Configuration',
        'key_grok_help': "Ключ от xAI (Grok).",
        'key_anth_help': "Ключ от Anthropic (Claude).",
        'key_oai_help': "Ключ от OpenAI (ChatGPT).",
        'key_gem_help': "Ключ от Google (Gemini).",
        'btn_save': "Сохранить",
        'card_add_model': "Добавить модель вручную",
        'add_prov_label': "Провайдер",
        'add_id_label': "ID Модели (напр. claude-3-opus)",
        'add_name_label': "Отображаемое имя",
        'btn_add': "Добавить",
        'msg_restart': "Настройки сохранены.\nПерезапустите приложение для смены языка.",
        'msg_model_added': "Модель добавлена!",
        'err_no_key': "Нет API ключа",
        'err_fields': "Заполните ID и Имя",

        # VPN
        'card_vpn': 'XRay / v2ray Proxy',
        'cb_use_vpn': "Использовать VPN прокси для запросов",
        'vpn_help': "Включить проксирование через XRay.",
        'path_xray': "Путь к xray.exe:",
        'path_conf': "Путь к config.json:",
        'btn_save_vpn': "Сохранить настройки VPN",

        # Tools
        'card_tools': 'Инструменты',
        'btn_collage': "Сделать коллаж из 'in'",
        'btn_translit': "Транслитерация имен в 'in'",
        'card_rename': "Пакетное переименование",
        'ren_templ_label': "Шаблон имени (например: Photo):",
        'ren_help': "Базовое имя для переименования.",
        'btn_rename': "Переименовать файлы в 'in'",

        # Processing Modes (Logic)
        'mode_1_name': 'Full HD', 'mode_1_info': '1920px • Стандарт для веба',
        'mode_2_name': 'Laptop', 'mode_2_info': '1366px • Для ноутбуков',
        'mode_3_name': 'Desktop', 'mode_3_info': '1000px • Контентные блоки',
        'mode_4_name': 'Tablet', 'mode_4_info': '768px • Планшеты',
        'mode_5_name': 'Mobile', 'mode_5_info': '375px • Мобильные устройства',
        'mode_6_name': 'Original', 'mode_6_info': 'Исходный размер • Только WebP',
        'mode_7_name': 'Headers', 'mode_7_info': '1920px + 800px (Mobile) • JPG',
        'mode_8_name': 'Claude', 'mode_8_info': '640x480 • Экономия токенов AI',
        'mode_9_name': 'Нумерация', 'mode_9_info': 'Переименование: photo1.jpg...',
        'mode_10_name': 'SEO AI', 'mode_10_info': 'Генерация метаданных',
        'mode_11_name': 'Коллаж', 'mode_11_info': 'Склейка всех фото',
        'mode_12_name': 'Транслит', 'mode_12_info': 'Кириллица -> Latin',
        
        # General
        'lang_label': 'Language / Язык (Restart required)',
    },
    'en': {
        'app_title': 'AI Image Tool Pro v1.0',
        'sidebar_title': 'AI Image Tool',
        'sidebar_sub': 'Pro v1.0',
        
        # Sidebar Buttons
        'nav_convert': 'Convert',
        'nav_seo': 'SEO & AI',
        'nav_tools': 'Tools',
        'nav_vpn': 'VPN',
        'nav_settings': 'Settings',
        'nav_logs': 'Logs',
        'nav_contacts': 'Contacts',
        'nav_about': 'About',
        'nav_support': 'Support',
        'vpn_off': '● VPN Off',
        'vpn_active': 'VPN Active',
        'vpn_error': 'VPN Error',

        # Support
        'card_support': 'Support Developer',
        'lbl_usdt': 'USDT (TRC20):',
        'btn_copy': 'Copy',
        'msg_copied': 'Copied to clipboard!',

        # About
        'card_about': 'About AI Image Tool',
        'about_text': """Powerful tool for image processing and AI-powered metadata generation.
        
Features:
• Convert and resize images for various formats (Web, Laptop, Mobile).
• Generate metadata (Title, Description, Alt) using Claude, Grok, GPT, Gemini.
• Create collages and transliterate filenames.
• VPN support (XRay/v2ray) for API access.
• Local processing and flexible configuration.""",

        # Contacts
        'card_contacts': 'Developer Contacts',
        'lbl_telegram': 'Telegram:',
        'lbl_email': 'Email:',

        # SEO Frame
        'card_gen_params': 'Generation Parameters',
        'src_label': 'Source',
        'src_help': "Source of images:\n'in': takes all from 'in' folder.\n'File': takes existing collage from 'out'.",
        'rb_in_folder': "Auto-Collage ('in' folder)",
        'rb_select_file': "File from 'out'",
        'btn_refresh': "⟳ Refresh List",
        'prov_label': 'AI Provider',
        'prov_help': "Choose AI Service:\nClaude/Grok/GPT/Gemini: Cloud based.",
        'model_label': 'Model',
        'model_help': "Specific neural network version.",
        'parts_label': 'Components',
        'parts_help': "Fields to generate:\nTitle: Header.\nDescription: Summary.\nAlt: Image description.",
        'fmt_label': 'Output Format',
        'fmt_help': "Result format:\nCSV: Spreadsheet.\nDOCX: Word Document.",
        
        'card_context': 'Context & Run',
        'ctx_label': 'Article Text (Context):',
        'ctx_help': "Paste article text here for better context.",
        'btn_run_seo': "🚀 START GENERATION",

        # Settings
        'card_api': 'API Keys Configuration',
        'key_grok_help': "Key for xAI (Grok).",
        'key_anth_help': "Key for Anthropic (Claude).",
        'key_oai_help': "Key for OpenAI (ChatGPT).",
        'key_gem_help': "Key for Google (Gemini).",
        'btn_save': "Save",
        'card_add_model': "Add Custom Model manually",
        'add_prov_label': "Provider",
        'add_id_label': "Model ID (e.g. claude-3-opus)",
        'add_name_label': "Display Name",
        'btn_add': "Add",
        'msg_restart': "Settings saved.\nRestart app to apply language changes.",
        'msg_model_added': "Model added!",
        'err_no_key': "No API Key",
        'err_fields': "Fill ID and Name",

        # VPN
        'card_vpn': 'XRay / v2ray Proxy',
        'cb_use_vpn': "Use VPN proxy for requests",
        'vpn_help': "Enable proxying via XRay.",
        'path_xray': "Path to xray.exe:",
        'path_conf': "Path to config.json:",
        'btn_save_vpn': "Save VPN Settings",

        # Tools
        'card_tools': 'Tools',
        'btn_collage': "Create collage from 'in'",
        'btn_translit': "Transliterate names in 'in'",
        'card_rename': "Batch Rename",
        'ren_templ_label': "Name Template (e.g. Photo):",
        'ren_help': "Base name for renaming.",
        'btn_rename': "Rename files in 'in'",

        # Processing Modes
        'mode_1_name': 'Full HD', 'mode_1_info': '1920px • Web Standard',
        'mode_2_name': 'Laptop', 'mode_2_info': '1366px • For Laptops',
        'mode_3_name': 'Desktop', 'mode_3_info': '1000px • Content Blocks',
        'mode_4_name': 'Tablet', 'mode_4_info': '768px • Tablets',
        'mode_5_name': 'Mobile', 'mode_5_info': '375px • Mobile Devices',
        'mode_6_name': 'Original', 'mode_6_info': 'Original Size • WebP only',
        'mode_7_name': 'Headers', 'mode_7_info': '1920px + 800px (Mobile) • JPG',
        'mode_8_name': 'Claude', 'mode_8_info': '640x480 • Save AI tokens',
        'mode_9_name': 'Numbering', 'mode_9_info': 'Rename: photo1.jpg...',
        'mode_10_name': 'SEO AI', 'mode_10_info': 'Generate Meta Tags',
        'mode_11_name': 'Collage', 'mode_11_info': 'Merge all photos',
        'mode_12_name': 'Translit', 'mode_12_info': 'Cyrillic -> Latin',
        
        # General
        'lang_label': 'Language / Язык (Restart required)',
    }
}
