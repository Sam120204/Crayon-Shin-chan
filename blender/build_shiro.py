"""Build Shiro (小白), the Nohara family's fluffy white cotton-ball dog, in Blender 4.0."""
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
    add_sphere,
    add_cylinder,
    export_glb,
)


def build_shiro():
    clear_scene()
    clear_mat_cache()

    mat_fur = make_mat("Shiro_Fur", "#FFFFFF", roughness=0.82)
    mat_fur_soft = make_mat("Shiro_FurSoft", "#F6F7FA", roughness=0.85)
    mat_collar = make_mat("Shiro_Collar", "#2E86DE", roughness=0.55)
    mat_tag = make_mat("Shiro_Tag", "#F7C948", roughness=0.35, metallic=0.4)
    mat_black = make_mat("Shiro_Black", "#16171A", roughness=0.22)
    mat_blush = make_mat("Shiro_Blush", "#FFB3BA", roughness=0.75)

    root = make_empty("Shiro_Root", (0, 0, 0))
    body_grp = make_empty("Shiro_Body", (0, 0, 0.16), parent=root)

    # Fluffy cotton-cloud body built from overlapping soft puffs
    add_sphere("Body_Core", 0.145, location=(0, 0.0, 0.0), scale=(0.95, 1.28, 0.88), mat=mat_fur, parent=body_grp)
    add_sphere("Body_Chest", 0.115, location=(0, -0.11, 0.02), scale=(1.0, 0.9, 0.95), mat=mat_fur, parent=body_grp)
    add_sphere("Body_Rump", 0.12, location=(0, 0.12, 0.01), scale=(0.98, 0.95, 0.92), mat=mat_fur_soft, parent=body_grp)
    add_sphere("Body_FluffL", 0.09, location=(-0.09, 0.02, 0.02), mat=mat_fur, parent=body_grp)
    add_sphere("Body_FluffR", 0.09, location=(0.09, 0.02, 0.02), mat=mat_fur, parent=body_grp)

    # Iconic blue collar + gold dog tag
    add_cylinder(
        "Collar",
        radius=0.095,
        depth=0.032,
        location=(0, -0.115, 0.085),
        rotation=(0.45, 0, 0),
        mat=mat_collar,
        parent=body_grp,
    )
    add_sphere("Collar_Tag", 0.022, location=(0, -0.195, 0.045), scale=(1.0, 0.45, 1.0), mat=mat_tag, parent=body_grp)

    # 4 cute stubby paws resting cleanly on Z=0
    paw_coords = [
        ("FL", -0.075, -0.105),
        ("FR", 0.075, -0.105),
        ("BL", -0.075, 0.105),
        ("BR", 0.075, 0.105),
    ]
    for pname, px, py in paw_coords:
        add_cylinder(f"Leg_{pname}", 0.036, 0.12, location=(px, py, -0.095), mat=mat_fur, parent=body_grp)
        add_sphere(f"Paw_{pname}", 0.040, location=(px, py - 0.012, -0.145), scale=(1.0, 1.2, 0.65), mat=mat_fur_soft, parent=body_grp)

    # --- HEAD (fluffy cotton ball!) ---
    head = make_empty("Shiro_Head", (0, -0.155, 0.145), parent=body_grp)
    add_sphere("Head_Core", 0.135, location=(0, 0, 0.04), scale=(1.12, 1.0, 0.96), mat=mat_fur, parent=head)
    add_sphere("Head_FluffTop", 0.088, location=(0, 0.01, 0.125), scale=(1.15, 0.95, 0.72), mat=mat_fur, parent=head)
    add_sphere("Head_CheekL", 0.082, location=(-0.095, -0.02, 0.015), mat=mat_fur, parent=head)
    add_sphere("Head_CheekR", 0.082, location=(0.095, -0.02, 0.015), mat=mat_fur, parent=head)
    add_sphere("Snout", 0.068, location=(0, -0.105, 0.015), scale=(1.05, 0.85, 0.8), mat=mat_fur, parent=head)

    # Floppy oval ears
    add_sphere("Shiro_Ear_L", 0.056, location=(-0.135, 0.01, 0.065), scale=(0.55, 0.75, 1.45), rotation=(0.1, 0.25, 0), mat=mat_fur_soft, parent=head)
    add_sphere("Shiro_Ear_R", 0.056, location=(0.135, 0.01, 0.065), scale=(0.55, 0.75, 1.45), rotation=(0.1, -0.25, 0), mat=mat_fur_soft, parent=head)

    # Button eyes, nose & blush
    add_sphere("Eye_L", 0.016, location=(-0.052, -0.128, 0.068), mat=mat_black, parent=head)
    add_sphere("Eye_R", 0.016, location=(0.052, -0.128, 0.068), mat=mat_black, parent=head)
    add_sphere("Nose", 0.020, location=(0, -0.165, 0.038), scale=(1.2, 0.8, 0.85), mat=mat_black, parent=head)
    add_sphere("Blush_L", 0.020, location=(-0.085, -0.115, 0.032), scale=(1.2, 0.4, 0.7), mat=mat_blush, parent=head)
    add_sphere("Blush_R", 0.020, location=(0.085, -0.115, 0.032), scale=(1.2, 0.4, 0.7), mat=mat_blush, parent=head)

    # --- WAGGING COTTON TAIL ---
    tail = make_empty("Shiro_Tail", (0, 0.21, 0.055), parent=body_grp)
    add_sphere("Tail_Puff1", 0.052, location=(0, 0.035, 0.04), mat=mat_fur, parent=tail)
    add_sphere("Tail_Puff2", 0.044, location=(0, 0.075, 0.085), mat=mat_fur, parent=tail)

    out_dir = os.path.abspath(os.path.join(SCRIPT_DIR, "..", "public", "models"))
    os.makedirs(out_dir, exist_ok=True)
    export_glb(os.path.join(out_dir, "shiro.glb"))


if __name__ == "__main__":
    build_shiro()
