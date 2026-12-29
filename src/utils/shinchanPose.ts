import { MathUtils, Object3D, Vector3, type Mesh } from 'three';

// The same drawing units and joint lengths as blender/build_shinchan.py.
const unit = 1 / 300;
const down = new Vector3(0, -1, 0);
const { lerp, smoothstep } = MathUtils;

export function bindShinchan(scene: Object3D) {
  const get = (name: string) => {
    const part = scene.getObjectByName(name);
    if (!part) throw new Error('Missing Shinchan joint: ' + name);
    return part;
  };
  const sides = (['L', 'R'] as const).map((side, i) => ({
    sign: i ? 1 : -1,
    shoulder: get('Arm_' + side), sleeve: get('Sleeve_' + side),
    elbow: get('Elbow_' + side), lower: get('SleeveLower_' + side), cuff: get('Ink_Cuff_' + side),
    hand: get('Hand_' + side), leg: get('Leg_' + side), knee: get('Knee_' + side),
    shoe: get('ShoeGrp_' + side),
    eyes: ['Eye_', 'Eye_Light_', 'Eye_Lid_'].map(prefix => get(prefix + side)),
    closedEye: get('Eye_Rest_' + side),
  }));
  return {
    sides, pelvis: get('Pelvis'), torso: get('Torso'), head: get('Head'),
    shirt: get('Shirt'), hem: get('Ink_Hem'),
    pointing: get('Pointing'), box: get('Chocobi'), biscuit: get('Biscuit'), lid: get('Lid'),
    mouths: [get('Mouth_Rim'), get('Mouth_Inside')] as Mesh[],
  };
}

type Side = ReturnType<typeof bindShinchan>['sides'][number];
type Point = [number, number, number];

// Targets are in torso coordinates. Only stretch the cloth, never the hands or cuffs' width.
function reach(side: Side, bend: Point, palm: Point, weight: number) {
  const { shoulder, sleeve, elbow, lower, cuff, hand, sign } = side;
  const upper = new Vector3(sign*13, -35, 3).lerp(new Vector3(...bend).sub(
    shoulder.position.clone().multiplyScalar(300)), weight);
  const fore = new Vector3(sign*5, -43, 6).lerp(new Vector3(...palm).sub(new Vector3(...bend)), weight);
  elbow.position.y = -upper.length()*unit;
  sleeve.scale.y = upper.length()/37;
  hand.position.y = -(fore.length()-12)*unit;
  lower.scale.y = cuff.scale.y = (fore.length()-12)/32;
  shoulder.quaternion.setFromUnitVectors(down, upper.normalize());
  elbow.quaternion.setFromUnitVectors(down, fore.normalize()).premultiply(shoulder.quaternion.clone().invert());
}

export function poseArms(side: Side, swing: number, spread: number, dance: number, wave: number,
  beam: number, fire: number, snack: number, scoop: number, bite: number) {
  const s = side.sign;
  if (dance > 0) {
    // The torso has folded forward. Its local -Z now points toward the sky.
    reach(side, [88*s, 62, -9], [s*(114+6*wave), 44, -53-8*s*wave], dance);
  } else if (beam > 0) {
    reach(side, [s*lerp(66,45,fire), 38, lerp(23,60,fire)],
      [s*lerp(47,23,fire), lerp(63,71,fire), lerp(60,109,fire)], beam);
  } else if (snack > 0) {
    if (s === 1) {
      reach(side, [77,39,34], [60,12,85], snack);
    } else {
      const x = -40+42*scoop-14*bite-12*Math.sin(Math.PI*bite);
      const y = 46-14*scoop+48*bite;
      const z = 77+14*scoop+21*bite+10*Math.sin(Math.PI*bite);
      reach(side, [-54+22*scoop, 33+16*bite, 50+15*bite], [x,y,z], snack);
    }
  } else {
    side.sleeve.scale.y = side.lower.scale.y = side.cuff.scale.y = 1;
    side.elbow.position.y = -37*unit;
    side.hand.position.y = -32*unit;
    side.shoulder.rotation.set(swing-.08, 0, spread+s*.35);
    side.elbow.rotation.set(-.06, 0, -s*.23);
  }
}

export function poseLeg(side: Side, stride: number, stance: number, sway: number, roll: number, height: number) {
  const { leg, knee, shoe, sign } = side;
  if (!stance) {
    leg.rotation.set(stride,0,0);
    knee.rotation.set(0,0,0);
    shoe.rotation.set(0,sign*.67,0);
    return;
  }
  // Two-link solve in the plane of the stance. Undo the pelvis roll before
  // solving, then counter-rotate the shoe so its sole stays on the ground.
  const dx = sign*(34+18*stance)-sway;
  const x = dx*Math.cos(roll)-height*Math.sin(roll)-sign*34;
  const y = height*Math.cos(roll)+dx*Math.sin(roll)-17;
  const d = Math.min(63, Math.hypot(x,y));
  const bend = Math.acos(Math.min(1,(d*d+30*30-33*33)/(60*d)));
  const upper = Math.atan2(x,y)+sign*bend;
  const lower = Math.atan2(x-30*Math.sin(upper),y-30*Math.cos(upper));
  leg.rotation.set(0,0,upper);
  knee.rotation.set(0,0,lower-upper);
  shoe.rotation.set(0,sign*(.67+.35*stance),-roll-lower,'ZYX');
}

export function poseSnack(rig: ReturnType<typeof bindShinchan>, time: number) {
  const ease = (a: number,b: number) => smoothstep(time,a,b);
  const snack = ease(0,.45)*(1-ease(4.4,4.9));
  const scoop = ease(.68,1.32)*(1-ease(2.66,3.26));
  const bite = ease(1.46,2.39)*(1-ease(2.6,3.16));
  const chewing = ease(2.4,2.63)*(1-ease(4,4.38));
  const { box, lid, biscuit } = rig;
  box.visible = snack > 0;
  box.scale.setScalar(snack);
  box.position.set(27*unit, (-36+31*snack)*unit, 91*unit);
  box.rotation.set(.06,-.12,-.06);
  lid.position.set(24.75*unit,42*unit,-14.29*unit);
  lid.rotation.set(-2.48*ease(.35,.78),-Math.PI/3,0,'YXZ');
  biscuit.visible = time > 1.46 && time < 2.62;
  biscuit.position.set((8-9*bite-12*Math.sin(Math.PI*bite))*unit,(38+50*bite+8*Math.sin(Math.PI*bite))*unit,(91+12*bite+18*Math.sin(Math.PI*bite))*unit);
  biscuit.rotation.z = .5-bite;
  biscuit.scale.setScalar(ease(1.44,1.65)*(1-ease(2.31,2.61)));
  for (const side of rig.sides) {
    const shut = chewing > .38;
    for (const eye of side.eyes) eye.visible = !shut;
    side.closedEye.visible = shut;
    side.closedEye.scale.setScalar(shut ? 1 : .001);
  }
  return { snack, scoop, bite, chewing };
}


export function animateMouth(mouths: Mesh[], closed: number, dt: number) {
  for (const mouth of mouths) {
    const weights = mouth.morphTargetInfluences;
    if (weights) weights[0] = MathUtils.damp(weights[0], MathUtils.clamp(closed,0,1), 23, dt);
  }
}
