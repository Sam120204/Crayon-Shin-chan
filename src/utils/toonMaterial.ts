import * as THREE from 'three';
import type { VisualStyle } from '../types/world';

let cachedGradientMap: THREE.DataTexture | null = null;

/**
 * Generates a bright, warm 3-band anime cel-shading gradient map (no muddy dark shadows!).
 */
export function getAnimeGradientMap(): THREE.DataTexture {
  if (cachedGradientMap) return cachedGradientMap;
  const colors = new Uint8Array([25, 163, 255]);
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

  if (src.transparent && src.opacity < 0.85) {
    return src;
  }

  const toon = new THREE.MeshToonMaterial({
    color: src.color.clone(),
    map: src.map,
    normalMap: src.normalMap,
    normalScale: src.normalScale ? src.normalScale.clone().multiplyScalar(0.18) : new THREE.Vector2(0.5, 0.5),
    emissive: src.emissive ? src.emissive.clone() : new THREE.Color(0x000000),
    emissiveIntensity: src.emissiveIntensity ?? 1,
    gradientMap: getAnimeGradientMap(),
    transparent: src.transparent,
    opacity: src.opacity,
    side: src.side,
  });
  // Preserve the flat cels and face ink, with enough diffuse light to read the time of day.
  if (/^(Shin|Shiro)_/.test(src.name) && !src.name.includes('Wood') && !src.name.includes('Roof')) {
    toon.emissive.copy(src.color);
    toon.emissiveMap = src.map;
    toon.emissiveIntensity = 0.57;
    toon.color.multiplyScalar(0.43);
  }
  // Plaster scratches belong to the detailed material, keep painted walls clean.
  if (src.name === 'Ext_Plaster' || src.name === 'Int_Plaster') {
    toon.map = null;
    toon.normalMap = null;
    toon.color.set('#fff0d6');
  }
  toon.name = src.name ? `${src.name}_Toon` : 'AnimeToon';
  return toon;
}

/**
 * Custom inverted-hull vertex-extrusion shader material for razor-sharp 2D-in-3D anime ink outlines
 * (just like Crayon Shin-chan: Shiro and the Coal Town!).
 */
function createHullOutlineMaterial(thickness: number, colorHex: string): THREE.ShaderMaterial {
  return new THREE.ShaderMaterial({
    uniforms: {
      uThickness: { value: thickness },
      uColor: { value: new THREE.Color(colorHex) },
    },
    vertexShader: `
      uniform float uThickness;
      void main() {
        vec3 extruded = position + normalize(normal) * uThickness;
        gl_Position = projectionMatrix * modelViewMatrix * vec4(extruded, 1.0);
      }
    `,
    fragmentShader: `
      uniform vec3 uColor;
      void main() {
        gl_FragColor = vec4(uColor, 1.0);
        #include <colorspace_fragment>
      }
    `,
    side: THREE.BackSide,
    depthWrite: true,
  });
}

const OUTLINE_MESH_TAG = '__anime_outline__';

/**
 * Attaches crisp inverted-hull ink outlines onto smooth character meshes (Shin-chan & Shiro),
 * skipping small facial features (eyes, eyebrows, blush, mouth) so the face stays super clean.
 */
export function attachCharacterOutlines(
  root: THREE.Object3D,
  enabled: boolean,
  thickness = 0.0085,
  colorHex = '#241913'
) {
  const skipPrefixes = [
    'Ink_',
    'Eye',
    'SockCuff',
    'ShoeToe',
    'Blush',
    'Mouth',
    'Nose',
    'Neck_Fur',
    'Sideburn',
    'Finger',
    'Thumb',
    'Collar_Tag',
    'Shirt_Belly',
    'Shirt_Collar',
    'Butt_',
  ];

  // Toggle existing outline meshes if already attached
  let foundExisting = false;
  root.traverse((obj) => {
    if (obj.userData?.[OUTLINE_MESH_TAG]) {
      obj.visible = enabled;
      foundExisting = true;
    }
  });
  if (foundExisting) return;

  const outlineMat = createHullOutlineMaterial(thickness, colorHex);
  const targets: THREE.Mesh[] = [];
  root.traverse((obj) => {
    if (!(obj instanceof THREE.Mesh)) return;
    if (obj.userData?.[OUTLINE_MESH_TAG]) return;
    if (skipPrefixes.some((p) => obj.name.startsWith(p))) return;
    targets.push(obj);
  });

  for (const mesh of targets) {
    const hull = new THREE.Mesh(mesh.geometry, outlineMat);
    hull.name = `${mesh.name}_Outline`;
    hull.userData = { [OUTLINE_MESH_TAG]: true };
    hull.raycast = () => {};
    hull.castShadow = false;
    hull.receiveShadow = false;
    hull.visible = enabled;
    mesh.add(hull);
  }
}

/**
 * Attaches delicate hand-drawn sepia-ink architectural edge lines onto house structures in Anime Toon mode.
 */
export function attachHouseLinework(root: THREE.Object3D, enabled: boolean) {
  let foundExisting = false;
  root.traverse((obj) => {
    if (obj.userData?.[OUTLINE_MESH_TAG]) {
      obj.visible = enabled;
      foundExisting = true;
    }
  });
  if (foundExisting) return;

  const skipPrefixes = [
    'Garden_',
    'Sakura_',
    'Shrub_',
    'Flower_',
    'Yard_Grass',
    'Front_Road',
    'Road_Dash',
    'StepStone',
    'Ground_Sub',
    'Dog_Kibble',
    'LivingRoom_TV_Screen',
    'Balc_Bar',
    'Picket',
  ];

  const lineMat = new THREE.LineBasicMaterial({
    color: '#463224',
    transparent: true,
    opacity: 0.28,
  });

  const targets: THREE.Mesh[] = [];
  root.traverse((obj) => {
    if (!(obj instanceof THREE.Mesh)) return;
    if (obj.userData?.[OUTLINE_MESH_TAG]) return;
    if (skipPrefixes.some((p) => obj.name.startsWith(p))) return;
    const mat = obj.material as THREE.MeshStandardMaterial;
    if (mat && mat.transparent && mat.opacity < 0.8) return;
    targets.push(obj);
  });

  for (const mesh of targets) {
    const edges = new THREE.EdgesGeometry(mesh.geometry, 32);
    if (edges.attributes.position.count === 0) {
      edges.dispose();
      continue;
    }
    const line = new THREE.LineSegments(edges, lineMat);
    line.name = `${mesh.name}_InkEdge`;
    line.userData = { [OUTLINE_MESH_TAG]: true };
    line.raycast = () => {};
    line.visible = enabled;
    mesh.add(line);
  }
}

/**
 * Switches a GLTF scene between crisp anime cel-shaded MeshToonMaterial and warm PBR MeshStandardMaterial.
 */
export function applyVisualStyle(root: THREE.Object3D, style: VisualStyle, skipNames?: Set<string>) {
  root.traverse((obj) => {
    if (!(obj instanceof THREE.Mesh)) return;
    if (obj.userData?.[OUTLINE_MESH_TAG]) return;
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
