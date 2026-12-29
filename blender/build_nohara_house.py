"""Build the iconic Crayon Shin-chan Nohara House (野原家) in Blender 4.0 and export GLB.

Coordinate convention (Blender -> glTF +Y up):
  Blender X = East/Right  -> Three.js +X
  Blender Y = North/Back  -> Three.js -Z  (so -Y is Front/South facing camera)
  Blender Z = Up          -> Three.js +Y

Named groups for React Three Fiber interactivity & cutaway toggles:
  - Roof_Upper
  - Roof_LowerEaves
  - SecondFloor_Group
  - FirstFloor_Group
  - Yard_Group
Named interactive nodes:
  - Door_Entrance
  - Door_Engawa_L, Door_Engawa_R
  - LivingRoom_TV, LivingRoom_TV_Screen
  - LivingRoom_Kotatsu
  - Kitchen_Fridge_Door
  - Bedroom_Closet_Door
  - Shiro_Doghouse
  - Garage_Car
"""
import math
import os
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from utils import (
    clear_scene,
    clear_mat_cache,
    make_mat,
    make_empty,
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
        # Exterior & Structure
        "plaster": make_mat("Ext_Plaster", "#F6EEDF", roughness=0.82),
        "plaster_inner": make_mat("Int_Plaster", "#FAF4E6", roughness=0.85),
        "roof_red": make_mat("Roof_Terracotta", "#C95538", roughness=0.68),
        "roof_ridge": make_mat("Roof_Ridge", "#A63F26", roughness=0.65),
        "trim_wood": make_mat("Wood_TrimDark", "#6E472B", roughness=0.72),
        "wood_warm": make_mat("Wood_Warm", "#C7935B", roughness=0.62),
        "wood_floor": make_mat("Wood_Floor", "#D9A86C", roughness=0.55),
        "wood_engawa": make_mat("Wood_Engawa", "#B88149", roughness=0.65),
        "wood_light": make_mat("Wood_Light", "#E6C79C", roughness=0.64),
        "concrete": make_mat("Concrete", "#CFC9BE", roughness=0.88),
        "fence_wall": make_mat("Fence_Block", "#DED2BD", roughness=0.85),
        "asphalt": make_mat("Road_Asphalt", "#585D66", roughness=0.92),
        "road_line": make_mat("Road_Line", "#F5F2E8", roughness=0.85),
        "grass": make_mat("Yard_Grass", "#79BD5E", roughness=0.90),
        "grass_dark": make_mat("Yard_GrassDark", "#5CA347", roughness=0.90),
        "stone": make_mat("Yard_Stone", "#A6A39B", roughness=0.88),
        "glass": make_mat("Window_Glass", "#B7E3F5", roughness=0.12, alpha=0.42),
        "window_frame": make_mat("Window_Frame", "#4E3A2C", roughness=0.55),
        # Rooms
        "tatami": make_mat("Tatami_Green", "#B8C77D", roughness=0.88),
        "tatami_border": make_mat("Tatami_Border", "#3F5935", roughness=0.85),
        "kitchen_floor": make_mat("Kitchen_Tile", "#EDE6D3", roughness=0.65),
        "genkan_tile": make_mat("Genkan_Tile", "#B0967C", roughness=0.75),
        "bath_tile": make_mat("Bath_BlueTile", "#7EC8E3", roughness=0.35),
        "bath_water": make_mat("Bath_Water", "#56CCF2", roughness=0.15, alpha=0.68),
        "ceramic": make_mat("Ceramic_White", "#F8F9FA", roughness=0.25),
        "metal": make_mat("Metal_Chrome", "#CDD4DC", roughness=0.25, metallic=0.75),
        "metal_dark": make_mat("Metal_Dark", "#3B3E45", roughness=0.45, metallic=0.6),
        # Anime Accent Colors
        "shiro_roof": make_mat("Shiro_BlueRoof", "#2E86DE", roughness=0.58),
        "mailbox_red": make_mat("Mailbox_Red", "#E03A3A", roughness=0.42),
        "kotatsu_blanket": make_mat("Kotatsu_Quilt", "#D95D39", roughness=0.85),
        "kotatsu_trim": make_mat("Kotatsu_Trim", "#F4D35E", roughness=0.82),
        "rug_green": make_mat("Living_Rug", "#8AB872", roughness=0.90),
        "cushion_blue": make_mat("Zabuton_Blue", "#4E89AE", roughness=0.85),
        "cushion_yellow": make_mat("Zabuton_Yellow", "#F4C95D", roughness=0.85),
        "cushion_pink": make_mat("Zabuton_Pink", "#ED899B", roughness=0.85),
        "chocobi_pink": make_mat("Chocobi_Pink", "#F57BA5", roughness=0.55),
        "chocobi_green": make_mat("Chocobi_Green", "#6DD47E", roughness=0.55),
        "tv_body": make_mat("TV_Body", "#43474F", roughness=0.48),
        "tv_screen": make_mat("TV_Screen", "#252930", roughness=0.18),
        "mint_fridge": make_mat("Kitchen_Mint", "#C8E8D5", roughness=0.35),
        "curry_pot": make_mat("Curry_PotRed", "#D64541", roughness=0.38),
        "futon_white": make_mat("Futon_White", "#FAF8F2", roughness=0.88),
        "futon_blue": make_mat("Futon_Blue", "#5B9BD5", roughness=0.85),
        "futon_pink": make_mat("Futon_Pink", "#F28B9E", roughness=0.85),
        "fusuma": make_mat("Fusuma_Paper", "#F4ECD8", roughness=0.88),
        "yellow_bucket": make_mat("Kerorin_Yellow", "#F9CA24", roughness=0.38),
        # Car (Hiroshi's Teal-Turquoise Sedan)
        "car_teal": make_mat("Car_Teal", "#2B9EB3", roughness=0.28, metallic=0.25),
        "car_glass": make_mat("Car_Glass", "#2D4250", roughness=0.15, alpha=0.78),
        "tire_black": make_mat("Tire_Black", "#23252A", roughness=0.85),
        "headlight": make_mat("Headlight", "#FFF6C2", roughness=0.2, emission_hex="#FFE885", emission_strength=0.6),
        "taillight": make_mat("Taillight", "#E53935", roughness=0.25),
        # Foliage & Decor
        "trunk": make_mat("Tree_Trunk", "#6E4A32", roughness=0.88),
        "sakura": make_mat("Sakura_Pink", "#F7B5CA", roughness=0.82),
        "sakura_light": make_mat("Sakura_Light", "#FAD4E1", roughness=0.85),
        "shrub": make_mat("Shrub_Green", "#4C9A43", roughness=0.88),
        "flower_pink": make_mat("Flower_Pink", "#F279A6", roughness=0.78),
        "flower_yellow": make_mat("Flower_Yellow", "#F7D358", roughness=0.78),
        "flower_blue": make_mat("Flower_Blue", "#6C9EEB", roughness=0.78),
        "cardboard": make_mat("Cardboard", "#C9A16B", roughness=0.88),
        "lamp_glow": make_mat("Lamp_Glow", "#FFF2C2", roughness=0.3, emission_hex="#FFE699", emission_strength=1.5),
        "scroll_ink": make_mat("Scroll_Paper", "#EFE6CE", roughness=0.85),
        "bike_red": make_mat("Bike_Red", "#D94436", roughness=0.38, metallic=0.2),
        "action_kamen": make_mat("ActionKamen_Blue", "#3B7DD8", roughness=0.45),
        "kibble": make_mat("Dog_Kibble", "#7A4B2A", roughness=0.85),
    }


def add_window(name, x, y, z, width, height, axis, M, parent):
    """Build a framed Japanese sliding window along X (facing Y) or Y (facing X)."""
    grp = make_empty(name, (x, y, z), parent=parent)
    ft = 0.06  # frame thickness
    fd = 0.16  # frame depth
    if axis == "X":
        # Top, bottom, left, right, center mullion
        add_box(f"{name}_Top", (width, fd, ft), (0, 0, height / 2), mat=M["window_frame"], parent=grp)
        add_box(f"{name}_Bot", (width + 0.08, fd + 0.06, ft), (0, 0, -height / 2), mat=M["window_frame"], parent=grp)
        add_box(f"{name}_L", (ft, fd, height), (-width / 2, 0, 0), mat=M["window_frame"], parent=grp)
        add_box(f"{name}_R", (ft, fd, height), (width / 2, 0, 0), mat=M["window_frame"], parent=grp)
        add_box(f"{name}_Mid", (ft * 0.7, fd * 0.7, height), (0, 0, 0), mat=M["window_frame"], parent=grp)
        add_box(f"{name}_Glass", (width - ft, 0.03, height - ft), (0, 0, 0), mat=M["glass"], parent=grp)
    else:
        add_box(f"{name}_Top", (fd, width, ft), (0, 0, height / 2), mat=M["window_frame"], parent=grp)
        add_box(f"{name}_Bot", (fd + 0.06, width + 0.08, ft), (0, 0, -height / 2), mat=M["window_frame"], parent=grp)
        add_box(f"{name}_L", (fd, ft, height), (0, -width / 2, 0), mat=M["window_frame"], parent=grp)
        add_box(f"{name}_R", (fd, ft, height), (0, width / 2, 0), mat=M["window_frame"], parent=grp)
        add_box(f"{name}_Mid", (fd * 0.7, ft * 0.7, height), (0, 0, 0), mat=M["window_frame"], parent=grp)
        add_box(f"{name}_Glass", (0.03, width - ft, height - ft), (0, 0, 0), mat=M["glass"], parent=grp)
    return grp


def build_yard(M):
    yard = make_empty("Yard_Group", (0, 0, 0))

    # --- BASE GROUND, LAWN & STREET ---
    # Surrounding ground pad
    add_box_bounds("Ground_Sub", -9.5, 9.5, -8.5, 6.8, -0.35, -0.02, mat=M["concrete"], parent=yard)
    # Lush yard grass (inside fences)
    add_box_bounds("Yard_GrassMain", -7.2, 7.2, -5.8, 5.2, -0.02, 0.03, mat=M["grass"], parent=yard)
    # Subtle grass stripes/patches for handcrafted charm
    add_box_bounds("Yard_GrassPatch1", -6.5, -2.5, -5.2, -2.6, 0.025, 0.036, mat=M["grass_dark"], parent=yard)
    add_box_bounds("Yard_GrassPatch2", -1.5, 0.2, -5.0, -2.8, 0.025, 0.036, mat=M["grass_dark"], parent=yard)

    # Front street & sidewalk (Y = -8.5 to -5.8)
    add_box_bounds("Front_Sidewalk", -9.5, 9.5, -6.5, -5.8, -0.02, 0.06, mat=M["concrete"], parent=yard)
    add_box_bounds("Front_Road", -9.5, 9.5, -8.5, -6.5, -0.02, 0.02, mat=M["asphalt"], parent=yard)
    for rx in range(-8, 9, 3):
        add_box(f"Road_Dash_{rx}", (1.4, 0.14, 0.02), (rx, -7.5, 0.025), mat=M["road_line"], parent=yard)

    # Concrete driveway & carport pad (X = 2.5 to 6.8, Y = -5.8 to -0.8)
    add_box_bounds("Carport_Pad", 2.4, 6.9, -5.85, -0.7, 0.0, 0.055, mat=M["concrete"], parent=yard)

    # Stepping stones from Front Gate (X=1.0, Y=-5.6) to Front Entrance (X=1.0, Y=-1.6)
    for i, sy in enumerate([-5.3, -4.5, -3.7, -2.9, -2.1]):
        sx = 1.0 + (0.12 if i % 2 == 0 else -0.10)
        add_cylinder(f"StepStone_{i}", 0.34, 0.05, location=(sx, sy, 0.04), mat=M["stone"], parent=yard)

    # --- ICONIC CONCRETE BLOCK GARDEN WALL + WOODEN SLATS ---
    wall_h = 0.92
    # Front wall segments (leaving gate gap X = 0.25..1.85 and driveway gap X = 2.55..6.55)
    add_box_bounds("Fence_FrontL", -7.25, 0.25, -5.92, -5.72, 0.0, wall_h, mat=M["fence_wall"], parent=yard, bevel=0.02)
    add_box_bounds("Fence_FrontMid", 1.85, 2.55, -5.92, -5.72, 0.0, wall_h, mat=M["fence_wall"], parent=yard, bevel=0.02)
    add_box_bounds("Fence_FrontR", 6.55, 7.25, -5.92, -5.72, 0.0, wall_h, mat=M["fence_wall"], parent=yard, bevel=0.02)
    # Brown cap rail along front wall
    add_box_bounds("Fence_CapL", -7.30, 0.25, -5.96, -5.68, wall_h, wall_h + 0.08, mat=M["trim_wood"], parent=yard)
    add_box_bounds("Fence_CapMid", 1.85, 2.55, -5.96, -5.68, wall_h, wall_h + 0.08, mat=M["trim_wood"], parent=yard)
    # Left, right, back perimeter walls
    add_box_bounds("Fence_West", -7.25, -7.05, -5.8, 5.25, 0.0, 1.05, mat=M["fence_wall"], parent=yard)
    add_box_bounds("Fence_East", 7.05, 7.25, -5.8, 5.25, 0.0, 1.05, mat=M["fence_wall"], parent=yard)
    add_box_bounds("Fence_North", -7.25, 7.25, 5.05, 5.25, 0.0, 1.05, mat=M["fence_wall"], parent=yard)

    # Gate pillars + "野原 NOHARA" nameplate + Red Mailbox
    add_box_bounds("Gate_PillarL", -0.05, 0.30, -6.02, -5.64, 0.0, 1.32, mat=M["fence_wall"], parent=yard, bevel=0.025)
    add_box_bounds("Gate_PillarR", 1.80, 2.15, -6.02, -5.64, 0.0, 1.32, mat=M["fence_wall"], parent=yard, bevel=0.025)
    add_box("Gate_CapL", (0.42, 0.44, 0.08), (0.125, -5.83, 1.35), mat=M["roof_red"], parent=yard, bevel=0.02)
    add_box("Gate_CapR", (0.42, 0.44, 0.08), (1.975, -5.83, 1.35), mat=M["roof_red"], parent=yard, bevel=0.02)
    # Nameplate plaque on left pillar
    add_box("Nohara_Nameplate", (0.26, 0.04, 0.14), (0.125, -6.03, 1.05), mat=M["ceramic"], parent=yard, bevel=0.01)
    # Cute red mailbox on right pillar
    add_box("Red_Mailbox", (0.26, 0.24, 0.34), (1.98, -6.05, 1.02), mat=M["mailbox_red"], parent=yard, bevel=0.03)
    add_box("Red_Mailbox_Slot", (0.18, 0.04, 0.04), (1.98, -6.17, 1.10), mat=M["metal_dark"], parent=yard)
    # Open welcoming gate leaves (folded back slightly so Shin-chan walks right through!)
    add_box("Gate_LeafL", (0.65, 0.06, 0.85), (0.35, -5.45, 0.52), rotation=(0, 0, 1.15), mat=M["trim_wood"], parent=yard)
    add_box("Gate_LeafR", (0.65, 0.06, 0.85), (1.75, -5.45, 0.52), rotation=(0, 0, -1.15), mat=M["trim_wood"], parent=yard)

    # --- SHIRO'S ICONIC BLUE-ROOF DOGHOUSE (Left front yard) ---
    doghouse = make_empty("Shiro_Doghouse", (-4.8, -3.7, 0.03), parent=yard)
    add_box("Doghouse_Floor", (1.05, 1.15, 0.08), (0, 0, 0.04), mat=M["wood_engawa"], parent=doghouse)
    add_box("Doghouse_WallL", (0.08, 1.05, 0.72), (-0.44, 0, 0.44), mat=M["wood_light"], parent=doghouse)
    add_box("Doghouse_WallR", (0.08, 1.05, 0.72), (0.44, 0, 0.44), mat=M["wood_light"], parent=doghouse)
    add_box("Doghouse_WallBack", (0.96, 0.08, 0.72), (0, 0.48, 0.44), mat=M["wood_light"], parent=doghouse)
    # Front face with opening
    add_box("Doghouse_FrontL", (0.24, 0.08, 0.72), (-0.36, -0.48, 0.44), mat=M["wood_light"], parent=doghouse)
    add_box("Doghouse_FrontR", (0.24, 0.08, 0.72), (0.36, -0.48, 0.44), mat=M["wood_light"], parent=doghouse)
    add_box("Doghouse_FrontTop", (0.96, 0.08, 0.22), (0, -0.48, 0.70), mat=M["wood_light"], parent=doghouse)
    # Iconic bright blue gabled roof
    add_gable_roof("Doghouse_Roof", 1.24, 1.32, 0.46, ridge_along="Y", location=(0, 0, 0.78), mat=M["shiro_roof"], parent=doghouse)
    # Nameplate "SHIRO"
    add_box("Doghouse_Sign", (0.36, 0.04, 0.14), (0, -0.54, 0.76), mat=M["ceramic"], parent=doghouse)
    # Red dog bowl with kibble
    add_cylinder("Dog_Bowl", 0.16, 0.08, radius_top=0.14, location=(0.76, -0.42, 0.04), mat=M["mailbox_red"], parent=doghouse)
    add_sphere("Dog_Kibble", 0.11, location=(0.76, -0.42, 0.07), scale=(1.0, 1.0, 0.42), mat=M["kibble"], parent=doghouse)

    # --- WOODEN ENGAWA PORCH (along Living Room front) ---
    add_box_bounds("Engawa_Deck", -5.55, -0.25, -2.38, -1.48, 0.16, 0.24, mat=M["wood_engawa"], parent=yard, bevel=0.015)
    for px in [-5.3, -3.6, -1.9, -0.45]:
        add_box(f"Engawa_Post_{px}", (0.12, 0.12, 0.18), (px, -2.25, 0.09), mat=M["trim_wood"], parent=yard)
    # Garden stepping stone onto engawa
    add_box("Engawa_StepStone", (0.85, 0.42, 0.12), (-2.9, -2.65, 0.06), mat=M["stone"], parent=yard, bevel=0.03)

    # --- LAUNDRY POLE (Monohoshi) WITH SHIN-CHAN'S CLOTHES ---
    laundry = make_empty("Yard_Laundry", (-6.2, -2.1, 0.03), parent=yard)
    add_cylinder("Laundry_Post1", 0.035, 1.65, location=(0, -0.9, 0.82), mat=M["metal"], parent=laundry)
    add_cylinder("Laundry_Post2", 0.035, 1.65, location=(0, 0.9, 0.82), mat=M["metal"], parent=laundry)
    add_cylinder("Laundry_Bar", 0.025, 2.0, location=(0, 0, 1.55), rotation=(math.pi / 2, 0, 0), mat=M["metal"], parent=laundry)
    # Hanging spare red shirt, yellow shorts, white towel
    add_box("Hang_Shirt", (0.05, 0.42, 0.46), (0, -0.45, 1.25), mat=M["mailbox_red"], parent=laundry, bevel=0.015)
    add_box("Hang_Shorts", (0.05, 0.34, 0.32), (0, 0.05, 1.32), mat=M["yellow_bucket"], parent=laundry, bevel=0.015)
    add_box("Hang_Towel", (0.04, 0.36, 0.56), (0, 0.52, 1.20), mat=M["futon_white"], parent=laundry, bevel=0.01)

    # --- HIROSHI'S ICONIC TEAL COMPACT SEDAN (Interactive!) ---
    car = make_empty("Garage_Car", (4.65, -3.25, 0.06), parent=yard)
    # Car body lower
    add_box("Car_Chassis", (1.68, 3.65, 0.58), (0, 0, 0.52), mat=M["car_teal"], parent=car, bevel=0.09)
    # Car cabin
    add_box("Car_Cabin", (1.48, 1.85, 0.54), (0, 0.18, 1.02), mat=M["car_teal"], parent=car, bevel=0.10)
    # Windshield & rear/side windows
    add_box("Car_Windshield", (1.36, 1.62, 0.40), (0, 0.18, 1.04), mat=M["car_glass"], parent=car, bevel=0.04)
    add_box("Car_SideGlass", (1.52, 1.52, 0.36), (0, 0.18, 1.04), mat=M["car_glass"], parent=car)
    # Bumpers
    add_box("Car_BumperF", (1.72, 0.18, 0.22), (0, -1.82, 0.34), mat=M["metal_dark"], parent=car, bevel=0.04)
    add_box("Car_BumperB", (1.72, 0.18, 0.22), (0, 1.82, 0.34), mat=M["metal_dark"], parent=car, bevel=0.04)
    # Headlights & Taillights
    add_box("Car_HeadlightL", (0.30, 0.08, 0.16), (-0.58, -1.83, 0.60), mat=M["headlight"], parent=car, bevel=0.02)
    add_box("Car_HeadlightR", (0.30, 0.08, 0.16), (0.58, -1.83, 0.60), mat=M["headlight"], parent=car, bevel=0.02)
    add_box("Car_TaillightL", (0.32, 0.08, 0.15), (-0.58, 1.83, 0.60), mat=M["taillight"], parent=car)
    add_box("Car_TaillightR", (0.32, 0.08, 0.15), (0.58, 1.83, 0.60), mat=M["taillight"], parent=car)
    # License plate
    add_box("Car_Plate", (0.34, 0.05, 0.16), (0, -1.86, 0.38), mat=M["ceramic"], parent=car)
    # 4 Wheels
    for wx, wy in [(-0.84, -1.15), (0.84, -1.15), (-0.84, 1.15), (0.84, 1.15)]:
        add_cylinder(f"Car_Wheel_{wx}_{wy}", 0.30, 0.20, location=(wx, wy, 0.30), rotation=(0, math.pi / 2, 0), mat=M["tire_black"], parent=car)
        add_cylinder(f"Car_Rim_{wx}_{wy}", 0.16, 0.22, location=(wx, wy, 0.30), rotation=(0, math.pi / 2, 0), mat=M["metal"], parent=car)

    # --- MISAE'S MAMACHARI BICYCLE (Near entrance) ---
    bike = make_empty("Misae_Bicycle", (2.55, -1.75, 0.06), parent=yard)
    bike.rotation_euler = (0, 0, -0.35)
    add_cylinder("Bike_WheelF", 0.28, 0.05, location=(0, -0.52, 0.28), rotation=(0, math.pi / 2, 0), mat=M["tire_black"], parent=bike)
    add_cylinder("Bike_WheelB", 0.28, 0.05, location=(0, 0.52, 0.28), rotation=(0, math.pi / 2, 0), mat=M["tire_black"], parent=bike)
    add_cylinder("Bike_Frame1", 0.025, 0.92, location=(0, 0.0, 0.44), rotation=(1.35, 0, 0), mat=M["bike_red"], parent=bike)
    add_cylinder("Bike_HandlePost", 0.022, 0.65, location=(0, -0.42, 0.62), rotation=(-0.22, 0, 0), mat=M["metal"], parent=bike)
    add_cylinder("Bike_HandleBar", 0.020, 0.48, location=(0, -0.35, 0.92), rotation=(0, math.pi / 2, 0), mat=M["metal_dark"], parent=bike)
    add_box("Bike_Basket", (0.28, 0.24, 0.22), (0, -0.56, 0.78), mat=M["wood_warm"], parent=bike, bevel=0.02)
    add_box("Bike_Seat", (0.16, 0.22, 0.07), (0, 0.22, 0.76), mat=M["trim_wood"], parent=bike, bevel=0.02)

    # --- GARDEN SHRUBS, HYDRANGEA FLOWERS & BACKYARD SAKURA TREE ---
    shrub_spots = [
        (-6.4, -5.2, 0.42), (-5.7, -5.3, 0.34), (-3.1, -5.3, 0.38),
        (-2.4, -5.35, 0.30), (-0.4, -5.3, 0.35), (6.5, -0.4, 0.42),
    ]
    flower_mats = [M["flower_pink"], M["flower_blue"], M["flower_yellow"]]
    for i, (sx, sy, sr) in enumerate(shrub_spots):
        add_sphere(f"Shrub_{i}", sr, location=(sx, sy, sr * 0.72), scale=(1.15, 1.0, 0.85), mat=M["shrub"], parent=yard)
        add_sphere(f"Flower_{i}_a", 0.11, location=(sx - 0.12, sy - 0.18, sr * 1.05), mat=flower_mats[i % 3], parent=yard)
        add_sphere(f"Flower_{i}_b", 0.09, location=(sx + 0.15, sy - 0.12, sr * 0.95), mat=flower_mats[(i + 1) % 3], parent=yard)

    # Charming Kasukabe Sakura Tree in back-left garden corner
    tree = make_empty("Yard_SakuraTree", (-6.35, 3.6, 0.03), parent=yard)
    add_cylinder("Tree_Trunk", 0.24, 2.35, radius_top=0.14, location=(0, 0, 1.15), mat=M["trunk"], parent=tree)
    add_cylinder("Tree_Branch1", 0.11, 1.1, radius_top=0.06, location=(0.35, -0.15, 2.1), rotation=(0.3, 0.75, 0), mat=M["trunk"], parent=tree)
    add_cylinder("Tree_Branch2", 0.10, 1.0, radius_top=0.05, location=(-0.25, 0.22, 2.2), rotation=(-0.3, -0.65, 0), mat=M["trunk"], parent=tree)
    canopy_puffs = [
        (0.0, 0.0, 3.0, 1.15, M["sakura"]),
        (0.75, -0.35, 2.65, 0.85, M["sakura_light"]),
        (-0.65, 0.35, 2.75, 0.88, M["sakura"]),
        (0.25, 0.65, 2.85, 0.78, M["sakura_light"]),
        (-0.25, -0.65, 2.55, 0.75, M["sakura"]),
    ]
    for idx, (cx, cy, cz, cr, cmat) in enumerate(canopy_puffs):
        add_sphere(f"Sakura_Canopy_{idx}", cr, location=(cx, cy, cz), scale=(1.1, 1.05, 0.85), mat=cmat, parent=tree)

    # Small garden storage shed (far west side)
    add_box_bounds("Yard_Shed", -6.95, -5.85, 0.2, 1.7, 0.03, 1.75, mat=M["concrete"], parent=yard, bevel=0.02)
    add_box_bounds("Yard_ShedRoof", -7.02, -5.78, 0.12, 1.78, 1.74, 1.88, mat=M["metal_dark"], parent=yard)

    return yard


def build_first_floor(M):
    f1 = make_empty("FirstFloor_Group", (0, 0, 0))
    z0 = 0.25  # 1st floor finished surface
    zh = 2.80  # 1st floor wall top
    wt = 0.18  # exterior wall thickness
    it = 0.12  # interior wall thickness

    # --- RAISED CONCRETE FOUNDATION ---
    add_box_bounds("F1_Foundation", -5.65, 5.45, -1.55, 4.55, 0.0, 0.23, mat=M["concrete"], parent=f1)

    # --- ROOM FLOORS (at Z = 0.23..0.255) ---
    # Living Room wooden floor (X=-5.6..-0.2, Y=-1.5..1.6)
    add_box_bounds("Floor_Living", -5.58, -0.18, -1.48, 1.62, 0.22, z0, mat=M["wood_floor"], parent=f1)
    # Entrance Genkan tile (X=-0.2..2.2, Y=-1.5..-0.45) + Hallway wood (Y=-0.45..1.6)
    add_box_bounds("Floor_Genkan", -0.18, 2.22, -1.48, -0.45, 0.12, 0.17, mat=M["genkan_tile"], parent=f1)
    add_box_bounds("Floor_Hallway", -0.18, 2.22, -0.45, 1.62, 0.22, z0, mat=M["wood_floor"], parent=f1)
    # Kitchen tile floor (X=-1.8..2.22, Y=1.62..4.48)
    add_box_bounds("Floor_Kitchen", -1.80, 2.22, 1.62, 4.48, 0.22, z0, mat=M["kitchen_floor"], parent=f1)
    # Master Bedroom Tatami Mats (X=-5.58..-1.80, Y=1.62..4.48) — 6 mats with borders!
    add_box_bounds("Floor_BedroomBase", -5.58, -1.80, 1.62, 4.48, 0.22, z0 - 0.005, mat=M["tatami_border"], parent=f1)
    for mx_i, (tx0, tx1) in enumerate([(-5.52, -4.32), (-4.26, -3.06), (-3.00, -1.85)]):
        for my_i, (ty0, ty1) in enumerate([(1.68, 3.02), (3.08, 4.42)]):
            add_box_bounds(f"Tatami_{mx_i}_{my_i}", tx0, tx1, ty0, ty1, 0.23, z0 + 0.008, mat=M["tatami"], parent=f1)
    # East Wing: Toilet (Y=-0.6..1.4) + Changing (Y=1.4..2.7) + Blue-tiled Bath (Y=2.7..4.48)
    add_box_bounds("Floor_Toilet", 2.22, 5.38, -0.60, 2.70, 0.22, z0, mat=M["kitchen_floor"], parent=f1)
    add_box_bounds("Floor_Bath", 2.22, 5.38, 2.70, 4.48, 0.22, z0, mat=M["bath_tile"], parent=f1)

    # --- EXTERIOR WALLS (with crisp openings for doors & windows) ---
    # South Wall (Y = -1.5):
    #   Living room Engawa opening: X = -4.6 to -1.1 (3.5m wide!)
    #   Entrance door opening: X = 0.45 to 1.65 (1.2m wide!)
    add_box_bounds("Wall_S_WCorner", -5.60, -4.60, -1.55, -1.55 + wt, z0, zh, mat=M["plaster"], parent=f1)
    add_box_bounds("Wall_S_EngawaHeader", -4.60, -1.10, -1.55, -1.55 + wt, 2.28, zh, mat=M["plaster"], parent=f1)
    add_box_bounds("Wall_S_Mid", -1.10, 0.45, -1.55, -1.55 + wt, z0, zh, mat=M["plaster"], parent=f1)
    add_box_bounds("Wall_S_EntHeader", 0.45, 1.65, -1.55, -1.55 + wt, 2.28, zh, mat=M["plaster"], parent=f1)
    add_box_bounds("Wall_S_EastCorner", 1.65, 2.32, -1.55, -1.55 + wt, z0, zh, mat=M["plaster"], parent=f1)
    # Recessed south wall for East Wing (Toilet/Bath starts at Y = -0.65 so carport has room!)
    add_box_bounds("Wall_S_EastWing", 2.22, 5.42, -0.68, -0.68 + wt, z0, zh, mat=M["plaster"], parent=f1)
    add_box_bounds("Wall_E_EntReturn", 2.18, 2.36, -1.55, -0.55, z0, zh, mat=M["plaster"], parent=f1)

    # West Wall (X = -5.60, Y = -1.55 to 4.55)
    add_box_bounds("Wall_W_Main", -5.60, -5.60 + wt, -1.55, 4.55, z0, zh, mat=M["plaster"], parent=f1)
    add_window("Win_Living_W", -5.56, -0.6, 1.55, 1.35, 1.05, "Y", M, f1)
    add_window("Win_Bedroom_W", -5.56, 2.6, 1.55, 1.35, 1.05, "Y", M, f1)

    # North Wall (Y = 4.55, X = -5.60 to 5.42)
    add_box_bounds("Wall_N_Main", -5.60, 5.42, 4.55 - wt, 4.55, z0, zh, mat=M["plaster"], parent=f1)
    add_window("Win_Kitchen_N", 0.25, 4.50, 1.62, 1.55, 0.85, "X", M, f1)
    add_window("Win_Bath_N", 3.85, 4.50, 1.72, 1.05, 0.72, "X", M, f1)

    # East Wall (X = 5.42, Y = -0.68 to 4.55)
    add_box_bounds("Wall_E_Main", 5.42 - wt, 5.42, -0.68, 4.55, z0, zh, mat=M["plaster"], parent=f1)
    add_window("Win_Toilet_E", 5.38, 0.55, 1.62, 0.72, 0.72, "Y", M, f1)

    # --- INTERIOR PARTITION WALLS (with generous walkable doorways!) ---
    # Living <-> Hallway (X = -0.20, doorway Y = -0.45..0.65)
    add_box_bounds("IntWall_LivHall_S", -0.26, -0.14, -1.42, -0.45, z0, zh, mat=M["plaster_inner"], parent=f1)
    add_box_bounds("IntWall_LivHall_N", -0.26, -0.14, 0.65, 1.62, z0, zh, mat=M["plaster_inner"], parent=f1)
    add_box_bounds("IntWall_LivHall_H", -0.26, -0.14, -0.45, 0.65, 2.25, zh, mat=M["plaster_inner"], parent=f1)

    # Living/Bedroom <-> Kitchen/Bedroom horizontal wall (Y = 1.62):
    #   Open arch between Living & Kitchen: X = -1.70..-0.40
    #   Hallway opens straight to Kitchen: X = 0.15..1.15
    add_box_bounds("IntWall_Mid_W", -5.42, -1.72, 1.56, 1.68, z0, zh, mat=M["plaster_inner"], parent=f1)
    add_box_bounds("IntWall_Mid_Pillar", -0.42, 0.15, 1.56, 1.68, z0, zh, mat=M["plaster_inner"], parent=f1)

    # Bedroom <-> Kitchen wall (X = -1.80, doorway Y = 2.0..3.15)
    add_box_bounds("IntWall_BedKit_S", -1.86, -1.74, 1.62, 2.02, z0, zh, mat=M["plaster_inner"], parent=f1)
    add_box_bounds("IntWall_BedKit_N", -1.86, -1.74, 3.15, 4.38, z0, zh, mat=M["plaster_inner"], parent=f1)
    add_box_bounds("IntWall_BedKit_H", -1.86, -1.74, 2.02, 3.15, 2.25, zh, mat=M["plaster_inner"], parent=f1)

    # Hallway/Kitchen <-> East Wing (X = 2.22, doorways at Y = 0.0..0.95 for Toilet and Y = 1.75..2.60 for Bath)
    add_box_bounds("IntWall_East_1", 2.16, 2.28, -0.58, 0.00, z0, zh, mat=M["plaster_inner"], parent=f1)
    add_box_bounds("IntWall_East_2", 2.16, 2.28, 0.95, 1.75, z0, zh, mat=M["plaster_inner"], parent=f1)
    add_box_bounds("IntWall_East_3", 2.16, 2.28, 2.60, 4.38, z0, zh, mat=M["plaster_inner"], parent=f1)
    # Toilet <-> Changing Room divider (Y = 1.38)
    add_box_bounds("IntWall_ToiletN", 2.28, 5.25, 1.32, 1.44, z0, zh, mat=M["plaster_inner"], parent=f1)
    # Changing Room <-> Bath glass/tile wall (Y = 2.70, doorway X = 2.55..3.45)
    add_box_bounds("IntWall_BathDiv", 3.45, 5.25, 2.64, 2.76, z0, zh, mat=M["bath_tile"], parent=f1)

    # --- INTERACTIVE DOORS ---
    # 1) Front Entrance Sliding Door (Door_Entrance)
    door_ent = make_empty("Door_Entrance", (1.05, -1.46, z0 - 0.08), parent=f1)
    add_box("Door_Entrance_Panel", (1.16, 0.07, 2.12), (0, 0, 1.06), mat=M["trim_wood"], parent=door_ent, bevel=0.01)
    add_box("Door_Entrance_Glass", (0.72, 0.08, 1.38), (0, 0, 1.18), mat=M["glass"], parent=door_ent)
    for gy in [0.75, 1.15, 1.55]:
        add_box(f"Door_Ent_Bar_{gy}", (0.76, 0.09, 0.04), (0, 0, gy), mat=M["trim_wood"], parent=door_ent)
    add_box("Door_Ent_Handle", (0.04, 0.14, 0.22), (-0.46, 0, 1.02), mat=M["metal"], parent=door_ent)

    # 2) Living Room Wide Sliding Glass Doors onto Engawa (Door_Engawa_L, Door_Engawa_R)
    for dname, dx, dy in [("Door_Engawa_L", -3.72, -1.49), ("Door_Engawa_R", -1.98, -1.42)]:
        dgrp = make_empty(dname, (dx, dy, z0), parent=f1)
        w = 1.78
        h = 2.02
        add_box(f"{dname}_Top", (w, 0.06, 0.08), (0, 0, h - 0.04), mat=M["window_frame"], parent=dgrp)
        add_box(f"{dname}_Bot", (w, 0.06, 0.12), (0, 0, 0.06), mat=M["window_frame"], parent=dgrp)
        add_box(f"{dname}_L", (0.07, 0.06, h), (-w / 2 + 0.035, 0, h / 2), mat=M["window_frame"], parent=dgrp)
        add_box(f"{dname}_R", (0.07, 0.06, h), (w / 2 - 0.035, 0, h / 2), mat=M["window_frame"], parent=dgrp)
        add_box(f"{dname}_Glass", (w - 0.14, 0.025, h - 0.20), (0, 0, h / 2 + 0.02), mat=M["glass"], parent=dgrp)

    # ==========================================================
    # ROOM 1: LIVING ROOM (Ima) FURNITURE & ICONIC PROPS
    # ==========================================================
    # Woven green rug
    add_box("Living_Rug", (2.85, 2.10, 0.022), (-2.85, 0.05, z0 + 0.011), mat=M["rug_green"], parent=f1, bevel=0.008)

    # Iconic Kotatsu Table (LivingRoom_Kotatsu)
    kotatsu = make_empty("LivingRoom_Kotatsu", (-2.85, 0.05, z0 + 0.02), parent=f1)
    # Cozy draped quilt skirt
    add_box("Kotatsu_Quilt", (1.68, 1.18, 0.34), (0, 0, 0.17), mat=M["kotatsu_blanket"], parent=kotatsu, bevel=0.10)
    add_box("Kotatsu_Trim", (1.72, 1.22, 0.06), (0, 0, 0.04), mat=M["kotatsu_trim"], parent=kotatsu, bevel=0.02)
    # Polished wooden tabletop
    add_box("Kotatsu_Top", (1.36, 0.90, 0.06), (0, 0, 0.37), mat=M["wood_warm"], parent=kotatsu, bevel=0.02)
    # Teapot & cups
    add_cylinder("Kotatsu_Teapot", 0.085, 0.12, location=(-0.22, 0.08, 0.46), mat=M["tatami_border"], parent=kotatsu)
    add_cylinder("Kotatsu_Cup1", 0.038, 0.07, location=(-0.05, 0.16, 0.435), mat=M["ceramic"], parent=kotatsu)
    add_cylinder("Kotatsu_Cup2", 0.038, 0.07, location=(-0.06, -0.05, 0.435), mat=M["ceramic"], parent=kotatsu)
    # Iconic Pink & Green Hexagonal Chocobi Snack Box!
    add_cylinder("Chocobi_Box", 0.075, 0.14, segments=6, location=(0.28, -0.10, 0.47), mat=M["chocobi_pink"], parent=kotatsu, smooth=False)
    add_cylinder("Chocobi_Stripe", 0.078, 0.035, segments=6, location=(0.28, -0.10, 0.47), mat=M["chocobi_green"], parent=kotatsu, smooth=False)
    # 4 Colorful Zabuton Cushions around the kotatsu
    cushions = [
        ("Zabuton_S", 0.0, -0.82, M["cushion_yellow"]),
        ("Zabuton_N", 0.0, 0.82, M["cushion_blue"]),
        ("Zabuton_W", -1.06, 0.0, M["cushion_pink"]),
        ("Zabuton_E", 1.06, 0.0, M["cushion_yellow"]),
    ]
    for cname, cx, cy, cmat in cushions:
        add_box(cname, (0.48, 0.48, 0.07), (cx, cy, 0.035), mat=cmat, parent=kotatsu, bevel=0.03)

    # Retro 90s CRT TV (LivingRoom_TV) against West Wall (facing East toward kotatsu!)
    tv = make_empty("LivingRoom_TV", (-5.05, 0.15, z0), parent=f1)
    # Wooden TV stand
    add_box("TV_Stand", (0.52, 1.08, 0.48), (0, 0, 0.24), mat=M["wood_engawa"], parent=tv, bevel=0.02)
    add_box("TV_VCR", (0.38, 0.56, 0.10), (0.04, 0, 0.26), mat=M["metal_dark"], parent=tv)
    # Chunky CRT housing
    add_box("TV_Chassis", (0.48, 0.78, 0.62), (0, 0, 0.79), mat=M["tv_body"], parent=tv, bevel=0.04)
    add_box("TV_BackTube", (0.20, 0.54, 0.44), (-0.28, 0, 0.79), mat=M["tv_body"], parent=tv, bevel=0.03)
    # Dedicated Screen Mesh (Three.js applies live animated Action Kamen canvas here!)
    add_box("LivingRoom_TV_Screen", (0.04, 0.62, 0.46), (0.245, 0, 0.81), mat=M["tv_screen"], parent=tv)
    # Rabbit-ear antennas
    add_cylinder("TV_Ant1", 0.012, 0.42, location=(0, -0.14, 1.24), rotation=(0.45, 0, 0), mat=M["metal"], parent=tv)
    add_cylinder("TV_Ant2", 0.012, 0.42, location=(0, 0.14, 1.24), rotation=(-0.45, 0, 0), mat=M["metal"], parent=tv)

    # Toy Shelf & Action Kamen Figure + Wall AC Unit
    add_box("Living_Shelf", (0.36, 0.95, 1.05), (-5.20, 1.05, z0 + 0.525), mat=M["wood_light"], parent=f1, bevel=0.015)
    add_cylinder("ActionKamen_Toy", 0.055, 0.24, location=(-5.15, 0.92, z0 + 1.18), mat=M["action_kamen"], parent=f1)
    add_sphere("ActionKamen_Head", 0.06, location=(-5.15, 0.92, z0 + 1.33), mat=M["action_kamen"], parent=f1)
    add_box("Living_AC", (0.24, 0.92, 0.28), (-5.28, 0.15, z0 + 2.15), mat=M["ceramic"], parent=f1, bevel=0.03)

    # ==========================================================
    # ROOM 2: ENTRANCE HALLWAY, SHOE CABINET, PHONE & STAIRS
    # ==========================================================
    # Shoe cabinet (getabako) on west side of genkan
    add_box("Genkan_ShoeCabinet", (0.34, 0.88, 0.88), (0.04, -0.95, 0.17 + 0.44), mat=M["wood_warm"], parent=f1, bevel=0.02)
    # Cute tiny yellow Shin-chan shoes in genkan
    add_box("Genkan_ShoeL", (0.10, 0.18, 0.06), (0.58, -1.10, 0.20), mat=M["yellow_bucket"], parent=f1, bevel=0.02)
    add_box("Genkan_ShoeR", (0.10, 0.18, 0.06), (0.72, -1.10, 0.20), mat=M["yellow_bucket"], parent=f1, bevel=0.02)
    # Iconic hallway corded telephone on stand
    add_box("Hall_PhoneStand", (0.34, 0.34, 0.72), (0.06, 0.92, z0 + 0.36), mat=M["wood_warm"], parent=f1, bevel=0.015)
    add_box("Hall_PhoneBase", (0.18, 0.20, 0.09), (0.06, 0.92, z0 + 0.77), mat=M["cushion_pink"], parent=f1, bevel=0.02)
    add_cylinder("Hall_PhoneHandset", 0.03, 0.20, location=(0.06, 0.92, z0 + 0.83), rotation=(math.pi / 2, 0, 0), mat=M["cushion_pink"], parent=f1)

    # Wooden Staircase going up to 2nd Floor (along East wall of Hallway, X=1.22..2.12, Y=-0.2..2.4)
    stairs = make_empty("Hall_Staircase", (0, 0, 0), parent=f1)
    num_steps = 11
    for i in range(num_steps):
        step_y = -0.15 + i * 0.24
        step_z = z0 + (i + 1) * (2.58 / num_steps)
        add_box(f"Stair_Step_{i}", (0.86, 0.26, 0.06), (1.68, step_y, step_z - 0.03), mat=M["wood_warm"], parent=stairs)
        add_box(f"Stair_Riser_{i}", (0.86, 0.04, 0.24), (1.68, step_y - 0.12, step_z - 0.15), mat=M["wood_light"], parent=stairs)
    # Compact stair handrail aligned parallel to the ascending stair slope
    add_cylinder("Stair_Rail", 0.028, 2.65, location=(1.25, 0.95, z0 + 1.55), rotation=(-0.82, 0, 0), mat=M["trim_wood"], parent=stairs)

    # ==========================================================
    # ROOM 3: KITCHEN & BREAKFAST DINING
    # ==========================================================
    # Kitchen counter along North Wall (X = -1.65 to 1.25, Y = 3.78 to 4.36)
    add_box_bounds("Kitchen_CounterBase", -1.65, 1.25, 3.76, 4.36, z0, z0 + 0.84, mat=M["mint_fridge"], parent=f1, bevel=0.015)
    add_box_bounds("Kitchen_CounterTop", -1.68, 1.28, 3.73, 4.38, z0 + 0.84, z0 + 0.90, mat=M["ceramic"], parent=f1, bevel=0.01)
    # Stainless sink + faucet
    add_box("Kitchen_Sink", (0.64, 0.44, 0.04), (0.35, 4.05, z0 + 0.90), mat=M["metal"], parent=f1)
    add_cylinder("Kitchen_Faucet", 0.02, 0.22, location=(0.35, 4.26, z0 + 1.00), mat=M["metal"], parent=f1)
    # 2-Burner Gas Stove + Simmering Curry Pot!
    add_box("Kitchen_Stove", (0.68, 0.46, 0.05), (-0.75, 4.04, z0 + 0.92), mat=M["metal_dark"], parent=f1)
    add_cylinder("Kitchen_CurryPot", 0.13, 0.15, location=(-0.90, 4.04, z0 + 1.02), mat=M["curry_pot"], parent=f1)
    add_cylinder("Kitchen_PotLid", 0.14, 0.03, location=(-0.90, 4.04, z0 + 1.10), mat=M["metal"], parent=f1)
    # White rice cooker
    add_cylinder("Kitchen_RiceCooker", 0.13, 0.20, location=(1.02, 4.04, z0 + 1.00), mat=M["ceramic"], parent=f1)
    # Upper wall cabinets
    add_box_bounds("Kitchen_UpperCab", -1.62, -0.45, 3.96, 4.36, z0 + 1.65, z0 + 2.35, mat=M["wood_light"], parent=f1, bevel=0.015)

    # Tall Retro Mint Refrigerator (Interactive Door!)
    fridge = make_empty("Kitchen_Fridge", (1.72, 3.98, z0), parent=f1)
    add_box("Fridge_Body", (0.68, 0.66, 1.72), (0, 0, 0.86), mat=M["mint_fridge"], parent=fridge, bevel=0.03)
    # Hinged door pivoted at right-front corner (+0.34, -0.33)
    fridge_door = make_empty("Kitchen_Fridge_Door", (0.34, -0.33, 0.86), parent=fridge)
    add_box("Fridge_DoorPanel", (0.68, 0.06, 1.68), (-0.34, -0.03, 0.0), mat=M["mint_fridge"], parent=fridge_door, bevel=0.025)
    add_box("Fridge_HandleTop", (0.04, 0.07, 0.34), (-0.60, -0.07, 0.38), mat=M["metal"], parent=fridge_door)
    add_box("Fridge_HandleBot", (0.04, 0.07, 0.34), (-0.60, -0.07, -0.22), mat=M["metal"], parent=fridge_door)
    # Colorful magnets on fridge
    add_sphere("Fridge_Mag1", 0.03, location=(-0.22, -0.07, 0.45), mat=M["mailbox_red"], parent=fridge_door)
    add_sphere("Fridge_Mag2", 0.03, location=(-0.38, -0.07, 0.32), mat=M["yellow_bucket"], parent=fridge_door)

    # Breakfast Dining Table & Chairs (X = -0.55, Y = 2.65)
    dtable = make_empty("Kitchen_Table", (-0.55, 2.65, z0), parent=f1)
    add_box("DTable_Top", (1.15, 0.78, 0.06), (0, 0, 0.72), mat=M["wood_light"], parent=dtable, bevel=0.02)
    for lx, ly in [(-0.50, -0.32), (0.50, -0.32), (-0.50, 0.32), (0.50, 0.32)]:
        add_box(f"DTable_Leg_{lx}_{ly}", (0.06, 0.06, 0.70), (lx, ly, 0.35), mat=M["wood_warm"], parent=dtable)
    # 2 compact chairs tucked neatly
    for cy_off, rot_z in [(-0.56, 0.0), (0.56, math.pi)]:
        c = make_empty(f"DChair_{cy_off}", (0, cy_off, 0), parent=dtable)
        c.rotation_euler = (0, 0, rot_z)
        add_box("Chair_Seat", (0.40, 0.38, 0.05), (0, 0, 0.44), mat=M["wood_warm"], parent=c, bevel=0.015)
        add_box("Chair_Back", (0.40, 0.05, 0.42), (0, -0.17, 0.65), mat=M["wood_warm"], parent=c, bevel=0.015)
        for clx, cly in [(-0.16, -0.15), (0.16, -0.15), (-0.16, 0.15), (0.16, 0.15)]:
            add_box(f"Chair_L_{clx}_{cly}", (0.04, 0.04, 0.44), (clx, cly, 0.22), mat=M["trim_wood"], parent=c)

    # ==========================================================
    # ROOM 4: MASTER TATAMI BEDROOM (Washitsu)
    # ==========================================================
    # Family Futon laid out cleanly on the tatami
    futon = make_empty("Bedroom_Futon", (-3.35, 3.05, z0 + 0.01), parent=f1)
    add_box("Futon_MatL", (0.88, 1.72, 0.08), (-0.46, 0, 0.04), mat=M["futon_white"], parent=futon, bevel=0.03)
    add_box("Futon_MatR", (0.88, 1.72, 0.08), (0.46, 0, 0.04), mat=M["futon_white"], parent=futon, bevel=0.03)
    add_box("Futon_QuiltL", (0.86, 1.22, 0.10), (-0.46, -0.15, 0.12), mat=M["futon_blue"], parent=futon, bevel=0.04)
    add_box("Futon_QuiltR", (0.86, 1.22, 0.10), (0.46, -0.15, 0.12), mat=M["futon_pink"], parent=futon, bevel=0.04)
    add_box("Futon_Pillow1", (0.36, 0.22, 0.08), (-0.46, 0.65, 0.11), mat=M["ceramic"], parent=futon, bevel=0.03)
    add_box("Futon_Pillow2", (0.36, 0.22, 0.08), (0.46, 0.65, 0.11), mat=M["ceramic"], parent=futon, bevel=0.03)
    add_box("Futon_PillowShin", (0.26, 0.18, 0.07), (0.0, 0.62, 0.11), mat=M["yellow_bucket"], parent=futon, bevel=0.025)

    # Tokonoma alcove scroll on North Wall
    add_box("Tokonoma_Scroll", (0.48, 0.03, 1.02), (-3.35, 4.35, z0 + 1.55), mat=M["scroll_ink"], parent=f1)
    add_cylinder("Tokonoma_RollerTop", 0.022, 0.56, location=(-3.35, 4.33, z0 + 2.06), rotation=(0, math.pi / 2, 0), mat=M["trim_wood"], parent=f1)
    add_cylinder("Tokonoma_RollerBot", 0.022, 0.56, location=(-3.35, 4.33, z0 + 1.04), rotation=(0, math.pi / 2, 0), mat=M["trim_wood"], parent=f1)

    # Misae's Vanity Mirror Table (SW corner of bedroom)
    add_box("Misae_Vanity", (0.42, 0.72, 0.44), (-5.12, 2.05, z0 + 0.22), mat=M["wood_warm"], parent=f1, bevel=0.015)
    add_box("Misae_Mirror", (0.05, 0.42, 0.52), (-5.26, 2.05, z0 + 0.70), mat=M["glass"], parent=f1)

    # Famous Stuffed Oshiire Closet (Interactive sliding door!)
    closet = make_empty("Bedroom_Closet", (-5.05, 3.65, z0), parent=f1)
    add_box("Closet_FrameTop", (0.72, 1.38, 0.10), (0, 0, 2.15), mat=M["trim_wood"], parent=closet)
    add_box("Closet_Shelf", (0.68, 1.32, 0.06), (0, 0, 1.02), mat=M["wood_light"], parent=closet)
    # Stuffed futons & boxes packed inside!
    add_box("Closet_Stuff1", (0.55, 0.62, 0.34), (-0.04, -0.25, 1.22), mat=M["futon_pink"], parent=closet, bevel=0.08)
    add_box("Closet_Stuff2", (0.52, 0.58, 0.32), (-0.02, 0.25, 1.22), mat=M["futon_blue"], parent=closet, bevel=0.08)
    add_box("Closet_Stuff3", (0.50, 0.68, 0.32), (0.0, 0.0, 1.56), mat=M["kotatsu_blanket"], parent=closet, bevel=0.08)
    add_box("Closet_Box1", (0.48, 0.52, 0.42), (-0.04, -0.24, 0.22), mat=M["cardboard"], parent=closet)
    add_box("Closet_Box2", (0.48, 0.48, 0.46), (-0.04, 0.28, 0.24), mat=M["cardboard"], parent=closet)
    # Sliding Fusuma Closet Door
    closet_door = make_empty("Bedroom_Closet_Door", (0.36, 0.0, 1.05), parent=closet)
    add_box("Closet_FusumaPanel", (0.06, 1.34, 2.08), (0, 0, 0), mat=M["fusuma"], parent=closet_door, bevel=0.01)
    add_box("Closet_FusumaTrim", (0.07, 1.36, 0.07), (0, 0, -1.01), mat=M["trim_wood"], parent=closet_door)
    add_sphere("Closet_Pull", 0.045, location=(0.04, -0.42, -0.05), scale=(0.4, 1.0, 1.0), mat=M["trim_wood"], parent=closet_door)

    # ==========================================================
    # ROOM 5: TOILET, CHANGING ROOM & JAPANESE OFURO BATHROOM
    # ==========================================================
    # Separate Toilet (X = 2.3..5.2, Y = -0.5..1.3)
    toilet = make_empty("Toilet_Unit", (4.72, 0.35, z0), parent=f1)
    add_box("Toilet_Tank", (0.24, 0.44, 0.62), (0.24, 0, 0.52), mat=M["ceramic"], parent=toilet, bevel=0.03)
    add_cylinder("Toilet_Base", 0.21, 0.38, location=(-0.06, 0, 0.19), mat=M["ceramic"], parent=toilet)
    add_sphere("Toilet_Seat", 0.23, location=(-0.06, 0, 0.38), scale=(1.15, 0.95, 0.22), mat=M["ceramic"], parent=toilet)
    add_cylinder("Toilet_Paper", 0.06, 0.12, location=(0.05, 0.42, 0.62), rotation=(0, math.pi / 2, 0), mat=M["futon_white"], parent=toilet)

    # Changing room washing machine & sink (Y = 1.45..2.62)
    add_box("Wash_Machine", (0.62, 0.62, 0.88), (4.82, 2.05, z0 + 0.44), mat=M["ceramic"], parent=f1, bevel=0.03)
    add_cylinder("Wash_Lid", 0.22, 0.04, location=(4.82, 2.05, z0 + 0.89), mat=M["bath_tile"], parent=f1)
    add_box("Bath_Vanity", (0.52, 0.72, 0.78), (3.85, 1.82, z0 + 0.39), mat=M["ceramic"], parent=f1, bevel=0.02)

    # Classic Japanese Ofuro Bath (Y = 2.75..4.36)
    tub = make_empty("Bath_Ofuro", (4.55, 3.62, z0), parent=f1)
    add_box("Tub_WallL", (0.10, 1.28, 0.62), (-0.56, 0, 0.31), mat=M["ceramic"], parent=tub, bevel=0.02)
    add_box("Tub_WallR", (0.10, 1.28, 0.62), (0.56, 0, 0.31), mat=M["ceramic"], parent=tub, bevel=0.02)
    add_box("Tub_WallS", (1.22, 0.10, 0.62), (0, -0.59, 0.31), mat=M["ceramic"], parent=tub, bevel=0.02)
    add_box("Tub_WallN", (1.22, 0.10, 0.62), (0, 0.59, 0.31), mat=M["ceramic"], parent=tub, bevel=0.02)
    add_box("Tub_Water", (1.04, 1.10, 0.48), (0, 0, 0.26), mat=M["bath_water"], parent=tub)
    # Iconic Yellow Kerorin Washbasin & Stool!
    add_cylinder("Kerorin_Basin", 0.16, 0.09, radius_top=0.18, location=(-1.15, 0.25, 0.05), mat=M["yellow_bucket"], parent=tub)
    add_box("Bath_Stool", (0.30, 0.22, 0.24), (-1.15, -0.18, 0.12), mat=M["bath_tile"], parent=tub, bevel=0.03)
    # Cute rubber ducky floating in bath!
    add_sphere("Bath_DuckBody", 0.065, location=(0.08, -0.12, 0.52), scale=(1.2, 0.9, 0.8), mat=M["yellow_bucket"], parent=tub)
    add_sphere("Bath_DuckHead", 0.045, location=(0.14, -0.12, 0.59), mat=M["yellow_bucket"], parent=tub)

    return f1


def build_second_floor(M):
    f2 = make_empty("SecondFloor_Group", (0, 0, 0))
    z0 = 2.86
    zh = 5.20
    wt = 0.18

    # Compact signature 2nd floor footprint: X = -3.75..3.75, Y = -0.15..4.25
    # Floor slab (with stair cutout over X = 1.15..2.20, Y = -0.05..2.45)
    add_box_bounds("F2_Floor_W", -3.75, 1.15, -0.15, 4.25, z0 - 0.10, z0, mat=M["wood_floor"], parent=f2)
    add_box_bounds("F2_Floor_EN", 1.15, 3.75, 2.45, 4.25, z0 - 0.10, z0, mat=M["tatami"], parent=f2)
    add_box_bounds("F2_Floor_EE", 2.20, 3.75, -0.15, 2.45, z0 - 0.10, z0, mat=M["tatami"], parent=f2)

    # 2F Exterior Walls (Cream plaster matching 1F)
    add_box_bounds("F2_Wall_S_W", -3.75, -0.45, -0.15, -0.15 + wt, z0, zh, mat=M["plaster"], parent=f2)
    add_box_bounds("F2_Wall_S_BalcHeader", -0.45, 1.75, -0.15, -0.15 + wt, z0 + 1.85, zh, mat=M["plaster"], parent=f2)
    add_box_bounds("F2_Wall_S_E", 1.75, 3.75, -0.15, -0.15 + wt, z0, zh, mat=M["plaster"], parent=f2)
    add_box_bounds("F2_Wall_N", -3.75, 3.75, 4.25 - wt, 4.25, z0, zh, mat=M["plaster"], parent=f2)
    add_box_bounds("F2_Wall_W", -3.75, -3.75 + wt, -0.15, 4.25, z0, zh, mat=M["plaster"], parent=f2)
    add_box_bounds("F2_Wall_E", 3.75 - wt, 3.75, -0.15, 4.25, z0, zh, mat=M["plaster"], parent=f2)

    # 2F Interior wall separating Hiroshi's Study (West) and Guest/Storage (East)
    add_box_bounds("F2_Wall_Mid_S", -0.25, -0.13, -0.05, 1.25, z0, zh, mat=M["plaster_inner"], parent=f2)
    add_box_bounds("F2_Wall_Mid_N", -0.25, -0.13, 2.35, 4.10, z0, zh, mat=M["plaster_inner"], parent=f2)

    # 2F Windows
    add_window("Win_2F_StudyS", -2.15, -0.10, z0 + 1.25, 1.45, 1.05, "X", M, f2)
    add_window("Win_2F_GuestS", 2.75, -0.10, z0 + 1.25, 1.15, 1.05, "X", M, f2)
    add_window("Win_2F_StudyW", -3.70, 2.05, z0 + 1.25, 1.35, 1.05, "Y", M, f2)
    add_window("Win_2F_GuestE", 3.70, 2.05, z0 + 1.25, 1.35, 1.05, "Y", M, f2)
    # Sliding glass door to balcony
    add_box("Balcony_GlassDoor", (2.15, 0.05, 1.82), (0.65, -0.08, z0 + 0.91), mat=M["glass"], parent=f2)

    # --- ICONIC FRONT BALCONY WITH AIRING FUTON ---
    add_box_bounds("Balcony_Floor", -1.45, 3.35, -1.22, -0.15, z0 - 0.12, z0 - 0.02, mat=M["concrete"], parent=f2)
    # Balcony railings
    add_box_bounds("Balcony_WallS", -1.45, 3.35, -1.25, -1.12, z0 - 0.05, z0 + 0.95, mat=M["plaster"], parent=f2)
    add_box_bounds("Balcony_WallW", -1.48, -1.35, -1.25, -0.15, z0 - 0.05, z0 + 0.95, mat=M["plaster"], parent=f2)
    add_box_bounds("Balcony_WallE", 3.22, 3.35, -1.25, -0.15, z0 - 0.05, z0 + 0.95, mat=M["plaster"], parent=f2)
    add_box_bounds("Balcony_CapS", -1.50, 3.40, -1.28, -1.08, z0 + 0.95, z0 + 1.03, mat=M["trim_wood"], parent=f2)
    # Fluffy patterned futon airing over the balcony railing!
    add_box("Balcony_AiringFuton", (1.35, 0.36, 0.72), (0.95, -1.18, z0 + 0.76), mat=M["futon_pink"], parent=f2, bevel=0.10)

    # --- HIROSHI'S STUDY (2F West: X = -3.55..-0.3) ---
    study = make_empty("Study_Furniture", (-2.05, 2.35, z0), parent=f2)
    # Mahogany desk + lamp + laptop
    add_box("Study_DeskTop", (1.45, 0.72, 0.06), (0, 0.85, 0.74), mat=M["trim_wood"], parent=study, bevel=0.015)
    add_box("Study_DeskL", (0.38, 0.66, 0.72), (-0.52, 0.85, 0.36), mat=M["trim_wood"], parent=study)
    add_box("Study_DeskR", (0.38, 0.66, 0.72), (0.52, 0.85, 0.36), mat=M["trim_wood"], parent=study)
    add_box("Study_LaptopBase", (0.36, 0.26, 0.025), (0.0, 0.82, 0.785), mat=M["metal"], parent=study)
    add_box("Study_LaptopScreen", (0.36, 0.02, 0.24), (0.0, 0.95, 0.90), rotation=(-0.18, 0, 0), mat=M["metal_dark"], parent=study)
    add_cylinder("Study_LampStand", 0.08, 0.36, radius_top=0.02, location=(-0.50, 0.95, 0.95), mat=M["metal"], parent=study)
    add_cylinder("Study_LampShade", 0.14, 0.12, radius_top=0.06, location=(-0.50, 0.95, 1.16), mat=M["lamp_glow"], parent=study)
    # Swivel office chair
    add_box("Study_ChairSeat", (0.48, 0.46, 0.07), (0, 0.22, 0.46), mat=M["metal_dark"], parent=study, bevel=0.025)
    add_box("Study_ChairBack", (0.46, 0.07, 0.50), (0, 0.02, 0.72), mat=M["metal_dark"], parent=study, bevel=0.025)
    add_cylinder("Study_ChairStem", 0.04, 0.42, location=(0, 0.22, 0.22), mat=M["metal"], parent=study)
    # Tall bookshelf on West wall
    add_box("Study_Bookshelf", (0.38, 1.65, 1.75), (-1.28, 0.0, 0.875), mat=M["wood_warm"], parent=study, bevel=0.015)
    # Colorful book rows
    for bi, (bz, bmat) in enumerate([(0.45, M["action_kamen"]), (0.90, M["mailbox_red"]), (1.35, M["tatami_border"])]):
        add_box(f"Study_Books_{bi}", (0.28, 1.42, 0.26), (-1.22, 0.0, bz), mat=bmat, parent=study)
    # Hiroshi's golf bag in corner!
    add_cylinder("Study_GolfBag", 0.16, 0.92, location=(1.15, 1.25, 0.46), mat=M["cushion_blue"], parent=study)
    add_cylinder("Study_GolfClub", 0.018, 0.45, location=(1.15, 1.25, 1.05), rotation=(0.15, 0.1, 0), mat=M["metal"], parent=study)

    # --- GUEST / STORAGE ROOM (2F East: X = 0.2..3.55) ---
    guest = make_empty("GuestRoom_Furniture", (2.15, 2.85, z0), parent=f2)
    # Stacked Misae bargain boxes + Shin-chan's cardboard fort!
    add_box("Guest_Box1", (0.72, 0.64, 0.56), (0.85, 0.65, 0.28), mat=M["cardboard"], parent=guest, bevel=0.015)
    add_box("Guest_Box2", (0.58, 0.54, 0.46), (0.82, 0.62, 0.79), rotation=(0, 0, 0.12), mat=M["cardboard"], parent=guest, bevel=0.015)
    add_box("Guest_ShinFort", (0.95, 0.85, 0.78), (-0.45, 0.68, 0.39), mat=M["cardboard"], parent=guest, bevel=0.02)
    add_box("Guest_FortRoof", (1.02, 0.90, 0.06), (-0.45, 0.68, 0.80), mat=M["chocobi_pink"], parent=guest)

    return f2


def add_sloped_eave(name, x0, x1, y0, y1, z_low, z_high, slope_toward, mat, parent):
    """Build a crisp sloped roof eave slab sloping down toward 'S', 'N', 'W', or 'E'."""
    import bpy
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
        else:  # E
            t = (x1 - x) / max(0.001, (x1 - x0))
        return z_low + t * (z_high - z_low)

    corners = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    verts = []
    for cx, cy in corners:
        verts.append((cx, cy, z_at(cx, cy) - thick))
    for cx, cy in corners:
        verts.append((cx, cy, z_at(cx, cy)))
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
    from utils import assign_mat
    if mat:
        assign_mat(obj, mat)
    if parent:
        obj.parent = parent
    return obj


def build_roofs(M):
    # --- LOWER EAVES ROOF (hollow perimeter eaves around 2F + carport roof!) ---
    lower = make_empty("Roof_LowerEaves", (0, 0, 0))

    # 4 perimeter eaves surrounding 2F footprint (X=-3.75..3.75, Y=-0.15..4.25) so 2F interior is 100% open!
    # West eave (over Living Room & Bedroom west side: X = -6.05..-3.68, Y = -2.05..4.95)
    add_sloped_eave("Roof_Eave_West", -6.05, -3.68, -2.05, 4.95, 2.74, 3.55, "W", M["roof_red"], lower)
    # East eave (over East Wing Toilet & Bath: X = 3.68..5.85, Y = -1.15..4.95)
    add_sloped_eave("Roof_Eave_East", 3.68, 5.85, -1.15, 4.95, 2.74, 3.55, "E", M["roof_red"], lower)
    # South eave left of Balcony (over Living Room Engawa front: X = -6.05..-1.40, Y = -2.25..-0.12)
    add_sloped_eave("Roof_Eave_SouthW", -6.05, -1.40, -2.25, -0.12, 2.74, 3.45, "S", M["roof_red"], lower)
    # South eave under Balcony front edge (X = -1.45..3.40, Y = -2.05..-1.18, stays cleanly below balcony floor z=2.76!)
    add_sloped_eave("Roof_Eave_SouthMid", -1.45, 3.40, -2.05, -1.15, 2.66, 2.84, "S", M["roof_red"], lower)
    # North back eave (X = -6.05..5.85, Y = 4.20..5.00)
    add_sloped_eave("Roof_Eave_North", -6.05, 5.85, 4.20, 5.00, 2.76, 3.35, "N", M["roof_red"], lower)

    # Living room ceiling pendant lamp (lives under Roof_LowerEaves so it disappears cleanly in 1F Open!)
    add_cylinder("Living_LampCord", 0.015, 0.35, location=(-2.85, 0.05, 2.62), mat=M["metal_dark"], parent=lower)
    add_cylinder("Living_LampShade", 0.28, 0.16, radius_top=0.12, location=(-2.85, 0.05, 2.42), mat=M["lamp_glow"], parent=lower)

    # Front entrance mini-gable porch canopy (iconic over Nohara front door!)
    add_gable_roof(
        "Roof_EntranceCanopy",
        width_x=2.35,
        depth_y=1.15,
        height_z=0.58,
        ridge_along="Y",
        location=(1.05, -1.85, 2.52),
        mat=M["roof_red"],
        parent=lower,
    )
    add_box("Roof_EntPostL", (0.11, 0.11, 2.48), (0.10, -2.25, 1.27), mat=M["trim_wood"], parent=lower)
    add_box("Roof_EntPostR", (0.11, 0.11, 2.48), (2.00, -2.25, 1.27), mat=M["trim_wood"], parent=lower)

    # Carport awning roof (X = 2.5..6.85, Y = -5.4..-0.65)
    add_box("Carport_Roof", (4.35, 4.75, 0.10), (4.68, -3.05, 2.55), rotation=(0.06, 0, 0), mat=M["roof_red"], parent=lower, bevel=0.02)
    for cx, cy in [(2.65, -5.20), (6.65, -5.20), (6.65, -0.95)]:
        add_box(f"Carport_Post_{cx}_{cy}", (0.13, 0.13, 2.50), (cx, cy, 1.30), mat=M["trim_wood"], parent=lower)

    # --- UPPER 2ND-FLOOR ICONIC TERRACOTTA ROOF (Roof_Upper) ---
    upper = make_empty("Roof_Upper", (0, 0, 0))
    add_prism_roof(
        "Roof_2F_Main",
        width_x=8.55,
        depth_y=5.45,
        height_z=1.55,
        location=(0.0, 2.05, 5.16),
        mat=M["roof_red"],
        parent=upper,
        hip_inset_x=1.65,
        hip_inset_y=2.55,
    )
    # Crisp terracotta ridge cap beam
    add_box("Roof_2F_RidgeCap", (5.35, 0.24, 0.18), (0.0, 2.05, 6.72), mat=M["roof_ridge"], parent=upper, bevel=0.04)
    # Decorative roof tile ribs along front slope
    for rx in range(-36, 38, 6):
        x_pos = rx / 10.0
        add_box(
            f"Roof_RibF_{rx}",
            (0.06, 2.85, 0.045),
            (x_pos, 0.72, 5.95),
            rotation=(0.54, 0, 0),
            mat=M["roof_ridge"],
            parent=upper,
        )
    # Classic Japanese rooftop TV antenna!
    ant = make_empty("Roof_TVAntenna", (1.65, 2.05, 6.75), parent=upper)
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
