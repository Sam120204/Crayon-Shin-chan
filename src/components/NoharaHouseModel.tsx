import { useEffect, useMemo, useRef } from 'react';
import * as THREE from 'three';
import { useFrame, type ThreeEvent } from '@react-three/fiber';
import { useGLTF } from '@react-three/drei';
import type {
  CutawayMode,
  InteractableId,
  TimeOfDay,
  VisualStyle,
  WorldInteractions,
} from '../types/world';
import { applyVisualStyle, attachHouseLinework } from '../utils/toonMaterial';
import { ActionKamenTVTexture } from '../utils/tvTexture';

interface NoharaHouseModelProps {
  modelUrl: string;
  isCustomModel: boolean;
  cutaway: CutawayMode;
  visualStyle: VisualStyle;
  timeOfDay: TimeOfDay;
  interactions: WorldInteractions;
  onInteract: (id: InteractableId) => void;
  onWalkTo: (target: [number, number, number]) => void;
}

const WALKABLE_PREFIXES = [
  'Floor_',
  'Tatami_',
  'Yard_Grass',
  'Carport_Pad',
  'Engawa_Deck',
  'StepStone_',
  'Front_Sidewalk',
  'F2_Floor_',
  'Balcony_Floor',
];

function findInteractableId(obj: THREE.Object3D | null): InteractableId | null {
  let curr: THREE.Object3D | null = obj;
  while (curr) {
    const n = curr.name;
    if (n === 'LivingRoom_TV' || n === 'LivingRoom_TV_Screen') return 'tv';
    if (n === 'Door_Entrance') return 'doorEntrance';
    if (n === 'Door_Engawa_L' || n === 'Door_Engawa_R') return 'doorEngawa';
    if (n === 'Bedroom_Closet' || n === 'Bedroom_Closet_Door') return 'closet';
    if (n === 'Kitchen_Fridge' || n === 'Kitchen_Fridge_Door') return 'fridge';
    if (n === 'Shiro_Doghouse') return 'shiro';
    if (n === 'Garage_Car') return 'car';
    curr = curr.parent;
  }
  return null;
}

function showFrontGarden(meshes: THREE.Mesh[], visible: boolean) {
  if (meshes[0]?.visible === visible) return;
  for (const mesh of meshes) mesh.visible = visible;
}

function isWalkableMesh(name: string): boolean {
  return WALKABLE_PREFIXES.some((prefix) => name.startsWith(prefix));
}

export function NoharaHouseModel({
  modelUrl,
  isCustomModel,
  cutaway,
  visualStyle,
  timeOfDay,
  interactions,
  onInteract,
  onWalkTo,
}: NoharaHouseModelProps) {
  const { scene: loadedScene } = useGLTF(modelUrl);
  const pointerDownPos = useRef<{ x: number; y: number } | null>(null);

  // Clone scene cleanly so switching models or styles never mutates GLTF cache
  const scene = useMemo(() => {
    const cloned = loadedScene.clone(true);
    cloned.traverse((obj) => {
      if (obj instanceof THREE.Mesh) {
        const mat = obj.material as THREE.MeshStandardMaterial;
        const isTransparent = Boolean(mat && mat.transparent && mat.opacity < 0.85);
        obj.castShadow = !isTransparent;
        obj.receiveShadow = true;
      }
    });

    // If user loads an external Sketchfab .glb, auto-normalize its scale and floor height
    if (isCustomModel) {
      const box = new THREE.Box3().setFromObject(cloned);
      const size = new THREE.Vector3();
      const center = new THREE.Vector3();
      box.getSize(size);
      box.getCenter(center);
      const maxDim = Math.max(size.x, size.y, size.z, 0.001);
      const targetSpan = 13.5;
      const scale = targetSpan / maxDim;
      cloned.scale.setScalar(scale);
      cloned.position.set(-center.x * scale, -box.min.y * scale, -center.z * scale);
    }

    return cloned;
  }, [loadedScene, isCustomModel]);

  // Cut away the near side of the garden at eye level. Keep the entire
  // perimeter in the dollhouse view and restore it as the camera turns.
  const frontGarden = useRef<THREE.Mesh[]>([]);
  const kennel = useRef<THREE.Object3D | undefined>(undefined);
  useEffect(() => {
    const nodes: THREE.Mesh[] = [];
    if (!isCustomModel) {
      scene.traverse(obj => {
        if (obj instanceof THREE.Mesh &&
          /^(Picket|Gate_|Nohara_Nameplate|Red_Mailbox|Fence_Front|Shrub_[0-4]_|Flower_[0-4]_)/.test(obj.name)) {
          nodes.push(obj);
        }
      });
    }
    frontGarden.current = nodes;
    kennel.current = isCustomModel ? undefined : scene.getObjectByName('Shiro_Doghouse');
  }, [scene, isCustomModel]);

  // Cache references to named Blender nodes & their resting transforms
  const nodesRef = useRef<{
    roofUpper?: THREE.Object3D;
    roofLower?: THREE.Object3D;
    secondFloor?: THREE.Object3D;
    doorEntrance?: THREE.Object3D;
    doorEngawaL?: THREE.Object3D;
    doorEngawaR?: THREE.Object3D;
    fridgeDoor?: THREE.Object3D;
    closetDoor?: THREE.Object3D;
    tvScreen?: THREE.Mesh;
    car?: THREE.Object3D;
    rest: Record<string, { pos: THREE.Vector3; rot: THREE.Euler }>;
  }>({ rest: {} });

  const tvAnimator = useMemo(() => new ActionKamenTVTexture(), []);
  const tvOnMat = useMemo(
    () =>
      new THREE.MeshBasicMaterial({
        map: tvAnimator.texture,
        toneMapped: false,
      }),
    [tvAnimator]
  );
  const tvOffMat = useMemo(
    () =>
      new THREE.MeshStandardMaterial({
        color: '#20252E',
        roughness: 0.2,
        metalness: 0.15,
      }),
    []
  );

  useEffect(() => {
    return () => {
      tvAnimator.dispose();
      tvOnMat.dispose();
      tvOffMat.dispose();
    };
  }, [tvAnimator, tvOnMat, tvOffMat]);

  // Bind named nodes whenever scene changes
  useEffect(() => {
    const record = (obj: THREE.Object3D | undefined, key: string) => {
      if (!obj) return undefined;
      nodesRef.current.rest[key] = {
        pos: obj.position.clone(),
        rot: obj.rotation.clone(),
      };
      return obj;
    };

    nodesRef.current = {
      roofUpper: record(scene.getObjectByName('Roof_Upper'), 'roofUpper'),
      roofLower: record(scene.getObjectByName('Roof_LowerEaves'), 'roofLower'),
      secondFloor: record(scene.getObjectByName('SecondFloor_Group'), 'secondFloor'),
      doorEntrance: record(scene.getObjectByName('Door_Entrance'), 'doorEntrance'),
      doorEngawaL: record(scene.getObjectByName('Door_Engawa_L'), 'doorEngawaL'),
      doorEngawaR: record(scene.getObjectByName('Door_Engawa_R'), 'doorEngawaR'),
      fridgeDoor: record(scene.getObjectByName('Kitchen_Fridge_Door'), 'fridgeDoor'),
      closetDoor: record(scene.getObjectByName('Bedroom_Closet_Door'), 'closetDoor'),
      tvScreen: scene.getObjectByName('LivingRoom_TV_Screen') as THREE.Mesh | undefined,
      car: record(scene.getObjectByName('Garage_Car'), 'car'),
      rest: {},
    };

    // Re-capture resting positions cleanly
    const pairs: [string, THREE.Object3D | undefined][] = [
      ['doorEntrance', nodesRef.current.doorEntrance],
      ['doorEngawaL', nodesRef.current.doorEngawaL],
      ['doorEngawaR', nodesRef.current.doorEngawaR],
      ['fridgeDoor', nodesRef.current.fridgeDoor],
      ['closetDoor', nodesRef.current.closetDoor],
      ['car', nodesRef.current.car],
    ];
    for (const [k, o] of pairs) {
      if (o) {
        nodesRef.current.rest[k] = { pos: o.position.clone(), rot: o.rotation.clone() };
      }
    }
  }, [scene]);

  // Apply Anime Toon vs Stylized 3D shading + hand-drawn architectural ink linework
  useEffect(() => {
    const skip = new Set(['LivingRoom_TV_Screen']);
    applyVisualStyle(scene, visualStyle, skip);
    if (!isCustomModel) {
      attachHouseLinework(scene, visualStyle === 'toon');
    }
  }, [scene, visualStyle, isCustomModel]);

  // Toggle cutaway roofs / 2nd floor visibility
  useEffect(() => {
    const { roofUpper, roofLower, secondFloor } = nodesRef.current;
    if (roofUpper) roofUpper.visible = cutaway === 'full';
    if (roofLower) roofLower.visible = cutaway !== 'floor1';
    if (secondFloor) secondFloor.visible = cutaway !== 'floor1';
  }, [cutaway, scene]);

  // Toggle TV screen material
  useEffect(() => {
    const screen = nodesRef.current.tvScreen;
    if (screen) {
      screen.material = interactions.tvOn ? tvOnMat : tvOffMat;
    }
  }, [interactions.tvOn, tvOnMat, tvOffMat, scene]);

  // Smooth interactive animations every frame
  useFrame((state, delta) => {
    const dt = Math.min(delta, 0.05);
    const eye = state.camera.position;
    const outsideFence = eye.z > 5.6 && eye.y < 2.45;
    showFrontGarden(frontGarden.current, !outsideFence);
    // A low orbit around the two characters can put the camera inside the
    // kennel or just behind a sliding pane. Restore them outside close-ups.
    const orbit = state.controls as { target?: THREE.Vector3 } | null;
    const target = orbit?.target;
    const inYard = target && target.z > 2.55 && target.x < -1.65 &&
      target.x > -3.85 && eye.distanceTo(target) < 3.7 && eye.y < 1.9;
    if (kennel.current) {
      kennel.current.visible = !(inYard && eye.x < -3.84 && Math.abs(eye.z - 3.08) < 1.15);
    }
    for (const door of [nodesRef.current.doorEngawaL, nodesRef.current.doorEngawaR]) {
      if (door) door.visible = !(inYard && eye.z < 1.6);
    }
    const lerpSpeed = 7.5 * dt;
    const { rest } = nodesRef.current;

    if (interactions.tvOn) {
      tvAnimator.update(dt);
    }

    // Front entrance door slides along +X
    if (nodesRef.current.doorEntrance && rest.doorEntrance) {
      const targetX = rest.doorEntrance.pos.x + (interactions.doorEntranceOpen ? 0.95 : 0);
      nodesRef.current.doorEntrance.position.x = THREE.MathUtils.lerp(
        nodesRef.current.doorEntrance.position.x,
        targetX,
        lerpSpeed
      );
    }

    // Living room Engawa sliding glass doors slide open
    if (nodesRef.current.doorEngawaL && rest.doorEngawaL) {
      const targetX = rest.doorEngawaL.pos.x + (interactions.doorEngawaOpen ? 1.1 : 0);
      nodesRef.current.doorEngawaL.position.x = THREE.MathUtils.lerp(
        nodesRef.current.doorEngawaL.position.x,
        targetX,
        lerpSpeed
      );
    }
    if (nodesRef.current.doorEngawaR && rest.doorEngawaR) {
      const targetX = rest.doorEngawaR.pos.x + (interactions.doorEngawaOpen ? -1.1 : 0);
      nodesRef.current.doorEngawaR.position.x = THREE.MathUtils.lerp(
        nodesRef.current.doorEngawaR.position.x,
        targetX,
        lerpSpeed
      );
    }

    // Kitchen Fridge hinged door swings open around Y
    if (nodesRef.current.fridgeDoor && rest.fridgeDoor) {
      const targetRotY = rest.fridgeDoor.rot.y + (interactions.fridgeOpen ? 1.45 : 0);
      nodesRef.current.fridgeDoor.rotation.y = THREE.MathUtils.lerp(
        nodesRef.current.fridgeDoor.rotation.y,
        targetRotY,
        lerpSpeed
      );
    }

    // Bedroom Oshiire Closet slides open along Z
    if (nodesRef.current.closetDoor && rest.closetDoor) {
      const targetZ = rest.closetDoor.pos.z + (interactions.closetOpen ? 0.88 : 0);
      nodesRef.current.closetDoor.position.z = THREE.MathUtils.lerp(
        nodesRef.current.closetDoor.position.z,
        targetZ,
        lerpSpeed
      );
    }

    // Hiroshi's car bouncy honk animation
    if (nodesRef.current.car && rest.car) {
      const now = performance.now();
      const honking = now < interactions.carHonkUntil;
      const bounce = honking ? Math.abs(Math.sin(state.clock.elapsedTime * 24)) * 0.08 : 0;
      nodesRef.current.car.position.y = THREE.MathUtils.lerp(
        nodesRef.current.car.position.y,
        rest.car.pos.y + bounce,
        18 * dt
      );
    }
  });

  const handlePointerDown = (e: ThreeEvent<PointerEvent>) => {
    pointerDownPos.current = { x: e.clientX, y: e.clientY };
  };

  const handleClick = (e: ThreeEvent<MouseEvent>) => {
    if (pointerDownPos.current) {
      const dist = Math.hypot(
        e.clientX - pointerDownPos.current.x,
        e.clientY - pointerDownPos.current.y
      );
      if (dist > 6) return; // Ignore orbit drags
    }

    // Three.js raycasting includes meshes hidden by room/yard cutaways.
    for (let node: THREE.Object3D | null = e.object; node; node = node.parent) {
      if (!node.visible) return;
    }
    const interactId = findInteractableId(e.object);
    if (interactId) {
      e.stopPropagation();
      onInteract(interactId);
      return;
    }

    if (isWalkableMesh(e.object.name) || isCustomModel) {
      e.stopPropagation();
      onWalkTo([e.point.x, e.point.y, e.point.z]);
    }
  };

  const handlePointerOver = (e: ThreeEvent<PointerEvent>) => {
    if (findInteractableId(e.object)) {
      e.stopPropagation();
      document.body.style.cursor = 'pointer';
    }
  };

  const handlePointerOut = () => {
    document.body.style.cursor = 'auto';
  };

  return (
    <group>
      <primitive
        object={scene}
        onPointerDown={handlePointerDown}
        onClick={handleClick}
        onPointerOver={handlePointerOver}
        onPointerOut={handlePointerOut}
      />

      {/* Live warm flickering TV light inside Living Room when Action Kamen is ON */}
      {!isCustomModel && interactions.tvOn && (
        <pointLight
          position={[-4.35, 1.15, -0.15]}
          intensity={timeOfDay === 'night' ? 3.5 : 1.8}
          distance={5.5}
          color="#74D0FF"
        />
      )}

      {/* Cool interior fridge glow when opened */}
      {!isCustomModel && interactions.fridgeOpen && (
        <pointLight position={[1.5, 1.15, -3.5]} intensity={1.8} distance={3.2} color="#D8F8FF" />
      )}

      {/* Warm cozy interior lamps at sunset / night */}
      {!isCustomModel && timeOfDay !== 'morning' && (
        <>
          <pointLight
            position={[-2.85, 2.25, -0.05]}
            intensity={timeOfDay === 'night' ? 4.2 : 2.0}
            distance={8.5}
            color="#FFE0A3"
          />
          <pointLight
            position={[0.0, 2.25, -3.0]}
            intensity={timeOfDay === 'night' ? 3.4 : 1.6}
            distance={7.0}
            color="#FFE7BA"
          />
          <pointLight
            position={[-3.35, 2.25, -3.0]}
            intensity={timeOfDay === 'night' ? 2.8 : 1.2}
            distance={6.5}
            color="#FFD59E"
          />
          <pointLight
            position={[1.05, 2.1, 2.0]}
            intensity={timeOfDay === 'night' ? 3.0 : 1.4}
            distance={6.5}
            color="#FFDF9E"
          />
        </>
      )}
    </group>
  );
}

useGLTF.preload('/models/nohara-house.glb');
