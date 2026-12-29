export type CutawayMode = 'full' | 'floor2' | 'floor1';
export type CameraMode = 'follow' | 'orbit' | 'pov';
export type TimeOfDay = 'morning' | 'sunset' | 'night';
export type VisualStyle = 'toon' | 'stylized';
export type ShinchanEmote = 'none' | 'beam' | 'butt' | 'chocobi' | 'callShiro';

export type RoomId =
  | 'yard'
  | 'living'
  | 'kitchen'
  | 'bedroom'
  | 'hallway'
  | 'bathroom'
  | 'study'
  | 'balcony';

export type InteractableId =
  | 'tv'
  | 'doorEntrance'
  | 'doorEngawa'
  | 'closet'
  | 'fridge'
  | 'shiro'
  | 'car';

export interface WorldInteractions {
  tvOn: boolean;
  doorEntranceOpen: boolean;
  doorEngawaOpen: boolean;
  closetOpen: boolean;
  fridgeOpen: boolean;
  shiroTrickStartedAt: number | null;
  carHonkUntil: number;
}

export interface RoomPreset {
  id: RoomId;
  label: string;
  zhLabel: string;
  floor: 1 | 2;
  shinchanPos: [number, number, number];
  cameraPos: [number, number, number];
  cameraTarget: [number, number, number];
  recommendedCutaway: CutawayMode;
}

export interface InteractableSpot {
  id: InteractableId;
  label: string;
  zhLabel: string;
  position: [number, number, number];
  radius: number;
}

export const ROOM_PRESETS: RoomPreset[] = [
  {
    id: 'yard',
    label: 'Front Yard',
    zhLabel: '前院',
    floor: 1,
    shinchanPos: [-2.62, 0.035, 3.4],
    cameraPos: [-2.42, 0.84, 5.68],
    cameraTarget: [-2.95, 0.55, 3.4],
    recommendedCutaway: 'full',
  },
  {
    id: 'living',
    label: 'Living Room',
    zhLabel: '客厅 · 暖桌',
    floor: 1,
    shinchanPos: [-2.0, 0.25, 0.85],
    cameraPos: [-2.2, 8.6, 5.2],
    cameraTarget: [-2.9, 0.65, -0.1],
    recommendedCutaway: 'floor1',
  },
  {
    id: 'kitchen',
    label: 'Kitchen',
    zhLabel: '厨房与餐厅',
    floor: 1,
    shinchanPos: [0.45, 0.25, -2.5],
    cameraPos: [0.8, 8.5, 2.5],
    cameraTarget: [0.0, 0.75, -3.2],
    recommendedCutaway: 'floor1',
  },
  {
    id: 'bedroom',
    label: 'Tatami Room',
    zhLabel: '和室卧室',
    floor: 1,
    shinchanPos: [-2.6, 0.25, -2.3],
    cameraPos: [-3.1, 8.6, 2.4],
    cameraTarget: [-3.6, 0.7, -3.1],
    recommendedCutaway: 'floor1',
  },
  {
    id: 'hallway',
    label: 'Entrance Hall',
    zhLabel: '玄关与楼梯',
    floor: 1,
    shinchanPos: [0.85, 0.25, 0.55],
    cameraPos: [1.5, 8.2, 5.8],
    cameraTarget: [1.0, 0.85, -0.3],
    recommendedCutaway: 'floor1',
  },
  {
    id: 'bathroom',
    label: 'Ofuro Bath',
    zhLabel: '浴室与洗手间',
    floor: 1,
    shinchanPos: [3.2, 0.25, -2.0],
    cameraPos: [6.8, 8.8, 2.8],
    cameraTarget: [3.9, 0.75, -2.3],
    recommendedCutaway: 'floor1',
  },
  {
    id: 'study',
    label: "Hiroshi's Study",
    zhLabel: '广志书房',
    floor: 2,
    shinchanPos: [-1.8, 2.86, -1.5],
    cameraPos: [-1.8, 11.0, 4.4],
    cameraTarget: [-1.8, 3.3, -1.9],
    recommendedCutaway: 'floor2',
  },
  {
    id: 'balcony',
    label: '2F Balcony',
    zhLabel: '阳台',
    floor: 2,
    shinchanPos: [0.6, 2.86, 0.65],
    cameraPos: [0.8, 8.8, 7.6],
    cameraTarget: [0.6, 3.3, 0.2],
    recommendedCutaway: 'floor2',
  },
];

export const SHIRO_POS: [number, number, number] = [-3.21, 0.035, 3.4];

export const INTERACTABLES: InteractableSpot[] = [
  {
    id: 'tv',
    label: 'Action Kamen TV',
    zhLabel: '开关电视',
    position: [-4.6, 0.25, -0.15],
    radius: 2.1,
  },
  {
    id: 'doorEngawa',
    label: 'Engawa Glass Doors',
    zhLabel: '拉玻璃门',
    position: [-2.85, 0.25, 1.5],
    radius: 2.1,
  },
  {
    id: 'doorEntrance',
    label: 'Front Door',
    zhLabel: '推拉大门',
    position: [1.05, 0.25, 1.5],
    radius: 1.85,
  },
  {
    id: 'closet',
    label: 'Stuffed Closet',
    zhLabel: '推拉壁橱',
    position: [-4.45, 0.25, -3.65],
    radius: 1.9,
  },
  {
    id: 'fridge',
    label: 'Kitchen Fridge',
    zhLabel: '开关冰箱',
    position: [1.55, 0.25, -3.55],
    radius: 1.75,
  },
  {
    id: 'shiro',
    label: 'Shiro (Cotton Candy!)',
    zhLabel: '变棉花糖',
    position: SHIRO_POS,
    radius: 2.2,
  },
  {
    id: 'car',
    label: "Hiroshi's Car",
    zhLabel: '按喇叭',
    position: [4.65, 0.06, 3.25],
    radius: 2.5,
  },
];

export function detectRoom(x: number, y: number, z: number): RoomPreset {
  if (y > 2.2) {
    if (z > 0.1) return ROOM_PRESETS.find((r) => r.id === 'balcony')!;
    return ROOM_PRESETS.find((r) => r.id === 'study')!;
  }
  if (z > 1.55 || x < -5.65 || x > 5.45 || z < -4.55) {
    return ROOM_PRESETS.find((r) => r.id === 'yard')!;
  }
  if (x > 2.2) {
    return ROOM_PRESETS.find((r) => r.id === 'bathroom')!;
  }
  if (z < -1.6) {
    if (x < -1.8) return ROOM_PRESETS.find((r) => r.id === 'bedroom')!;
    return ROOM_PRESETS.find((r) => r.id === 'kitchen')!;
  }
  if (x < -0.2) {
    return ROOM_PRESETS.find((r) => r.id === 'living')!;
  }
  return ROOM_PRESETS.find((r) => r.id === 'hallway')!;
}
