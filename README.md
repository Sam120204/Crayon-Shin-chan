# 野原家 · Nohara House 3D (Crayon Shin-chan Interactive Web App)

An interactive 3D Crayon Shin-chan **Nohara House** web application built with **Blender 4.0 (Python → glTF 2.0 `.glb`)**, **React Three Fiber**, and **Three.js** — ready for one-click deployment on **Vercel**.

## Features

- **Blender-Built `.glb` 3D Assets (`public/models/`, total ~1.8 MB)**:
  - `nohara-house.glb` — Two-story Nohara House with terracotta roofs, front yard, Shiro's blue-roofed doghouse, carport with Hiroshi's teal sedan, Misae's bicycle, living room with kotatsu & Chocobi & CRT TV, kitchen & fridge, tatami bedroom with futons & stuffed oshiire closet, separate toilet & blue-tiled ofuro bath, plus 2nd-floor Hiroshi's study, guest room, and balcony.
  - `shinchan.glb` — Articulated 3D Crayon Shin-chan with separate `Pelvis`, `Torso`, `Head`, `Arm_L`, `Arm_R`, `Leg_L`, `Leg_R` pivots for real-time procedural animations.
  - `shiro.glb` — Fluffy cotton-ball Shiro with wagging tail and spinning **Cotton Candy (棉花糖)** trick.
- **Playable Shin-chan Controls**:
  - `WASD` / `Arrow Keys` / On-screen D-Pad / **Click anywhere on the floor** to walk Shin-chan around the yard, rooms, and stairs.
  - `Space` to jump, `Shift` to sprint.
  - Emotes: `1` **动感光波 (Action Beam)**, `2` **屁屁舞 (Butt Dance)**, `3` **吃巧克比 (Chocobi)**, `4` **叫小白 (Call Shiro)**.
- **Interactive Named Blender Nodes** (click directly or press `E` nearby):
  - `LivingRoom_TV` — Toggles live animated **Action Kamen** broadcast on the CRT screen.
  - `Door_Entrance` & `Door_Engawa_L/R` — Smooth sliding front door and living room glass doors.
  - `Bedroom_Closet_Door` — Reveals Misae's stuffed futon closet.
  - `Kitchen_Fridge_Door` — Hinged mint-cream refrigerator door with interior glow.
  - `Shiro_Doghouse` / `Shiro` — Triggers Shiro's spinning Cotton Candy trick.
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

If you have Blender 4.0+ installed and want to customize the 3D house or characters in `blender/`:

```bash
npm run build:models
```

## Deploy to Vercel

1. Import this GitHub repository (`Sam120204/Crayon-Shin-chan`) in [Vercel](https://vercel.com/new).
2. Vercel automatically detects **Vite** and uses [`vercel.json`](./vercel.json) (`npm run build` → `dist/`).
3. Click **Deploy** — your live 3D Nohara House URL will be ready in under a minute.
