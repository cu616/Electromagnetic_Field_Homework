# -*- coding: utf-8 -*-
"""
按主模型几何（BuildV2.java，间距方案 A、Z 面口字型）重画布局示意插图：
  结果/图1_极板布局.png     —— 三个面的正视图（X+ / Y+ / Z+）
  结果/图1_俯视图XY.png     —— XY 截面（z = 0）
  结果/图2_侧视图XZ.png     —— XZ 截面（y = 19.415，过 Z 注入板中心）
坐标：原点在 TM 中心，X/Y 水平、Z 竖直；单位 mm。
用法：python draw_layout.py
"""
import os
from PIL import Image, ImageDraw, ImageFont

WS = r"J:\Jzhuomian\work\大三\电磁场\电磁场小组作业"
OUT = os.path.join(WS, "结果")

FONT = r"C:\Windows\Fonts\msyh.ttc"
FONT_B = r"C:\Windows\Fonts\msyhbd.ttc"


def font(size, bold=False):
    return ImageFont.truetype(FONT_B if bold else FONT, size)


C_SENSE = ((191, 225, 251), (46, 111, 191))      # 感应极板：浅蓝 / 深蓝边
C_INJ = ((189, 240, 203), (46, 158, 85))         # 注入极板：浅绿 / 深绿边
C_TM = ((251, 221, 226), (192, 57, 43))
C_PANEL = (255, 255, 255)
C_LINE = (120, 120, 120)
C_FRAME = (240, 240, 240)


def draw_face(d, cx, cy, S, items, panel=50.0):
    """面视图：items = [(编号, x_mm, y_mm, w_mm, h_mm, 'sense'|'inj'), ...]，轴为 (横, 纵)。"""
    d.rectangle([cx - panel / 2 * S, cy - panel / 2 * S, cx + panel / 2 * S, cy + panel / 2 * S],
                fill=C_PANEL, outline=C_LINE, width=2)
    for num, x, y, w, h, kind in items:
        fill, edge = C_SENSE if kind == "sense" else C_INJ
        x0, x1 = cx + (x - w / 2) * S, cx + (x + w / 2) * S
        y0, y1 = cy - (y - h / 2) * S, cy - (y + h / 2) * S
        d.rectangle([x0, min(y0, y1), x1, max(y0, y1)], fill=fill, outline=edge, width=2)
        f = font(22)
        tw = d.textlength(num, font=f)
        d.text(((x0 + x1) / 2 - tw / 2, (y0 + y1) / 2 - 13), num, fill=(20, 40, 80), font=f)


def fig_faces():
    W, H = 1400, 480
    img = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(img)
    d.text((70, 16), "敏感探头极板布局（三个面的正视图，单位 mm；蓝=感应极板，绿=注入极板）",
           fill=(20, 20, 20), font=font(23))
    S = 6.0
    cy = 230
    # X+ 面：(横, 纵) = (Y, Z)
    items = [("1", 10.48, 0, 16.96, 48, "sense"), ("2", -10.48, 0, 16.96, 48, "sense")]
    draw_face(d, 240, cy, S, items)
    d.text((110, 396), "X+ 面（纵=Z，横=Y）", fill=(20, 20, 20), font=font(17))
    # Y+ 面：(横, 纵) = (X, Z)
    items = [("7", 0, 15.0, 48, 12.83, "sense"), ("5", 0, 0, 48, 9.17, "inj"),
             ("8", 0, -15.0, 48, 12.83, "sense")]
    draw_face(d, 700, cy, S, items)
    d.text((570, 396), "Y+ 面（纵=Z，横=X）", fill=(20, 20, 20), font=font(17))
    # Z+ 面（口字型）：(横, 纵) = (X, Y)
    items = [("11", 18.585, 0, 12.83, 48, "sense"), ("12", -18.585, 0, 12.83, 48, "sense"),
             ("15", 0, 19.415, 18, 9.17, "inj"), ("16", 0, -19.415, 18, 9.17, "inj")]
    draw_face(d, 1160, cy, S, items)
    d.text((1010, 396), "Z+ 面（纵=Y，横=X；“口”字型）", fill=(20, 20, 20), font=font(17))
    p = os.path.join(OUT, "图1_极板布局.png")
    img.save(p)
    print("saved", p, img.size)


def fig_section(name, caption, plates, S=5.0, box=(76.4, 74.4)):
    """截面图：plates = [(编号, x_mm, z_mm, w_mm, h_mm, 'sense'|'inj'), ...]（横 X，纵 Z/Y）。"""
    W, H = 760, 540
    img = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(img)
    cx, cy = 380, 248
    # 内腔壁（框架内壁）
    d.rectangle([cx - box[0] / 2 * S, cy - box[1] / 2 * S, cx + box[0] / 2 * S, cy + box[1] / 2 * S],
                fill=C_FRAME, outline=(90, 90, 90), width=3)
    # TM
    d.rectangle([cx - 25 * S, cy - 25 * S, cx + 25 * S, cy + 25 * S], fill=C_TM[0], outline=C_TM[1], width=3)
    f = font(24)
    tw = d.textlength("TM", font=f)
    d.text((cx - tw / 2, cy - 15), "TM", fill=C_TM[1], font=f)
    for num, x, y, w, h, kind in plates:
        fill, edge = C_SENSE if kind == "sense" else C_INJ
        x0, x1 = cx + (x - w / 2) * S, cx + (x + w / 2) * S
        y0, y1 = cy - (y - h / 2) * S, cy - (y + h / 2) * S
        d.rectangle([x0, min(y0, y1), x1, max(y0, y1)], fill=fill, outline=edge, width=2)
        f2 = font(18)
        tw = d.textlength(num, font=f2)
        d.text(((x0 + x1) / 2 - tw / 2, (y0 + y1) / 2 - 11), num, fill=(20, 40, 80), font=f2)
    d.text((40, H - 52), caption, fill=(20, 20, 20), font=font(18))
    p = os.path.join(OUT, name)
    img.save(p)
    print("saved", p, img.size)


def fig_top():
    # XY 截面（z = 0）：X 面 4 块感应 + Y 面注入 5、6；TM
    plates = [
        ("1", 33.1, 10.48, 6.2, 16.96, "sense"), ("2", 33.1, -10.48, 6.2, 16.96, "sense"),
        ("3", -33.1, 10.48, 6.2, 16.96, "sense"), ("4", -33.1, -10.48, 6.2, 16.96, "sense"),
        ("5", 0, 32.1, 48, 6.2, "inj"), ("6", 0, -32.1, 48, 6.2, "inj"),
    ]
    # 注意：本函数坐标 (横=X, 纵=Y)；用 box=(76.4, 74.4)
    fig_section("图1_俯视图XY.png", "俯视图（XY 截面，z = 0；Z 向极板未显示；单位 mm）", plates, box=(76.4, 74.4))


def fig_side():
    # XZ 截面（y = 19.415）：Z 面：11/12/15（上）、13/14/17（下）；TM
    plates = [
        ("11", 18.585, 32.1, 12.83, 6.2, "sense"), ("12", -18.585, 32.1, 12.83, 6.2, "sense"),
        ("15", 0, 32.1, 18, 6.2, "inj"),
        ("13", 18.585, -32.1, 12.83, 6.2, "sense"), ("14", -18.585, -32.1, 12.83, 6.2, "sense"),
        ("17", 0, -32.1, 18, 6.2, "inj"),
    ]
    fig_section("图2_侧视图XZ.png", "侧视图（XZ 截面，y = 19.415，过 Z 注入板中心；Y 向极板未显示；单位 mm）",
                plates, box=(76.4, 74.4))


if __name__ == "__main__":
    fig_faces()
    fig_top()
    fig_side()
