import { useEffect, useMemo, useRef, type MutableRefObject } from 'react';
import * as THREE from 'three';
import { useFrame } from '@react-three/fiber';
import { Html, useGLTF } from '@react-three/drei';
import type { ShinchanEmote, VisualStyle } from '../types/world';
import { ROOM_PRESETS, SHIRO_POS } from '../types/world';
import { animateMouth, bindShinchan, poseArms, poseLeg, poseSnack } from '../utils/shinchanPose';
import { applyVisualStyle, attachCharacterOutlines } from '../utils/toonMaterial';

export interface ShinchanStateRef {
  position: THREE.Vector3;
  rotationY: number;
  speed: number;
}

export interface VirtualPadState {
  up: boolean;
  down: boolean;
  left: boolean;
  right: boolean;
  jump: boolean;
}

interface ShinchanControllerProps {
  visualStyle: VisualStyle;
  emote: ShinchanEmote;
  emoteStartedAt: number;
  speechText: string | null;
  teleportTarget: [number, number, number] | null;
  onTeleportComplete: () => void;
  walkTarget: [number, number, number] | null;
  onWalkTargetReached: () => void;
  shinchanStateRef: MutableRefObject<ShinchanStateRef>;
  virtualPadRef: MutableRefObject<VirtualPadState>;
  onTriggerEmote: (emote: ShinchanEmote) => void;
  onTriggerInteract: () => void;
}

/**
 * Computes walkable ground elevation for the Nohara plot (yard, 1F interior, wooden staircase, 2F).
 */
function getFloorElevation(x: number, z: number, currentY: number): number {
  // Already on 2nd floor: stay on 2F unless walking down the stairs
  if (currentY > 1.65) {
    // Staircase descent corridor: X in [1.15, 2.20], Z in [-2.55, 0.25]
    if (x >= 1.12 && x <= 2.22 && z >= -2.55 && z <= 0.28) {
      const t = THREE.MathUtils.clamp((0.2 - z) / 2.6, 0, 1);
      return THREE.MathUtils.lerp(0.25, 2.86, t);
    }
    // 2F interior + front balcony bounds
    if (x >= -3.6 && x <= 3.6 && z >= -4.1 && z <= 1.15) {
      return 2.86;
    }
    // Dropped off 2F -> land cleanly on 1F or yard
  }

  // Climbing up the staircase from 1st floor
  if (x >= 1.18 && x <= 2.15 && z >= -2.45 && z <= 0.22 && currentY >= 0.2) {
    const t = THREE.MathUtils.clamp((0.18 - z) / 2.55, 0, 1);
    return THREE.MathUtils.lerp(0.25, 2.86, t);
  }

  // Inside 1st Floor house footprint
  if (x >= -5.45 && x <= 5.25 && z >= -4.4 && z <= 1.52) {
    // Recessed SE carport cutout (X > 2.25 && Z > 0.65 is carport outside)
    if (x > 2.28 && z > 0.65) return 0.05;
    return 0.25;
  }

  // Wooden Engawa porch along living room front
  if (x >= -5.55 && x <= -0.25 && z > 1.52 && z <= 2.4) {
    return 0.22;
  }

  // Front Yard / Driveway / Sidewalk
  return 0.035;
}

export function ShinchanController({
  visualStyle,
  emote,
  emoteStartedAt,
  speechText,
  teleportTarget,
  onTeleportComplete,
  walkTarget,
  onWalkTargetReached,
  shinchanStateRef,
  virtualPadRef,
  onTriggerEmote,
  onTriggerInteract,
}: ShinchanControllerProps) {
  const { scene: loadedScene } = useGLTF('/models/shinchan.glb');
  const rootRef = useRef<THREE.Group>(null);
  const beamGroupRef = useRef<THREE.Group>(null);
  const velocityY = useRef(0);
  const isGrounded = useRef(true);
  const walkCycle = useRef(0);
  const keys = useRef<Record<string, boolean>>({});
  const activeWalkTarget = useRef<THREE.Vector3 | null>(null);

  const scene = useMemo(() => {
    const cloned = loadedScene.clone(true);
    cloned.traverse((obj) => {
      if (obj instanceof THREE.Mesh) {
        obj.castShadow = true;
        obj.receiveShadow = false;
        const mat = obj.material as THREE.MeshStandardMaterial;
        if (mat?.map) {
          mat.map.wrapS = THREE.RepeatWrapping;
          mat.map.wrapT = THREE.ClampToEdgeWrapping;
          mat.map.needsUpdate = true;
        }
      }
    });
    return cloned;
  }, [loadedScene]);

  const rig = useMemo(() => bindShinchan(scene), [scene]);
  const turnStart = useRef(-1);
  const danceYaw = useRef(0);

  useEffect(() => {
    applyVisualStyle(scene, visualStyle);
    attachCharacterOutlines(scene, visualStyle === 'toon', 0.0062, '#21141b');
  }, [scene, visualStyle]);

  // Apply teleport requests from Room Navigator
  useEffect(() => {
    if (!teleportTarget || !rootRef.current) return;
    rootRef.current.position.set(teleportTarget[0], teleportTarget[1], teleportTarget[2]);
    shinchanStateRef.current.position.set(teleportTarget[0], teleportTarget[1], teleportTarget[2]);
    rootRef.current.rotation.y = -0.075;
    velocityY.current = 0;
    isGrounded.current = true;
    activeWalkTarget.current = null;
    onTeleportComplete();
  }, [teleportTarget, onTeleportComplete, shinchanStateRef]);

  // Update click-to-walk target
  useEffect(() => {
    if (!walkTarget) {
      activeWalkTarget.current = null;
      return;
    }
    const [x, y, z] = walkTarget;
    activeWalkTarget.current = new THREE.Vector3(
      THREE.MathUtils.clamp(x, -6.7, 6.7), y, THREE.MathUtils.clamp(z, -4.65, 5.5)
    );
  }, [walkTarget]);

  // Keyboard listeners
  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.target instanceof HTMLInputElement || e.target instanceof HTMLTextAreaElement) return;
      const code = e.code;
      if (e.repeat && (code === 'KeyE' || code.startsWith('Digit'))) return;
      keys.current[code] = true;

      if (code === 'Space' && isGrounded.current) {
        e.preventDefault();
        velocityY.current = 4.9;
        isGrounded.current = false;
      } else if (code === 'Digit1') {
        onTriggerEmote('beam');
      } else if (code === 'Digit2') {
        onTriggerEmote('butt');
      } else if (code === 'Digit3') {
        onTriggerEmote('chocobi');
      } else if (code === 'Digit4') {
        onTriggerEmote('callShiro');
      } else if (code === 'KeyE') {
        onTriggerInteract();
      }
    };
    const onKeyUp = (e: KeyboardEvent) => {
      keys.current[e.code] = false;
    };
    const onBlur = () => {
      keys.current = {};
      Object.assign(virtualPadRef.current, { up: false, down: false, left: false, right: false, jump: false });
    };

    window.addEventListener('keydown', onKeyDown);
    window.addEventListener('keyup', onKeyUp);
    window.addEventListener('blur', onBlur);
    return () => {
      window.removeEventListener('keydown', onKeyDown);
      window.removeEventListener('keyup', onKeyUp);
      window.removeEventListener('blur', onBlur);
    };
  }, [onTriggerEmote, onTriggerInteract, virtualPadRef]);

  const moveVec = useMemo(() => new THREE.Vector3(), []);
  const camForward = useMemo(() => new THREE.Vector3(), []);
  const camRight = useMemo(() => new THREE.Vector3(), []);

  useFrame((state, delta) => {
    const root = rootRef.current;
    if (!root) return;
    const dt = Math.min(delta, 0.05);
    const t = state.clock.elapsedTime;

    // 1) Read keyboard + virtual D-pad input relative to camera yaw
    const k = keys.current;
    const pad = virtualPadRef.current;
    if (pad.jump) {
      pad.jump = false;
      if (isGrounded.current) {
        velocityY.current = 4.9;
        isGrounded.current = false;
      }
    }
    let inputForward = 0;
    let inputRight = 0;

    if (k.KeyW || k.ArrowUp || pad.up) inputForward += 1;
    if (k.KeyS || k.ArrowDown || pad.down) inputForward -= 1;
    if (k.KeyD || k.ArrowRight || pad.right) inputRight += 1;
    if (k.KeyA || k.ArrowLeft || pad.left) inputRight -= 1;

    moveVec.set(0, 0, 0);

    if (inputForward !== 0 || inputRight !== 0) {
      // Manual input cancels click-to-walk
      if (activeWalkTarget.current) onWalkTargetReached();
      activeWalkTarget.current = null;
      state.camera.getWorldDirection(camForward);
      camForward.setY(0);
      if (camForward.lengthSq() < 0.001) camForward.set(0, 0, -1);
      camForward.normalize();
      camRight.crossVectors(camForward, THREE.Object3D.DEFAULT_UP).normalize();

      moveVec.addScaledVector(camForward, inputForward).addScaledVector(camRight, inputRight);
      if (moveVec.lengthSq() > 0.001) moveVec.normalize();
    } else if (activeWalkTarget.current) {
      const dx = activeWalkTarget.current.x - root.position.x;
      const dz = activeWalkTarget.current.z - root.position.z;
      const dist = Math.hypot(dx, dz);
      if (dist < 0.22) {
        activeWalkTarget.current = null;
        onWalkTargetReached();
      } else {
        moveVec.set(dx / dist, 0, dz / dist);
      }
    }

    const isSprinting = Boolean(k.ShiftLeft || k.ShiftRight);
    const moveSpeed = isSprinting ? 4.4 : 2.9;
    const isMoving = moveVec.lengthSq() > 0.01;

    if (isMoving) {
      const nextX = THREE.MathUtils.clamp(root.position.x + moveVec.x * moveSpeed * dt, -6.7, 6.7);
      const nextZ = THREE.MathUtils.clamp(root.position.z + moveVec.z * moveSpeed * dt, -4.65, 5.5);
      root.position.x = nextX;
      root.position.z = nextZ;

      const targetYaw = Math.atan2(moveVec.x, moveVec.z);
      // Shortest angular interpolation
      let diff = targetYaw - root.rotation.y;
      while (diff > Math.PI) diff -= Math.PI * 2;
      while (diff < -Math.PI) diff += Math.PI * 2;
      root.rotation.y += diff * Math.min(1, 12 * dt);
    }

    // 2) Floor elevation + cartoon gravity
    const groundY = getFloorElevation(root.position.x, root.position.z, root.position.y);
    if (!isGrounded.current || root.position.y > groundY + 0.02) {
      velocityY.current -= 14.5 * dt;
      root.position.y += velocityY.current * dt;
      if (root.position.y <= groundY) {
        root.position.y = groundY;
        velocityY.current = 0;
        isGrounded.current = true;
      }
    } else {
      root.position.y = THREE.MathUtils.lerp(root.position.y, groundY, Math.min(1, 14 * dt));
    }

    // Sync shared ref for CameraRig & Shiro
    shinchanStateRef.current.position.copy(root.position);
    shinchanStateRef.current.rotationY = root.rotation.y;
    shinchanStateRef.current.speed = isMoving ? moveSpeed : 0;

    const { pelvis, torso, head, pointing, mouths } = rig;
    const { lerp, smoothstep } = THREE.MathUtils;
    const elapsed = (performance.now() - emoteStartedAt) / 1000;
    const ease = (a: number, b: number) => smoothstep(elapsed, a, b);
    const { snack, scoop, bite, chewing } = poseSnack(rig, emote === 'chocobi' ? elapsed : 0);
    const beam = emote === 'beam' ? ease(0,.45)*(1-ease(2.88,3.5)) : 0;
    const fire = ease(.64,.87)*(1-ease(2.65,3.06));
    const turn = emote === 'butt' ? ease(0,.55)*(1-ease(3.04,3.59)) : 0;
    const dance = emote === 'butt' ? ease(.34,.82)*(1-ease(2.78,3.24)) : 0;
    const wave = Math.sin((elapsed-.78)*Math.PI*3.8);
    const camYaw = Math.atan2(state.camera.position.x-root.position.x,
      state.camera.position.z-root.position.z) - root.rotation.y;
    const view = Math.atan2(Math.sin(camYaw), Math.cos(camYaw));
    if (turnStart.current !== emoteStartedAt) {
      turnStart.current = emoteStartedAt;
      danceYaw.current = view > 0 ? view-Math.PI : view+Math.PI;
    }
    if (isMoving) walkCycle.current += dt * (isSprinting ? 14 : 10);

    let pelvisY = 80/300;
    let pelvisRotY = 0;
    let pelvisRotZ = 0;
    let torsoRotX = 0;
    let torsoRotZ = 0;
    let pitch = isMoving ? 0 : -.04;
    let headRotY = 0;
    let headRotZ = 0;
    let armLRotX = 0;
    let armRRotX = 0;
    let armLRotZ = 0;
    let armRRotZ = 0;
    let legLRotX = 0;
    let legRRotX = 0;
    const sway = 13*wave*dance;

    if (emote === 'beam') {
      pelvisY -= beam*8/300;
      torsoRotX = beam*(.04+.06*fire);
      pitch = -.24*beam;
      headRotZ = .025*fire*Math.sin(16*elapsed);
    } else if (emote === 'butt') {
      pelvisRotY = danceYaw.current*turn;
      pelvisRotZ = .13*dance*wave;
      pelvisY -= dance*(16+3*wave*wave)/300;
      torsoRotX = dance*1.53;
      torsoRotZ = -.11*dance*wave;
      pitch = -.49*dance;
    } else if (emote === 'chocobi') {
      headRotY = .14*snack-.15*bite;
      pitch = .09*snack-.17*bite-.18*chewing+.035*chewing*Math.cos(elapsed*16);
      headRotZ = -.08*chewing;
    } else if (emote === 'callShiro') {
      // Face the puppy and point with the near hand, even after walking or orbiting.
      const yaw = Math.atan2(SHIRO_POS[0] - root.position.x, SHIRO_POS[2] - root.position.z) - root.rotation.y;
      const turn = Math.atan2(Math.sin(yaw), Math.cos(yaw));
      pelvisRotY = turn * 0.61;
      torsoRotX = 0.11;
      headRotY = turn * 0.035;
      armLRotX = 0.78;
      armLRotZ = -0.44;
      armRRotX = -1.05 + Math.sin(t * 7) * 0.035;
      armRRotZ = -0.28;
      pitch = -.015;
    } else if (!isGrounded.current) {
      // Mid-air cartoon jump pose!
      armLRotZ = -1.35;
      armRRotZ = 1.35;
      legLRotX = -0.55;
      legRRotX = 0.45;
    } else if (isMoving) {
      // Bouncy energetic 5-year-old cartoon trot!
      const s = Math.sin(walkCycle.current);
      const c = Math.abs(Math.cos(walkCycle.current));
      pelvisY += c * 0.018;
      torsoRotZ = s * 0.08;
      torsoRotX = isSprinting ? 0.16 : 0.08;
      headRotZ = -s * 0.06;
      legLRotX = s * 0.78;
      legRRotX = -s * 0.78;
      armLRotX = -s * 0.72;
      armRRotX = s * 0.72;
    } else {
      // Playful idle breathing & cheeky head tilt
      const rear = smoothstep(Math.abs(view), 1.6, 2.95);
      const overShoulder = Math.max(-2.04,-1.84-Math.sin(view));
      headRotY = lerp(-.215+.035*Math.sin(t*1.4), overShoulder, rear);
      pitch = lerp(-.04, -.07, rear);
      headRotZ = 0.024 * Math.sin(t * 1.8);
      armLRotZ = -0.008 - Math.sin(t * 3.0) * 0.012;
      armRRotZ = 0.008 + Math.sin(t * 3.0) * 0.012;
    }

    pointing.scale.setScalar(emote === 'callShiro' ? 1 : .001);
    const speaking = Boolean(speechText) || beam > .2;
    let closed = speaking ? .08 + Math.sin(t*13)*.075 : 1;
    if (bite || chewing) closed = 1 - bite*.97 - chewing*(.09+.09*Math.sin(elapsed*16));
    animateMouth(mouths, closed, dt);
    const blend = Math.min(1, 14*dt);
    const poseBlend = emote === 'butt' || emote === 'beam' ? 1 : blend;
    pelvis.position.set(sway*Math.cos(pelvisRotY)/300, lerp(pelvis.position.y, pelvisY, poseBlend),
      -sway*Math.sin(pelvisRotY)/300);
    pelvis.rotation.set(0, lerp(pelvis.rotation.y, pelvisRotY, poseBlend),
      lerp(pelvis.rotation.z, pelvisRotZ, poseBlend));
    torso.rotation.set(lerp(torso.rotation.x,torsoRotX,poseBlend), 0, lerp(torso.rotation.z,torsoRotZ,poseBlend));
    head.rotation.set(lerp(head.rotation.x,pitch,blend), lerp(head.rotation.y,headRotY,blend),
      lerp(head.rotation.z,headRotZ,blend), 'YXZ');
    // Let the hem stay over the waistband as the shoulders fold forward.
    rig.shirt.rotation.set(-.61*dance, 0, 0);
    rig.hem.rotation.set(-.61*dance, 0, 0);
    head.scale.setZ(1-.25*dance);
    head.position.setY((93-11*dance)/300);

    for (const side of rig.sides) {
      const left = side.sign < 0;
      poseArms(side, left ? armLRotX : armRRotX, left ? armLRotZ : armRRotZ,
        dance, wave, beam, fire, snack, scoop, bite);
      poseLeg(side, left ? legLRotX : legRRotX, dance+beam, sway, pelvisRotZ, pelvisY*300);
    }
    const effect = beamGroupRef.current;
    if (effect) {
      effect.visible = elapsed > .84 && elapsed < 2.66;
      effect.position.set(0, .49, .415);
      effect.children.forEach((burst, index) => {
        const phase = (elapsed-.84) % .61;
        burst.position.x = (index ? 1 : -1)*.077;
        burst.children.forEach((ring, i) => {
          const age = phase - i*.036;
          ring.visible = age >= 0 && age < .46;
          ring.position.z = age*3.4;
          ring.scale.setScalar(.33+age*1.2);
        });
      });
    }
  });

  return (
    <group ref={rootRef} position={ROOM_PRESETS[0].shinchanPos} rotation={[0, -0.075, 0]}>
      <primitive object={scene} />

      {/* Crisp soft ground contact shadow disc */}
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.003, 0]}>
        <circleGeometry args={[0.21, 36]} />
        <meshBasicMaterial color="#1D1A16" transparent opacity={0.15} depthWrite={false} />
      </mesh>

      {/* Glowing Golden Action Beam Rings (动感光波!) */}
      {emote === 'beam' && (
        <group ref={beamGroupRef} position={[0, 0.56, 0]}>
          {[-1, 1].map(side => (
            <group key={side}>
              {['#FFC326', '#FFFEDE', '#FFD32A'].map(color => (
                <mesh key={color}>
                  <torusGeometry args={[.09, .009, 8, 44]} />
                  <meshBasicMaterial color={color} transparent opacity={.93} />
                </mesh>
              ))}
            </group>
          ))}
        </group>
      )}

      {/* Manga Comic Speech Bubble above Shin-chan */}
      {speechText && (
        <Html position={[0, 1.09, 0]} center style={{ pointerEvents: 'none' }} zIndexRange={[20, 0]}>
          <div className="shin-speech-bubble">{speechText}</div>
        </Html>
      )}
    </group>
  );
}

useGLTF.preload('/models/shinchan.glb');
