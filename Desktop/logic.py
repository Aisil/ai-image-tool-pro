import os
import logging
import shutil
import csv
import base64
import requests
from datetime import datetime
from PIL import Image, ImageDraw, ImageFont
import config


# --- LOGIC FUNCTIONS ---
def transliterate_text(text):
    res = []
    for char in text:
        lc = char.lower()
        res.append(config.TRANSLIT_MAP.get(lc, char) if lc in config.TRANSLIT_MAP else char)
    return "".join(res).capitalize() if text and text[0].isupper() else "".join(res)

def rename_files_translit():
    logging.info("Запуск транслитерации...")
    try: files = [f for f in os.listdir(config.INPUT_FOLDER) if any(f.lower().endswith(e) for e in config.IMAGE_EXTENSIONS)]
    except: return
    c = 0
    for fn in files:
        n, e = os.path.splitext(fn)
        new_n = transliterate_text(n) + e
        if fn != new_n:
            try: os.rename(config.INPUT_FOLDER/fn, config.INPUT_FOLDER/new_n); c += 1
            except: pass
    logging.info(f"Успешно переименовано: {c} файлов")

def create_collage(in_f, out_f, base, limit=0):
    logging.info(f"Генерация коллажа '{base}'...")
    try:
        files = sorted([f for f in os.listdir(in_f) if f.lower().endswith(tuple(config.IMAGE_EXTENSIONS))])
        if not files: return False
        imgs = []
        for f in files:
            try:
                with Image.open(in_f/f) as i:
                    if i.mode!='RGB': i=i.convert('RGB')
                    scale = 450/max(i.size)
                    i = i.resize((int(i.width*scale), int(i.height*scale)), Image.Resampling.LANCZOS)
                    imgs.append((i, f))
            except: pass
        if not imgs: return False
        chunks = [imgs[i:i+limit] for i in range(0, len(imgs), limit)] if limit > 0 else [imgs]
        cnt = 1
        for chunk in chunks:
            tw = 1800
            rows, curr, cw = [], [], 0
            for img, name in chunk:
                if cw + img.width > tw: rows.append(curr); curr=[]; cw=0
                curr.append((img, name)); cw += img.width+10
            if curr: rows.append(curr)
            th = sum(max(x[0].height for x in r)+40 for r in rows)+20
            res = Image.new('RGB', (tw, th), 'white')
            draw = ImageDraw.Draw(res)
            try: font = ImageFont.truetype("arial.ttf", 20)
            except: font = ImageFont.load_default()
            y = 10
            for row in rows:
                rh = max(x[0].height for x in row)
                rw = sum(x[0].width for x in row)+10*(len(row)-1)
                x = (tw-rw)//2
                for img, name in row:
                    res.paste(img, (x, y))
                    draw.text((x, y+img.height+5), os.path.splitext(name)[0], fill='black', font=font)
                    x += img.width+10
                y += rh+40
            fname = f"{base}.webp" if len(chunks)==1 else f"{base}_{cnt}.webp"
            res.save(out_f/fname, 'WEBP', quality=90)
            cnt+=1
        logging.info(f"Коллаж сохранен: {fname}")
        return True
    except Exception as e: logging.error(f"Collage Err: {e}"); return False


def gen_metadata(path, ctx, conf, key, model, fields):
    # --- CLOUD API PATH ---
    logging.info(f"AI Запрос ({model})...")
    try:
        with Image.open(path) as i:
            if i.mode!='RGB': i=i.convert('RGB')
            from io import BytesIO; b=BytesIO(); i.save(b,'JPEG',quality=65)
            b64=base64.b64encode(b.getvalue()).decode()
        
        cols = ["File Name"]
        descs = []
        if fields['title']:
            cols.append("Title")
            descs.append("- **Title:** Strict Russian text. Max 60 chars.")
        else: cols.append("IGNORE")
        if fields['desc']:
            cols.append("Description")
            descs.append("- **Description:** Strict Russian text. Max 160 chars.")
        else: cols.append("IGNORE")
        if fields['alt']:
            cols.append("Alt Attribute")
            descs.append("- **Alt Attribute:** Detailed Russian text describing the image content combined with context from the article.")
        else: cols.append("IGNORE")

        cols_str = ";".join([c for c in cols if c != "IGNORE"])
        fields_instr_str = "\n".join(descs)
        
        prompt = f"""You are an SEO expert. Language: Russian.
Task: Analyze the provided image collage and the accompanying article text.
The collage contains multiple images. Below each image is a caption with its filename.
1. Identify each image and read its filename caption accurately.
2. Generate metadata for each image using the visual content and the Article Context.

Article Context:
{ctx[:3000]}...

Output Requirements:
- Output Format: CSV style data.
- Delimiter: semicolon (;).
- One line per image found in the collage.
- Columns: {cols_str}
- Strict Field Rules:
{fields_instr_str}

Return ONLY the CSV data. No introductory text."""
        
        if "gemini" in conf['config_section'].lower():
            # Gemini Payload
            parts = [{"text": prompt}]
            parts.append({"inline_data": {"mime_type": "image/jpeg", "data": b64}})
            payload = {
                "contents": [{"parts": parts}]
            }
            # Remove key from endpoint for safety if in header, but config puts it in URL-param format for Gemini usually
            # But here config uses {model} path param. Requests params can be used or appended to URL.
            # config.py defines endpoint with ?key={api_key}, so we format it.
            # Headers for Gemini are minimal usually, x-goog-api-key can be used too.
            # Our config.py puts key in URL.
        else:
            # Standard OpenAI/Anthropic/Grok Payload
            content = [{"type":"text","text":prompt}]
            if "anthropic" in conf['config_section'].lower(): 
                content.append({"type":"image","source":{"type":"base64","media_type":"image/jpeg","data":b64}})
            else: 
                content.append({"type":"image_url","image_url":{"url":f"data:image/jpeg;base64,{b64}"}})
            
            payload = {"model":model, "max_tokens":4000, "messages":[{"role":"user","content":content}]}

        proxies = config.vpn_manager.get_proxy_dict()
        if proxies: logging.info("Используется VPN туннель.")
        
        # URL construction
        ep = conf['endpoint']
        if "{model}" in ep: ep = ep.replace("{model}", model)
        if "{api_key}" in ep: ep = ep.replace("{api_key}", key)
        
        # Headers construction
        hdrs = conf['headers'].copy()
        for k,v in hdrs.items(): 
            if '{api_key}' in v: hdrs[k] = v.format(api_key=key)

        resp = requests.post(ep, headers=hdrs, json=payload, proxies=proxies, timeout=180)
        if resp.status_code!=200: logging.error(f"API Err: {resp.text}"); return ""
        return conf['response_extractor'](resp)
    except Exception as e: logging.error(f"Req Err: {e}"); return ""

def save_docx(rows, fields, path):
    try:
        import docx
        from docx.shared import Pt, RGBColor
        doc = docx.Document()
        style = doc.styles['Normal']
        style.font.name = 'Arial'
        style.font.size = Pt(11)
        
        for r in rows:
            if not r: continue
            fname = r[0].strip().strip('"')
            p = doc.add_paragraph()
            runner = p.add_run(f"Файл: {fname}")
            runner.bold = True
            runner.font.color.rgb = RGBColor(0, 51, 102)
            
            idx=1
            if fields['title'] and idx<len(r): doc.add_paragraph(f"Title: {r[idx].strip('"')}"); idx+=1
            if fields['desc'] and idx<len(r): doc.add_paragraph(f"Desc: {r[idx].strip('"')}"); idx+=1
            if fields['alt'] and idx<len(r): doc.add_paragraph(f"Alt: {r[idx].strip('"')}"); idx+=1
            doc.add_paragraph("-" * 20)
            
        try: doc.save(path)
        except PermissionError:
            new_p = path.parent / f"{path.stem}_{datetime.now().strftime('%H%M%S')}.docx"
            doc.save(new_p); logging.warning(f"Файл занят. Сохранено как: {new_p.name}")
    except Exception as e: logging.error(f"Docx Err: {e}")

def worker_dispatcher(choice, base_name="", article_ctx="", key="", prov="anthropic", model="", config_obj=None, seo_source="", extra=None):
    if extra is None: extra = {}
    mode = config.PROCESSING_MODES.get(choice)
    if not mode: return

    if mode['type'] == 'process':
        backup = config.OLD_FOLDER/f"bkp_{datetime.now().strftime('%H%M%S')}"; backup.mkdir(exist_ok=True)
        if choice=='8': config.CLAUDE_FOLDER.mkdir(exist_ok=True)
        files = [f for f in os.listdir(config.INPUT_FOLDER) if f.lower().endswith(tuple(config.IMAGE_EXTENSIONS))]
        logging.info(f"Обработка {len(files)} файлов...")
        for f in files:
            try:
                inp = config.INPUT_FOLDER/f
                if choice == '7':
                    with Image.open(inp) as i:
                        i.resize((1920, int(i.height*1920/i.width))).save(config.OUTPUT_FOLDER/f"{os.path.splitext(f)[0]}_desk.jpg", 'JPEG')
                        i.resize((800, int(i.height*800/i.width))).save(config.OUTPUT_FOLDER/f"{os.path.splitext(f)[0]}_mobi.jpg", 'JPEG')
                else:
                    w = mode.get('width', 0)
                    with Image.open(inp) as i:
                        if w and i.width>w: i=i.resize((w, int(i.height*w/i.width)), Image.Resampling.LANCZOS)
                        out = config.CLAUDE_FOLDER if choice=='8' else config.OUTPUT_FOLDER
                        i.save(out/f"{os.path.splitext(f)[0]}.webp", 'WEBP', quality=85)
                shutil.move(str(inp), str(backup/f))
            except Exception as e: logging.error(f"Ошибка {f}: {e}")
        logging.info("Готово.")

    elif mode['type'] == 'rename':
        cnt = 1
        for f in sorted(os.listdir(config.INPUT_FOLDER)):
            if f.lower().endswith(tuple(config.IMAGE_EXTENSIONS)):
                os.rename(config.INPUT_FOLDER/f, config.INPUT_FOLDER/f"{base_name}{cnt}{os.path.splitext(f)[1]}")
                cnt+=1
        logging.info("Переименование завершено.")

    elif mode['type'] == 'translit':
        rename_files_translit()

    elif mode['type'] == 'collage':
        create_collage(config.INPUT_FOLDER, config.OUTPUT_FOLDER, base_name, extra.get('limit', 0))

    elif mode['type'] == 'metadata':
        if seo_source == "in_folder":
            create_collage(config.INPUT_FOLDER, config.OUTPUT_FOLDER, "_temp")
            p = config.OUTPUT_FOLDER/"_temp.webp"
        else: p = config.OUTPUT_FOLDER/extra.get('file', '')
        
        if p and p.exists():
            res = gen_metadata(p, article_ctx, config.AI_PROVIDERS[prov], key, model, extra['fields'])
            if res:
                rows = list(csv.reader(res.splitlines(), delimiter=';'))
                
                header = ["FileName"]
                if extra['fields']['title']: header.append("Title")
                if extra['fields']['desc']: header.append("Description")
                if extra['fields']['alt']: header.append("Alt")

                final_rows = []
                for r in rows:
                    if not r: continue
                    if r[0].lower().strip().startswith('file') or r[0].lower().strip().startswith('файл'): continue
                    
                    fname = r[0].strip()
                    if not fname.lower().endswith(('.png', '.jpg', '.jpeg', '.webp', '.gif')):
                        fname += ".webp"
                    r[0] = fname
                    final_rows.append(r)

                if extra['fmt']=='docx': save_docx(final_rows, extra['fields'], config.SCRIPT_DIR/"metadata.docx")
                else:
                    with open(config.SCRIPT_DIR/"metadata.csv", 'w', newline='', encoding='utf-8') as f:
                        writer = csv.writer(f, delimiter=';')
                        writer.writerow(header)
                        writer.writerows(final_rows)
                logging.info("Метаданные сохранены.")
            if seo_source == "in_folder": os.remove(p)
