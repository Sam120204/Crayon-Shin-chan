"""Build an architecturally faithful, richly textured 3D Crayon Shin-chan Nohara House (野原家) in Blender 4.0.

Combines authentic anime details from reference 3D models:
- Two-tier crimson-terracotta tiled roofs with crisp white fascia trim, gutters, downspouts & Yagi TV antenna
- Warm cream plaster 1F + horizontal Japanese clapboard siding 2F + cantilevered front balcony with metal railings
- Iconic warm ochre-yellow perimeter wall, white wooden picket front fence, brick gate pillars with "NOHARA" sign & red postbox
- Iconic BLUE corrugated carport roof over Hiroshi's sculpted teal sedan & Misae's bicycle
- White wooden Shiro doghouse with blue gable roof, slatted vent & "SHIRO" plaque
- Fully furnished cutaway-ready 1F & 2F rooms with hand-painted anime textures packed directly into the GLB
"""
import math
import os
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import bpy
from utils import (
    clear_scene,
    clear_mat_cache,
    make_mat,
    make_textured_mat,
    make_pbr_mat,
    make_empty,
    assign_mat,
    apply_box_uv,
    apply_planar_face_uv,
    add_box,
    add_box_bounds,
    add_cylinder,
    add_sphere,
    add_prism_roof,
    add_gable_roof,
    export_glb,
)


def make_materials():
    return {
        # Full Coupled PBR Materials (Albedo + Tangent Normal + Packed ORM: AO/Roughness/Metallic)
        "plaster": make_pbr_mat("Ext_Plaster", "wall_plaster", normal_strength=0.90),
        "siding_2f": make_pbr_mat("Ext_Siding2F", "wall_siding", normal_strength=1.05),
        "plaster_inner": make_pbr_mat("Int_Plaster", "wall_plaster", normal_strength=0.55),
        "roof_red": make_pbr_mat("Roof_Terracotta", "roof_tiles", normal_strength=1.15),
        "roof_ridge": make_pbr_mat("Roof_Ridge", "roof_tiles", normal_strength=0.80),
        "fascia_white": make_pbr_mat("Roof_WhiteTrim", "wall_plaster", normal_strength=0.35),
        "carport_blue": make_pbr_mat("Carport_BlueRoof", "carport_blue", normal_strength=1.20),
        "grass": make_pbr_mat("Yard_Grass", "grass_lawn", normal_strength=0.85),
        "asphalt": make_pbr_mat("Road_Asphalt", "asphalt_road", normal_strength=1.10),
        "brick": make_pbr_mat("Gate_Brick", "brick_pillar", normal_strength=1.25),
        "yellow_wall": make_pbr_mat("Fence_YellowWall", "yellow_wall", normal_strength=1.10),
        "wood_floor": make_pbr_mat("Wood_Floor", "wood_floor", normal_strength=0.95),
        "tatami": make_pbr_mat("Tatami_Mat", "tatami_mat", normal_strength=0.95),
        "kitchen_floor": make_pbr_mat("Kitchen_Tile", "kitchen_tile", normal_strength=0.85),
        "bath_tile": make_pbr_mat("Bath_BlueTile", "bath_tile", normal_strength=0.95),
        "kotatsu_blanket": make_pbr_mat("Kotatsu_Plaid", "kotatsu_plaid", normal_strength=0.85),
        "trim_wood": make_pbr_mat("Wood_TrimDark", "dark_wood_worn", normal_strength=0.95),
        "wood_warm": make_pbr_mat("Wood_Warm", "wood_floor", normal_strength=0.75),
        "wood_engawa": make_pbr_mat("Wood_Engawa", "wood_floor", normal_strength=0.90),
        "concrete": make_pbr_mat("Concrete", "concrete_worn", normal_strength=0.95),
        "concrete_dark": make_pbr_mat("Concrete_Foundation", "concrete_worn", normal_strength=1.05),
        "stone": make_pbr_mat("Yard_Stone", "concrete_worn", normal_strength=1.15),
        "car_teal": make_pbr_mat("Car_Teal", "car_teal_pbr", normal_strength=0.75),
        "mailbox_red": make_pbr_mat("Mailbox_Red", "red_metal_pbr", normal_strength=0.85),
        "bike_red": make_pbr_mat("Bike_Red", "red_metal_pbr", normal_strength=0.75),
        "sign_nohara": make_textured_mat("Sign_Nohara", "sign_nohara.png", roughness=0.35),
        "sign_shiro": make_textured_mat("Sign_Shiro", "sign_shiro.png", roughness=0.38),
        "scroll_ink": make_textured_mat("Scroll_Tokonoma", "scroll_tokonoma.png", roughness=0.86),
        "chocobi": make_textured_mat("Chocobi_Wrap", "chocobi_tex.png", roughness=0.45),

        # Clean Accent & Optical Materials (Glass, Water, Ceramic, Emissive Lamps)
        "picket_white": make_pbr_mat("Fence_WhitePicket", "wall_siding", normal_strength=0.45),
        "wood_light": make_pbr_mat("Wood_Light", "wood_floor", normal_strength=0.55),
        "road_line": make_mat("Road_Line", "#F5F2E8", roughness=0.88),
        "glass": make_mat("Window_Glass", "#B8E4F8", roughness=0.06, metallic=0.05, alpha=0.34),
        "window_frame": make_pbr_mat("Window_Frame", "dark_wood_worn", normal_strength=0.75),
        "genkan_tile": make_pbr_mat("Genkan_YellowTile", "kitchen_tile", normal_strength=0.80),
        "bath_water": make_mat("Bath_Water", "#4AC6EE", roughness=0.06, alpha=0.66),
        "ceramic": make_mat("Ceramic_White", "#F8FAFC", roughness=0.18),
        "metal": make_mat("Metal_Chrome", "#CFD8E2", roughness=0.22, metallic=0.88),
        "metal_dark": make_mat("Metal_Dark", "#353942", roughness=0.38, metallic=0.72),
        "shiro_roof": make_mat("Shiro_BlueRoof", "#3676D3"),
        "shiro_wall": make_pbr_mat("Shiro_WhiteWood", "wall_siding", normal_strength=0.70),
        "kotatsu_trim": make_mat("Kotatsu_Trim", "#EBC756", roughness=0.86),
        "rug_green": make_pbr_mat("Living_Rug", "tatami_mat", normal_strength=0.65),
        "cushion_blue": make_mat("Zabuton_Blue", "#4A84AC", roughness=0.88),
        "cushion_yellow": make_mat("Zabuton_Yellow", "#EDBE4C", roughness=0.88),
        "cushion_pink": make_mat("Zabuton_Pink", "#E68296", roughness=0.88),
        "tv_body": make_mat("TV_Body", "#3A3F48", roughness=0.38, metallic=0.15),
        "tv_screen": make_mat("TV_Screen", "#1A1E26", roughness=0.12),
        "mint_fridge": make_mat("Kitchen_Mint", "#C2E6D2", roughness=0.22, metallic=0.15),
        "curry_pot": make_mat("Curry_PotRed", "#D43D38", roughness=0.24, metallic=0.32),
        "futon_white": make_mat("Futon_White", "#F8F5EE", roughness=0.90),
        "futon_blue": make_mat("Futon_Blue", "#5594CE", roughness=0.88),
        "futon_pink": make_mat("Futon_Pink", "#ED8498", roughness=0.88),
        "fusuma": make_pbr_mat("Fusuma_Paper", "wall_plaster", normal_strength=0.40),
        "yellow_bucket": make_mat("Kerorin_Yellow", "#F7C422", roughness=0.28),
        "car_glass": make_mat("Car_Glass", "#1C2E3C", roughness=0.06, metallic=0.15, alpha=0.76),
        "tire_black": make_mat("Tire_Black", "#1D1F24", roughness=0.86),
        "headlight": make_mat("Headlight", "#FFF6C2", roughness=0.12, emission_hex="#FFE280", emission_strength=1.4),
        "taillight": make_mat("Taillight", "#E2322E", roughness=0.18, emission_hex="#C9221E", emission_strength=0.4),
        "trunk": make_pbr_mat("Tree_Trunk", "dark_wood_worn", normal_strength=1.10),
        "sakura": make_mat("Sakura_Pink", "#F5B2C8", roughness=0.86),
        "sakura_light": make_mat("Sakura_Light", "#FADAE6", roughness=0.88),
        "sakura_deep": make_mat("Sakura_Deep", "#E58CAD", roughness=0.85),
        "shrub": make_pbr_mat("Shrub_Green", "grass_lawn", normal_strength=0.90),
        "shrub_hi": make_pbr_mat("Shrub_Light", "grass_lawn", normal_strength=0.75),
        "flower_pink": make_mat("Flower_Pink", "#EE74A2", roughness=0.76),
        "flower_yellow": make_mat("Flower_Yellow", "#F5D050", roughness=0.76),
        "flower_blue": make_mat("Flower_Blue", "#6298EB", roughness=0.76),
        "cardboard": make_pbr_mat("Cardboard", "wood_floor", normal_strength=0.55),
        "lamp_glow": make_mat("Lamp_Glow", "#FFF0B8", roughness=0.25, emission_hex="#FFD97D", emission_strength=2.2),
        "action_kamen": make_mat("ActionKamen_Blue", "#2F72D0", roughness=0.30, metallic=0.18),
        "kibble": make_mat("Dog_Kibble", "#754626", roughness=0.88),
        "tatami_border": make_mat("Tatami_Border", "#365630", roughness=0.86),
    }


def add_window(name, x, y, z, width, height, axis, M, parent):
    """Framed Japanese sliding window with warm dark-wood casing and crisp sill."""
    grp = make_empty(name, (x, y, z), parent=parent)
    ft = 0.065
    fd = 0.18
    if axis == "X":
        add_box(f"{name}_Top", (width + 0.06, fd, ft), (0, 0, height / 2), mat=M["window_frame"], parent=grp, bevel=0.01)
        add_box(f"{name}_Bot", (width + 0.12, fd + 0.08, ft), (0, 0, -height / 2), mat=M["fascia_white"], parent=grp, bevel=0.01)
        add_box(f"{name}_L", (ft, fd, height), (-width / 2, 0, 0), mat=M["window_frame"], parent=grp)
        add_box(f"{name}_R", (ft, fd, height), (width / 2, 0, 0), mat=M["window_frame"], parent=grp)
        add_box(f"{name}_Mid", (ft * 0.65, fd * 0.72, height), (0, 0, 0), mat=M["window_frame"], parent=grp)
        add_box(f"{name}_Glass", (width - ft, 0.03, height - ft), (0, 0, 0), mat=M["glass"], parent=grp)
    else:
        add_box(f"{name}_Top", (fd, width + 0.06, ft), (0, 0, height / 2), mat=M["window_frame"], parent=grp, bevel=0.01)
        add_box(f"{name}_Bot", (fd + 0.08, width + 0.12, ft), (0, 0, -height / 2), mat=M["fascia_white"], parent=grp, bevel=0.01)
        add_box(f"{name}_L", (fd, ft, height), (0, -width / 2, 0), mat=M["window_frame"], parent=grp)
        add_box(f"{name}_R", (fd, ft, height), (0, width / 2, 0), mat=M["window_frame"], parent=grp)
        add_box(f"{name}_Mid", (fd * 0.72, ft * 0.65, height), (0, 0, 0), mat=M["window_frame"], parent=grp)
        add_box(f"{name}_Glass", (0.03, width - ft, height - ft), (0, 0, 0), mat=M["glass"], parent=grp)
    return grp


def add_sloped_eave(name, x0, x1, y0, y1, z_low, z_high, slope_toward, mat, parent, uv_scale=0.52):
    """Build a crisp sloped tiled roof eave slab sloping down toward 'S', 'N', 'W', or 'E'."""
    mesh = bpy.data.meshes.new(name + "_Mesh")
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    thick = 0.14

    def z_at(x, y):
        if slope_toward == "S":
            t = (y - y0) / max(0.001, (y1 - y0))
        elif slope_toward == "N":
            t = (y1 - y) / max(0.001, (y1 - y0))
        elif slope_toward == "W":
            t = (x - x0) / max(0.001, (x1 - x0))
        else:
            t = (x1 - x) / max(0.001, (x1 - x0))
        return z_low + t * (z_high - z_low)

    corners = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    verts = [(cx, cy, z_at(cx, cy) - thick) for (cx, cy) in corners] + [
        (cx, cy, z_at(cx, cy)) for (cx, cy) in corners
    ]
    faces = [
        (0, 3, 2, 1),
        (4, 5, 6, 7),
        (0, 1, 5, 4),
        (1, 2, 6, 5),
        (2, 3, 7, 6),
        (3, 0, 4, 7),
    ]
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    apply_box_uv(obj, scale=uv_scale)
    if mat:
        assign_mat(obj, mat)
    if parent:
        obj.parent = parent
    return obj


def build_yard(M):
    yard = make_empty("Yard_Group", (0, 0, 0))

    # --- BASE GROUND, TEXTURED ANIME LAWN & SUBURBAN STREET ---
    add_box_bounds("Ground_Sub", -9.6, 9.6, -8.8, 6.8, -0.35, -0.02, mat=M["concrete"], parent=yard)
    add_box_bounds("Yard_GrassMain", -7.2, 7.2, -5.8, 5.2, -0.02, 0.035, mat=M["grass"], parent=yard, uv_scale=0.38)

    # Suburban sidewalk, curb & textured asphalt road
    add_box_bounds("Front_Sidewalk", -9.6, 9.6, -6.55, -5.80, -0.02, 0.065, mat=M["concrete"], parent=yard)
    add_box_bounds("Front_Curb", -9.6, 9.6, -6.62, -6.52, -0.02, 0.085, mat=M["stone"], parent=yard)
    add_box_bounds("Front_Road", -9.6, 9.6, -8.80, -6.58, -0.02, 0.025, mat=M["asphalt"], parent=yard, uv_scale=0.32)
    for rx in range(-8, 9, 3):
        add_box(f"Road_Dash_{rx}", (1.45, 0.14, 0.015), (rx, -7.65, 0.032), mat=M["road_line"], parent=yard)

    # Concrete driveway & carport pad
    add_box_bounds("Carport_Pad", 2.35, 6.95, -5.88, -0.68, 0.0, 0.055, mat=M["concrete"], parent=yard)

    # Stepping stones from Front Gate to Entrance
    for i, sy in enumerate([-5.25, -4.45, -3.65, -2.85, -2.08]):
        sx = 1.05 + (0.12 if i % 2 == 0 else -0.10)
        add_cylinder(f"StepStone_{i}", 0.34, 0.055, location=(sx, sy, 0.042), mat=M["stone"], parent=yard)

    # --- ICONIC NOHARA PERIMETER: OCHRE-YELLOW WALLS + WHITE FRONT PICKET FENCE + BRICK PILLARS ---
    # Ochre-yellow concrete perimeter walls (West, East, Back, and short front-right corner)
    add_box_bounds("Fence_West", -7.28, -7.04, -5.85, 5.25, 0.0, 1.15, mat=M["yellow_wall"], parent=yard, bevel=0.02, uv_scale=0.55)
    add_box_bounds("Fence_East", 7.04, 7.28, -5.85, 5.25, 0.0, 1.15, mat=M["yellow_wall"], parent=yard, bevel=0.02, uv_scale=0.55)
    add_box_bounds("Fence_North", -7.28, 7.28, 5.02, 5.26, 0.0, 1.15, mat=M["yellow_wall"], parent=yard, bevel=0.02, uv_scale=0.55)
    add_box_bounds("Fence_FrontMid", 2.02, 2.55, -5.92, -5.72, 0.0, 0.96, mat=M["yellow_wall"], parent=yard, bevel=0.02, uv_scale=0.55)
    add_box_bounds("Fence_FrontR", 6.58, 7.28, -5.92, -5.72, 0.0, 0.96, mat=M["yellow_wall"], parent=yard, bevel=0.02, uv_scale=0.55)

    # Front garden low concrete curb + CRISP WHITE WOODEN PICKET FENCE (X = -7.04 to -0.08)
    add_box_bounds("Fence_FrontCurb", -7.15, -0.05, -5.94, -5.70, 0.0, 0.24, mat=M["yellow_wall"], parent=yard, bevel=0.02, uv_scale=0.6)
    add_box_bounds("Picket_RailLow", -7.02, -0.05, -5.84, -5.78, 0.42, 0.48, mat=M["picket_white"], parent=yard)
    add_box_bounds("Picket_RailHi", -7.02, -0.05, -5.84, -5.78, 0.86, 0.92, mat=M["picket_white"], parent=yard)
    px = -6.92
    pidx = 0
    while px <= -0.14:
        add_box(f"Picket_{pidx}", (0.11, 0.035, 0.82), (px, -5.86, 0.65), mat=M["picket_white"], parent=yard, bevel=0.008)
        # Cute pointed picket cap
        add_box(f"PicketTip_{pidx}", (0.075, 0.035, 0.075), (px, -5.86, 1.07), rotation=(0, math.pi / 4, 0), mat=M["picket_white"], parent=yard)
        px += 0.22
        pidx += 1

    # Reddish-brown Brick Gate Pillars + Terracotta Caps + "NOHARA" Sign + Red Mailbox
    add_box_bounds("Gate_PillarL", -0.08, 0.34, -6.04, -5.62, 0.0, 1.38, mat=M["brick"], parent=yard, bevel=0.02, uv_scale=0.8)
    add_box_bounds("Gate_PillarR", 1.76, 2.18, -6.04, -5.62, 0.0, 1.38, mat=M["brick"], parent=yard, bevel=0.02, uv_scale=0.8)
    add_box("Gate_CapL", (0.48, 0.48, 0.09), (0.13, -5.83, 1.41), mat=M["roof_ridge"], parent=yard, bevel=0.02)
    add_box("Gate_CapR", (0.48, 0.48, 0.09), (1.97, -5.83, 1.41), mat=M["roof_ridge"], parent=yard, bevel=0.02)
    # Painted "NOHARA" nameplate plaque
    sign_n = add_box("Nohara_Nameplate", (0.34, 0.04, 0.17), (0.13, -6.06, 1.06), mat=M["sign_nohara"], parent=yard)
    apply_planar_face_uv(sign_n)
    # Bright red Japanese mailbox
    add_box("Red_Mailbox", (0.28, 0.24, 0.36), (1.97, -6.08, 1.02), mat=M["mailbox_red"], parent=yard, bevel=0.035)
    add_box("Red_Mailbox_Slot", (0.18, 0.04, 0.04), (1.97, -6.20, 1.11), mat=M["metal_dark"], parent=yard)
    # Welcoming dark-wood open gate leaves
    add_box("Gate_LeafL", (0.66, 0.06, 0.90), (0.36, -5.42, 0.54), rotation=(0, 0, 1.12), mat=M["trim_wood"], parent=yard, bevel=0.01)
    add_box("Gate_LeafR", (0.66, 0.06, 0.90), (1.74, -5.42, 0.54), rotation=(0, 0, -1.12), mat=M["trim_wood"], parent=yard, bevel=0.01)

    # --- SHIRO'S WHITE WOODEN DOGHOUSE WITH BLUE GABLE ROOF & "SHIRO" PLAQUE ---
    doghouse = make_empty("Shiro_Doghouse", (-4.49, -3.08, 0.035), parent=yard)
    doghouse.rotation_euler.z = 0.57
    doghouse.scale = (0.91, 0.91, 0.91)
    add_box("Doghouse_Floor", (1.08, 1.18, 0.08), (0, 0, 0.04), mat=M["wood_engawa"], parent=doghouse, bevel=0.015)
    add_box("Doghouse_WallL", (0.08, 1.06, 0.72), (-0.44, 0, 0.44), mat=M["shiro_wall"], parent=doghouse)
    add_box("Doghouse_WallR", (0.08, 1.06, 0.72), (0.44, 0, 0.44), mat=M["shiro_wall"], parent=doghouse)
    # Side vent slats (authentic `sadraccoon03` detail!)
    for vz in [0.46, 0.56, 0.66]:
        add_box(f"Doghouse_Vent_{vz}", (0.04, 0.48, 0.035), (0.49, 0, vz), mat=M["shiro_roof"], parent=doghouse)
    add_box("Doghouse_WallBack", (0.96, 0.08, 0.72), (0, 0.48, 0.44), mat=M["shiro_wall"], parent=doghouse)
    # A continuous arch above the opening, with a recessed inner reveal.
    depth = 0.08
    contour = [(-0.48, 0.08), (-0.235, 0.08)]
    for i in range(25):
        a = math.pi * i / 24
        contour.append((-0.235 * math.cos(a), 0.355 + 0.235 * math.sin(a)))
    contour.extend([(0.235, 0.08), (0.48, 0.08), (0.48, 0.79), (0, 1.13), (-0.48, 0.79)])
    n = len(contour)
    vertices = [(x, y, z) for y in (-0.54, -0.54 + depth) for x, z in contour]
    faces = [tuple(range(n)), tuple(reversed(range(n, n * 2)))]
    for i in range(n):
        j = (i + 1) % n
        faces.append((j, i, i+n, j+n))
    facade_mesh = bpy.data.meshes.new("Kennel_Arch")
    facade_mesh.from_pydata(vertices, [], faces)
    facade = bpy.data.objects.new("Doghouse_Arch", facade_mesh)
    bpy.context.scene.collection.objects.link(facade)
    assign_mat(facade, M["shiro_wall"])
    apply_box_uv(facade)
    facade.parent = doghouse
    add_gable_roof("Doghouse_Gable", 0.96, 0.97, 0.34, ridge_along="Y",
                   location=(0, 0.025, 0.79), mat=M["shiro_wall"], parent=doghouse)
    trim = make_mat("Kennel_Trim", "#B6E4FA")
    for side in (-1, 1):
        slope = (0, side * math.atan(0.70), 0)
        add_box("Doghouse_Roof", (0.77, 1.31, 0.074), (side*0.292, 0, 0.96),
                rotation=slope, parent=doghouse, mat=M["shiro_roof"], bevel=0.012)
        add_box("Doghouse_Eaves", (0.77, 0.03, 0.034), (side*0.292, -0.65, 0.93),
                rotation=slope, parent=doghouse, mat=trim, bevel=0.006)
    add_cylinder("Doghouse_Ridge", 0.05, 1.34, (0, 0, 1.16), (math.pi/2, 0, 0),
                 mat=M["shiro_roof"], parent=doghouse)
    sign_s = add_box("Doghouse_Sign", (0.44, 0.042, 0.17), (0, -0.568, 0.745),
                     mat=M["sign_shiro"], parent=doghouse)
    apply_planar_face_uv(sign_s)
    # Red dog bowl with kibble
    add_cylinder("Dog_Bowl", 0.16, 0.08, radius_top=0.14, location=(0.40, -0.81, 0.04), mat=M["mailbox_red"], parent=doghouse)
    add_sphere("Dog_Kibble", 0.11, location=(0.40, -0.81, 0.072), scale=(1.0, 1.0, 0.42), mat=M["kibble"], parent=doghouse)

    # Individual pieces break up the flat surface of the kibble.
    for i in range(12):
        a = math.tau * i / 12
        r = 0.076 if i % 2 else 0.042
        add_sphere("Dog_Kibble_Piece", 0.023, (0.40 + r*math.cos(a), -0.81 + r*math.sin(a), 0.114 - r*0.18),
                   mat=M["kibble"], parent=doghouse, segments=10, rings=6)

    # --- WOODEN ENGAWA PORCH (along Living Room front) ---
    add_box_bounds("Engawa_Deck", -5.55, -0.25, -2.38, -1.48, 0.16, 0.24, mat=M["wood_floor"], parent=yard, bevel=0.015, uv_scale=0.6)
    for px in [-5.3, -3.6, -1.9, -0.45]:
        add_box(f"Engawa_Post_{px}", (0.12, 0.12, 0.18), (px, -2.25, 0.09), mat=M["trim_wood"], parent=yard)
    add_box("Engawa_StepStone", (0.90, 0.46, 0.12), (-2.9, -2.66, 0.06), mat=M["stone"], parent=yard, bevel=0.035)

    build_porch_garden(yard, M)

    # --- LAUNDRY POLE (Monohoshi) WITH SHIN-CHAN'S CLOTHES ---
    laundry = make_empty("Yard_Laundry", (-6.22, -1.05, 0.035), parent=yard)
    add_cylinder("Laundry_Post1", 0.032, 1.65, location=(0, -0.9, 0.82), mat=M["metal"], parent=laundry)
    add_cylinder("Laundry_Post2", 0.032, 1.65, location=(0, 0.9, 0.82), mat=M["metal"], parent=laundry)
    add_cylinder("Laundry_Bar", 0.022, 2.0, location=(0, 0, 1.55), rotation=(math.pi / 2, 0, 0), mat=M["metal"], parent=laundry)
    add_box("Hang_Shirt", (0.05, 0.42, 0.46), (0, -0.45, 1.25), mat=M["mailbox_red"], parent=laundry, bevel=0.02)
    add_box("Hang_Shorts", (0.05, 0.34, 0.32), (0, 0.05, 1.32), mat=M["yellow_bucket"], parent=laundry, bevel=0.02)
    add_box("Hang_Towel", (0.04, 0.36, 0.56), (0, 0.52, 1.20), mat=M["futon_white"], parent=laundry, bevel=0.015)

    # --- HIROSHI'S SCULPTED TEAL COMPACT SEDAN (Interactive!) ---
    car = make_empty("Garage_Car", (4.65, -3.25, 0.06), parent=yard)
    add_box("Car_Chassis", (1.72, 3.72, 0.56), (0, 0, 0.50), mat=M["car_teal"], parent=car, bevel=0.14, bevel_segments=3)
    add_box("Car_Cabin", (1.48, 1.88, 0.54), (0, 0.16, 1.00), mat=M["car_teal"], parent=car, bevel=0.14, bevel_segments=3)
    add_box("Car_Windshield", (1.36, 1.64, 0.38), (0, 0.16, 1.01), mat=M["car_glass"], parent=car, bevel=0.05)
    add_box("Car_SideGlass", (1.51, 1.50, 0.34), (0, 0.16, 1.01), mat=M["car_glass"], parent=car, bevel=0.02)
    # Front grille + side mirrors
    add_box("Car_Grille", (0.68, 0.06, 0.16), (0, -1.85, 0.56), mat=M["metal_dark"], parent=car, bevel=0.02)
    add_box("Car_MirrorL", (0.16, 0.10, 0.10), (-0.86, -0.58, 0.88), mat=M["car_teal"], parent=car, bevel=0.025)
    add_box("Car_MirrorR", (0.16, 0.10, 0.10), (0.86, -0.58, 0.88), mat=M["car_teal"], parent=car, bevel=0.025)
    add_box("Car_BumperF", (1.76, 0.18, 0.22), (0, -1.84, 0.34), mat=M["metal_dark"], parent=car, bevel=0.05)
    add_box("Car_BumperB", (1.76, 0.18, 0.22), (0, 1.84, 0.34), mat=M["metal_dark"], parent=car, bevel=0.05)
    add_box("Car_HeadlightL", (0.32, 0.08, 0.17), (-0.58, -1.85, 0.58), mat=M["headlight"], parent=car, bevel=0.03)
    add_box("Car_HeadlightR", (0.32, 0.08, 0.17), (0.58, -1.85, 0.58), mat=M["headlight"], parent=car, bevel=0.03)
    add_box("Car_TaillightL", (0.34, 0.08, 0.15), (-0.58, 1.85, 0.58), mat=M["taillight"], parent=car, bevel=0.02)
    add_box("Car_TaillightR", (0.34, 0.08, 0.15), (0.58, 1.85, 0.58), mat=M["taillight"], parent=car, bevel=0.02)
    add_box("Car_Plate", (0.36, 0.05, 0.16), (0, -1.88, 0.38), mat=M["ceramic"], parent=car)
    for wx, wy in [(-0.86, -1.16), (0.86, -1.16), (-0.86, 1.16), (0.86, 1.16)]:
        add_cylinder(f"Car_Wheel_{wx}_{wy}", 0.31, 0.22, location=(wx, wy, 0.31), rotation=(0, math.pi / 2, 0), mat=M["tire_black"], parent=car)
        add_cylinder(f"Car_Rim_{wx}_{wy}", 0.17, 0.24, location=(wx, wy, 0.31), rotation=(0, math.pi / 2, 0), mat=M["metal"], parent=car)

    # --- MISAE'S MAMACHARI BICYCLE ---
    bike = make_empty("Misae_Bicycle", (2.55, -1.75, 0.06), parent=yard)
    bike.rotation_euler = (0, 0, -0.35)
    add_cylinder("Bike_WheelF", 0.28, 0.05, location=(0, -0.52, 0.28), rotation=(0, math.pi / 2, 0), mat=M["tire_black"], parent=bike)
    add_cylinder("Bike_WheelB", 0.28, 0.05, location=(0, 0.52, 0.28), rotation=(0, math.pi / 2, 0), mat=M["tire_black"], parent=bike)
    add_cylinder("Bike_Frame1", 0.025, 0.92, location=(0, 0.0, 0.44), rotation=(1.35, 0, 0), mat=M["bike_red"], parent=bike)
    add_cylinder("Bike_HandlePost", 0.022, 0.65, location=(0, -0.42, 0.62), rotation=(-0.22, 0, 0), mat=M["metal"], parent=bike)
    add_cylinder("Bike_HandleBar", 0.020, 0.48, location=(0, -0.35, 0.92), rotation=(0, math.pi / 2, 0), mat=M["metal_dark"], parent=bike)
    add_box("Bike_Basket", (0.28, 0.24, 0.22), (0, -0.56, 0.78), mat=M["wood_warm"], parent=bike, bevel=0.025)
    add_box("Bike_Seat", (0.16, 0.22, 0.07), (0, 0.22, 0.76), mat=M["trim_wood"], parent=bike, bevel=0.025)

    # --- LAYERED GHIBLI-STYLE GARDEN SHRUBS, HYDRANGEAS & LUSH SAKURA TREE ---
    shrub_spots = [
        (-6.4, -5.25, 0.42), (-5.7, -5.32, 0.35), (-3.15, -5.32, 0.38),
        (-2.45, -5.35, 0.31), (-0.52, -5.30, 0.34), (6.5, -0.35, 0.44),
    ]
    flower_mats = [M["flower_pink"], M["flower_blue"], M["flower_yellow"]]
    for i, (sx, sy, sr) in enumerate(shrub_spots):
        add_sphere(f"Shrub_{i}_a", sr, location=(sx, sy, sr * 0.72), scale=(1.15, 1.0, 0.85), mat=M["shrub"], parent=yard)
        add_sphere(f"Shrub_{i}_b", sr * 0.72, location=(sx + 0.22, sy + 0.10, sr * 0.85), mat=M["shrub_hi"], parent=yard)
        add_sphere(f"Flower_{i}_a", 0.11, location=(sx - 0.12, sy - 0.20, sr * 1.06), mat=flower_mats[i % 3], parent=yard)
        add_sphere(f"Flower_{i}_b", 0.095, location=(sx + 0.16, sy - 0.14, sr * 0.96), mat=flower_mats[(i + 1) % 3], parent=yard)

    # Multi-clustered painterly Sakura Tree in back-left garden corner
    tree = make_empty("Yard_SakuraTree", (-6.35, 3.6, 0.035), parent=yard)
    add_cylinder("Tree_Trunk", 0.26, 2.45, radius_top=0.14, location=(0, 0, 1.2), mat=M["trunk"], parent=tree)
    add_cylinder("Tree_Branch1", 0.11, 1.2, radius_top=0.055, location=(0.38, -0.15, 2.2), rotation=(0.3, 0.72, 0), mat=M["trunk"], parent=tree)
    add_cylinder("Tree_Branch2", 0.10, 1.1, radius_top=0.05, location=(-0.28, 0.24, 2.3), rotation=(-0.3, -0.68, 0), mat=M["trunk"], parent=tree)
    canopy_puffs = [
        (0.0, 0.0, 3.15, 1.05, M["sakura"]),
        (0.82, -0.35, 2.75, 0.85, M["sakura_light"]),
        (-0.72, 0.35, 2.85, 0.88, M["sakura"]),
        (0.30, 0.72, 2.95, 0.78, M["sakura_light"]),
        (-0.32, -0.68, 2.65, 0.76, M["sakura_deep"]),
        (0.55, 0.35, 3.45, 0.72, M["sakura_light"]),
        (-0.45, -0.15, 3.48, 0.68, M["sakura"]),
        (0.15, -0.45, 3.25, 0.65, M["sakura_light"]),
    ]
    for idx, (cx, cy, cz, cr, cmat) in enumerate(canopy_puffs):
        add_sphere(f"Sakura_Canopy_{idx}", cr, location=(cx, cy, cz), scale=(1.12, 1.06, 0.84), mat=cmat, parent=tree)

    # Garden storage shed (far west side)
    add_box_bounds("Yard_Shed", -6.95, -5.85, 0.2, 1.7, 0.035, 1.75, mat=M["concrete"], parent=yard, bevel=0.025)
    add_box_bounds("Yard_ShedRoof", -7.02, -5.78, 0.12, 1.78, 1.74, 1.88, mat=M["metal_dark"], parent=yard, bevel=0.015)

    return yard


def build_porch_garden(yard, M):
    """Small yard details grouped by material to keep draw calls low."""
    import random
    import bmesh
    from mathutils import Matrix

    rng = random.Random(21)
    beds = {}
    def oval(material, center, radii, angle=0.0, tilt=0.0):
        if material not in beds:
            beds[material] = bmesh.new()
        matrix = (Matrix.Translation(center) @ Matrix.Rotation(angle, 4, 'Z')
                  @ Matrix.Rotation(tilt, 4, 'Y') @ Matrix.Diagonal((*radii, 1)))
        bmesh.ops.create_uvsphere(beds[material], u_segments=8, v_segments=6,
                                  radius=1, matrix=matrix)

    clay = make_mat("Clay", "#D87447")
    lip = make_mat("Pot_Rim", "#F49C68")
    leaf = make_mat("Leaf", "#60A64C")
    petal = make_mat("Daisy", "#FFFCEE")
    for index, (x, y, scale) in enumerate([(-1.65, -2.10, 0.91), (-1.26, -2.12, 0.68)]):
        pot = make_empty(f"Planter_{index}", (x, y, 0.24), parent=yard)
        pot.scale = (scale,) * 3
        add_cylinder("Pot", 0.128, 0.26, (0, 0, 0.13), radius_top=0.18, mat=clay, parent=pot)
        add_cylinder("Pot_Rim", 0.19, 0.055, (0, 0, 0.251), mat=lip, parent=pot)
        add_cylinder("Soil", 0.165, 0.02, (0, 0, 0.275), mat=M["trunk"], parent=pot)
        for k in range(10):
            a = k * math.pi / 5
            oval(leaf if k % 2 else M["shrub_hi"],
                 (x + 0.11 * scale * math.cos(a), y + 0.11 * scale * math.sin(a), 0.24 + 0.37 * scale),
                 (0.065 * scale, 0.043 * scale, 0.165 * scale), a, 0.85 if k % 2 else 0.50)
        for k in range(5):
            a = k * 2.4
            fx, fy = x + math.cos(a) * 0.11 * scale, y + math.sin(a) * 0.095 * scale
            h = scale * rng.uniform(0.48, 0.66)
            oval(leaf, (fx, fy, 0.24 + h * 0.75), (0.009, 0.009, h * 0.25))
            for j in range(5):
                t = j * math.tau / 5
                oval(M["flower_pink"] if index == 0 else petal,
                     (fx + math.cos(t) * 0.048, fy, 0.24 + h + math.sin(t) * 0.048),
                     (0.038, 0.025, 0.039))
            oval(M["flower_yellow"], (fx, fy - 0.026, 0.24 + h), (0.03, 0.02, 0.03))

    # Scatter short, fanned blades and tiny daisies around the edges of the play area.
    for i in range(92):
        x, y = rng.uniform(-5.6, -0.34), rng.uniform(-5.1, -2.45)
        if -3.8 < x < -2.12 and -4.6 < y < -2.45:
            continue
        h = rng.uniform(0.032, 0.082)
        for j in range(3):
            oval(leaf if j % 2 else M["shrub_hi"], (x + (j-1) * 0.021, y, 0.04 + h * 0.25),
                 (0.015, 0.009, h * 0.60), 0.15, (j-1)*0.72)
        if i % 4 == 0:
            for j in range(5):
                a = math.tau * j / 5
                oval(petal, (x + math.cos(a)*0.023, y + math.sin(a)*0.019, 0.04+h+math.sin(a)*0.014),
                     (0.019, 0.016, 0.012))
            oval(M["flower_yellow"], (x, y-0.006, 0.05+h), (0.015, 0.015, 0.012))
    for material, bm in beds.items():
        mesh = bpy.data.meshes.new("Garden_" + material.name)
        bm.to_mesh(mesh)
        bm.free()
        obj = bpy.data.objects.new(mesh.name, mesh)
        bpy.context.scene.collection.objects.link(obj)
        obj.parent = yard
        assign_mat(obj, material)
        for face in mesh.polygons:
            face.use_smooth = True


def build_first_floor(M):
    f1 = make_empty("FirstFloor_Group", (0, 0, 0))
    z0 = 0.25
    zh = 2.80
    wt = 0.18

    # --- RAISED CONCRETE FOUNDATION WITH VENT GRILLES ---
    add_box_bounds("F1_Foundation", -5.65, 5.45, -1.55, 4.55, 0.0, 0.23, mat=M["concrete_dark"], parent=f1)
    # Yellow-tiled exterior entry porch step (iconic `sadraccoon03` detail!)
    add_box_bounds("Genkan_PorchStep", 0.35, 1.78, -2.02, -1.48, 0.03, 0.16, mat=M["genkan_tile"], parent=f1, bevel=0.015)

    # --- TEXTURED ROOM FLOORS ---
    add_box_bounds("Floor_Living", -5.58, -0.18, -1.48, 1.62, 0.22, z0, mat=M["wood_floor"], parent=f1, uv_scale=0.55)
    add_box_bounds("Floor_Genkan", -0.18, 2.22, -1.48, -0.45, 0.12, 0.17, mat=M["genkan_tile"], parent=f1)
    add_box_bounds("Floor_Hallway", -0.18, 2.22, -0.45, 1.62, 0.22, z0, mat=M["wood_floor"], parent=f1, uv_scale=0.55)
    add_box_bounds("Floor_Kitchen", -1.80, 2.22, 1.62, 4.48, 0.22, z0, mat=M["kitchen_floor"], parent=f1, uv_scale=0.65)
    # 6 Authentic Woven Tatami Mats with heri borders!
    add_box_bounds("Floor_BedroomBase", -5.58, -1.80, 1.62, 4.48, 0.22, z0 - 0.004, mat=M["tatami_border"], parent=f1)
    for mx_i, (tx0, tx1) in enumerate([(-5.52, -4.32), (-4.26, -3.06), (-3.00, -1.85)]):
        for my_i, (ty0, ty1) in enumerate([(1.68, 3.02), (3.08, 4.42)]):
            tm = add_box_bounds(f"Tatami_{mx_i}_{my_i}", tx0, tx1, ty0, ty1, 0.23, z0 + 0.008, mat=M["tatami"], parent=f1, uv_scale=0.75)
            apply_planar_face_uv(tm)
    add_box_bounds("Floor_Toilet", 2.22, 5.38, -0.60, 2.70, 0.22, z0, mat=M["kitchen_floor"], parent=f1, uv_scale=0.65)
    add_box_bounds("Floor_Bath", 2.22, 5.38, 2.70, 4.48, 0.22, z0, mat=M["bath_tile"], parent=f1, uv_scale=0.85)

    # --- EXTERIOR WALLS (Warm Textured Stucco Plaster) ---
    add_box_bounds("Wall_S_WCorner", -5.60, -4.60, -1.55, -1.55 + wt, z0, zh, mat=M["plaster"], parent=f1, uv_scale=0.45)
    add_box_bounds("Wall_S_EngawaHeader", -4.60, -1.10, -1.55, -1.55 + wt, 2.28, zh, mat=M["plaster"], parent=f1, uv_scale=0.45)
    add_box_bounds("Wall_S_Mid", -1.10, 0.45, -1.55, -1.55 + wt, z0, zh, mat=M["plaster"], parent=f1, uv_scale=0.45)
    add_box_bounds("Wall_S_EntHeader", 0.45, 1.65, -1.55, -1.55 + wt, 2.28, zh, mat=M["plaster"], parent=f1, uv_scale=0.45)
    add_box_bounds("Wall_S_EastCorner", 1.65, 2.32, -1.55, -1.55 + wt, z0, zh, mat=M["plaster"], parent=f1, uv_scale=0.45)
    add_box_bounds("Wall_S_EastWing", 2.22, 5.42, -0.68, -0.68 + wt, z0, zh, mat=M["plaster"], parent=f1, uv_scale=0.45)
    add_box_bounds("Wall_E_EntReturn", 2.18, 2.36, -1.55, -0.55, z0, zh, mat=M["plaster"], parent=f1, uv_scale=0.45)
    add_box_bounds("Wall_W_Main", -5.60, -5.60 + wt, -1.55, 4.55, z0, zh, mat=M["plaster"], parent=f1, uv_scale=0.45)
    add_box_bounds("Wall_N_Main", -5.60, 5.42, 4.55 - wt, 4.55, z0, zh, mat=M["plaster"], parent=f1, uv_scale=0.45)
    add_box_bounds("Wall_E_Main", 5.42 - wt, 5.42, -0.68, 4.55, z0, zh, mat=M["plaster"], parent=f1, uv_scale=0.45)

    # Vertical exterior corner rain downspouts (authentic Japanese house architectural detail!)
    add_cylinder("Downspout_SW", 0.042, 2.65, location=(-5.64, -1.58, 1.48), mat=M["fascia_white"], parent=f1)
    add_cylinder("Downspout_SE", 0.042, 2.65, location=(2.36, -1.58, 1.48), mat=M["fascia_white"], parent=f1)

    add_window("Win_Living_W", -5.56, -0.6, 1.55, 1.35, 1.05, "Y", M, f1)
    add_window("Win_Bedroom_W", -5.56, 2.6, 1.55, 1.35, 1.05, "Y", M, f1)
    add_window("Win_Kitchen_N", 0.25, 4.50, 1.62, 1.55, 0.85, "X", M, f1)
    add_window("Win_Bath_N", 3.85, 4.50, 1.72, 1.05, 0.72, "X", M, f1)
    add_window("Win_Toilet_E", 5.38, 0.55, 1.62, 0.72, 0.72, "Y", M, f1)

    # --- INTERIOR PARTITION WALLS ---
    add_box_bounds("IntWall_LivHall_S", -0.26, -0.14, -1.42, -0.45, z0, zh, mat=M["plaster_inner"], parent=f1)
    add_box_bounds("IntWall_LivHall_N", -0.26, -0.14, 0.65, 1.62, z0, zh, mat=M["plaster_inner"], parent=f1)
    add_box_bounds("IntWall_LivHall_H", -0.26, -0.14, -0.45, 0.65, 2.25, zh, mat=M["plaster_inner"], parent=f1)
    add_box_bounds("IntWall_Mid_W", -5.42, -1.72, 1.56, 1.68, z0, zh, mat=M["plaster_inner"], parent=f1)
    add_box_bounds("IntWall_Mid_Pillar", -0.42, 0.15, 1.56, 1.68, z0, zh, mat=M["plaster_inner"], parent=f1)
    add_box_bounds("IntWall_BedKit_S", -1.86, -1.74, 1.62, 2.02, z0, zh, mat=M["plaster_inner"], parent=f1)
    add_box_bounds("IntWall_BedKit_N", -1.86, -1.74, 3.15, 4.38, z0, zh, mat=M["plaster_inner"], parent=f1)
    add_box_bounds("IntWall_BedKit_H", -1.86, -1.74, 2.02, 3.15, 2.25, zh, mat=M["plaster_inner"], parent=f1)
    add_box_bounds("IntWall_East_1", 2.16, 2.28, -0.58, 0.00, z0, zh, mat=M["plaster_inner"], parent=f1)
    add_box_bounds("IntWall_East_2", 2.16, 2.28, 0.95, 1.75, z0, zh, mat=M["plaster_inner"], parent=f1)
    add_box_bounds("IntWall_East_3", 2.16, 2.28, 2.60, 4.38, z0, zh, mat=M["plaster_inner"], parent=f1)
    add_box_bounds("IntWall_ToiletN", 2.28, 5.25, 1.32, 1.44, z0, zh, mat=M["plaster_inner"], parent=f1)
    add_box_bounds("IntWall_BathDiv", 3.45, 5.25, 2.64, 2.76, z0, zh, mat=M["bath_tile"], parent=f1, uv_scale=0.85)

    # --- INTERACTIVE DOORS ---
    door_ent = make_empty("Door_Entrance", (1.05, -1.46, z0 - 0.08), parent=f1)
    add_box("Door_Entrance_Panel", (1.16, 0.07, 2.12), (0, 0, 1.06), mat=M["trim_wood"], parent=door_ent, bevel=0.012)
    add_box("Door_Entrance_Glass", (0.72, 0.08, 1.38), (0, 0, 1.18), mat=M["glass"], parent=door_ent)
    for gy in [0.75, 1.15, 1.55]:
        add_box(f"Door_Ent_Bar_{gy}", (0.76, 0.09, 0.04), (0, 0, gy), mat=M["trim_wood"], parent=door_ent)
    add_box("Door_Ent_Handle", (0.04, 0.14, 0.22), (-0.46, 0, 1.02), mat=M["metal"], parent=door_ent)

    for dname, dx, dy in [("Door_Engawa_L", -3.72, -1.49), ("Door_Engawa_R", -1.98, -1.42)]:
        dgrp = make_empty(dname, (dx, dy, z0), parent=f1)
        w, h = 1.78, 2.02
        add_box(f"{dname}_Top", (w, 0.06, 0.08), (0, 0, h - 0.04), mat=M["window_frame"], parent=dgrp)
        add_box(f"{dname}_Bot", (w, 0.06, 0.12), (0, 0, 0.06), mat=M["window_frame"], parent=dgrp)
        add_box(f"{dname}_L", (0.07, 0.06, h), (-w / 2 + 0.035, 0, h / 2), mat=M["window_frame"], parent=dgrp)
        add_box(f"{dname}_R", (0.07, 0.06, h), (w / 2 - 0.035, 0, h / 2), mat=M["window_frame"], parent=dgrp)
        add_box(f"{dname}_Glass", (w - 0.14, 0.025, h - 0.20), (0, 0, h / 2 + 0.02), mat=M["glass"], parent=dgrp)

    # --- ROOM 1: LIVING ROOM (Kotatsu, Plaid Quilt, Chocobi, Action Kamen TV) ---
    add_box("Living_Rug", (2.88, 2.12, 0.022), (-2.85, 0.05, z0 + 0.011), mat=M["rug_green"], parent=f1, bevel=0.01)

    kotatsu = make_empty("LivingRoom_Kotatsu", (-2.85, 0.05, z0 + 0.02), parent=f1)
    add_box("Kotatsu_Quilt", (1.68, 1.18, 0.34), (0, 0, 0.17), mat=M["kotatsu_blanket"], parent=kotatsu, bevel=0.11, uv_scale=0.85)
    add_box("Kotatsu_Trim", (1.72, 1.22, 0.06), (0, 0, 0.04), mat=M["kotatsu_trim"], parent=kotatsu, bevel=0.025)
    add_box("Kotatsu_Top", (1.36, 0.90, 0.06), (0, 0, 0.37), mat=M["wood_warm"], parent=kotatsu, bevel=0.02)
    add_cylinder("Kotatsu_Teapot", 0.085, 0.12, location=(-0.22, 0.08, 0.46), mat=M["tatami_border"], parent=kotatsu)
    add_cylinder("Kotatsu_Cup1", 0.038, 0.07, location=(-0.05, 0.16, 0.435), mat=M["ceramic"], parent=kotatsu)
    add_cylinder("Kotatsu_Cup2", 0.038, 0.07, location=(-0.06, -0.05, 0.435), mat=M["ceramic"], parent=kotatsu)
    # Textured Pink-Green Starry Chocobi Box!
    add_cylinder("Chocobi_Box", 0.078, 0.145, segments=6, location=(0.28, -0.10, 0.475), mat=M["chocobi"], parent=kotatsu, smooth=False, uv_scale=3.2)
    for cname, cx, cy, cmat in [
        ("Zabuton_S", 0.0, -0.82, M["cushion_yellow"]),
        ("Zabuton_N", 0.0, 0.82, M["cushion_blue"]),
        ("Zabuton_W", -1.06, 0.0, M["cushion_pink"]),
        ("Zabuton_E", 1.06, 0.0, M["cushion_yellow"]),
    ]:
        add_box(cname, (0.48, 0.48, 0.075), (cx, cy, 0.038), mat=cmat, parent=kotatsu, bevel=0.035)

    tv = make_empty("LivingRoom_TV", (-5.05, 0.15, z0), parent=f1)
    add_box("TV_Stand", (0.52, 1.08, 0.48), (0, 0, 0.24), mat=M["wood_engawa"], parent=tv, bevel=0.02)
    add_box("TV_VCR", (0.38, 0.56, 0.10), (0.04, 0, 0.26), mat=M["metal_dark"], parent=tv)
    add_box("TV_Chassis", (0.48, 0.78, 0.62), (0, 0, 0.79), mat=M["tv_body"], parent=tv, bevel=0.045)
    add_box("TV_BackTube", (0.20, 0.54, 0.44), (-0.28, 0, 0.79), mat=M["tv_body"], parent=tv, bevel=0.03)
    add_box("LivingRoom_TV_Screen", (0.04, 0.62, 0.46), (0.245, 0, 0.81), mat=M["tv_screen"], parent=tv)
    add_cylinder("TV_Ant1", 0.012, 0.42, location=(0, -0.14, 1.24), rotation=(0.45, 0, 0), mat=M["metal"], parent=tv)
    add_cylinder("TV_Ant2", 0.012, 0.42, location=(0, 0.14, 1.24), rotation=(-0.45, 0, 0), mat=M["metal"], parent=tv)

    add_box("Living_Shelf", (0.36, 0.95, 1.05), (-5.20, 1.05, z0 + 0.525), mat=M["wood_light"], parent=f1, bevel=0.018)
    add_cylinder("ActionKamen_Toy", 0.055, 0.24, location=(-5.15, 0.92, z0 + 1.18), mat=M["action_kamen"], parent=f1)
    add_sphere("ActionKamen_Head", 0.06, location=(-5.15, 0.92, z0 + 1.33), mat=M["action_kamen"], parent=f1)
    add_box("Living_AC", (0.24, 0.92, 0.28), (-5.28, 0.15, z0 + 2.15), mat=M["ceramic"], parent=f1, bevel=0.035)

    # --- ROOM 2: ENTRANCE HALLWAY, SHOE CABINET, PHONE & STAIRS ---
    add_box("Genkan_ShoeCabinet", (0.34, 0.88, 0.88), (0.04, -0.95, 0.17 + 0.44), mat=M["wood_warm"], parent=f1, bevel=0.02)
    add_box("Genkan_ShoeL", (0.10, 0.18, 0.06), (0.58, -1.10, 0.20), mat=M["yellow_bucket"], parent=f1, bevel=0.02)
    add_box("Genkan_ShoeR", (0.10, 0.18, 0.06), (0.72, -1.10, 0.20), mat=M["yellow_bucket"], parent=f1, bevel=0.02)
    add_box("Hall_PhoneStand", (0.34, 0.34, 0.72), (0.06, 0.92, z0 + 0.36), mat=M["wood_warm"], parent=f1, bevel=0.015)
    add_box("Hall_PhoneBase", (0.18, 0.20, 0.09), (0.06, 0.92, z0 + 0.77), mat=M["cushion_pink"], parent=f1, bevel=0.02)
    add_cylinder("Hall_PhoneHandset", 0.03, 0.20, location=(0.06, 0.92, z0 + 0.83), rotation=(math.pi / 2, 0, 0), mat=M["cushion_pink"], parent=f1)

    stairs = make_empty("Hall_Staircase", (0, 0, 0), parent=f1)
    num_steps = 11
    for i in range(num_steps):
        step_y = -0.15 + i * 0.24
        step_z = z0 + (i + 1) * (2.58 / num_steps)
        add_box(f"Stair_Step_{i}", (0.86, 0.26, 0.06), (1.68, step_y, step_z - 0.03), mat=M["wood_warm"], parent=stairs)
        add_box(f"Stair_Riser_{i}", (0.86, 0.04, 0.24), (1.68, step_y - 0.12, step_z - 0.15), mat=M["wood_light"], parent=stairs)
    add_cylinder("Stair_Rail", 0.028, 2.65, location=(1.25, 0.95, z0 + 1.55), rotation=(-0.82, 0, 0), mat=M["trim_wood"], parent=stairs)

    # --- ROOM 3: KITCHEN & DINING ---
    add_box_bounds("Kitchen_CounterBase", -1.65, 1.25, 3.76, 4.36, z0, z0 + 0.84, mat=M["mint_fridge"], parent=f1, bevel=0.018)
    add_box_bounds("Kitchen_CounterTop", -1.68, 1.28, 3.73, 4.38, z0 + 0.84, z0 + 0.90, mat=M["ceramic"], parent=f1, bevel=0.012)
    add_box("Kitchen_Sink", (0.64, 0.44, 0.04), (0.35, 4.05, z0 + 0.90), mat=M["metal"], parent=f1)
    add_cylinder("Kitchen_Faucet", 0.02, 0.22, location=(0.35, 4.26, z0 + 1.00), mat=M["metal"], parent=f1)
    add_box("Kitchen_Stove", (0.68, 0.46, 0.05), (-0.75, 4.04, z0 + 0.92), mat=M["metal_dark"], parent=f1)
    add_cylinder("Kitchen_CurryPot", 0.13, 0.15, location=(-0.90, 4.04, z0 + 1.02), mat=M["curry_pot"], parent=f1)
    add_cylinder("Kitchen_PotLid", 0.14, 0.03, location=(-0.90, 4.04, z0 + 1.10), mat=M["metal"], parent=f1)
    add_cylinder("Kitchen_RiceCooker", 0.13, 0.20, location=(1.02, 4.04, z0 + 1.00), mat=M["ceramic"], parent=f1)
    add_box_bounds("Kitchen_UpperCab", -1.62, -0.45, 3.96, 4.36, z0 + 1.65, z0 + 2.35, mat=M["wood_light"], parent=f1, bevel=0.015)

    fridge = make_empty("Kitchen_Fridge", (1.72, 3.98, z0), parent=f1)
    add_box("Fridge_Body", (0.68, 0.66, 1.72), (0, 0, 0.86), mat=M["mint_fridge"], parent=fridge, bevel=0.035)
    fridge_door = make_empty("Kitchen_Fridge_Door", (0.34, -0.33, 0.86), parent=fridge)
    add_box("Fridge_DoorPanel", (0.68, 0.06, 1.68), (-0.34, -0.03, 0.0), mat=M["mint_fridge"], parent=fridge_door, bevel=0.028)
    add_box("Fridge_HandleTop", (0.04, 0.07, 0.34), (-0.60, -0.07, 0.38), mat=M["metal"], parent=fridge_door)
    add_box("Fridge_HandleBot", (0.04, 0.07, 0.34), (-0.60, -0.07, -0.22), mat=M["metal"], parent=fridge_door)
    add_sphere("Fridge_Mag1", 0.03, location=(-0.22, -0.07, 0.45), mat=M["mailbox_red"], parent=fridge_door)
    add_sphere("Fridge_Mag2", 0.03, location=(-0.38, -0.07, 0.32), mat=M["yellow_bucket"], parent=fridge_door)

    dtable = make_empty("Kitchen_Table", (-0.55, 2.65, z0), parent=f1)
    add_box("DTable_Top", (1.15, 0.78, 0.06), (0, 0, 0.72), mat=M["wood_light"], parent=dtable, bevel=0.022)
    for lx, ly in [(-0.50, -0.32), (0.50, -0.32), (-0.50, 0.32), (0.50, 0.32)]:
        add_box(f"DTable_Leg_{lx}_{ly}", (0.06, 0.06, 0.70), (lx, ly, 0.35), mat=M["wood_warm"], parent=dtable)
    for cy_off, rot_z in [(-0.56, 0.0), (0.56, math.pi)]:
        c = make_empty(f"DChair_{cy_off}", (0, cy_off, 0), parent=dtable)
        c.rotation_euler = (0, 0, rot_z)
        add_box("Chair_Seat", (0.40, 0.38, 0.05), (0, 0, 0.44), mat=M["wood_warm"], parent=c, bevel=0.018)
        add_box("Chair_Back", (0.40, 0.05, 0.42), (0, -0.17, 0.65), mat=M["wood_warm"], parent=c, bevel=0.018)
        for clx, cly in [(-0.16, -0.15), (0.16, -0.15), (-0.16, 0.15), (0.16, 0.15)]:
            add_box(f"Chair_L_{clx}_{cly}", (0.04, 0.04, 0.44), (clx, cly, 0.22), mat=M["trim_wood"], parent=c)

    # --- ROOM 4: MASTER TATAMI BEDROOM ---
    futon = make_empty("Bedroom_Futon", (-3.35, 3.05, z0 + 0.01), parent=f1)
    add_box("Futon_MatL", (0.88, 1.72, 0.08), (-0.46, 0, 0.04), mat=M["futon_white"], parent=futon, bevel=0.035)
    add_box("Futon_MatR", (0.88, 1.72, 0.08), (0.46, 0, 0.04), mat=M["futon_white"], parent=futon, bevel=0.035)
    add_box("Futon_QuiltL", (0.86, 1.22, 0.10), (-0.46, -0.15, 0.12), mat=M["futon_blue"], parent=futon, bevel=0.045)
    add_box("Futon_QuiltR", (0.86, 1.22, 0.10), (0.46, -0.15, 0.12), mat=M["futon_pink"], parent=futon, bevel=0.045)
    add_box("Futon_Pillow1", (0.36, 0.22, 0.08), (-0.46, 0.65, 0.11), mat=M["ceramic"], parent=futon, bevel=0.03)
    add_box("Futon_Pillow2", (0.36, 0.22, 0.08), (0.46, 0.65, 0.11), mat=M["ceramic"], parent=futon, bevel=0.03)
    add_box("Futon_PillowShin", (0.26, 0.18, 0.07), (0.0, 0.62, 0.11), mat=M["yellow_bucket"], parent=futon, bevel=0.028)

    scroll = add_box("Tokonoma_Scroll", (0.50, 0.03, 1.04), (-3.35, 4.35, z0 + 1.55), mat=M["scroll_ink"], parent=f1)
    apply_planar_face_uv(scroll)
    add_cylinder("Tokonoma_RollerTop", 0.022, 0.58, location=(-3.35, 4.33, z0 + 2.07), rotation=(0, math.pi / 2, 0), mat=M["trim_wood"], parent=f1)
    add_cylinder("Tokonoma_RollerBot", 0.022, 0.58, location=(-3.35, 4.33, z0 + 1.03), rotation=(0, math.pi / 2, 0), mat=M["trim_wood"], parent=f1)

    add_box("Misae_Vanity", (0.42, 0.72, 0.44), (-5.12, 2.05, z0 + 0.22), mat=M["wood_warm"], parent=f1, bevel=0.018)
    add_box("Misae_Mirror", (0.05, 0.42, 0.52), (-5.26, 2.05, z0 + 0.70), mat=M["glass"], parent=f1)

    closet = make_empty("Bedroom_Closet", (-5.05, 3.65, z0), parent=f1)
    add_box("Closet_FrameTop", (0.72, 1.38, 0.10), (0, 0, 2.15), mat=M["trim_wood"], parent=closet)
    add_box("Closet_Shelf", (0.68, 1.32, 0.06), (0, 0, 1.02), mat=M["wood_light"], parent=closet)
    add_box("Closet_Stuff1", (0.55, 0.62, 0.34), (-0.04, -0.25, 1.22), mat=M["futon_pink"], parent=closet, bevel=0.09)
    add_box("Closet_Stuff2", (0.52, 0.58, 0.32), (-0.02, 0.25, 1.22), mat=M["futon_blue"], parent=closet, bevel=0.09)
    add_box("Closet_Stuff3", (0.50, 0.68, 0.32), (0.0, 0.0, 1.56), mat=M["kotatsu_blanket"], parent=closet, bevel=0.09)
    add_box("Closet_Box1", (0.48, 0.52, 0.42), (-0.04, -0.24, 0.22), mat=M["cardboard"], parent=closet)
    add_box("Closet_Box2", (0.48, 0.48, 0.46), (-0.04, 0.28, 0.24), mat=M["cardboard"], parent=closet)
    closet_door = make_empty("Bedroom_Closet_Door", (0.36, 0.0, 1.05), parent=closet)
    add_box("Closet_FusumaPanel", (0.06, 1.34, 2.08), (0, 0, 0), mat=M["fusuma"], parent=closet_door, bevel=0.01)
    add_box("Closet_FusumaTrim", (0.07, 1.36, 0.07), (0, 0, -1.01), mat=M["trim_wood"], parent=closet_door)
    add_sphere("Closet_Pull", 0.045, location=(0.04, -0.42, -0.05), scale=(0.4, 1.0, 1.0), mat=M["trim_wood"], parent=closet_door)

    # --- ROOM 5: TOILET, CHANGING ROOM & SKY-BLUE OFURO BATH ---
    toilet = make_empty("Toilet_Unit", (4.72, 0.35, z0), parent=f1)
    add_box("Toilet_Tank", (0.24, 0.44, 0.62), (0.24, 0, 0.52), mat=M["ceramic"], parent=toilet, bevel=0.035)
    add_cylinder("Toilet_Base", 0.21, 0.38, location=(-0.06, 0, 0.19), mat=M["ceramic"], parent=toilet)
    add_sphere("Toilet_Seat", 0.23, location=(-0.06, 0, 0.38), scale=(1.15, 0.95, 0.22), mat=M["ceramic"], parent=toilet)
    add_cylinder("Toilet_Paper", 0.06, 0.12, location=(0.05, 0.42, 0.62), rotation=(0, math.pi / 2, 0), mat=M["futon_white"], parent=toilet)

    add_box("Wash_Machine", (0.62, 0.62, 0.88), (4.82, 2.05, z0 + 0.44), mat=M["ceramic"], parent=f1, bevel=0.035)
    add_cylinder("Wash_Lid", 0.22, 0.04, location=(4.82, 2.05, z0 + 0.89), mat=M["shiro_roof"], parent=f1)
    add_box("Bath_Vanity", (0.52, 0.72, 0.78), (3.85, 1.82, z0 + 0.39), mat=M["ceramic"], parent=f1, bevel=0.025)

    tub = make_empty("Bath_Ofuro", (4.55, 3.62, z0), parent=f1)
    add_box("Tub_WallL", (0.10, 1.28, 0.62), (-0.56, 0, 0.31), mat=M["ceramic"], parent=tub, bevel=0.025)
    add_box("Tub_WallR", (0.10, 1.28, 0.62), (0.56, 0, 0.31), mat=M["ceramic"], parent=tub, bevel=0.025)
    add_box("Tub_WallS", (1.22, 0.10, 0.62), (0, -0.59, 0.31), mat=M["ceramic"], parent=tub, bevel=0.025)
    add_box("Tub_WallN", (1.22, 0.10, 0.62), (0, 0.59, 0.31), mat=M["ceramic"], parent=tub, bevel=0.025)
    add_box("Tub_Water", (1.04, 1.10, 0.48), (0, 0, 0.26), mat=M["bath_water"], parent=tub)
    add_cylinder("Kerorin_Basin", 0.16, 0.09, radius_top=0.18, location=(-1.15, 0.25, 0.05), mat=M["yellow_bucket"], parent=tub)
    add_box("Bath_Stool", (0.30, 0.22, 0.24), (-1.15, -0.18, 0.12), mat=M["shiro_roof"], parent=tub, bevel=0.03)
    add_sphere("Bath_DuckBody", 0.065, location=(0.08, -0.12, 0.52), scale=(1.2, 0.9, 0.8), mat=M["yellow_bucket"], parent=tub)
    add_sphere("Bath_DuckHead", 0.045, location=(0.14, -0.12, 0.59), mat=M["yellow_bucket"], parent=tub)

    return f1


def build_second_floor(M):
    f2 = make_empty("SecondFloor_Group", (0, 0, 0))
    z0 = 2.86
    zh = 5.20
    wt = 0.18

    # 2F Floors
    add_box_bounds("F2_Floor_W", -3.75, 1.15, -0.15, 4.25, z0 - 0.10, z0, mat=M["wood_floor"], parent=f2, uv_scale=0.55)
    add_box_bounds("F2_Floor_EN", 1.15, 3.75, 2.45, 4.25, z0 - 0.10, z0, mat=M["tatami"], parent=f2, uv_scale=0.65)
    add_box_bounds("F2_Floor_EE", 2.20, 3.75, -0.15, 2.45, z0 - 0.10, z0, mat=M["tatami"], parent=f2, uv_scale=0.65)

    # 2F Exterior Walls with authentic horizontal Japanese clapboard siding!
    add_box_bounds("F2_Wall_S_W", -3.75, -0.45, -0.15, -0.15 + wt, z0, zh, mat=M["siding_2f"], parent=f2, uv_scale=0.55)
    add_box_bounds("F2_Wall_S_BalcHeader", -0.45, 1.75, -0.15, -0.15 + wt, z0 + 1.85, zh, mat=M["siding_2f"], parent=f2, uv_scale=0.55)
    add_box_bounds("F2_Wall_S_E", 1.75, 3.75, -0.15, -0.15 + wt, z0, zh, mat=M["siding_2f"], parent=f2, uv_scale=0.55)
    add_box_bounds("F2_Wall_N", -3.75, 3.75, 4.25 - wt, 4.25, z0, zh, mat=M["siding_2f"], parent=f2, uv_scale=0.55)
    add_box_bounds("F2_Wall_W", -3.75, -3.75 + wt, -0.15, 4.25, z0, zh, mat=M["siding_2f"], parent=f2, uv_scale=0.55)
    add_box_bounds("F2_Wall_E", 3.75 - wt, 3.75, -0.15, 4.25, z0, zh, mat=M["siding_2f"], parent=f2, uv_scale=0.55)

    # 2F Interior Divider
    add_box_bounds("F2_Wall_Mid_S", -0.25, -0.13, -0.05, 1.25, z0, zh, mat=M["plaster_inner"], parent=f2)
    add_box_bounds("F2_Wall_Mid_N", -0.25, -0.13, 2.35, 4.10, z0, zh, mat=M["plaster_inner"], parent=f2)

    # 2F Windows (including iconic tall narrow blue-tinted window on right just like `sadraccoon03`!)
    add_window("Win_2F_StudyS", -2.15, -0.10, z0 + 1.25, 1.45, 1.05, "X", M, f2)
    add_window("Win_2F_NarrowE", 2.75, -0.10, z0 + 1.32, 0.72, 1.18, "X", M, f2)
    add_window("Win_2F_StudyW", -3.70, 2.05, z0 + 1.25, 1.35, 1.05, "Y", M, f2)
    add_window("Win_2F_GuestE", 3.70, 2.05, z0 + 1.25, 1.35, 1.05, "Y", M, f2)
    add_box("Balcony_GlassDoor", (2.15, 0.05, 1.82), (0.65, -0.08, z0 + 0.91), mat=M["glass"], parent=f2)

    # --- AUTHENTIC CANTILEVERED FRONT BALCONY WITH METAL RAILING & AIRING FUTON ---
    add_box_bounds("Balcony_Floor", -1.45, 3.35, -1.24, -0.15, z0 - 0.12, z0 - 0.02, mat=M["concrete"], parent=f2)
    # Crisp lower solid cream parapet + vertical metallic railing bars (`sadraccoon03` style!)
    add_box_bounds("Balcony_ParapetS", -1.45, 3.35, -1.26, -1.14, z0 - 0.06, z0 + 0.42, mat=M["plaster"], parent=f2)
    add_box_bounds("Balcony_WallW", -1.48, -1.35, -1.26, -0.15, z0 - 0.06, z0 + 0.96, mat=M["plaster"], parent=f2)
    add_box_bounds("Balcony_WallE", 3.22, 3.35, -1.26, -0.15, z0 - 0.06, z0 + 0.96, mat=M["plaster"], parent=f2)
    # Metallic top & mid handrail + crisp vertical bars
    add_box_bounds("Balcony_TopRail", -1.48, 3.38, -1.24, -1.16, z0 + 0.94, z0 + 1.01, mat=M["metal"], parent=f2)
    bx = -1.22
    bidx = 0
    while bx <= 3.12:
        add_cylinder(f"Balc_Bar_{bidx}", 0.016, 0.56, location=(bx, -1.20, z0 + 0.68), mat=M["metal"], parent=f2)
        bx += 0.24
        bidx += 1
    # Fluffy pink futon airing over the balcony railing!
    add_box("Balcony_AiringFuton", (1.35, 0.36, 0.72), (0.95, -1.20, z0 + 0.76), mat=M["futon_pink"], parent=f2, bevel=0.11)

    # --- HIROSHI'S STUDY ---
    study = make_empty("Study_Furniture", (-2.05, 2.35, z0), parent=f2)
    add_box("Study_DeskTop", (1.45, 0.72, 0.06), (0, 0.85, 0.74), mat=M["trim_wood"], parent=study, bevel=0.018)
    add_box("Study_DeskL", (0.38, 0.66, 0.72), (-0.52, 0.85, 0.36), mat=M["trim_wood"], parent=study)
    add_box("Study_DeskR", (0.38, 0.66, 0.72), (0.52, 0.85, 0.36), mat=M["trim_wood"], parent=study)
    add_box("Study_LaptopBase", (0.36, 0.26, 0.025), (0.0, 0.82, 0.785), mat=M["metal"], parent=study)
    add_box("Study_LaptopScreen", (0.36, 0.02, 0.24), (0.0, 0.95, 0.90), rotation=(-0.18, 0, 0), mat=M["metal_dark"], parent=study)
    add_cylinder("Study_LampStand", 0.08, 0.36, radius_top=0.02, location=(-0.50, 0.95, 0.95), mat=M["metal"], parent=study)
    add_cylinder("Study_LampShade", 0.14, 0.12, radius_top=0.06, location=(-0.50, 0.95, 1.16), mat=M["lamp_glow"], parent=study)
    add_box("Study_ChairSeat", (0.48, 0.46, 0.07), (0, 0.22, 0.46), mat=M["metal_dark"], parent=study, bevel=0.028)
    add_box("Study_ChairBack", (0.46, 0.07, 0.50), (0, 0.02, 0.72), mat=M["metal_dark"], parent=study, bevel=0.028)
    add_cylinder("Study_ChairStem", 0.04, 0.42, location=(0, 0.22, 0.22), mat=M["metal"], parent=study)
    add_box("Study_Bookshelf", (0.38, 1.65, 1.75), (-1.28, 0.0, 0.875), mat=M["wood_warm"], parent=study, bevel=0.018)
    for bi, (bz, bmat) in enumerate([(0.45, M["action_kamen"]), (0.90, M["mailbox_red"]), (1.35, M["tatami_border"])]):
        add_box(f"Study_Books_{bi}", (0.28, 1.42, 0.26), (-1.22, 0.0, bz), mat=bmat, parent=study)
    add_cylinder("Study_GolfBag", 0.16, 0.92, location=(1.15, 1.25, 0.46), mat=M["cushion_blue"], parent=study)
    add_cylinder("Study_GolfClub", 0.018, 0.45, location=(1.15, 1.25, 1.05), rotation=(0.15, 0.1, 0), mat=M["metal"], parent=study)

    # --- GUEST / STORAGE ROOM ---
    guest = make_empty("GuestRoom_Furniture", (2.15, 2.85, z0), parent=f2)
    add_box("Guest_Box1", (0.72, 0.64, 0.56), (0.85, 0.65, 0.28), mat=M["cardboard"], parent=guest, bevel=0.018)
    add_box("Guest_Box2", (0.58, 0.54, 0.46), (0.82, 0.62, 0.79), rotation=(0, 0, 0.12), mat=M["cardboard"], parent=guest, bevel=0.018)
    add_box("Guest_ShinFort", (0.95, 0.85, 0.78), (-0.45, 0.68, 0.39), mat=M["cardboard"], parent=guest, bevel=0.022)
    add_box("Guest_FortRoof", (1.02, 0.90, 0.06), (-0.45, 0.68, 0.80), mat=M["futon_pink"], parent=guest)

    return f2


def build_roofs(M):
    # --- LOWER EAVES ROOF (hollow perimeter tiled eaves + crisp white fascia + BLUE corrugated carport!) ---
    lower = make_empty("Roof_LowerEaves", (0, 0, 0))

    add_sloped_eave("Roof_Eave_West", -6.08, -3.68, -2.08, 4.98, 2.74, 3.55, "W", M["roof_red"], lower)
    add_sloped_eave("Roof_Eave_East", 3.68, 5.88, -1.18, 4.98, 2.74, 3.55, "E", M["roof_red"], lower)
    add_sloped_eave("Roof_Eave_SouthW", -6.08, -1.40, -2.28, -0.12, 2.74, 3.45, "S", M["roof_red"], lower)
    add_sloped_eave("Roof_Eave_SouthMid", -1.45, 3.40, -2.08, -1.15, 2.66, 2.84, "S", M["roof_red"], lower)
    add_sloped_eave("Roof_Eave_North", -6.08, 5.88, 4.20, 5.02, 2.76, 3.35, "N", M["roof_red"], lower)

    # Crisp White Fascia Trim & Gutters wrapping the 1F eaves (instant architectural polish!)
    add_box("Fascia_1F_SouthW", (4.72, 0.08, 0.16), (-3.74, -2.28, 2.68), mat=M["fascia_white"], parent=lower)
    add_box("Fascia_1F_West", (0.08, 7.12, 0.16), (-6.08, 1.45, 2.68), mat=M["fascia_white"], parent=lower)
    add_box("Fascia_1F_East", (0.08, 6.20, 0.16), (5.88, 1.90, 2.68), mat=M["fascia_white"], parent=lower)

    # Living room ceiling pendant lamp (lives under Roof_LowerEaves so it disappears cleanly in 1F Open)
    add_cylinder("Living_LampCord", 0.015, 0.35, location=(-2.85, 0.05, 2.62), mat=M["metal_dark"], parent=lower)
    add_cylinder("Living_LampShade", 0.28, 0.16, radius_top=0.12, location=(-2.85, 0.05, 2.42), mat=M["lamp_glow"], parent=lower)

    # Front entrance mini-gable porch canopy with white fascia
    add_gable_roof(
        "Roof_EntranceCanopy",
        width_x=2.38,
        depth_y=1.18,
        height_z=0.58,
        ridge_along="Y",
        location=(1.05, -1.85, 2.52),
        mat=M["roof_red"],
        parent=lower,
    )
    add_box("Roof_EntPostL", (0.11, 0.11, 2.48), (0.10, -2.25, 1.27), mat=M["trim_wood"], parent=lower)
    add_box("Roof_EntPostR", (0.11, 0.11, 2.48), (2.00, -2.25, 1.27), mat=M["trim_wood"], parent=lower)

    # ICONIC BLUE CORRUGATED CARPORT AWNING ROOF (just like the anime & Sketchfab ref!)
    add_box("Carport_Roof", (4.38, 4.78, 0.09), (4.68, -3.05, 2.54), rotation=(0.06, 0, 0), mat=M["carport_blue"], parent=lower, bevel=0.018, uv_scale=0.6)
    add_box("Carport_FrameFront", (4.44, 0.10, 0.13), (4.68, -5.42, 2.38), mat=M["fascia_white"], parent=lower)
    add_box("Carport_FrameSide", (0.10, 4.82, 0.13), (6.86, -3.05, 2.52), rotation=(0.06, 0, 0), mat=M["fascia_white"], parent=lower)
    for cx, cy in [(2.65, -5.20), (6.65, -5.20), (6.65, -0.95)]:
        add_box(f"Carport_Post_{cx}_{cy}", (0.12, 0.12, 2.46), (cx, cy, 1.26), mat=M["metal"], parent=lower)

    # --- UPPER 2ND-FLOOR TILED TERRACOTTA ROOF WITH WHITE FASCIA & YAGI TV ANTENNA ---
    upper = make_empty("Roof_Upper", (0, 0, 0))
    add_prism_roof(
        "Roof_2F_Main",
        width_x=8.65,
        depth_y=5.55,
        height_z=1.58,
        location=(0.0, 2.05, 5.16),
        mat=M["roof_red"],
        parent=upper,
        hip_inset_x=1.68,
        hip_inset_y=2.58,
        uv_scale=0.52,
    )
    # Crisp white fascia band framing the entire 2F roofline
    add_box("Fascia_2F_S", (8.72, 0.09, 0.15), (0.0, -0.73, 5.16), mat=M["fascia_white"], parent=upper)
    add_box("Fascia_2F_N", (8.72, 0.09, 0.15), (0.0, 4.83, 5.16), mat=M["fascia_white"], parent=upper)
    add_box("Fascia_2F_W", (0.09, 5.62, 0.15), (-4.33, 2.05, 5.16), mat=M["fascia_white"], parent=upper)
    add_box("Fascia_2F_E", (0.09, 5.62, 0.15), (4.33, 2.05, 5.16), mat=M["fascia_white"], parent=upper)

    # Terracotta ridge cap beam
    add_box("Roof_2F_RidgeCap", (5.42, 0.24, 0.18), (0.0, 2.05, 6.74), mat=M["roof_ridge"], parent=upper, bevel=0.045)

    # Classic Japanese rooftop Yagi TV antenna
    ant = make_empty("Roof_TVAntenna", (1.65, 2.05, 6.76), parent=upper)
    add_cylinder("Ant_Mast", 0.028, 1.35, location=(0, 0, 0.65), mat=M["metal"], parent=ant)
    add_cylinder("Ant_Cross", 0.018, 1.15, location=(0, 0, 1.22), rotation=(math.pi / 2, 0, 0), mat=M["metal"], parent=ant)
    for ay in [-0.42, -0.14, 0.14, 0.42]:
        add_cylinder(f"Ant_Elem_{ay}", 0.012, 0.72, location=(0, ay, 1.22), rotation=(0, math.pi / 2, 0), mat=M["metal"], parent=ant)

    return lower, upper


def build_nohara_house():
    clear_scene()
    clear_mat_cache()
    M = make_materials()

    build_yard(M)
    build_first_floor(M)
    build_second_floor(M)
    build_roofs(M)

    out_dir = os.path.abspath(os.path.join(SCRIPT_DIR, "..", "public", "models"))
    os.makedirs(out_dir, exist_ok=True)
    export_glb(os.path.join(out_dir, "nohara-house.glb"))


if __name__ == "__main__":
    build_nohara_house()
