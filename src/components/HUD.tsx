import { useRef, useState, type MutableRefObject } from 'react';
import {
  Camera,
  Eye,
  Home,
  Layers,
  MapPin,
  Moon,
  Orbit,
  Palette,
  Sparkles,
  Sun,
  Sunrise,
  Upload,
  X,
} from 'lucide-react';
import {
  ROOM_PRESETS,
  type CameraMode,
  type CutawayMode,
  type InteractableSpot,
  type RoomPreset,
  type ShinchanEmote,
  type TimeOfDay,
  type VisualStyle,
} from '../types/world';
import type { VirtualPadState } from './ShinchanController';

interface HUDProps {
  currentRoom: RoomPreset;
  cutaway: CutawayMode;
  onChangeCutaway: (mode: CutawayMode) => void;
  cameraMode: CameraMode;
  onChangeCameraMode: (mode: CameraMode) => void;
  timeOfDay: TimeOfDay;
  onChangeTimeOfDay: (time: TimeOfDay) => void;
  visualStyle: VisualStyle;
  onChangeVisualStyle: (style: VisualStyle) => void;
  activeEmote: ShinchanEmote;
  onTriggerEmote: (emote: ShinchanEmote) => void;
  onSelectRoom: (room: RoomPreset) => void;
  nearbyInteractable: InteractableSpot | null;
  onTriggerInteract: () => void;
  virtualPadRef: MutableRefObject<VirtualPadState>;
  isCustomModel: boolean;
  onUploadCustomGlb: (file: File) => void;
  onResetDefaultGlb: () => void;
}

export function HUD({
  currentRoom,
  cutaway,
  onChangeCutaway,
  cameraMode,
  onChangeCameraMode,
  timeOfDay,
  onChangeTimeOfDay,
  visualStyle,
  onChangeVisualStyle,
  activeEmote,
  onTriggerEmote,
  onSelectRoom,
  nearbyInteractable,
  onTriggerInteract,
  virtualPadRef,
  isCustomModel,
  onUploadCustomGlb,
  onResetDefaultGlb,
}: HUDProps) {
  const [showGlbModal, setShowGlbModal] = useState(false);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const setPad = (dir: keyof VirtualPadState, pressed: boolean) => {
    virtualPadRef.current[dir] = pressed;
  };

  return (
    <div className="hud-layer">
      {/* TOP BAR */}
      <header className="hud-top">
        <div className="brand-card">
          <div className="brand-emblem" aria-hidden="true">
            野
          </div>
          <div className="brand-title-group">
            <h1 className="brand-title">野原家 · Nohara House 3D</h1>
            <div className="brand-sub">
              <span>Kasukabe · Blender GLB</span>
              <span className="room-chip-live">
                <MapPin size={11} />
                {currentRoom.zhLabel}
              </span>
            </div>
          </div>
        </div>

        <div className="top-controls">
          {/* Cutaway Mode */}
          {!isCustomModel && (
            <div className="pill-group" role="group" aria-label="House cutaway view">
              <button
                id="btn-cutaway-full"
                className={`pill-btn ${cutaway === 'full' ? 'active' : ''}`}
                onClick={() => onChangeCutaway('full')}
                title="Full exterior with terracotta roofs"
              >
                <Home size={13} />
                <span>Full House</span>
              </button>
              <button
                id="btn-cutaway-2f"
                className={`pill-btn ${cutaway === 'floor2' ? 'active' : ''}`}
                onClick={() => onChangeCutaway('floor2')}
                title="Lift upper roof to inspect 2nd floor"
              >
                <Layers size={13} />
                <span>2F Open</span>
              </button>
              <button
                id="btn-cutaway-1f"
                className={`pill-btn ${cutaway === 'floor1' ? 'active' : ''}`}
                onClick={() => onChangeCutaway('floor1')}
                title="Dollhouse cutaway of 1st floor rooms"
              >
                <Layers size={13} />
                <span>1F Open</span>
              </button>
            </div>
          )}

          {/* Camera Mode */}
          <div className="pill-group" role="group" aria-label="Camera mode">
            <button
              id="btn-cam-follow"
              className={`pill-btn ${cameraMode === 'follow' ? 'active-blue' : ''}`}
              onClick={() => onChangeCameraMode('follow')}
            >
              <Camera size={13} />
              <span>Follow</span>
            </button>
            <button
              id="btn-cam-orbit"
              className={`pill-btn ${cameraMode === 'orbit' ? 'active-blue' : ''}`}
              onClick={() => onChangeCameraMode('orbit')}
            >
              <Orbit size={13} />
              <span>Orbit</span>
            </button>
            <button
              id="btn-cam-pov"
              className={`pill-btn ${cameraMode === 'pov' ? 'active-blue' : ''}`}
              onClick={() => onChangeCameraMode('pov')}
            >
              <Eye size={13} />
              <span>Shin POV</span>
            </button>
          </div>

          {/* Time of Day */}
          <div className="pill-group" role="group" aria-label="Time of day">
            <button
              id="btn-time-morning"
              className={`pill-btn ${timeOfDay === 'morning' ? 'active-yellow' : ''}`}
              onClick={() => onChangeTimeOfDay('morning')}
              title="Sunny Kasukabe Morning"
            >
              <Sun size={13} />
            </button>
            <button
              id="btn-time-sunset"
              className={`pill-btn ${timeOfDay === 'sunset' ? 'active-yellow' : ''}`}
              onClick={() => onChangeTimeOfDay('sunset')}
              title="Golden Sunset"
            >
              <Sunrise size={13} />
            </button>
            <button
              id="btn-time-night"
              className={`pill-btn ${timeOfDay === 'night' ? 'active-blue' : ''}`}
              onClick={() => onChangeTimeOfDay('night')}
              title="Cozy Kasukabe Night"
            >
              <Moon size={13} />
            </button>
          </div>

          {/* Cinematic PBR vs Anime Toon Toggle */}
          <button
            id="btn-style-toggle"
            className="icon-action-btn"
            onClick={() => onChangeVisualStyle(visualStyle === 'toon' ? 'stylized' : 'toon')}
            title="Switch between Cinematic Coupled-PBR and Anime Cel-Shaded Toon rendering"
          >
            <Palette size={14} />
            <span>{visualStyle === 'toon' ? 'Anime Toon' : 'Cinematic PBR'}</span>
          </button>

          {/* Load Custom GLB (e.g. Sketchfab) */}
          <button
            id="btn-custom-glb"
            className="icon-action-btn"
            onClick={() => setShowGlbModal(true)}
            title="Load a custom .glb 3D model (such as from Sketchfab or Blender)"
          >
            <Upload size={14} />
            <span>{isCustomModel ? 'Custom GLB' : 'Import .GLB'}</span>
          </button>
        </div>
      </header>

      {/* MIDDLE LEFT: ROOM TELEPORT NAVIGATOR */}
      <div className="hud-mid">
        {!isCustomModel && (
          <nav className="room-sidebar" aria-label="Room teleport menu">
            <div className="sidebar-label">
              <span>Rooms · 房间传送</span>
            </div>
            {ROOM_PRESETS.map((room) => (
              <button
                key={room.id}
                id={`btn-room-${room.id}`}
                className={`room-btn ${currentRoom.id === room.id ? 'active' : ''}`}
                onClick={() => onSelectRoom(room)}
              >
                <div className="room-btn-text">
                  <span className="room-btn-main">{room.label}</span>
                  <span className="room-btn-zh">{room.zhLabel}</span>
                </div>
                <span className="room-floor-tag">{room.floor}F</span>
              </button>
            ))}
          </nav>
        )}
      </div>

      {/* BOTTOM BAR: D-PAD + SHIN-CHAN EMOTES + INTERACT PROMPT */}
      <footer className="hud-bottom">
        <div className="dpad-card" aria-label="Movement controls">
          <div className="dpad-grid">
            <div className="dpad-key empty" />
            <button
              id="dpad-up"
              className="dpad-key"
              onPointerDown={() => setPad('up', true)}
              onPointerUp={() => setPad('up', false)}
              onPointerLeave={() => setPad('up', false)}
              aria-label="Walk forward"
            >
              W
            </button>
            <div className="dpad-key empty" />
            <button
              id="dpad-left"
              className="dpad-key"
              onPointerDown={() => setPad('left', true)}
              onPointerUp={() => setPad('left', false)}
              onPointerLeave={() => setPad('left', false)}
              aria-label="Walk left"
            >
              A
            </button>
            <button
              id="dpad-down"
              className="dpad-key"
              onPointerDown={() => setPad('down', true)}
              onPointerUp={() => setPad('down', false)}
              onPointerLeave={() => setPad('down', false)}
              aria-label="Walk backward"
            >
              S
            </button>
            <button
              id="dpad-right"
              className="dpad-key"
              onPointerDown={() => setPad('right', true)}
              onPointerUp={() => setPad('right', false)}
              onPointerLeave={() => setPad('right', false)}
              aria-label="Walk right"
            >
              D
            </button>
          </div>
          <div className="dpad-hint">WASD / Click floor · Space Jump</div>
        </div>

        <div className="center-dock">
          {nearbyInteractable && !isCustomModel && (
            <button
              id="btn-context-interact"
              className="interact-banner"
              onClick={onTriggerInteract}
            >
              <span className="keycap">E</span>
              <Sparkles size={15} />
              <span>
                {nearbyInteractable.zhLabel} ({nearbyInteractable.label})
              </span>
            </button>
          )}

          <div className="emote-dock" role="group" aria-label="Shin-chan actions">
            <button
              id="btn-emote-beam"
              className={`emote-btn ${activeEmote === 'beam' ? 'active' : ''}`}
              onClick={() => onTriggerEmote('beam')}
            >
              <span className="emote-num">1</span>
              <span>⚡</span>
              <span className="emote-label">动感光波</span>
            </button>
            <button
              id="btn-emote-butt"
              className={`emote-btn ${activeEmote === 'butt' ? 'active' : ''}`}
              onClick={() => onTriggerEmote('butt')}
            >
              <span className="emote-num">2</span>
              <span>🍑</span>
              <span className="emote-label">屁屁舞</span>
            </button>
            <button
              id="btn-emote-chocobi"
              className={`emote-btn ${activeEmote === 'chocobi' ? 'active' : ''}`}
              onClick={() => onTriggerEmote('chocobi')}
            >
              <span className="emote-num">3</span>
              <span>⭐</span>
              <span className="emote-label">吃巧克比</span>
            </button>
            <button
              id="btn-emote-shiro"
              className={`emote-btn ${activeEmote === 'callShiro' ? 'active' : ''}`}
              onClick={() => onTriggerEmote('callShiro')}
            >
              <span className="emote-num">4</span>
              <span>🐶</span>
              <span className="emote-label">叫小白</span>
            </button>
          </div>
        </div>

        <div className="bottom-right-meta">
          <div className="status-chip">Drag to Orbit · Scroll to Zoom · Click Objects</div>
        </div>
      </footer>

      {/* CUSTOM .GLB LOADER MODAL */}
      {showGlbModal && (
        <div className="modal-backdrop" onClick={() => setShowGlbModal(false)}>
          <div className="modal-card" onClick={(e) => e.stopPropagation()}>
            <div className="modal-header">
              <h2 className="modal-title">Import Custom House .GLB</h2>
              <button
                className="modal-close"
                onClick={() => setShowGlbModal(false)}
                aria-label="Close modal"
              >
                <X size={16} />
              </button>
            </div>
            <p className="modal-body">
              By default, this app loads our custom Blender-built <strong>Nohara House</strong>{' '}
              (<code>public/models/nohara-house.glb</code>) with cutaway floors, interactive TV,
              sliding doors, and Shiro. You can also preview any local <code>.glb</code> model
              (e.g. exported from Blender or downloaded from Sketchfab) right here and walk
              Shin-chan around it!
            </p>
            <input
              ref={fileInputRef}
              type="file"
              accept=".glb,.gltf"
              style={{ display: 'none' }}
              onChange={(e) => {
                const file = e.target.files?.[0];
                if (file) {
                  onUploadCustomGlb(file);
                  setShowGlbModal(false);
                }
              }}
            />
            <div className="upload-zone" onClick={() => fileInputRef.current?.click()}>
              <Upload size={22} />
              <span>Click to choose a .glb file from your computer</span>
            </div>
            <div className="modal-actions">
              {isCustomModel && (
                <button
                  className="btn-secondary"
                  onClick={() => {
                    onResetDefaultGlb();
                    setShowGlbModal(false);
                  }}
                >
                  Restore Blender Nohara House
                </button>
              )}
              <button className="btn-primary" onClick={() => setShowGlbModal(false)}>
                Done
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
