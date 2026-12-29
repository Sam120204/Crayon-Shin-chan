# 野原家 · Nohara House 3D (Crayon Shin-chan Interactive Web App)

An interactive 3D Crayon Shin-chan **Nohara House** web application built with **Blender (Python → glTF 2.0 `.glb`)**, **React Three Fiber**, and **Three.js** — ready for one-click deployment on **Vercel**.

## 快速上手

打开后默认进入前院双人近景。点击左上角的 **野原家** 可以选房间或回到前院。右上角的相机可以切换跟随、全景、越肩视角和房屋楼层。设置里可以切换动画描边与柔光 3D，或预览本地 GLB。

用方向键或 WASD 走动，按住 Shift 跑步，空格跳跃。靠近物品后按 E 互动。手机可使用左下方向键和右下按钮。

小新站定时，把镜头转到他背后，他会回头看。按 **1** 让小新屈肘蓄力、双手前伸发射动感光波。按 **2** 让他背对镜头，屈膝摆动。按 **3** 看他打开巧克比，拿出星形饼干，闭眼咀嚼。再次按同一按键即可重播。关节和道具在 `blender/build_shinchan.py` 中生成，网页动作由 `src/utils/shinchanPose.ts` 和 `ShinchanController.tsx` 控制。

在前院按 **4**、选择 **叫小白**，或点击小白和狗屋，都能看到棉花糖表演。小白会先蜷起四肢，变成白色绒球，短暂弹跳后恢复站姿。动作保存在 `shiro.glb` 内的 `CottonCandy` 动画中，时长 3.6 秒。

## Features

- **Blender-Built `.glb` 3D Assets (`public/models/`, generated with Blender 5.3.1)**:
  - `nohara-house.glb` — Two-story Nohara House with terracotta roofs, front yard, Shiro's blue-roofed doghouse, carport with Hiroshi's teal sedan, Misae's bicycle, living room with kotatsu & Chocobi & CRT TV, kitchen & fridge, tatami bedroom with futons & stuffed oshiire closet, separate toilet & blue-tiled ofuro bath, plus 2nd-floor Hiroshi's study, guest room, and balcony.
  - `shinchan.glb` — Articulated 3D Crayon Shin-chan with separate `Pelvis`, `Torso`, `Head`, `Arm_L`, `Arm_R`, `Leg_L`, `Leg_R` pivots for real-time procedural animations.
  - `shiro.glb` — Four-paw standing Shiro with articulated ears, tilted head, wagging tail and a **Cotton Candy (棉花糖)** transformation baked into the GLB.
- **Playable Shin-chan Controls**:
  - `WASD` / `Arrow Keys` / On-screen D-Pad / **Click anywhere on the floor** to walk Shin-chan around the yard, rooms, and stairs.
  - `Space` to jump, `Shift` to sprint.
  - Emotes: `1` **动感光波 (Action Beam)**, `2` **屁屁舞 (Butt Dance)**, `3` **吃巧克比 (Chocobi)**, `4` **叫小白 (Call Shiro)**.
- **Interactive Named Blender Nodes** (click directly or press `E` nearby):
  - `LivingRoom_TV` — Toggles live animated **Action Kamen** broadcast on the CRT screen.
  - `Door_Entrance` & `Door_Engawa_L/R` — Smooth sliding front door and living room glass doors.
  - `Bedroom_Closet_Door` — Reveals Misae's stuffed futon closet.
  - `Kitchen_Fridge_Door` — Hinged mint-cream refrigerator door with interior glow.
  - `Shiro_Doghouse` / `Shiro` — Triggers Shiro's Cotton Candy transformation.
  - `Garage_Car` — Honks & bounces Hiroshi's car.
- **Visual & Camera Modes**:
  - **Cutaway Modes**: `Full House`, `2F Open`, `1F Open` (auto-opens when Shin-chan walks indoors).
  - **Camera Modes**: `Follow` (orbitable 3rd-person), `Orbit` (free dollhouse), `Shin POV`.
  - **Lighting & Shading**: `Morning` / `Sunset` / `Night` + `Anime Toon` (`MeshToonMaterial`) vs `Soft 3D`.
  - **Custom `.GLB` Importer**: Preview any custom `.glb` (such as a Sketchfab model) directly in the browser.

## Local Development

```bash
npm install
npm run dev
```

## Regenerating the 3D Models with Blender

With Blender on your PATH you can rebuild just the models using the textures in the repository. These scripts start with an empty scene. Run them in background processes.

```bash
blender --background --python blender/build_shinchan.py
blender --background --python blender/build_shiro.py
blender --background --python blender/build_nohara_house.py
```

For [Blender Lab MCP](https://www.blender.org/lab/mcp-server/), call `execute_blender_code_for_cli` with a saved scratch .blend and the following Python, replacing the project path. The CLI runs a separate Blender process.

```python
from pathlib import Path
import bpy, runpy

root = Path("/absolute/path/to/Crayon-Shin-chan")
result = {}
for name in ("shinchan", "shiro", "nohara_house"):
    runpy.run_path(str(root / "blender" / f"build_{name}.py"), run_name="__main__")
    result[name] = len(bpy.context.scene.objects)
```

To also regenerate the procedural house textures before rebuilding all three models:

```bash
npm run build:models
```

## Deploy to Vercel

1. Import this GitHub repository (`Sam120204/Crayon-Shin-chan`) in [Vercel](https://vercel.com/new).
2. Vercel automatically detects **Vite** and uses [`vercel.json`](./vercel.json) (`npm run build` → `dist/`).
3. Click **Deploy** — your live 3D Nohara House URL will be ready in under a minute.
