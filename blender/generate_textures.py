"""Generate crisp, hand-painted anime-style 512x512 PNG textures for the Nohara House GLB."""
import math
import os
import random
from PIL import Image, ImageDraw, ImageFilter, ImageFont

OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "textures")
os.makedirs(OUT_DIR, exist_ok=True)


def _rng(seed):
    return random.Random(seed)


def _find_cjk_font(size):
    candidates = [
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
        "/usr/share/fonts/truetype/noto/NotoSansCJK-Bold.ttc",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ]
    for p in candidates:
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    return ImageFont.load_default()


def save(img, name):
    path = os.path.join(OUT_DIR, name)
    img.save(path, "PNG", optimize=True)
    return path


def gen_roof_tiles():
    """Japanese crimson-terracotta kawara roof tiles with subtle anime painterly shading."""
    w, h = 512, 512
    img = Image.new("RGB", (w, h), (198, 66, 46))
    draw = ImageDraw.Draw(img)
    r = _rng(101)

    rows = 8
    cols = 8
    rh = h // rows
    cw = w // cols

    for row in range(rows):
        y0 = row * rh
        offset = (cw // 2) if (row % 2 == 1) else 0
        for col in range(-1, cols + 1):
            x0 = col * cw + offset
            shade = r.randint(-14, 14)
            base = (
                max(0, min(255, 206 + shade)),
                max(0, min(255, 68 + shade // 2)),
                max(0, min(255, 48 + shade // 2)),
            )
            hi = (min(255, base[0] + 22), min(255, base[1] + 18), min(255, base[2] + 12))
            shadow = (max(0, base[0] - 48), max(0, base[1] - 24), max(0, base[2] - 18))

            # Main curved tile body
            draw.rectangle([x0 + 2, y0, x0 + cw - 2, y0 + rh - 6], fill=base)
            # Soft rounded sunlit highlight ridge on left-center of each tile
            draw.rectangle([x0 + 8, y0 + 4, x0 + cw // 2, y0 + rh - 10], fill=hi)
            # Scalloped bottom shadow lip
            draw.pieslice([x0, y0 + rh - 24, x0 + cw, y0 + rh + 12], 0, 180, fill=base)
            draw.arc([x0, y0 + rh - 24, x0 + cw, y0 + rh + 12], 0, 180, fill=shadow, width=4)
            # Vertical overlap seam
            draw.line([x0 + 1, y0, x0 + 1, y0 + rh], fill=shadow, width=3)

        # Horizontal course shadow line
        draw.line([0, y0 + rh - 2, w, y0 + rh - 2], fill=(138, 38, 28), width=4)

    img = img.filter(ImageFilter.SMOOTH)
    save(img, "roof_tiles.png")


def gen_wall_plaster():
    """Warm sunlit Kasukabe cream plaster with delicate watercolor paper grain."""
    w, h = 512, 512
    img = Image.new("RGB", (w, h), (249, 242, 227))
    draw = ImageDraw.Draw(img)
    r = _rng(202)
    for _ in range(900):
        x = r.randint(0, w)
        y = r.randint(0, h)
        rad = r.randint(6, 26)
        delta = r.randint(-7, 6)
        col = (248 + delta, 240 + delta, 224 + delta)
        draw.ellipse([x - rad, y - rad, x + rad, y + rad], fill=col)
    img = img.filter(ImageFilter.GaussianBlur(radius=3))
    save(img, "wall_plaster.png")


def gen_wall_siding():
    """Clean Japanese horizontal cream/warm-gray clapboard siding for 2nd floor."""
    w, h = 512, 512
    img = Image.new("RGB", (w, h), (244, 238, 226))
    draw = ImageDraw.Draw(img)
    r = _rng(203)
    boards = 12
    bh = h // boards
    for i in range(boards):
        y0 = i * bh
        d = r.randint(-5, 5)
        draw.rectangle([0, y0, w, y0 + bh], fill=(244 + d, 237 + d, 224 + d))
        # Subtle shadow lip at bottom of each horizontal siding plank
        draw.rectangle([0, y0 + bh - 5, w, y0 + bh], fill=(214, 205, 190))
        draw.line([0, y0 + bh - 1, w, y0 + bh - 1], fill=(186, 176, 160), width=2)
        draw.line([0, y0 + 2, w, y0 + 2], fill=(254, 250, 242), width=2)
    save(img, "wall_siding.png")


def gen_grass_lawn():
    """Lush sunlit Ghibli-anime grass lawn with soft brushstroke patches & tiny clovers."""
    w, h = 512, 512
    img = Image.new("RGB", (w, h), (124, 192, 92))
    draw = ImageDraw.Draw(img)
    r = _rng(303)

    # Soft sunlit watercolor blotches
    for _ in range(180):
        x = r.randint(0, w)
        y = r.randint(0, h)
        rx = r.randint(18, 56)
        ry = r.randint(14, 46)
        col = r.choice([(136, 204, 98), (112, 180, 82), (148, 212, 108), (104, 172, 78)])
        draw.ellipse([x - rx, y - ry, x + rx, y + ry], fill=col)

    img = img.filter(ImageFilter.GaussianBlur(radius=6))
    draw = ImageDraw.Draw(img)

    # Crisp stylized anime grass tufts
    for _ in range(420):
        x = r.randint(4, w - 4)
        y = r.randint(8, h - 4)
        col = r.choice([(84, 152, 64), (156, 218, 114), (96, 164, 70)])
        draw.line([x, y, x - 3, y - 9], fill=col, width=2)
        draw.line([x, y, x + 2, y - 11], fill=col, width=2)

    # Tiny sunlit clover flowers
    for _ in range(28):
        x = r.randint(10, w - 10)
        y = r.randint(10, h - 10)
        col = r.choice([(255, 252, 224), (255, 232, 110)])
        draw.ellipse([x - 3, y - 3, x + 3, y + 3], fill=col)

    save(img, "grass_lawn.png")


def gen_brick_pillar():
    """Warm Japanese reddish-brown garden bricks with crisp cream mortar."""
    w, h = 512, 512
    img = Image.new("RGB", (w, h), (222, 212, 196))
    draw = ImageDraw.Draw(img)
    r = _rng(404)
    rows = 10
    cols = 4
    rh = h // rows
    cw = w // cols
    for row in range(rows):
        y0 = row * rh
        off = (cw // 2) if row % 2 == 1 else 0
        for col in range(-1, cols + 1):
            x0 = col * cw + off
            d = r.randint(-16, 16)
            col_b = (
                max(0, min(255, 168 + d)),
                max(0, min(255, 86 + d // 2)),
                max(0, min(255, 64 + d // 2)),
            )
            draw.rounded_rectangle([x0 + 4, y0 + 4, x0 + cw - 4, y0 + rh - 4], radius=4, fill=col_b)
            # Top highlight
            draw.line([x0 + 8, y0 + 7, x0 + cw - 8, y0 + 7], fill=(min(255, col_b[0] + 22), min(255, col_b[1] + 16), min(255, col_b[2] + 12)), width=2)
    save(img, "brick_pillar.png")


def gen_yellow_wall():
    """Iconic Nohara House warm ochre-yellow perimeter concrete block wall."""
    w, h = 512, 512
    img = Image.new("RGB", (w, h), (235, 196, 92))
    draw = ImageDraw.Draw(img)
    r = _rng(405)
    rows = 6
    cols = 4
    rh = h // rows
    cw = w // cols
    for row in range(rows):
        y0 = row * rh
        off = (cw // 2) if row % 2 == 1 else 0
        for col in range(-1, cols + 1):
            x0 = col * cw + off
            d = r.randint(-8, 8)
            draw.rectangle([x0 + 2, y0 + 2, x0 + cw - 2, y0 + rh - 2], fill=(236 + d, 196 + d, 94 + d // 2))
            draw.rectangle([x0, y0, x0 + cw, y0 + rh], outline=(204, 162, 68), width=3)
    img = img.filter(ImageFilter.SMOOTH)
    save(img, "yellow_wall.png")


def gen_wood_floor():
    """Warm honey Japanese wooden floorboards with clean planks & grain."""
    w, h = 512, 512
    img = Image.new("RGB", (w, h), (218, 166, 108))
    draw = ImageDraw.Draw(img)
    r = _rng(505)
    planks = 8
    pw = w // planks
    for i in range(planks):
        x0 = i * pw
        d = r.randint(-12, 12)
        base = (218 + d, 164 + d, 104 + d // 2)
        draw.rectangle([x0, 0, x0 + pw, h], fill=base)
        # Subtle longitudinal wood grain lines
        for _ in range(14):
            gx = x0 + r.randint(4, pw - 4)
            gd = r.randint(-10, 8)
            draw.line([gx, 0, gx, h], fill=(base[0] + gd, base[1] + gd, base[2] + gd // 2), width=1)
        # Cross butt joint
        jy = r.randint(60, h - 60)
        draw.line([x0, jy, x0 + pw, jy], fill=(166, 118, 68), width=2)
        draw.line([x0, 0, x0, h], fill=(162, 114, 66), width=3)
    save(img, "wood_floor.png")


def gen_tatami_mat():
    """Authentic Japanese woven tatami mat with fine igusa rush weave and dark green heri border."""
    w, h = 512, 512
    img = Image.new("RGB", (w, h), (190, 206, 128))
    draw = ImageDraw.Draw(img)
    r = _rng(606)
    for y in range(0, h, 3):
        d = r.randint(-7, 7)
        draw.line([0, y, w, y], fill=(188 + d, 204 + d, 126 + d // 2), width=2)
    # Crisp dark emerald brocade heri border along left & right edges
    b = 26
    draw.rectangle([0, 0, b, h], fill=(54, 86, 48))
    draw.rectangle([w - b, 0, w, h], fill=(54, 86, 48))
    for y in range(12, h, 24):
        draw.rectangle([6, y, b - 6, y + 8], outline=(98, 134, 82), width=2)
        draw.rectangle([w - b + 6, y, w - 6, y + 8], outline=(98, 134, 82), width=2)
    save(img, "tatami_mat.png")


def gen_bath_tile():
    """Sparkling Japanese nostalgic sky-blue ceramic bathroom tiles."""
    w, h = 512, 512
    img = Image.new("RGB", (w, h), (242, 248, 252))
    draw = ImageDraw.Draw(img)
    r = _rng(707)
    n = 8
    s = w // n
    for gy in range(n):
        for gx in range(n):
            d = r.randint(-10, 12)
            col = (122 + d, 200 + d // 2, 232 + d // 2)
            x0, y0 = gx * s + 3, gy * s + 3
            draw.rounded_rectangle([x0, y0, x0 + s - 6, y0 + s - 6], radius=4, fill=col)
            # Glossy anime ceramic corner glint
            draw.line([x0 + 6, y0 + 6, x0 + 18, y0 + 6], fill=(210, 242, 255), width=3)
    save(img, "bath_tile.png")


def gen_kitchen_tile():
    """Cozy cream-and-warm-apricot Japanese kitchen floor tiles."""
    w, h = 512, 512
    img = Image.new("RGB", (w, h), (220, 210, 194))
    draw = ImageDraw.Draw(img)
    n = 6
    s = w // n
    for gy in range(n):
        for gx in range(n):
            col = (248, 240, 224) if (gx + gy) % 2 == 0 else (238, 224, 200)
            x0, y0 = gx * s + 2, gy * s + 2
            draw.rectangle([x0, y0, x0 + s - 4, y0 + s - 4], fill=col)
    save(img, "kitchen_tile.png")


def gen_kotatsu_plaid():
    """Warm Japanese red-orange & mustard plaid kotatsu blanket pattern."""
    w, h = 512, 512
    img = Image.new("RGB", (w, h), (218, 92, 56))
    draw = ImageDraw.Draw(img)
    step = 64
    for i in range(0, w, step):
        draw.rectangle([i, 0, i + 16, h], fill=(192, 66, 40))
        draw.rectangle([0, i, w, i + 16], fill=(192, 66, 40))
    for i in range(0, w, step):
        draw.line([i + 34, 0, i + 34, h], fill=(246, 212, 102), width=5)
        draw.line([0, i + 34, w, i + 34], fill=(246, 212, 102), width=5)
        draw.line([i + 44, 0, i + 44, h], fill=(252, 244, 226), width=2)
        draw.line([0, i + 44, w, i + 44], fill=(252, 244, 226), width=2)
    save(img, "kotatsu_plaid.png")


def gen_carport_blue():
    """Iconic Nohara blue corrugated carport awning roof."""
    w, h = 512, 512
    img = Image.new("RGB", (w, h), (66, 124, 214))
    draw = ImageDraw.Draw(img)
    ribs = 16
    rw = w // ribs
    for i in range(ribs):
        x0 = i * rw
        draw.rectangle([x0, 0, x0 + rw // 2, h], fill=(86, 148, 232))
        draw.rectangle([x0 + rw // 2, 0, x0 + rw, h], fill=(54, 106, 192))
        draw.line([x0 + 3, 0, x0 + 3, h], fill=(136, 188, 250), width=3)
    save(img, "carport_blue.png")


def gen_asphalt():
    """Suburban Japanese asphalt road with gentle grain."""
    w, h = 512, 512
    img = Image.new("RGB", (w, h), (92, 97, 106))
    draw = ImageDraw.Draw(img)
    r = _rng(808)
    for _ in range(3200):
        x = r.randint(0, w - 1)
        y = r.randint(0, h - 1)
        d = r.randint(-14, 16)
        draw.point((x, y), fill=(92 + d, 97 + d, 106 + d))
    save(img, "asphalt_road.png")


def gen_signs():
    """Generate Nohara nameplate, Shiro doghouse sign, Tokonoma scroll, and Chocobi wrap."""
    # 1) NOHARA ceramic gate nameplate ("野 原" / NOHARA)
    img = Image.new("RGB", (256, 128), (252, 249, 242))
    draw = ImageDraw.Draw(img)
    draw.rectangle([6, 6, 250, 122], outline=(62, 46, 36), width=5)
    f_big = _find_cjk_font(48)
    f_sm = _find_cjk_font(20)
    draw.text((128, 46), "NOHARA", fill=(42, 32, 26), font=f_big, anchor="mm")
    draw.text((128, 92), "KASUKABE 1-2", fill=(186, 68, 48), font=f_sm, anchor="mm")
    save(img, "sign_nohara.png")

    # 2) SHIRO doghouse sign
    img = Image.new("RGB", (256, 128), (252, 250, 245))
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle([6, 6, 250, 122], radius=16, outline=(46, 134, 222), width=6)
    draw.text((128, 64), "SHIRO", fill=(46, 134, 222), font=f_big, anchor="mm")
    save(img, "sign_shiro.png")

    # 3) Tokonoma hanging scroll
    img = Image.new("RGB", (256, 512), (244, 235, 212))
    draw = ImageDraw.Draw(img)
    draw.rectangle([16, 20, 240, 492], outline=(118, 92, 62), width=12)
    # Stylized brushstroke calligraphy + red seal
    for cy in [120, 200, 285, 365]:
        draw.line([88, cy, 168, cy - 8], fill=(38, 34, 30), width=12)
        draw.line([128, cy - 26, 124, cy + 28], fill=(38, 34, 30), width=10)
    draw.rectangle([168, 405, 202, 442], fill=(198, 52, 42))
    save(img, "scroll_tokonoma.png")

    # 4) Chocobi pink & green star pattern!
    img = Image.new("RGB", (256, 256), (246, 126, 168))
    draw = ImageDraw.Draw(img)
    draw.rectangle([0, 92, 256, 164], fill=(112, 214, 128))
    for sx in range(28, 256, 54):
        for sy in [42, 212]:
            draw.ellipse([sx - 12, sy - 12, sx + 12, sy + 12], fill=(254, 232, 92))
    draw.text((128, 128), "CHOCOBI", fill=(255, 255, 255), font=_find_cjk_font(34), anchor="mm")
    save(img, "chocobi_tex.png")


def generate_all():
    gen_roof_tiles()
    gen_wall_plaster()
    gen_wall_siding()
    gen_grass_lawn()
    gen_brick_pillar()
    gen_yellow_wall()
    gen_wood_floor()
    gen_tatami_mat()
    gen_bath_tile()
    gen_kitchen_tile()
    gen_kotatsu_plaid()
    gen_carport_blue()
    gen_asphalt()
    gen_signs()
    print(f"[Textures] Generated all anime textures in {OUT_DIR}")


if __name__ == "__main__":
    generate_all()
