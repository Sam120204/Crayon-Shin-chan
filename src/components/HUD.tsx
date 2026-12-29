import { useEffect, useRef, useState, type MutableRefObject } from 'react';
import {
  ArrowBigUpDash, Camera, ChevronDown, ChevronLeft, ChevronRight, ChevronUp,
  CircleHelp, Hand, House, MapPin, Moon, SlidersHorizontal, Sun, Sunset, Upload, X,
} from 'lucide-react';
import { ActionSticker, HouseSticker } from './Stickers';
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

const actions = [
  ['beam', '动感光波'], ['butt', '屁屁舞'], ['chocobi', '吃巧克比'], ['callShiro', '叫小白'],
] as const;
const times = [['morning', '早晨', Sun], ['sunset', '黄昏', Sunset], ['night', '夜晚', Moon]] as const;
const directions = [
  ['up', '前进', ChevronUp], ['left', '向左', ChevronLeft],
  ['down', '后退', ChevronDown], ['right', '向右', ChevronRight],
] as const;

type Menu = 'rooms' | 'camera' | 'settings' | 'help';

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
  const [menu, setMenu] = useState<Menu | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);
  const toggle = (key: Menu) => setMenu(menu === key ? null : key);

  useEffect(() => {
    if (!menu) return;
    function close(event: KeyboardEvent) {
      if (event.key === 'Escape') setMenu(null);
    }
    function outside(event: PointerEvent) {
      if (event.target instanceof Element && !event.target.closest('.toolbar')) setMenu(null);
    }
    window.addEventListener('keydown', close);
    window.addEventListener('pointerdown', outside);
    return () => {
      window.removeEventListener('keydown', close);
      window.removeEventListener('pointerdown', outside);
    };
  }, [menu]);

  return (
    <div className="hud">
      <header className="toolbar">
        <button className="location raised" onClick={() => toggle('rooms')} aria-expanded={menu === 'rooms'} aria-label="切换房间">
          <HouseSticker />
          <span><b>{isCustomModel ? '自定义场景' : '野原家'}</b>
            <small><MapPin size={13} />{isCustomModel ? '本地模型' : currentRoom.zhLabel}</small>
          </span>
          <ChevronDown size={18} />
        </button>

        <div className="tools">
          <div className="times raised" role="group" aria-label="时间">
            {times.map(([id, label, Icon]) => (
              <button key={id} id={'btn-time-' + id} title={label} aria-label={label}
                aria-pressed={timeOfDay === id} onClick={() => onChangeTimeOfDay(id)}><Icon /></button>
            ))}
          </div>
          {([['camera', '视角', Camera], ['settings', '场景设置', SlidersHorizontal], ['help', '玩法说明', CircleHelp]] as const)
            .map(([key, label, Icon]) => <button key={key} className={'tool raised ' + key} onClick={() => toggle(key)}
              title={label} aria-label={label} aria-expanded={menu === key}><Icon /></button>)}
        </div>

        {menu && (
          <section className={'panel raised ' + menu}>
            <div className="panel-heading">
              <h2>{{ rooms: '想去哪里？', camera: '镜头与楼层', settings: '场景设置', help: '怎么玩？' }[menu]}</h2>
              <button aria-label="关闭" onClick={() => setMenu(null)}><X size={18} /></button>
            </div>
            {menu === 'rooms' && !isCustomModel && ([1, 2] as const).map(floor => (
              <div key={floor}>
                <h3>{floor === 1 ? '一楼' : '二楼'}</h3>
                <div className="choices rooms-list">
                  {ROOM_PRESETS.filter(room => room.floor === floor).map(room => (
                    <button key={room.id} id={'btn-room-' + room.id} aria-pressed={currentRoom.id === room.id}
                      onClick={() => { onSelectRoom(room); setMenu(null); }}>{room.zhLabel}</button>
                  ))}
                </div>
              </div>
            ))}
            {menu === 'camera' && <>
              <h3>视角</h3>
              <div className="choices">
                {([['follow', '跟随'], ['orbit', '全景'], ['pov', '越肩']] as const).map(([key, label]) => (
                  <button key={key} id={'btn-cam-' + key} aria-pressed={cameraMode === key}
                    onClick={() => { onChangeCameraMode(key); setMenu(null); }}>{label}</button>
                ))}
              </div>
              {!isCustomModel && <>
                <h3>显示楼层</h3>
                <div className="choices">
                  {([['full', '整栋'], ['floor1', '一楼'], ['floor2', '二楼']] as const).map(([key, label]) => (
                    <button key={key} aria-pressed={cutaway === key}
                      onClick={() => { onChangeCutaway(key); setMenu(null); }}>{label}</button>
                  ))}
                </div>
              </>}
            </>}
            {menu === 'settings' && <>
              <h3>画面风格</h3>
              <div className="choices">
                <button aria-pressed={visualStyle === 'toon'} onClick={() => onChangeVisualStyle('toon')}>动画描边</button>
                <button aria-pressed={visualStyle === 'stylized'} onClick={() => onChangeVisualStyle('stylized')}>柔光 3D</button>
              </div>
              <h3>本地模型</h3>
              <button className="import" id="btn-custom-glb" onClick={() => fileInputRef.current?.click()}>
                <Upload size={17} /> 导入 GLB 场景
              </button>
              <input hidden ref={fileInputRef} type="file" accept=".glb,.gltf" onChange={event => {
                const file = event.target.files?.[0];
                if (file) { onUploadCustomGlb(file); setMenu(null); }
              }} />
            </>}
            {(menu === 'rooms' || menu === 'settings') && isCustomModel &&
              <button className="import" onClick={() => { onResetDefaultGlb(); setMenu(null); }}><House size={16} /> 回到野原家</button>}
            {menu === 'help' && <dl>
              <dt>走动</dt><dd>点击地面或按 WASD</dd>
              <dt>跑步</dt><dd>移动时按住 Shift</dd>
              <dt>跳跃</dt><dd>空格键</dd>
              <dt>互动</dt><dd>点击物品或靠近后按 E</dd>
              <dt>动作</dt><dd>数字键 1 至 4</dd>
              <dt>镜头</dt><dd>拖动旋转，滚轮或双指缩放</dd>
              <dt>传送</dt><dd>点击左上角的小屋选房间</dd>
            </dl>}
          </section>
        )}
      </header>

      <footer className="controls">
        <div className="pad" role="group" aria-label="移动">
          {directions.map(([dir, label, Icon]) => (
            <button key={dir} id={'dpad-' + dir} aria-label={label}
              onPointerDown={event => {
                event.currentTarget.setPointerCapture(event.pointerId);
                virtualPadRef.current[dir] = true;
              }}
              onLostPointerCapture={() => { virtualPadRef.current[dir] = false; }}
              onPointerCancel={() => { virtualPadRef.current[dir] = false; }}>
              <Icon />
            </button>
          ))}
        </div>
        <div className="actions raised" role="group" aria-label="小新动作">
          {actions.map(([id, label], i) => (
            <button aria-label={label} id={'btn-emote-' + id} key={id} aria-pressed={activeEmote === id} onClick={() => onTriggerEmote(id)}>
              <kbd>{i + 1}</kbd><ActionSticker action={id} /><span>{label}</span>
            </button>
          ))}
        </div>
        <div className="play">
          <button className="jump raised" title="跳跃（空格）" onClick={() => { virtualPadRef.current.jump = true; }}>
            <ArrowBigUpDash />跳跃
          </button>
          {nearbyInteractable && !isCustomModel &&
            <button id="btn-context-interact" className="interact raised" onClick={onTriggerInteract}>
              <Hand /><span>{nearbyInteractable.zhLabel}</span><kbd>E</kbd>
            </button>}
        </div>
      </footer>
    </div>
  );
}
