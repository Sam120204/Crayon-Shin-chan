"""Generate coupled procedural PBR texture sets (Albedo, Tangent Normal, Packed ORM) for Nohara House.

Every physical wear feature (scratches, chips, rust, oxidation, rain streaks, moss, grout, wood grain,
damp puddles) is derived from shared procedural fields so the same mark simultaneously alters:
  - Base Color (albedo)
  - Micro-relief (tangent-space OpenGL normal map)
  - Specular roughness (ORM Green channel)
  - Metallic response (ORM Blue channel)
  - Cavity ambient occlusion (ORM Red channel)
"""
import math
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont

OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "textures")
os.makedirs(OUT_DIR, exist_ok=True)


# ---------------------------------------------------------------------------
# Tileable Vectorized Noise, Scratch & Normal-Map Helpers
# ---------------------------------------------------------------------------

def tileable_noise(h, w, freq_y, freq_x, seed):
    """Smooth bilinearly/quintic-interpolated periodic value noise on [0, 1)."""
    rng = np.random.default_rng(seed)
    grid = rng.random((freq_y, freq_x), dtype=np.float32)

    ys = np.linspace(0, freq_y, h, endpoint=False, dtype=np.float32)
    xs = np.linspace(0, freq_x, w, endpoint=False, dtype=np.float32)
    yi = np.floor(ys).astype(np.int32)
    xi = np.floor(xs).astype(np.int32)
    fy = ys - yi
    fx = xs - xi
    # Quintic smoothstep
    sy = fy * fy * fy * (fy * (fy * 6.0 - 15.0) + 10.0)
    sx = fx * fx * fx * (fx * (fx * 6.0 - 15.0) + 10.0)

    y0 = yi % freq_y
    y1 = (yi + 1) % freq_y
    x0 = xi % freq_x
    x1 = (xi + 1) % freq_x

    c00 = grid[np.ix_(y0, x0)]
    c10 = grid[np.ix_(y0, x1)]
    c01 = grid[np.ix_(y1, x0)]
    c11 = grid[np.ix_(y1, x1)]

    top = c00 * (1.0 - sx[None, :]) + c10 * sx[None, :]
    bot = c01 * (1.0 - sx[None, :]) + c11 * sx[None, :]
    return top * (1.0 - sy[:, None]) + bot * sy[:, None]


def fbm(h, w, base_freq=8, octaves=4, seed=1, stretch_x=1.0, stretch_y=1.0):
    """Seamless multi-octave fractal Brownian motion in [0, 1]."""
    acc = np.zeros((h, w), dtype=np.float32)
    amp = 1.0
    norm = 0.0
    for o in range(octaves):
        fy = max(2, int(round(base_freq * (2 ** o) * stretch_y)))
        fx = max(2, int(round(base_freq * (2 ** o) * stretch_x)))
        acc += amp * tileable_noise(h, w, min(h, fy), min(w, fx), seed + o * 31)
        norm += amp
        amp *= 0.5
    return acc / norm


def generate_scratches(h, w, count=22, seed=99, width_px=1.6, length_range=(0.06, 0.28)):
    """Generate crisp tileable physical scratches/scuffs mask in [0, 1]."""
    rng = np.random.default_rng(seed)
    canvas = Image.new("L", (w, h), 0)
    draw = ImageDraw.Draw(canvas)
    for _ in range(count):
        x0 = rng.uniform(0, w)
        y0 = rng.uniform(0, h)
        ang = rng.uniform(0, math.pi * 2.0)
        length = rng.uniform(length_range[0], length_range[1]) * w
        steps = 6
        pts = [(x0, y0)]
        cx, cy = x0, y0
        for _s in range(steps):
            ang += rng.uniform(-0.22, 0.22)
            cx += math.cos(ang) * (length / steps)
            cy += math.sin(ang) * (length / steps)
            pts.append((cx, cy))
        val = int(rng.uniform(140, 255))
        lw = max(1, int(round(width_px * rng.uniform(0.7, 1.4))))
        for ox in (-w, 0, w):
            for oy in (-h, 0, h):
                shifted = [(px + ox, py + oy) for (px, py) in pts]
                draw.line(shifted, fill=val, width=lw)
    return np.asarray(canvas, dtype=np.float32) / 255.0


def height_to_normal(height, strength=3.0):
    """Convert periodic [0,1] height field to OpenGL tangent-space Normal Map uint8 (H,W,3)."""
    # Periodic central Sobel derivatives
    hx_p = np.roll(height, -1, axis=1)
    hx_m = np.roll(height, 1, axis=1)
    hy_p = np.roll(height, -1, axis=0)
    hy_m = np.roll(height, 1, axis=0)

    dx = (hx_p - hx_m) * 0.5 * strength
    dy = (hy_p - hy_m) * 0.5 * strength  # +row is down; in OpenGL +Y is up -> ny = +dH/drow

    nx = -dx
    ny = dy
    nz = np.ones_like(height, dtype=np.float32)
    inv_len = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    nx *= inv_len
    ny *= inv_len
    nz *= inv_len

    rgb = np.stack([(nx * 0.5 + 0.5), (ny * 0.5 + 0.5), (nz * 0.5 + 0.5)], axis=-1)
    return np.clip(rgb * 255.0, 0, 255).astype(np.uint8)


def save_rgb(arr_f32_0_255, filename):
    arr = np.clip(arr_f32_0_255, 0, 255).astype(np.uint8)
    Image.fromarray(arr, mode="RGB").save(os.path.join(OUT_DIR, filename), "PNG", optimize=True)


def save_pbr_set(name, albedo_255, height_01, rough_01, metal_01=None, ao_01=None, normal_strength=3.2):
    """Save coupled {name}.png (512 Albedo), {name}_normal.png (256), and {name}_orm.png (256 R=AO,G=Rough,B=Metal)."""
    h, w = height_01.shape
    if metal_01 is None:
        metal_01 = np.zeros((h, w), dtype=np.float32)
    elif np.isscalar(metal_01):
        metal_01 = np.full((h, w), float(metal_01), dtype=np.float32)

    if ao_01 is None:
        ao_01 = np.clip(0.55 + 0.45 * height_01, 0.35, 1.0)

    # Gently couple micro-crevice AO directly into albedo so dark joints stay tight even without heavy SSAO
    albedo_ao = albedo_255 * (0.76 + 0.24 * ao_01[:, :, None])
    save_rgb(albedo_ao, f"{name}.png")

    normal_u8 = height_to_normal(height_01, strength=normal_strength)
    Image.fromarray(normal_u8, mode="RGB").resize((256, 256), Image.Resampling.BILINEAR).save(
        os.path.join(OUT_DIR, f"{name}_normal.png"), "PNG", optimize=True
    )

    orm = np.stack([
        np.clip(ao_01, 0.0, 1.0) * 255.0,
        np.clip(rough_01, 0.04, 0.99) * 255.0,
        np.clip(metal_01, 0.0, 1.0) * 255.0,
    ], axis=-1)
    orm_u8 = np.clip(orm, 0, 255).astype(np.uint8)
    Image.fromarray(orm_u8, mode="RGB").resize((256, 256), Image.Resampling.BILINEAR).save(
        os.path.join(OUT_DIR, f"{name}_orm.png"), "PNG", optimize=True
    )


def _find_cjk_font(size):
    for p in [
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
        "/usr/share/fonts/truetype/noto/NotoSansCJK-Bold.ttc",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ]:
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    return ImageFont.load_default()


# ---------------------------------------------------------------------------
# Coupled Real-World Weathered PBR Materials
# ---------------------------------------------------------------------------

def gen_roof_tiles():
    """Terracotta Japanese kawara tiles: curved ceramic ridges, mossy soot valleys, chipped clay edges."""
    S = 512
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32) / S
    rows, cols = 8.0, 8.0

    row_id = np.floor(yy * rows)
    v_loc = (yy * rows) % 1.0
    u_shifted = (xx * cols + (row_id % 2.0) * 0.5)
    col_id = np.floor(u_shifted) % cols
    u_loc = u_shifted % 1.0

    # Per-tile kiln variation hash
    tile_hash = np.sin(row_id * 12.9898 + col_id * 78.233) * 43758.5453
    tile_var = (tile_hash - np.floor(tile_hash)) - 0.5  # [-0.5, 0.5]

    # Curved barrel kawara profile + overlapping course step
    arch = np.sin(u_loc * math.pi) ** 0.72
    overlap_step = np.clip((1.0 - v_loc) * 10.0, 0.0, 1.0)
    seam_v = np.clip(np.minimum(u_loc, 1.0 - u_loc) * 16.0, 0.0, 1.0)
    seam_h = np.clip(np.minimum(v_loc, 1.0 - v_loc) * 14.0, 0.0, 1.0)

    n_macro = fbm(S, S, 6, 4, seed=101)
    n_micro = fbm(S, S, 24, 3, seed=102)
    chips = np.clip((fbm(S, S, 18, 3, seed=103) - 0.74) * 5.0, 0.0, 1.0) * (1.0 - seam_h * 0.7)

    # Height field: tile crown + course overlap - seam valleys - chips
    height = (0.28 + 0.55 * arch) * (0.65 + 0.35 * overlap_step) * (0.55 + 0.45 * seam_v)
    height = np.clip(height + (n_micro - 0.5) * 0.08 - chips * 0.22, 0.0, 1.0)

    # Coupled moss & soot accumulation inside deep tile valleys
    valley = np.clip(1.0 - arch * seam_v * seam_h, 0.0, 1.0)
    moss = np.clip((valley * 0.85 + n_macro * 0.55 - 0.62) * 3.0, 0.0, 1.0)

    # Albedo: rich sun-baked terracotta -> darkened mossy crevices -> pale raw clay on chips
    albedo = np.zeros((S, S, 3), dtype=np.float32)
    albedo[:, :, 0] = 204.0 + tile_var * 26.0 + (n_macro - 0.5) * 20.0
    albedo[:, :, 1] = 68.0 + tile_var * 14.0 + (n_macro - 0.5) * 12.0
    albedo[:, :, 2] = 46.0 + tile_var * 10.0 + (n_macro - 0.5) * 10.0

    # Moss/soot darkens & shifts greenish-brown
    moss_col = np.array([76.0, 62.0, 44.0], dtype=np.float32)
    albedo = albedo * (1.0 - moss[:, :, None] * 0.68) + moss_col * (moss[:, :, None] * 0.68)
    # Chipped edges expose pale unglazed clay
    clay_col = np.array([212.0, 164.0, 134.0], dtype=np.float32)
    albedo = albedo * (1.0 - chips[:, :, None] * 0.65) + clay_col * (chips[:, :, None] * 0.65)

    # Coupled Roughness: sunlit ceramic tile crown semi-gloss (0.38), valleys/moss/chips matte (0.92)
    rough = 0.38 + 0.20 * (1.0 - arch) + 0.14 * n_micro + 0.36 * moss + 0.35 * chips
    ao = np.clip(0.45 + 0.55 * (seam_v * seam_h * (0.5 + 0.5 * arch)), 0.32, 1.0)
    save_pbr_set("roof_tiles", albedo, height, rough, metal_01=0.0, ao_01=ao, normal_strength=6.5)


def gen_wall_plaster():
    """Kasukabe stucco plaster: hand-troweled micro-relief, vertical rain-runoff streaks, hairline cracks."""
    S = 512
    n_trowel = fbm(S, S, 10, 4, seed=201)
    n_fine = fbm(S, S, 36, 3, seed=202)
    rain_streaks = fbm(S, S, 8, 4, seed=203, stretch_x=3.5, stretch_y=0.35)
    rain_stain = np.clip((rain_streaks - 0.56) * 2.6, 0.0, 1.0)

    # Hairline stucco cracks & minor edge knocks
    cracks = generate_scratches(S, S, count=14, seed=204, width_px=1.2, length_range=(0.08, 0.22))
    height = np.clip(0.55 + (n_trowel - 0.5) * 0.25 + (n_fine - 0.5) * 0.18 - cracks * 0.38, 0.0, 1.0)

    albedo = np.zeros((S, S, 3), dtype=np.float32)
    albedo[:, :, 0] = 246.0 + (n_trowel - 0.5) * 14.0
    albedo[:, :, 1] = 238.0 + (n_trowel - 0.5) * 14.0
    albedo[:, :, 2] = 221.0 + (n_trowel - 0.5) * 12.0

    # Rain stains & hairline cracks couple color + roughness + normal
    stain_col = np.array([196.0, 184.0, 162.0], dtype=np.float32)
    crack_col = np.array([148.0, 136.0, 118.0], dtype=np.float32)
    albedo = albedo * (1.0 - rain_stain[:, :, None] * 0.36) + stain_col * (rain_stain[:, :, None] * 0.36)
    albedo = albedo * (1.0 - cracks[:, :, None] * 0.55) + crack_col * (cracks[:, :, None] * 0.55)

    rough = 0.72 + 0.14 * n_fine + 0.16 * rain_stain + 0.22 * cracks
    ao = np.clip(0.75 + 0.25 * height - cracks * 0.35, 0.35, 1.0)
    save_pbr_set("wall_plaster", albedo, height, rough, metal_01=0.0, ao_01=ao, normal_strength=3.4)


def gen_wall_siding():
    """2F Japanese horizontal clapboard siding with beveled shadow gaps, subtle wood grain & rain patina."""
    S = 512
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32) / S
    boards = 12.0
    v_loc = (yy * boards) % 1.0
    bid = np.floor(yy * boards)
    bvar = ((np.sin(bid * 41.3) * 43758.5) % 1.0) - 0.5

    grain = fbm(S, S, 12, 4, seed=210, stretch_x=0.4, stretch_y=4.0)
    weather = fbm(S, S, 6, 3, seed=211, stretch_x=2.5, stretch_y=0.5)
    water_edge = np.clip((v_loc - 0.72) * 3.5, 0.0, 1.0) * np.clip((weather - 0.42) * 2.2, 0.0, 1.0)
    scuffs = generate_scratches(S, S, count=12, seed=212, width_px=1.3, length_range=(0.05, 0.15))

    # Overlapping clapboard bevel ramp
    bevel = np.clip(v_loc * 1.15, 0.0, 1.0) * np.clip((1.0 - v_loc) * 18.0, 0.0, 1.0)
    height = np.clip(0.22 + 0.68 * bevel + (grain - 0.5) * 0.10 - scuffs * 0.25, 0.0, 1.0)

    albedo = np.zeros((S, S, 3), dtype=np.float32)
    albedo[:, :, 0] = 242.0 + bvar * 10.0 + (grain - 0.5) * 10.0
    albedo[:, :, 1] = 235.0 + bvar * 10.0 + (grain - 0.5) * 10.0
    albedo[:, :, 2] = 220.0 + bvar * 8.0 + (grain - 0.5) * 8.0

    # Rain dirt & scuff exposure
    albedo -= water_edge[:, :, None] * np.array([34.0, 34.0, 30.0], dtype=np.float32)
    albedo -= scuffs[:, :, None] * np.array([42.0, 38.0, 32.0], dtype=np.float32)

    rough = 0.62 + 0.16 * grain + 0.24 * water_edge + 0.26 * scuffs
    ao = np.clip(0.45 + 0.55 * np.clip((1.0 - v_loc) * 12.0, 0.0, 1.0), 0.38, 1.0)
    save_pbr_set("wall_siding", albedo, height, rough, metal_01=0.0, ao_01=ao, normal_strength=5.2)


def gen_brick_pillar():
    """Weathered Japanese garden bricks: recessed mortar, chipped corners & white mineral efflorescence."""
    S = 512
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32) / S
    rows, cols = 10.0, 4.0
    row_id = np.floor(yy * rows)
    v_loc = (yy * rows) % 1.0
    u_sh = xx * cols + (row_id % 2.0) * 0.5
    col_id = np.floor(u_sh) % cols
    u_loc = u_sh % 1.0

    bhash = ((np.sin(row_id * 17.1 + col_id * 91.7) * 43758.5) % 1.0) - 0.5
    n_rough = fbm(S, S, 16, 4, seed=401)
    n_salt = fbm(S, S, 8, 3, seed=402)

    # Brick face vs deep mortar groove
    bx = np.clip(np.minimum(u_loc, 1.0 - u_loc) * 16.0 - 0.35, 0.0, 1.0)
    by = np.clip(np.minimum(v_loc, 1.0 - v_loc) * 10.0 - 0.35, 0.0, 1.0)
    brick_mask = bx * by

    # Coupled corner chips on brick edges
    edge_zone = brick_mask * (1.0 - np.clip(bx * by * 2.2 - 0.8, 0.0, 1.0))
    chips = np.clip((n_rough - 0.66) * 4.5, 0.0, 1.0) * edge_zone
    efflor = np.clip((n_salt - 0.65) * 3.8, 0.0, 1.0) * brick_mask

    height = np.clip(0.18 + 0.72 * brick_mask + (n_rough - 0.5) * 0.14 - chips * 0.35, 0.0, 1.0)

    brick_col = np.stack([
        166.0 + bhash * 32.0 + (n_rough - 0.5) * 24.0,
        84.0 + bhash * 18.0 + (n_rough - 0.5) * 16.0,
        62.0 + bhash * 14.0 + (n_rough - 0.5) * 12.0,
    ], axis=-1)
    mortar_col = np.stack([
        210.0 + (n_rough - 0.5) * 18.0,
        200.0 + (n_rough - 0.5) * 16.0,
        184.0 + (n_rough - 0.5) * 14.0,
    ], axis=-1)

    albedo = mortar_col * (1.0 - brick_mask[:, :, None]) + brick_col * brick_mask[:, :, None]
    # Chipped brick shows brighter dusty orange-clay interior; efflorescence shows chalky mineral white
    albedo = albedo * (1.0 - chips[:, :, None] * 0.5) + np.array([198.0, 128.0, 96.0]) * (chips[:, :, None] * 0.5)
    albedo = albedo * (1.0 - efflor[:, :, None] * 0.42) + np.array([232.0, 228.0, 218.0]) * (efflor[:, :, None] * 0.42)

    rough = 0.74 + 0.16 * n_rough + 0.18 * (1.0 - brick_mask) + 0.18 * chips + 0.14 * efflor
    ao = np.clip(0.38 + 0.62 * brick_mask - chips * 0.25, 0.30, 1.0)
    save_pbr_set("brick_pillar", albedo, height, rough, metal_01=0.0, ao_01=ao, normal_strength=6.8)


def gen_yellow_wall():
    """Ochre-yellow Kasukabe concrete block perimeter wall with porous aggregate, moss splash & scuffs."""
    S = 512
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32) / S
    rows, cols = 6.0, 4.0
    row_id = np.floor(yy * rows)
    v_loc = (yy * rows) % 1.0
    u_sh = xx * cols + (row_id % 2.0) * 0.5
    u_loc = u_sh % 1.0

    bx = np.clip(np.minimum(u_loc, 1.0 - u_loc) * 24.0 - 0.25, 0.0, 1.0)
    by = np.clip(np.minimum(v_loc, 1.0 - v_loc) * 18.0 - 0.25, 0.0, 1.0)
    block = bx * by

    n_pores = fbm(S, S, 24, 4, seed=410)
    n_damp = fbm(S, S, 6, 4, seed=411, stretch_x=1.8, stretch_y=0.6)
    moss = np.clip((n_damp - 0.58) * 2.8, 0.0, 1.0)
    scuffs = generate_scratches(S, S, count=16, seed=412, width_px=1.8, length_range=(0.05, 0.16))

    height = np.clip(0.28 + 0.58 * block + (n_pores - 0.5) * 0.22 - scuffs * 0.28, 0.0, 1.0)
    albedo = np.stack([
        228.0 + (n_pores - 0.5) * 18.0,
        188.0 + (n_pores - 0.5) * 16.0,
        92.0 + (n_pores - 0.5) * 12.0,
    ], axis=-1)
    # Joints darken, moss shifts earthy olive, scuffs expose pale concrete dust
    albedo *= (0.76 + 0.24 * block[:, :, None])
    albedo = albedo * (1.0 - moss[:, :, None] * 0.45) + np.array([124.0, 128.0, 74.0]) * (moss[:, :, None] * 0.45)
    albedo = albedo * (1.0 - scuffs[:, :, None] * 0.45) + np.array([216.0, 206.0, 186.0]) * (scuffs[:, :, None] * 0.45)

    rough = 0.78 + 0.14 * n_pores + 0.14 * moss + 0.16 * scuffs
    ao = np.clip(0.42 + 0.58 * block, 0.35, 1.0)
    save_pbr_set("yellow_wall", albedo, height, rough, metal_01=0.0, ao_01=ao, normal_strength=5.2)


def gen_wood_floor():
    """Japanese honey hardwood planks: deep plank bevels, natural wood grain, footstep sheen & scuff scratches."""
    S = 512
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32) / S
    planks = 8.0
    pid = np.floor(xx * planks)
    u_loc = (xx * planks) % 1.0
    pvar = ((np.sin(pid * 29.7) * 43758.5) % 1.0) - 0.5

    # Elongated longitudinal wood grain + subtle annual rings
    grain_base = fbm(S, S, 10, 4, seed=501, stretch_x=5.5, stretch_y=0.5)
    rings = np.sin((grain_base * 14.0 + xx * 18.0) * math.pi) * 0.5 + 0.5
    wood_fiber = 0.65 * grain_base + 0.35 * rings

    # Plank seams + staggered cross-butt joints
    joint_y = ((yy + (pid * 0.37)) % 1.0)
    seam_x = np.clip(np.minimum(u_loc, 1.0 - u_loc) * 28.0 - 0.25, 0.0, 1.0)
    seam_y = np.clip(np.minimum(joint_y, 1.0 - joint_y) * 48.0 - 0.2, 0.0, 1.0)
    plank_mask = seam_x * seam_y

    # Coupled furniture & footstep scratches!
    scratches = generate_scratches(S, S, count=24, seed=502, width_px=1.3, length_range=(0.05, 0.18))
    wear_polish = fbm(S, S, 4, 3, seed=503)  # smooth walked-on center sheen

    height = np.clip(0.20 + 0.68 * plank_mask + (wood_fiber - 0.5) * 0.14 - scratches * 0.30, 0.0, 1.0)

    albedo = np.stack([
        214.0 + pvar * 24.0 + (wood_fiber - 0.5) * 28.0,
        158.0 + pvar * 20.0 + (wood_fiber - 0.5) * 24.0,
        98.0 + pvar * 14.0 + (wood_fiber - 0.5) * 18.0,
    ], axis=-1)
    albedo *= (0.58 + 0.42 * plank_mask[:, :, None])
    # Scratches cut through warm varnish to paler raw wood fiber!
    albedo = albedo * (1.0 - scratches[:, :, None] * 0.55) + np.array([234.0, 198.0, 152.0]) * (scratches[:, :, None] * 0.55)

    # Coupled Roughness: satin varnished wood (0.30..0.48), dark seams & scratches matte (0.88)
    rough = 0.32 + 0.18 * (1.0 - wear_polish) + 0.14 * (1.0 - wood_fiber) + 0.45 * (1.0 - plank_mask) + 0.42 * scratches
    ao = np.clip(0.35 + 0.65 * plank_mask - scratches * 0.25, 0.28, 1.0)
    save_pbr_set("wood_floor", albedo, height, rough, metal_01=0.0, ao_01=ao, normal_strength=4.8)


def gen_dark_wood_worn():
    """Weathered dark cedar trim, porch posts & wooden doors with brushed grain and sun-scuffed edges."""
    S = 512
    grain = fbm(S, S, 12, 4, seed=510, stretch_x=0.5, stretch_y=5.0)
    scuffs = generate_scratches(S, S, count=20, seed=511, width_px=1.6, length_range=(0.06, 0.22))
    height = np.clip(0.55 + (grain - 0.5) * 0.32 - scuffs * 0.34, 0.0, 1.0)

    albedo = np.stack([
        106.0 + (grain - 0.5) * 26.0,
        66.0 + (grain - 0.5) * 18.0,
        40.0 + (grain - 0.5) * 12.0,
    ], axis=-1)
    # Scuffs expose lighter splintered cedar wood
    albedo = albedo * (1.0 - scuffs[:, :, None] * 0.58) + np.array([164.0, 122.0, 82.0]) * (scuffs[:, :, None] * 0.58)

    rough = 0.56 + 0.22 * (1.0 - grain) + 0.30 * scuffs
    ao = np.clip(0.55 + 0.45 * height, 0.40, 1.0)
    save_pbr_set("dark_wood_worn", albedo, height, rough, metal_01=0.0, ao_01=ao, normal_strength=4.5)


def gen_tatami_mat():
    """Woven igusa rush tatami mat with fine reed normal relief & brocade dark-green heri border."""
    S = 512
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32) / S
    reeds = np.sin(yy * 160.0 * math.pi) * 0.5 + 0.5
    cross_weave = np.sin(xx * 24.0 * math.pi) * 0.5 + 0.5
    n_wear = fbm(S, S, 6, 3, seed=601)

    border = ((xx < 0.055) | (xx > 0.945)).astype(np.float32)
    cloth_weave = (np.sin(xx * 180.0 * math.pi) * np.sin(yy * 180.0 * math.pi)) * 0.5 + 0.5

    height = (0.45 + 0.35 * reeds + 0.12 * cross_weave) * (1.0 - border) + (0.62 + 0.18 * cloth_weave) * border

    rush_col = np.stack([
        186.0 + (n_wear - 0.5) * 20.0 + (reeds - 0.5) * 14.0,
        202.0 + (n_wear - 0.5) * 18.0 + (reeds - 0.5) * 14.0,
        124.0 + (n_wear - 0.5) * 14.0 + (reeds - 0.5) * 10.0,
    ], axis=-1)
    heri_col = np.stack([
        48.0 + cloth_weave * 18.0,
        78.0 + cloth_weave * 24.0,
        44.0 + cloth_weave * 14.0,
    ], axis=-1)

    albedo = rush_col * (1.0 - border[:, :, None]) + heri_col * border[:, :, None]
    rough = (0.76 + 0.14 * (1.0 - reeds) + 0.08 * n_wear) * (1.0 - border) + (0.64 + 0.18 * cloth_weave) * border
    save_pbr_set("tatami_mat", albedo, height, rough, metal_01=0.0, normal_strength=3.8)


def gen_bath_tile():
    """Glazed sky-blue Japanese ceramic bath tiles: glossy pillowed faces vs recessed matte grout & soap watermarks."""
    S = 512
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32) / S
    n = 8.0
    u_loc = (xx * n) % 1.0
    v_loc = (yy * n) % 1.0
    tid = np.floor(xx * n) * 13.7 + np.floor(yy * n) * 41.3
    tvar = ((np.sin(tid) * 43758.5) % 1.0) - 0.5

    # Pillowed ceramic dome vs sunken grout
    tx = np.clip(np.minimum(u_loc, 1.0 - u_loc) * 14.0 - 0.45, 0.0, 1.0)
    ty = np.clip(np.minimum(v_loc, 1.0 - v_loc) * 14.0 - 0.45, 0.0, 1.0)
    tile = tx * ty
    pillow = np.sin(u_loc * math.pi) * np.sin(v_loc * math.pi)
    water_spots = np.clip((fbm(S, S, 10, 3, seed=701) - 0.55) * 2.5, 0.0, 1.0)

    height = np.clip(0.15 + 0.68 * tile + 0.15 * pillow * tile, 0.0, 1.0)
    tile_col = np.stack([
        118.0 + tvar * 18.0,
        196.0 + tvar * 12.0,
        228.0 + tvar * 12.0,
    ], axis=-1)
    grout_col = np.array([228.0, 232.0, 234.0], dtype=np.float32)
    albedo = grout_col * (1.0 - tile[:, :, None]) + tile_col * tile[:, :, None]

    # Glossy glazed ceramic (0.14..0.28) vs matte grout (0.92) & subtle lime/soap spots (0.42)
    rough = 0.92 * (1.0 - tile) + (0.14 + 0.24 * water_spots) * tile
    ao = np.clip(0.45 + 0.55 * tile, 0.35, 1.0)
    save_pbr_set("bath_tile", albedo, height, rough, metal_01=0.0, ao_01=ao, normal_strength=5.0)


def gen_kitchen_tile():
    """Warm Japanese checkerboard kitchen floor tiles with satin ceramic sheen, recessed grout & wear."""
    S = 512
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32) / S
    n = 6.0
    u_loc = (xx * n) % 1.0
    v_loc = (yy * n) % 1.0
    checker = ((np.floor(xx * n) + np.floor(yy * n)) % 2.0)

    tx = np.clip(np.minimum(u_loc, 1.0 - u_loc) * 20.0 - 0.35, 0.0, 1.0)
    ty = np.clip(np.minimum(v_loc, 1.0 - v_loc) * 20.0 - 0.35, 0.0, 1.0)
    tile = tx * ty
    wear = fbm(S, S, 8, 3, seed=710)
    scuffs = generate_scratches(S, S, count=14, seed=711, width_px=1.1, length_range=(0.04, 0.14))

    height = np.clip(0.22 + 0.72 * tile - scuffs * 0.15, 0.0, 1.0)
    c1 = np.array([246.0, 238.0, 222.0], dtype=np.float32)
    c2 = np.array([232.0, 218.0, 194.0], dtype=np.float32)
    tcol = c1 * (1.0 - checker[:, :, None]) + c2 * checker[:, :, None] + (wear[:, :, None] - 0.5) * 10.0
    albedo = np.array([186.0, 178.0, 164.0]) * (1.0 - tile[:, :, None]) + tcol * tile[:, :, None]

    rough = 0.90 * (1.0 - tile) + (0.28 + 0.22 * wear + 0.35 * scuffs) * tile
    ao = np.clip(0.50 + 0.50 * tile, 0.40, 1.0)
    save_pbr_set("kitchen_tile", albedo, height, rough, metal_01=0.0, ao_01=ao, normal_strength=4.2)


def gen_carport_blue():
    """Corrugated blue painted metal carport awning with oxidized chalky streaks & bolt-line rust."""
    S = 512
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32) / S
    ribs = np.sin(xx * 32.0 * math.pi) * 0.5 + 0.5
    n_ox = fbm(S, S, 7, 4, seed=801, stretch_x=1.4, stretch_y=0.5)
    n_rust = fbm(S, S, 16, 4, seed=802)
    scratches = generate_scratches(S, S, count=16, seed=803, width_px=1.2, length_range=(0.06, 0.22))

    # Rust forms along horizontal purlin lines & deep rib valleys
    purlin = np.exp(-(((yy * 3.0) % 1.0 - 0.5) / 0.09) ** 2)
    rust = np.clip((n_rust * 0.7 + purlin * 0.55 + (1.0 - ribs) * 0.25 - 0.82) * 4.5, 0.0, 1.0)
    oxidation = np.clip((n_ox - 0.54) * 2.4, 0.0, 1.0)

    # Height: crisp corrugated ribs + crusty rust bumps - scratch grooves
    height = np.clip(0.18 + 0.68 * ribs + rust * 0.14 * n_rust - scratches * 0.22, 0.0, 1.0)

    albedo = np.stack([
        62.0 + oxidation * 48.0,
        122.0 + oxidation * 36.0,
        210.0 + oxidation * 14.0,
    ], axis=-1)
    # Rust turns sienna-orange, scratches reveal bright galvanized zinc-steel!
    albedo = albedo * (1.0 - rust[:, :, None] * 0.85) + np.array([154.0, 74.0, 38.0]) * (rust[:, :, None] * 0.85)
    albedo = albedo * (1.0 - scratches[:, :, None] * 0.78) + np.array([204.0, 212.0, 218.0]) * (scratches[:, :, None] * 0.78)

    # Coupled Roughness & Metallic: painted sheet (rough 0.34, metal 0.32), chalky ox (rough 0.66), rust (rough 0.92, metal 0), scratches (rough 0.26, metal 0.88)!
    rough = np.clip(0.32 + 0.32 * oxidation + 0.58 * rust - 0.12 * scratches, 0.18, 0.96)
    metal = np.clip(0.32 * (1.0 - oxidation * 0.6) * (1.0 - rust) + 0.85 * scratches, 0.0, 0.95)
    save_pbr_set("carport_blue", albedo, height, rough, metal_01=metal, normal_strength=6.8)


def gen_asphalt_and_puddles():
    """Damp suburban Kasukabe asphalt with mineral aggregate, rain-soaked puddles & separate puddle mask."""
    S = 512
    agg = fbm(S, S, 48, 4, seed=901)
    macro = fbm(S, S, 6, 4, seed=902)
    cracks = generate_scratches(S, S, count=10, seed=903, width_px=1.6, length_range=(0.10, 0.32))
    # Smooth post-rain puddle mask (1 = glossy wet puddle, 0 = damp/dry aggregate)
    puddle = np.clip((macro - 0.46) * 3.8, 0.0, 1.0)

    # Puddles flatten out aggregate normal bumps into mirror-flat water!
    height = np.clip((0.45 + (agg - 0.5) * 0.42 - cracks * 0.35) * (1.0 - puddle * 0.92) + 0.52 * (puddle * 0.92), 0.0, 1.0)

    # Wet asphalt is physically much darker than dry asphalt!
    dry_col = np.stack([
        104.0 + (agg - 0.5) * 36.0,
        108.0 + (agg - 0.5) * 36.0,
        116.0 + (agg - 0.5) * 38.0,
    ], axis=-1)
    wet_col = dry_col * 0.56
    albedo = dry_col * (1.0 - puddle[:, :, None]) + wet_col * puddle[:, :, None]
    albedo -= cracks[:, :, None] * 42.0

    # Dry aggregate matte (0.86) -> wet rain puddles glossy mirror (0.07)!
    rough = 0.86 * (1.0 - puddle) + 0.07 * puddle
    save_pbr_set("asphalt_road", albedo, height, rough, metal_01=0.0, normal_strength=4.5)

    # Save dedicated roughness mask for MeshReflectorMaterial wet street puddles
    # (low value = mirror reflection, high value = matte dry asphalt)
    refl_rough = np.clip((0.88 * (1.0 - puddle) + 0.06 * puddle) * 255.0, 0, 255).astype(np.uint8)
    Image.fromarray(refl_rough, mode="L").save(os.path.join(OUT_DIR, "puddle_roughness.png"), "PNG", optimize=True)


def gen_painted_metals():
    """Weathered painted metals: Hiroshi's teal car (Misae's scuffs!) & rusty red mailbox/bike."""
    S = 512
    # 1) Hiroshi's Teal Sedan — glossy clearcoat + subtle micro-scratches & bare-metal parking scuffs!
    swirl = fbm(S, S, 18, 3, seed=910)
    scratches = generate_scratches(S, S, count=18, seed=911, width_px=1.2, length_range=(0.05, 0.20))
    chips = np.clip((fbm(S, S, 22, 3, seed=912) - 0.78) * 6.5, 0.0, 1.0)
    damage = np.clip(scratches + chips, 0.0, 1.0)

    height = np.clip(0.55 + (swirl - 0.5) * 0.03 - scratches * 0.30 - chips * 0.35, 0.0, 1.0)
    albedo = np.stack([
        34.0 + (swirl - 0.5) * 8.0,
        152.0 + (swirl - 0.5) * 10.0,
        178.0 + (swirl - 0.5) * 10.0,
    ], axis=-1)
    # Bare brushed steel revealed inside Misae's parking scratches!
    albedo = albedo * (1.0 - damage[:, :, None] * 0.82) + np.array([198.0, 204.0, 210.0]) * (damage[:, :, None] * 0.82)
    rough = np.clip(0.16 + 0.08 * swirl + 0.24 * damage, 0.12, 0.85)
    metal = np.clip(0.32 + 0.58 * damage, 0.0, 0.94)
    save_pbr_set("car_teal_pbr", albedo, height, rough, metal_01=metal, normal_strength=3.0)

    # 2) Weathered Red Enamel Metal (Mailbox & Bicycle) — glossy red + rust spots & chips!
    ox = fbm(S, S, 12, 4, seed=920)
    rust = np.clip((ox - 0.68) * 4.5, 0.0, 1.0)
    sc = generate_scratches(S, S, count=14, seed=921, width_px=1.3, length_range=(0.05, 0.18))
    height2 = np.clip(0.54 + rust * 0.18 - sc * 0.26, 0.0, 1.0)
    albedo2 = np.zeros((S, S, 3), dtype=np.float32)
    albedo2[:, :] = np.array([222.0, 52.0, 48.0])
    albedo2 = albedo2 * (1.0 - rust[:, :, None] * 0.82) + np.array([138.0, 62.0, 32.0]) * (rust[:, :, None] * 0.82)
    albedo2 = albedo2 * (1.0 - sc[:, :, None] * 0.72) + np.array([205.0, 208.0, 214.0]) * (sc[:, :, None] * 0.72)
    rough2 = np.clip(0.24 + 0.68 * rust + 0.12 * sc, 0.18, 0.95)
    metal2 = np.clip(0.28 * (1.0 - rust) + 0.62 * sc, 0.0, 0.92)
    save_pbr_set("red_metal_pbr", albedo2, height2, rough2, metal_01=metal2, normal_strength=3.6)


def gen_concrete_worn():
    """Weathered Japanese sidewalk, driveway & foundation concrete with aggregate pits, seams & damp stains."""
    S = 512
    n_agg = fbm(S, S, 28, 4, seed=930)
    n_stain = fbm(S, S, 5, 4, seed=931)
    damp = np.clip((n_stain - 0.56) * 2.6, 0.0, 1.0)
    cracks = generate_scratches(S, S, count=12, seed=932, width_px=1.4, length_range=(0.08, 0.24))

    height = np.clip(0.54 + (n_agg - 0.5) * 0.30 - cracks * 0.38, 0.0, 1.0)
    albedo = np.stack([
        208.0 + (n_agg - 0.5) * 24.0,
        202.0 + (n_agg - 0.5) * 22.0,
        192.0 + (n_agg - 0.5) * 20.0,
    ], axis=-1)
    albedo *= (1.0 - damp[:, :, None] * 0.26)
    albedo -= cracks[:, :, None] * 48.0

    # Dry pitted concrete (0.88), damp rain patches drop roughness (0.34)!
    rough = np.clip(0.84 + 0.12 * n_agg - 0.48 * damp + 0.14 * cracks, 0.28, 0.98)
    save_pbr_set("concrete_worn", albedo, height, rough, metal_01=0.0, normal_strength=4.2)


def gen_kotatsu_plaid():
    """Woven Japanese cotton tartan plaid kotatsu blanket with fabric weave normal & soft sheen."""
    S = 512
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32) / S
    weave = (np.sin(xx * 180.0 * math.pi) * np.sin(yy * 180.0 * math.pi)) * 0.5 + 0.5
    folds = fbm(S, S, 5, 3, seed=940)

    # Classic warm terracotta-red, mustard & cream plaid
    sx = (xx * 8.0) % 1.0
    sy = (yy * 8.0) % 1.0
    dark_band = ((sx < 0.24) | (sy < 0.24)).astype(np.float32)
    gold_line = (((np.abs(sx - 0.56) < 0.045) | (np.abs(sy - 0.56) < 0.045))).astype(np.float32)
    cream_line = (((np.abs(sx - 0.68) < 0.022) | (np.abs(sy - 0.68) < 0.022))).astype(np.float32)

    albedo = np.zeros((S, S, 3), dtype=np.float32)
    albedo[:, :] = np.array([216.0, 90.0, 56.0])
    albedo = albedo * (1.0 - dark_band[:, :, None] * 0.24)
    albedo = albedo * (1.0 - gold_line[:, :, None]) + np.array([244.0, 206.0, 96.0]) * gold_line[:, :, None]
    albedo = albedo * (1.0 - cream_line[:, :, None]) + np.array([250.0, 242.0, 224.0]) * cream_line[:, :, None]
    albedo += (weave[:, :, None] - 0.5) * 14.0

    height = np.clip(0.45 + 0.28 * weave + (folds - 0.5) * 0.24, 0.0, 1.0)
    rough = 0.80 + 0.14 * (1.0 - weave)
    save_pbr_set("kotatsu_plaid", albedo, height, rough, metal_01=0.0, normal_strength=2.8)


def gen_grass_lawn():
    """Sunlit Kasukabe lawn with organic soil/blade relief, sunlit patches & subtle morning dew sheen."""
    S = 512
    n_patch = fbm(S, S, 6, 4, seed=301)
    n_blades = fbm(S, S, 36, 4, seed=302)
    dew = np.clip((fbm(S, S, 10, 3, seed=303) - 0.58) * 2.5, 0.0, 1.0)

    albedo = np.stack([
        96.0 + n_patch * 44.0 + (n_blades - 0.5) * 24.0,
        162.0 + n_patch * 48.0 + (n_blades - 0.5) * 28.0,
        72.0 + n_patch * 24.0 + (n_blades - 0.5) * 16.0,
    ], axis=-1)

    height = np.clip(0.35 + 0.55 * n_blades + (n_patch - 0.5) * 0.15, 0.0, 1.0)
    # Matte grass with subtle morning dew specular patches
    rough = np.clip(0.88 - 0.28 * dew + 0.08 * (1.0 - n_blades), 0.52, 0.96)
    save_pbr_set("grass_lawn", albedo, height, rough, metal_01=0.0, normal_strength=3.6)


def gen_signs():
    """Crisp ceramic NOHARA nameplate, SHIRO doghouse sign, Tokonoma scroll, and Chocobi wrap."""
    f_big = _find_cjk_font(48)
    f_sm = _find_cjk_font(20)

    img = Image.new("RGB", (256, 128), (248, 244, 234))
    draw = ImageDraw.Draw(img)
    draw.rectangle([6, 6, 250, 122], outline=(62, 46, 36), width=5)
    draw.text((128, 46), "NOHARA", fill=(42, 32, 26), font=f_big, anchor="mm")
    draw.text((128, 92), "KASUKABE 1-2", fill=(186, 68, 48), font=f_sm, anchor="mm")
    img.save(os.path.join(OUT_DIR, "sign_nohara.png"), "PNG", optimize=True)

    img = Image.new("RGB", (256, 128), (250, 248, 242))
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle([6, 6, 250, 122], radius=16, outline=(46, 134, 222), width=6)
    draw.text((128, 64), "SHIRO", fill=(46, 134, 222), font=f_big, anchor="mm")
    img.save(os.path.join(OUT_DIR, "sign_shiro.png"), "PNG", optimize=True)

    img = Image.new("RGB", (256, 512), (242, 232, 206))
    draw = ImageDraw.Draw(img)
    draw.rectangle([16, 20, 240, 492], outline=(118, 92, 62), width=12)
    for cy in [120, 200, 285, 365]:
        draw.line([88, cy, 168, cy - 8], fill=(38, 34, 30), width=12)
        draw.line([128, cy - 26, 124, cy + 28], fill=(38, 34, 30), width=10)
    draw.rectangle([168, 405, 202, 442], fill=(198, 52, 42))
    img.save(os.path.join(OUT_DIR, "scroll_tokonoma.png"), "PNG", optimize=True)

    img = Image.new("RGB", (256, 256), (246, 126, 168))
    draw = ImageDraw.Draw(img)
    draw.rectangle([0, 92, 256, 164], fill=(112, 214, 128))
    for sx in range(28, 256, 54):
        for sy in [42, 212]:
            draw.ellipse([sx - 12, sy - 12, sx + 12, sy + 12], fill=(254, 232, 92))
    draw.text((128, 128), "CHOCOBI", fill=(255, 255, 255), font=_find_cjk_font(34), anchor="mm")
    img.save(os.path.join(OUT_DIR, "chocobi_tex.png"), "PNG", optimize=True)


def generate_all():
    gen_roof_tiles()
    gen_wall_plaster()
    gen_wall_siding()
    gen_brick_pillar()
    gen_yellow_wall()
    gen_wood_floor()
    gen_dark_wood_worn()
    gen_tatami_mat()
    gen_bath_tile()
    gen_kitchen_tile()
    gen_carport_blue()
    gen_asphalt_and_puddles()
    gen_painted_metals()
    gen_concrete_worn()
    gen_kotatsu_plaid()
    gen_grass_lawn()
    gen_signs()
    print(f"[PBR Textures] Generated all coupled Albedo + Normal + ORM maps in {OUT_DIR}")


if __name__ == "__main__":
    generate_all()
