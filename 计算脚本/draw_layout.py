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

WS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(WS, "结果")

FONT = r"C:\Windows\Fonts\msyh.ttc"
FONT_B = r"C:\Windows\Fonts\msyhbd.ttc"


def font(size, bold=False):
    return ImageFont.truetype(FONT_B if bold else FONT, size)


C_SENSE = ((191, 225, 251), (46, 111, 191))      # 感应极板：浅蓝 / 深蓝边
C_INJ = ((189, 240, 203), (46, 158, 85))         # 注入极板：浅绿 / 深绿边
C_TM = ((251, 221, 226), (192, 57, 43))
C_SUP = ((232, 230, 155), (156, 150, 50))        # 支撑板：黄绿
C_WALL = ((195, 195, 195), (90, 90, 90))         # 外框壁
C_PANEL = (255, 255, 255)
C_LINE = (120, 120, 120)
C_FRAME = (242, 244, 247)


def dashed_rect(d, box, color=(30, 150, 80), width=2, dash=10, gap=6):
    x0,y0,x1,y1=box
    for xx in range(int(x0),int(x1),dash+gap): d.line([(xx,y0),(min(xx+dash,x1),y0)],fill=color,width=width)
    for xx in range(int(x0),int(x1),dash+gap): d.line([(xx,y1),(min(xx+dash,x1),y1)],fill=color,width=width)
    for yy in range(int(y0),int(y1),dash+gap): d.line([(x0,yy),(x0,min(yy+dash,y1))],fill=color,width=width)
    for yy in range(int(y0),int(y1),dash+gap): d.line([(x1,yy),(x1,min(yy+dash,y1))],fill=color,width=width)

def draw_face(d, cx, cy, S, items, panel=50.0):
    """面视图：items = [(编号, x_mm, y_mm, w_mm, h_mm, 'sense'|'inj'), ...]，轴为 (横, 纵)。"""
    d.rectangle([cx - panel / 2 * S, cy - panel / 2 * S, cx + panel / 2 * S, cy + panel / 2 * S],
                fill=C_PANEL, outline=C_LINE, width=2)
    dashed_rect(d, [cx - 24*S, cy - 24*S, cx + 24*S, cy + 24*S])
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
    d.text((70, 16), "敏感探头 A48 极板布局（三个面的正视图，单位 mm；蓝=感应，绿=注入；虚线=48×48 上限）",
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
    items = [("11", 17.585, 0, 12.83, 48, "sense"), ("12", -17.585, 0, 12.83, 48, "sense"),
             ("15", 0, 19.415, 18, 9.17, "inj"), ("16", 0, -19.415, 18, 9.17, "inj")]
    draw_face(d, 1160, cy, S, items)
    d.text((1010, 396), "Z+ 面（纵=Y，横=X；“口”字型）", fill=(20, 20, 20), font=font(17))
    p = os.path.join(OUT, "图1_极板布局.png")
    img.save(p)
    print("saved", p, img.size)


def fig_section(name, caption, plates, supports=None, S=5.0, box=(76.4, 74.4)):
    """截面图：plates = [(编号, x_mm, z_mm, w_mm, h_mm, 'sense'|'inj'), ...]（横 X，纵 Z/Y）。"""
    W, H = 760, 540
    img = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(img)
    cx, cy = 380, 248
    # 外框架壁（2 mm）
    d.rectangle([cx - (box[0] / 2 + 2) * S, cy - (box[1] / 2 + 2) * S,
                 cx + (box[0] / 2 + 2) * S, cy + (box[1] / 2 + 2) * S],
                fill=C_WALL[0], outline=C_WALL[1], width=2)
    # 内腔壁（框架内壁）
    d.rectangle([cx - box[0] / 2 * S, cy - box[1] / 2 * S, cx + box[0] / 2 * S, cy + box[1] / 2 * S],
                fill=C_FRAME, outline=(90, 90, 90), width=2)
    # 支撑板（2 mm, εr=2.1）
    for x, y, w, h in (supports or []):
        x0, x1 = cx + (x - w / 2) * S, cx + (x + w / 2) * S
        y0, y1 = cy - (y - h / 2) * S, cy - (y + h / 2) * S
        d.rectangle([x0, min(y0, y1), x1, max(y0, y1)], fill=C_SUP[0], outline=C_SUP[1], width=1)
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
    d.text((28, H - 48), caption, fill=(20, 20, 20), font=font(17))
    p = os.path.join(OUT, name)
    img.save(p)
    print("saved", p, img.size)


def fig_top():
    # XY 截面（z = 0）：X 面 4 块感应 + Y 面注入 5、6；支撑板 + 外框；TM
    plates = [
        ("1", 33.1, 10.48, 6.2, 16.96, "sense"), ("2", 33.1, -10.48, 6.2, 16.96, "sense"),
        ("3", -33.1, 10.48, 6.2, 16.96, "sense"), ("4", -33.1, -10.48, 6.2, 16.96, "sense"),
        ("5", 0, 32.1, 48, 6.2, "inj"), ("6", 0, -32.1, 48, 6.2, "inj"),
    ]
    supports = [
        (37.2, 0, 2.0, 50.0), (-37.2, 0, 2.0, 50.0),
        (0, 36.2, 50.0, 2.0), (0, -36.2, 50.0, 2.0),
    ]
    fig_section("图1_俯视图XY.png", "俯视图（XY 截面，z=0；黄=2 mm 支撑板，灰=2 mm 外框；单位 mm）",
                plates, supports=supports, box=(76.4, 74.4))


def fig_side():
    # XZ 截面（y = 19.415）：Z 面 11/12/15（上）、13/14/17（下）；X± 支撑板（y∈[-25,25]）与 Z± 支撑板；TM
    plates = [
        ("11", 17.585, 32.1, 12.83, 6.2, "sense"), ("12", -17.585, 32.1, 12.83, 6.2, "sense"),
        ("15", 0, 32.1, 18, 6.2, "inj"),
        ("13", 17.585, -32.1, 12.83, 6.2, "sense"), ("14", -17.585, -32.1, 12.83, 6.2, "sense"),
        ("17", 0, -32.1, 18, 6.2, "inj"),
    ]
    supports = [
        (37.2, 0, 2.0, 50.0), (-37.2, 0, 2.0, 50.0),
        (0, 36.2, 50.0, 2.0), (0, -36.2, 50.0, 2.0),
    ]
    fig_section("图2_侧视图XZ.png", "侧视图（XZ 截面，y=19.415，过 Z 注入板中心；黄=支撑板，灰=外框；mm）",
                plates, supports=supports, box=(76.4, 74.4))


def fig_layer_order():
    """重画 说明B_截面层序图.png，修正旧图中 '25+5+6.2+2+2=38.2' 的算术笔误。"""
    W, H = 1480, 820
    img = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(img)

    def draw_band(y0, title, formula, layers):
        d.text((52, y0), title, fill=(20, 20, 20), font=font(28, bold=True))
        d.text((52, y0 + 40), formula, fill=(70, 75, 85), font=font(21))
        bx, by, bw, bh = 52, y0 + 82, 1376, 146
        n = len(layers)
        cw = bw / n
        for idx, (top_txt, sub_txt, bot_txt, fill_c, txt_c) in enumerate(layers):
            x0 = bx + idx * cw
            x1 = bx + (idx + 1) * cw
            d.rectangle([x0, by, x1, by + bh], fill=fill_c, outline=(70, 75, 85), width=2)
            f1 = font(21, bold=True)
            f2 = font(18)
            f3 = font(20, bold=True)
            cx = (x0 + x1) / 2
            if sub_txt:
                tw1 = d.textlength(top_txt, font=f1)
                d.text((cx - tw1 / 2, by + 22), top_txt, fill=(25, 30, 38), font=f1)
                tw2 = d.textlength(sub_txt, font=f2)
                d.text((cx - tw2 / 2, by + 54), sub_txt, fill=(45, 50, 58), font=f2)
            else:
                tw1 = d.textlength(top_txt, font=f1)
                d.text((cx - tw1 / 2, by + 36), top_txt, fill=(25, 30, 38), font=f1)
            tw3 = d.textlength(bot_txt, font=f3)
            d.text((cx - tw3 / 2, by + 102), bot_txt, fill=txt_c, font=f3)
        d.line([(bx, by + bh + 22), (bx + bw, by + bh + 22)], fill=(90, 95, 105), width=2)
        note = "← 中心 TM  |  由内向外（内腔半宽不含外框壁厚，外廓半宽含 2 mm 壁厚） →"
        d.text((bx, by + bh + 32), note, fill=(65, 70, 80), font=font(18))

    gray = (176, 178, 182)
    yel = (206, 205, 114)
    blu = (120, 162, 224)
    grn = (118, 182, 120)
    air = (242, 244, 248)
    tm = (224, 152, 156)
    red = (150, 28, 28)

    x_layers = [
        ("框架壁", "(接地)", "2 mm", gray, red),
        ("支撑板", "εr = 2.1", "2 mm", yel, red),
        ("X 感应极板", "", "6.2 mm", blu, red),
        ("空气隙", "", "5 mm", air, red),
        ("TM 检验质量", "", "50×50×50", tm, red),
        ("空气隙", "", "5 mm", air, red),
        ("X 感应极板", "", "6.2 mm", blu, red),
        ("支撑板", "εr = 2.1", "2 mm", yel, red),
        ("框架壁", "(接地)", "2 mm", gray, red),
    ]
    z_layers = [
        ("框架壁", "(接地)", "2 mm", gray, red),
        ("支撑板", "εr = 2.1", "2 mm", yel, red),
        ("Z 注入极板", "", "6.2 mm", grn, red),
        ("空气隙", "", "4 mm", air, red),
        ("TM 检验质量", "", "50×50×50", tm, red),
        ("空气隙", "", "4 mm", air, red),
        ("Z 注入极板", "", "6.2 mm", grn, red),
        ("支撑板", "εr = 2.1", "2 mm", yel, red),
        ("框架壁", "(接地)", "2 mm", gray, red),
    ]

    draw_band(
        34,
        "① X 方向层序（示意，非等比）",
        "内腔半宽自洽：25 + 5 + 6.2 + 2 = 38.2 = 76.4/2 mm；含 2 mm 外框壁厚后外廓半宽：38.2 + 2 = 40.2 = 80.4/2 mm",
        x_layers,
    )
    draw_band(
        356,
        "② Z 方向层序（Y 方向同理）",
        "内腔半宽自洽：25 + 4 + 6.2 + 2 = 37.2 = 74.4/2 mm；含 2 mm 外框壁厚后外廓半宽：37.2 + 2 = 39.2 = 78.4/2 mm",
        z_layers,
    )

    d.text(
        (52, 690),
        "注 1：题目幻灯片三维图未画金属外框架与支撑板，实际极板贴在支撑板朝向 TM 的内表面，支撑板贴在接地金属外框内壁。",
        fill=(155, 32, 32),
        font=font(19),
    )
    d.text(
        (52, 728),
        "注 2：层序沿穿过极板中心的连线量取——X 向穿过 X 感应板中心；Y 向取 x=0, z=0（Y 注入板）；Z 向取 x=0, y=±19.415（Z 注入板，A48 口字型）。",
        fill=(155, 32, 32),
        font=font(19),
    )

    p = os.path.join(OUT, "说明B_截面层序图.png")
    img.save(p)
    print("saved", p, img.size)


if __name__ == "__main__":
    import shutil
    fig_faces()
    fig_top()
    fig_side()
    fig_layer_order()
    assets = os.path.join(WS, "报告_Typst", "assets")
    if os.path.isdir(assets):
        for fn in ["图1_极板布局.png", "图1_俯视图XY.png", "图2_侧视图XZ.png", "说明B_截面层序图.png"]:
            shutil.copy2(os.path.join(OUT, fn), os.path.join(assets, fn))
        print("synced assets ->", assets)
