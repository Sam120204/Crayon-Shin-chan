import { Suspense, useCallback, useEffect, useRef, useState, type MutableRefObject } from 'react';
import * as THREE from 'three';
import { Canvas, useFrame } from '@react-three/fiber';
import {
  INTERACTABLES,
  ROOM_PRESETS,
  detectRoom,
  type CameraMode,
  type CutawayMode,
  type InteractableId,
  type InteractableSpot,
  type RoomPreset,
  type ShinchanEmote,
  type TimeOfDay,
  type VisualStyle,
  type WorldInteractions,
} from './types/world';
import { NoharaHouseModel } from './components/NoharaHouseModel';
import {
  ShinchanController,
  type ShinchanStateRef,
  type VirtualPadState,
} from './components/ShinchanController';
import { ShiroController } from './components/ShiroController';
import { CameraRig } from './components/CameraRig';
import { SceneEnvironment } from './components/SceneEnvironment';
import { WetGroundReflector } from './components/WetGroundReflector';
import { PostFX } from './components/PostFX';
import { HUD } from './components/HUD';

/** Throttled sensor inside Canvas that reports Shin-chan's current room & nearest interactable */
function ProximitySensor({
  shinchanStateRef,
  onRoomChange,
  onNearbyChange,
}: {
  shinchanStateRef: MutableRefObject<ShinchanStateRef>;
  onRoomChange: (room: RoomPreset) => void;
  onNearbyChange: (spot: InteractableSpot | null) => void;
}) {
  const accum = useRef(0);
  const lastRoomId = useRef<string>('yard');
  const lastSpotId = useRef<string | null>(null);

  useFrame((_, delta) => {
    accum.current += delta;
    if (accum.current < 0.16) return;
    accum.current = 0;

    const p = shinchanStateRef.current.position;
    const room = detectRoom(p.x, p.y, p.z);
    if (room.id !== lastRoomId.current) {
      lastRoomId.current = room.id;
      onRoomChange(room);
    }

    let closest: InteractableSpot | null = null;
    let bestDist = Infinity;
    for (const spot of INTERACTABLES) {
      const d = Math.hypot(p.x - spot.position[0], p.z - spot.position[2]);
      if (d < spot.radius && Math.abs(p.y - spot.position[1]) < 1.3 && d < bestDist) {
        bestDist = d;
        closest = spot;
      }
    }
    const nextSpotId = closest ? closest.id : null;
    if (nextSpotId !== lastSpotId.current) {
      lastSpotId.current = nextSpotId;
      onNearbyChange(closest);
    }
  });

  return null;
}

/** Animated golden target marker when user clicks the floor to send Shin-chan walking */
function WalkDestinationRing({ target }: { target: [number, number, number] | null }) {
  const ringRef = useRef<THREE.Mesh>(null);

  useFrame((state) => {
    if (!ringRef.current) return;
    const pulse = 1 + Math.sin(state.clock.elapsedTime * 8) * 0.16;
    ringRef.current.scale.set(pulse, pulse, 1);
  });

  if (!target) return null;
  return (
    <mesh ref={ringRef} position={[target[0], target[1] + 0.04, target[2]]} rotation={[-Math.PI / 2, 0, 0]}>
      <ringGeometry args={[0.2, 0.3, 28]} />
      <meshBasicMaterial color="#FCD12A" transparent opacity={0.92} side={THREE.DoubleSide} />
    </mesh>
  );
}

const DEFAULT_HOUSE_URL = '/models/nohara-house.glb';

export function App() {
  const [houseUrl, setHouseUrl] = useState<string>(DEFAULT_HOUSE_URL);
  const [isCustomModel, setIsCustomModel] = useState<boolean>(false);
  const [cutaway, setCutaway] = useState<CutawayMode>('full');
  const [cameraMode, setCameraMode] = useState<CameraMode>('follow');
  const [timeOfDay, setTimeOfDay] = useState<TimeOfDay>('morning');
  const [visualStyle, setVisualStyle] = useState<VisualStyle>('stylized');
  const [currentRoom, setCurrentRoom] = useState<RoomPreset>(ROOM_PRESETS[0]);
  const [nearbyInteractable, setNearbyInteractable] = useState<InteractableSpot | null>(null);

  const [emote, setEmote] = useState<ShinchanEmote>('none');
  const [speechText, setSpeechText] = useState<string | null>('大家好！欢迎来野原家玩~ ✨');
  const [teleportTarget, setTeleportTarget] = useState<[number, number, number] | null>(null);
  const [walkTarget, setWalkTarget] = useState<[number, number, number] | null>(null);
  const [cameraPreset, setCameraPreset] = useState<{
    pos: [number, number, number];
    target: [number, number, number];
    seq: number;
  } | null>(null);

  const [interactions, setInteractions] = useState<WorldInteractions>({
    tvOn: true,
    doorEntranceOpen: false,
    doorEngawaOpen: true,
    closetOpen: false,
    fridgeOpen: false,
    shiroSpinUntil: 0,
    carHonkUntil: 0,
  });

  const shinchanStateRef = useRef<ShinchanStateRef>({
    position: new THREE.Vector3(-1.4, 0.035, 4.1),
    rotationY: 0.2,
    speed: 0,
  });

  const virtualPadRef = useRef<VirtualPadState>({
    up: false,
    down: false,
    left: false,
    right: false,
  });

  const speechTimerRef = useRef<number | null>(null);
  const emoteTimerRef = useRef<number | null>(null);

  const showSpeech = useCallback((text: string, durationMs = 2800) => {
    setSpeechText(text);
    if (speechTimerRef.current) window.clearTimeout(speechTimerRef.current);
    speechTimerRef.current = window.setTimeout(() => setSpeechText(null), durationMs);
  }, []);

  // Auto-hide initial greeting after 3.5s
  useEffect(() => {
    speechTimerRef.current = window.setTimeout(() => setSpeechText(null), 3500);
    return () => {
      if (speechTimerRef.current) window.clearTimeout(speechTimerRef.current);
      if (emoteTimerRef.current) window.clearTimeout(emoteTimerRef.current);
    };
  }, []);

  const handleTriggerEmote = useCallback(
    (nextEmote: ShinchanEmote) => {
      setEmote(nextEmote);
      if (emoteTimerRef.current) window.clearTimeout(emoteTimerRef.current);

      if (nextEmote === 'beam') {
        showSpeech('动感光波~ Biu Biu Biu! ⚡', 3600);
      } else if (nextEmote === 'butt') {
        showSpeech('大象~ 屁屁外星人来啦! 🍑', 3600);
      } else if (nextEmote === 'chocobi') {
        showSpeech('哇！是小新最爱的巧克比! ⭐', 3600);
      } else if (nextEmote === 'callShiro') {
        showSpeech('小白！表演棉花糖绝技! 🐶', 3600);
        setInteractions((prev) => ({ ...prev, shiroSpinUntil: performance.now() + 3600 }));
      }

      emoteTimerRef.current = window.setTimeout(() => setEmote('none'), 3600);
    },
    [showSpeech]
  );

  const handleInteract = useCallback(
    (id: InteractableId) => {
      setInteractions((prev) => {
        switch (id) {
          case 'tv': {
            const next = !prev.tvOn;
            showSpeech(next ? '哇！动感超人开始了！📺⚡' : '美冴把电视关掉啦...', 2400);
            return { ...prev, tvOn: next };
          }
          case 'doorEntrance': {
            const next = !prev.doorEntranceOpen;
            showSpeech(next ? '我回来啦！(おかえり~)' : '把大门关好~', 2000);
            return { ...prev, doorEntranceOpen: next };
          }
          case 'doorEngawa': {
            const next = !prev.doorEngawaOpen;
            showSpeech(next ? '拉开落地窗晒太阳~ ☀️' : '拉上玻璃门~', 2000);
            return { ...prev, doorEngawaOpen: next };
          }
          case 'closet': {
            const next = !prev.closetOpen;
            showSpeech(next ? '哇啊啊！美冴的棉被要塌下来啦！😱' : '快把壁橱推回去！', 2600);
            return { ...prev, closetOpen: next };
          }
          case 'fridge': {
            const next = !prev.fridgeOpen;
            showSpeech(next ? '偷偷看看有没有布丁和冰激凌~ 🍮' : '关好冰箱省电费！', 2400);
            return { ...prev, fridgeOpen: next };
          }
          case 'shiro': {
            showSpeech('乖小白~ 变身棉花糖！☁️', 2600);
            return { ...prev, shiroSpinUntil: performance.now() + 3000 };
          }
          case 'car': {
            showSpeech('嘀嘀！爸爸还要还32年房贷和车贷~ 🚗', 2600);
            return { ...prev, carHonkUntil: performance.now() + 1400 };
          }
        }
      });
    },
    [showSpeech]
  );

  const handleContextInteract = useCallback(() => {
    if (nearbyInteractable) {
      handleInteract(nearbyInteractable.id);
    }
  }, [nearbyInteractable, handleInteract]);

  const handleSelectRoom = useCallback(
    (room: RoomPreset) => {
      setCurrentRoom(room);
      setCutaway(room.recommendedCutaway);
      setTeleportTarget(room.shinchanPos);
      setWalkTarget(null);
      setCameraPreset({
        pos: room.cameraPos,
        target: room.cameraTarget,
        seq: Date.now(),
      });
      showSpeech(`来到${room.zhLabel}啦！`, 1900);
    },
    [showSpeech]
  );

  const handleRoomDetected = useCallback((room: RoomPreset) => {
    setCurrentRoom(room);
    // Smoothly auto-open the roof if Shin-chan walks indoors while in Full House view
    setCutaway((prev) => {
      if (prev === 'full' && room.id !== 'yard') {
        return room.floor === 2 ? 'floor2' : 'floor1';
      }
      return prev;
    });
  }, []);

  const handleUploadCustomGlb = useCallback(
    (file: File) => {
      if (isCustomModel && houseUrl.startsWith('blob:')) {
        URL.revokeObjectURL(houseUrl);
      }
      const nextUrl = URL.createObjectURL(file);
      setHouseUrl(nextUrl);
      setIsCustomModel(true);
      setTeleportTarget([0, 0.05, 4.5]);
      showSpeech(`已加载自定义模型：${file.name}`, 2800);
    },
    [houseUrl, isCustomModel, showSpeech]
  );

  const handleResetDefaultGlb = useCallback(() => {
    if (isCustomModel && houseUrl.startsWith('blob:')) {
      URL.revokeObjectURL(houseUrl);
    }
    setHouseUrl(DEFAULT_HOUSE_URL);
    setIsCustomModel(false);
    setCutaway('full');
    setTeleportTarget([-1.4, 0.035, 4.1]);
    showSpeech('回到 Blender 野原家啦！🏠', 2200);
  }, [houseUrl, isCustomModel, showSpeech]);

  return (
    <main className="app-shell">
      <div className="canvas-layer">
        <Canvas
          shadows
          dpr={[1, 1.5]}
          camera={{ position: [-4.8, 9.0, 21.0], fov: 44, near: 0.1, far: 140 }}
          gl={{ antialias: true, toneMapping: THREE.NoToneMapping }}
        >
          <SceneEnvironment timeOfDay={timeOfDay} />

          <Suspense fallback={null}>
            <NoharaHouseModel
              modelUrl={houseUrl}
              isCustomModel={isCustomModel}
              cutaway={cutaway}
              visualStyle={visualStyle}
              timeOfDay={timeOfDay}
              interactions={interactions}
              onInteract={handleInteract}
              onWalkTo={(pt) => setWalkTarget(pt)}
            />

            <ShinchanController
              visualStyle={visualStyle}
              emote={emote}
              speechText={speechText}
              teleportTarget={teleportTarget}
              onTeleportComplete={() => setTeleportTarget(null)}
              walkTarget={walkTarget}
              onWalkTargetReached={() => setWalkTarget(null)}
              shinchanStateRef={shinchanStateRef}
              virtualPadRef={virtualPadRef}
              onTriggerEmote={handleTriggerEmote}
              onTriggerInteract={handleContextInteract}
            />

            {!isCustomModel && (
              <ShiroController
                visualStyle={visualStyle}
                spinUntil={interactions.shiroSpinUntil}
                shinchanStateRef={shinchanStateRef}
                onPetShiro={() => handleInteract('shiro')}
              />
            )}
          </Suspense>

          {!isCustomModel && (
            <Suspense fallback={null}>
              <WetGroundReflector timeOfDay={timeOfDay} />
            </Suspense>
          )}

          <WalkDestinationRing target={walkTarget} />

          <CameraRig
            cameraMode={cameraMode}
            shinchanStateRef={shinchanStateRef}
            cameraPreset={cameraPreset}
          />

          <ProximitySensor
            shinchanStateRef={shinchanStateRef}
            onRoomChange={handleRoomDetected}
            onNearbyChange={setNearbyInteractable}
          />

          <PostFX timeOfDay={timeOfDay} />
        </Canvas>
      </div>

      <HUD
        currentRoom={currentRoom}
        cutaway={cutaway}
        onChangeCutaway={setCutaway}
        cameraMode={cameraMode}
        onChangeCameraMode={setCameraMode}
        timeOfDay={timeOfDay}
        onChangeTimeOfDay={setTimeOfDay}
        visualStyle={visualStyle}
        onChangeVisualStyle={setVisualStyle}
        activeEmote={emote}
        onTriggerEmote={handleTriggerEmote}
        onSelectRoom={handleSelectRoom}
        nearbyInteractable={nearbyInteractable}
        onTriggerInteract={handleContextInteract}
        virtualPadRef={virtualPadRef}
        isCustomModel={isCustomModel}
        onUploadCustomGlb={handleUploadCustomGlb}
        onResetDefaultGlb={handleResetDefaultGlb}
      />
    </main>
  );
}

export default App;
