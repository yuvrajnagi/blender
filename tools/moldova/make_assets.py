"""Prepare the flags and the bright interface preset from local source files."""
from pathlib import Path
import io
import sys
import xml.etree.ElementTree as ET

import cairosvg
import numpy as np
from PIL import Image

root = Path(__file__).resolve().parents[2]
template = root / "scripts/startup/bl_app_templates_system/Moldova"
theme = root / "scripts/presets/interface_theme/Moldova.xml"
width, height, count = 768, 384, 32
source = np.array(Image.open(io.BytesIO(cairosvg.svg2png(
    url=sys.argv[1], output_width=width, output_height=height))).convert("RGB"))
y, x = np.mgrid[:height, :width]
wave_x = x / width * 2.4 * np.pi
wave_y = y / height * 1.6
frames = []
for index in range(count):
    phase = index * 2 * np.pi / count
    angle = wave_x + wave_y - phase
    sx = np.clip(x + 15 * np.sin(angle), 0, width - 1)
    sy = np.clip(y + 19 * np.sin(angle - 0.7), 0, height - 1)
    ix, iy = sx.astype(int), sy.astype(int)
    jx, jy = np.minimum(ix + 1, width - 1), np.minimum(iy + 1, height - 1)
    dx, dy = (sx - ix)[:, :, None], (sy - iy)[:, :, None]
    upper = source[iy, ix] * (1 - dx) + source[iy, jx] * dx
    lower = source[jy, ix] * (1 - dx) + source[jy, jx] * dx
    lighting = 0.94 + 0.12 * np.cos(angle) + 0.03 * np.cos(2 * angle)
    light = (upper * (1 - dy) + lower * dy) * lighting[:, :, None]
    light += np.maximum(lighting[:, :, None] - 0.92, 0) * 95
    frames.append(Image.fromarray(light.clip(0, 255).astype("uint8")))

gif = template / "Flag of Moldova.gif"
frames[0].save(gif, save_all=True, append_images=frames[1:], loop=0, duration=80)
# Blender reads the exact GIF frames from a single texture.
atlas = Image.new("RGB", (width * 4, height * 8))
with Image.open(gif) as animation:
    for index in range(count):
        animation.seek(index)
        atlas.paste(animation.convert("RGB"), (index % 4 * width, index // 4 * height))
atlas.save(template / "flag_frames.png", optimize=True)
Image.fromarray(source).save(template / "flag.png", optimize=True)

tree = ET.parse(sys.argv[2])
interface = tree.find(".//ThemeUserInterface")
interface.attrib.update(
    icon_saturation="1", widget_text_cursor="#d20036", widget_emboss="#00164630",
    editor_outline="#142b63", panel_roundness="0.45", icon_scene="#164faf",
    icon_collection="#b66a03", icon_object="#c41848", icon_object_data="#245cc0",
    icon_modifier="#215fc7", icon_shading="#bd2550", icon_folder="#b57400",
)
for widget in interface.iter("ThemeWidgetColors"):
    widget.attrib.update(outline="#9eadd0ff", inner_sel="#154bb6ff",
                         text="#132c63", text_sel="#fff5c0", item="#1852bfff")
for group in ("wcol_regular", "wcol_tool", "wcol_toolbar_item", "wcol_radio",
              "wcol_text", "wcol_option", "wcol_toggle", "wcol_num",
              "wcol_numslider", "wcol_box", "wcol_menu", "wcol_pulldown",
              "wcol_menu_back", "wcol_menu_item", "wcol_tooltip", "wcol_scroll", "wcol_list_item"):
    node = interface.find(f"{group}/ThemeWidgetColors")
    if node is not None:
        node.set("inner", {
            "wcol_tool": "#ffe26bff", "wcol_toolbar_item": "#e3edffff",
            "wcol_toggle": "#ffde65ff", "wcol_box": "#e3ecffef",
            "wcol_menu_back": "#fff2c4fa", "wcol_tooltip": "#fff2c4fa", "wcol_menu_item": "#fff2c4fa",
            "wcol_scroll": "#b5c7eeff", "wcol_list_item": "#e8efffff",
        }.get(group, "#fff5d6ff"))
for area in tree.iter("ThemeSpaceGeneric"):
    area.attrib.update(back="#e9f0ff", title="#142f68", text="#172f69",
                       text_hi="#ae143c", header="#ffda59", header_text="#142f68",
                       header_text_hi="#a41437", button="#e7effff0",
                       button_title="#132e66", button_text="#132e66",
                       button_text_hi="#aa173c", navigation_bar="#ffdf68ff",
                       execution_buts="#e3ecffff", tab_active="#ffdf65ff",
                       tab_inactive="#cbdaf7ff", tab_back="#183866ff",
                       tab_outline="#8da4d0ff")
for area in tree.iter("ThemeSpaceGradient"):
    area.attrib.update(title="#132c63", text="#132c63", text_hi="#a41437",
                       header="#ffda59", header_text="#132c63", header_text_hi="#a41437",
                       tab_active="#ffdf65ff", tab_inactive="#cbdaf7ff")
for panel in tree.iter("ThemePanelColors"):
    panel.attrib.update(header="#ffdc61f6", back="#f3f6fff5", sub_back="#dbe7fcf2")
for window in tree.iter("ThemeView3D"):
    window.attrib.update(object_active="#ffc600", object_selected="#ff6e19",
                         grid="#e8eef852", wire="#153b84")
for timeline in tree.iter("ThemeDopeSheet"):
    timeline.attrib.update(frame_current="#ce1747", time_scrub_background="#fff0b8")
ET.indent(tree, space="  ")
tree.write(theme, encoding="utf-8", xml_declaration=False)
