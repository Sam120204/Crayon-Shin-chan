import * as THREE from 'three';
import type { VisualStyle } from '../types/world';

let cachedGradientMap: THREE.DataTexture | null = null;

/**
 * Generates a crisp 4-step anime cel-shading gradient map for MeshToonMaterial.
 */
export function getAnimeGradientMap(): THREE.DataTexture {
  if (cachedGradientMap) return cachedGradientMap;
  const colors = new Uint8Array([92, 148, 212, 255]);
  const tex = new THREE.DataTexture(colors, colors.length, 1, THREE.RedFormat);
  tex.minFilter = THREE.NearestFilter;
  tex.magFilter = THREE.NearestFilter;
  tex.generateMipmaps = false;
  tex.needsUpdate = true;
  cachedGradientMap = tex;
  return tex;
}

const originalMaterials = new WeakMap<THREE.Mesh, THREE.Material | THREE.Material[]>();
const toonMaterials = new WeakMap<THREE.Mesh, THREE.Material | THREE.Material[]>();

function toToonMaterial(src: THREE.Material): THREE.Material {
  if (!(src instanceof THREE.MeshStandardMaterial)) return src;

  // Keep transparent glass & water as glossy standard materials so reflections feel fresh
  if (src.transparent && src.opacity < 0.85) {
    return src;
  }

  const toon = new THREE.MeshToonMaterial({
    color: src.color.clone(),
    map: src.map,
    emissive: src.emissive ? src.emissive.clone() : new THREE.Color(0x000000),
    emissiveIntensity: src.emissiveIntensity ?? 1,
    gradientMap: getAnimeGradientMap(),
    transparent: src.transparent,
    opacity: src.opacity,
    side: src.side,
  });
  toon.name = src.name ? `${src.name}_Toon` : 'AnimeToon';
  return toon;
}

/**
 * Switches a GLTF scene between crisp anime cel-shaded MeshToonMaterial and warm PBR MeshStandardMaterial.
 */
export function applyVisualStyle(root: THREE.Object3D, style: VisualStyle, skipNames?: Set<string>) {
  root.traverse((obj) => {
    if (!(obj instanceof THREE.Mesh)) return;
    if (skipNames?.has(obj.name)) return;

    if (!originalMaterials.has(obj)) {
      originalMaterials.set(obj, obj.material);
    }

    if (style === 'toon') {
      let cached = toonMaterials.get(obj);
      if (!cached) {
        const orig = originalMaterials.get(obj)!;
        cached = Array.isArray(orig) ? orig.map(toToonMaterial) : toToonMaterial(orig);
        toonMaterials.set(obj, cached);
      }
      obj.material = cached;
    } else {
      obj.material = originalMaterials.get(obj)!;
    }
  });
}
