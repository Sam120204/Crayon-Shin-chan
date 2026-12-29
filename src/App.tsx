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
  const [visualStyle, setVisualStyle] = useState<VisualStyle>('toon');
  const [currentRoom, setCurrentRoom] = useState<RoomPreset>(ROOM_PRESETS[0]);
  const [nearbyInteractable, setNearbyInteractable] = useState<InteractableSpot | null>(null);

  const [emote, setEmote] = useState<ShinchanEmote>('none');
  const [emoteStartedAt, setEmoteStartedAt] = useState(0);
  const [speechText, setSpeechText] = useState<string | null>(null);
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
    shiroTrickStartedAt: null,
    carHonkUntil: 0,
  });

  const shinchanStateRef = useRef<ShinchanStateRef>({
    position: new THREE.Vector3(...ROOM_PRESETS[0].shinchanPos),
    rotationY: -0.075,
    speed: 0,
  });

  const virtualPadRef = useRef<VirtualPadState>({
    up: false,
    down: false,
    left: false,
    right: false,
    jump: false,
  });

  const speechTimerRef = useRef<number | null>(null);
  const emoteTimerRef = useRef<number | null>(null);

  const showSpeech = useCallback((text: string, durationMs = 2800) => {
    setSpeechText(text);
    if (speechTimerRef.current) window.clearTimeout(speechTimerRef.current);
    speechTimerRef.current = window.setTimeout(() => setSpeechText(null), durationMs);
  }, []);

  useEffect(() => {
    return () => {
      if (speechTimerRef.current) window.clearTimeout(speechTimerRef.current);
      if (emoteTimerRef.current) window.clearTimeout(emoteTimerRef.current);
    };
  }, []);

  const handleTriggerEmote = useCallback(
    (nextEmote: ShinchanEmote) => {
      setEmoteStartedAt(performance.now());
      setEmote(nextEmote);
      if (emoteTimerRef.current) window.clearTimeout(emoteTimerRef.current);

      if (nextEmote === 'beam') {
        showSpeech('动感光波！哔哔哔！', 2750);
      } else if (nextEmote === 'butt') {
        showSpeech('屁屁外星人来啦！', 1600);
      } else if (nextEmote === 'chocobi') {
        showSpeech('哇，是巧克比！', 1450);
      } else if (nextEmote === 'callShiro') {
        showSpeech('小白，棉花糖！', 1550);
        const startedAt = performance.now();
        setInteractions((prev) => ({ ...prev, shiroTrickStartedAt: startedAt }));
      }

      emoteTimerRef.current = window.setTimeout(() => setEmote('none'), nextEmote === 'chocobi' ? 5000 : 3600);
    },
    [showSpeech]
  );

  const handleInteract = useCallback(
    (id: InteractableId) => {
      if (id === 'shiro') {
        handleTriggerEmote('callShiro');
        return;
      }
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
          case 'car': {
            showSpeech('嘀嘀！爸爸还要还32年房贷和车贷~ 🚗', 2600);
            return { ...prev, carHonkUntil: performance.now() + 1400 };
          }
        }
      });
    },
    [showSpeech, handleTriggerEmote]
  );

  const handleContextInteract = useCallback(() => {
    if (nearbyInteractable) {
      handleInteract(nearbyInteractable.id);
    }
  }, [nearbyInteractable, handleInteract]);

  const handleSelectRoom = useCallback(
    (room: RoomPreset) => {
      setCurrentRoom(room);
      setCameraMode('follow');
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
      setWalkTarget(null);
      setCameraMode('orbit');
      setCameraPreset({ pos: [-6, 9, 18], target: [0, 2.2, 0], seq: Date.now() });
      setHouseUrl(nextUrl);
      setIsCustomModel(true);
      setTeleportTarget([0, 0.05, 4.5]);
      showSpeech(`已加载自定义模型：${file.name}`, 2800);
    },
    [houseUrl, isCustomModel, showSpeech]
  );

  const changeCamera = useCallback((mode: CameraMode) => {
    setCameraMode(mode);
    const { x, y, z } = shinchanStateRef.current.position;
    if (mode === 'orbit') {
      setCameraPreset({ pos: [-6, 9, 18], target: [0, 2.2, 0], seq: Date.now() });
    } else if (mode === 'follow') {
      setCameraPreset({ pos: [x + 0.5, y + 1.3, z + 2.4], target: [x, y + 0.5, z], seq: Date.now() });
    } else {
      setCameraPreset(null);
    }
  }, []);

  const handleResetDefaultGlb = useCallback(() => {
    if (isCustomModel && houseUrl.startsWith('blob:')) {
      URL.revokeObjectURL(houseUrl);
    }
    setHouseUrl(DEFAULT_HOUSE_URL);
    setIsCustomModel(false);
    setCutaway('full');
    handleSelectRoom(ROOM_PRESETS[0]);
    showSpeech('我回来了！', 2200);
  }, [houseUrl, isCustomModel, showSpeech, handleSelectRoom]);

  return (
    <main className="app-shell">
      <div className="canvas-layer">
        <Canvas
          shadows="percentage"
          dpr={[1, 1.75]}
          camera={{ position: ROOM_PRESETS[0].cameraPos, fov: 43, near: 0.035, far: 140 }}
          gl={{ antialias: true, toneMapping: THREE.NoToneMapping }}
        >
          <SceneEnvironment timeOfDay={timeOfDay} toon={visualStyle === 'toon'} />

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
              emoteStartedAt={emoteStartedAt}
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
                trickStartedAt={interactions.shiroTrickStartedAt}
                shinchanStateRef={shinchanStateRef}
                onPetShiro={() => handleInteract('shiro')}
              />
            )}
          </Suspense>

          {!isCustomModel && visualStyle === 'stylized' && (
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

          {visualStyle === 'stylized' && <PostFX timeOfDay={timeOfDay} />}
        </Canvas>
      </div>

      <HUD
        currentRoom={currentRoom}
        cutaway={cutaway}
        onChangeCutaway={mode => {
          setCutaway(mode);
          if (mode === 'full') changeCamera('orbit');
          else {
            setCameraMode('orbit');
            setCameraPreset({ pos: [0, 14, 5], target: [0, mode === 'floor1' ? 0.25 : 2.86, -1.5], seq: Date.now() });
          }
        }}
        cameraMode={cameraMode}
        onChangeCameraMode={changeCamera}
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
