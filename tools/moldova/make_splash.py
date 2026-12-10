"""Composite the rendered diorama over a frame of the flag for the splash."""
from pathlib import Path
import sys

from PIL import Image, ImageFilter

root = Path(__file__).resolve().parents[2]
art = root / "scripts/startup/bl_app_templates_system/Moldova"
diorama = Image.open(sys.argv[1]).convert("RGBA")
flag = Image.open(art / "Flag of Moldova.gif")
flag.seek(12)
cloth = flag.convert("RGB").resize(diorama.size, Image.Resampling.LANCZOS)
cloth = cloth.filter(ImageFilter.GaussianBlur(5))
background = Image.blend(cloth, Image.new("RGB", cloth.size, "#182e56"), .47)
background.paste(diorama, mask=diorama.getchannel("A"))
background.save(art / "splash.png", optimize=True)
