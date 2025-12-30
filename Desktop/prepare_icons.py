from PIL import Image
import os
import shutil

src = "icon.ico"
sizes = [16, 48, 128]
dirs = ["Plugin for google browser", "Plugin for mozilla browser"]

if not os.path.exists(src):
    print("Error: icon.ico not found")
    exit(1)

try:
    img = Image.open(src)
    # Ensure RGBA
    if img.mode != 'RGBA':
        img = img.convert('RGBA')
        
    for d in dirs:
        if not os.path.exists(d):
            os.makedirs(d)
        
        for s in sizes:
            # High quality resize
            resized = img.resize((s, s), Image.Resampling.LANCZOS)
            out_path = os.path.join(d, f"icon{s}.png")
            resized.save(out_path, "PNG")
            print(f"Saved {out_path}")
            
except Exception as e:
    print(f"Error processing icon: {e}")
