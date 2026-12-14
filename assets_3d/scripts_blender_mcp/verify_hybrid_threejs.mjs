// [OWNER: M2] Node.js verification script using bundled Three.js 0.170.0 + GLTFLoader.js
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

if (typeof globalThis.self === 'undefined') {
  globalThis.self = globalThis;
}

const THREE = await import('../../mobile/assets/3d_viewer/three.module.min.js');
const { GLTFLoader } = await import('../../mobile/assets/3d_viewer/GLTFLoader.js');

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const REPO_ROOT = path.resolve(__dirname, '..', '..');
const BUNDLED_DIR = path.join(REPO_ROOT, 'mobile', 'assets', '3d_bundled');
const CLIPS_DIR = path.join(BUNDLED_DIR, 'clips');

const FEMALE_SCALE = 1.66 / 1.78;
const REQUIRED_MUSCLE_MATS = [
  'Mat_Muscle_Chest',
  'Mat_Muscle_Shoulders',
  'Mat_Muscle_Biceps',
  'Mat_Muscle_Triceps',
  'Mat_Muscle_Back_Lats',
  'Mat_Muscle_Traps',
  'Mat_Muscle_Abs_Core',
  'Mat_Muscle_Glutes',
  'Mat_Muscle_Quads',
  'Mat_Muscle_Hamstrings',
  'Mat_Muscle_Calves',
];
const REQUIRED_BONES = [
  'Root', 'Pelvis', 'Spine_01', 'Spine_02', 'Spine_03',
  'Clavicle_L', 'UpperArm_L', 'Forearm_L', 'Hand_L',
  'Clavicle_R', 'UpperArm_R', 'Forearm_R', 'Hand_R',
  'Neck', 'Head',
  'Thigh_L', 'Calf_L', 'Foot_L',
  'Thigh_R', 'Calf_R', 'Foot_R',
];
const REQUIRED_BONE_SET = new Set(REQUIRED_BONES);

const loader = new GLTFLoader();

function parseGlbBuffer(filePath) {
  const buf = fs.readFileSync(filePath);
  const ab = buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength);
  return new Promise((resolve, reject) => {
    loader.parse(ab, '', resolve, reject);
  });
}

function inspectMannequin(gltf, label) {
  const bones = new Map();
  const restTransforms = new Map();
  const muscleMats = new Set();
  const morphNames = new Set();

  gltf.scene.traverse((obj) => {
    if (obj.isMesh) {
      const mats = Array.isArray(obj.material) ? obj.material : [obj.material];
      for (const m of mats) {
        if (m && m.name && m.name.startsWith('Mat_Muscle_')) {
          muscleMats.add(m.name);
        }
      }
      const dict = obj.morphTargetDictionary || {};
      for (const k of Object.keys(dict)) morphNames.add(k);
    }
    if (REQUIRED_BONE_SET.has(obj.name) && !bones.has(obj.name)) {
      bones.set(obj.name, obj);
      restTransforms.set(obj, {
        pos: obj.position.clone(),
        quat: obj.quaternion.clone(),
        scale: obj.scale.clone(),
      });
    }
  });

  for (const req of REQUIRED_MUSCLE_MATS) {
    if (!muscleMats.has(req)) {
      throw new Error(`${label} thieu material ${req}`);
    }
  }
  for (const req of ['Morph_Slim', 'Morph_BodyFat', 'Morph_MuscleMass', 'Morph_HandGrip']) {
    if (!morphNames.has(req)) {
      throw new Error(`${label} thieu morph target ${req}`);
    }
  }
  for (const req of REQUIRED_BONES) {
    if (!bones.has(req)) {
      throw new Error(`${label} thieu bone ${req}`);
    }
  }

  return { root: gltf.scene, bones, restTransforms };
}

function restoreRest(mannequin) {
  for (const [obj, tr] of mannequin.restTransforms.entries()) {
    obj.position.copy(tr.pos);
    obj.quaternion.copy(tr.quat);
    obj.scale.copy(tr.scale);
  }
  mannequin.root.updateMatrixWorld(true);
}

function retargetClip(sourceClip, bonesByName, posScale) {
  const tracks = [];
  for (const track of sourceClip.tracks) {
    const dotIdx = track.name.lastIndexOf('.');
    const nodeName = dotIdx >= 0 ? track.name.slice(0, dotIdx) : track.name;
    const prop = dotIdx >= 0 ? track.name.slice(dotIdx + 1) : '';
    if (!bonesByName.has(nodeName)) continue;

    const cloned = track.clone();
    if (prop === 'position' && Math.abs(posScale - 1.0) > 1e-6) {
      const vals = cloned.values;
      for (let i = 0; i < vals.length; i++) vals[i] *= posScale;
    }
    tracks.push(cloned);
  }
  return new THREE.AnimationClip(sourceClip.name, sourceClip.duration, tracks);
}

function assertFiniteMatrix(mat4, ctx) {
  for (let i = 0; i < 16; i++) {
    if (!Number.isFinite(mat4.elements[i])) {
      throw new Error(`${ctx}: non-finite matrix element`);
    }
  }
}

function jointAngleDeg(a, b, c) {
  const v1 = new THREE.Vector3().subVectors(a, b);
  const v2 = new THREE.Vector3().subVectors(c, b);
  const len1 = v1.length();
  const len2 = v2.length();
  if (len1 < 1e-5 || len2 < 1e-5) return 180.0;
  v1.divideScalar(len1);
  v2.divideScalar(len2);
  const dot = Math.max(-1.0, Math.min(1.0, v1.dot(v2)));
  return (Math.acos(dot) * 180.0) / Math.PI;
}

const BICEP_CURL_CODES = new Set([
  'BARBELL_BICEP_CURL',
  'CABLE_BICEP_CURL',
  'DUMBBELL_HAMMER_CURL',
  'INCLINE_DUMBBELL_CURL',
]);

const SINGLE_ARM_RIGHT_GRIP_CODES = new Set([
  'CONCENTRATION_CURL',
  'ONE_ARM_DUMBBELL_ROW',
]);

const OVERHEAD_BEHIND_HEAD_CODES = new Set([
  'OVERHEAD_DUMBBELL_TRICEP_EXT',
  'CABLE_OVERHEAD_TRICEP_EXT',
]);

function getBoneAxes(b) {
  const m = new THREE.Matrix3().setFromMatrix4(b.matrixWorld);
  return {
    pos: new THREE.Vector3().setFromMatrixPosition(b.matrixWorld),
    x: new THREE.Vector3(1, 0, 0).applyMatrix3(m).normalize(),
    y: new THREE.Vector3(0, 1, 0).applyMatrix3(m).normalize(),
    z: new THREE.Vector3(0, 0, 1).applyMatrix3(m).normalize(),
  };
}

function projAngleDeg(v1, v2, axis) {
  const p1 = v1.clone().addScaledVector(axis, -v1.dot(axis));
  const p2 = v2.clone().addScaledVector(axis, -v2.dot(axis));
  if (p1.length() < 1e-4 || p2.length() < 1e-4) return 0;
  p1.normalize();
  p2.normalize();
  return (Math.acos(Math.max(-1, Math.min(1, p1.dot(p2)))) * 180.0) / Math.PI;
}

function transportedTwistDeg(ay, az, by, bz) {
  const q = new THREE.Quaternion().setFromUnitVectors(ay, by);
  const azTr = az.clone().applyQuaternion(q);
  return projAngleDeg(azTr, bz, by);
}

function segTriHit(p0, p1, a, b, c) {
  const dir = p1.clone().sub(p0);
  const len = dir.length();
  if (len < 1e-5) return false;
  dir.divideScalar(len);
  const e1 = b.clone().sub(a);
  const e2 = c.clone().sub(a);
  const h = dir.clone().cross(e2);
  const det = e1.dot(h);
  if (Math.abs(det) < 1e-7) return false;
  const f = 1.0 / det;
  const s = p0.clone().sub(a);
  const u = f * s.dot(h);
  if (u < 0 || u > 1) return false;
  const q = s.clone().cross(e1);
  const v = f * dir.dot(q);
  if (v < 0 || u + v > 1) return false;
  const t = f * e2.dot(q);
  return t > 0.03 && t < len - 0.03;
}

function extractEquipTris(equipRoot, excludeSubstrs) {
  const tris = [];
  const vA = new THREE.Vector3();
  const vB = new THREE.Vector3();
  const vC = new THREE.Vector3();
  equipRoot.traverse((o) => {
    if (!o.isMesh) return;
    const name = o.name || '';
    if (excludeSubstrs.some((sub) => name.includes(sub))) return;
    const g = o.geometry;
    const pos = g.attributes.position;
    if (!pos) return;
    const idx = g.index;
    const mw = o.matrixWorld;
    const triCount = idx ? idx.count / 3 : pos.count / 3;
    for (let i = 0; i < triCount; i++) {
      const i0 = idx ? idx.getX(i * 3) : i * 3;
      const i1 = idx ? idx.getX(i * 3 + 1) : i * 3 + 1;
      const i2 = idx ? idx.getX(i * 3 + 2) : i * 3 + 2;
      vA.fromBufferAttribute(pos, i0).applyMatrix4(mw);
      vB.fromBufferAttribute(pos, i1).applyMatrix4(mw);
      vC.fromBufferAttribute(pos, i2).applyMatrix4(mw);
      tris.push([vA.clone(), vB.clone(), vC.clone(), name]);
    }
  });
  return tris;
}

const _triObj = new THREE.Triangle();
const _closestPt = new THREE.Vector3();
function minDistToTris(pt, tris) {
  let best = 999;
  for (const [a, b, c] of tris) {
    _triObj.set(a, b, c);
    _triObj.closestPointToPoint(pt, _closestPt);
    const d = pt.distanceTo(_closestPt);
    if (d < best) best = d;
  }
  return best;
}

async function main() {
  const manifestPath = path.join(REPO_ROOT, 'assets_3d', 'exported_glb', 'assets_manifest.json');
  const manifest = JSON.parse(fs.readFileSync(manifestPath, 'utf-8'));
  if (manifest.total_exercises !== 100) {
    throw new Error(`Manifest total_exercises expected 100, got ${manifest.total_exercises}`);
  }

  const maleGltf = await parseGlbBuffer(path.join(BUNDLED_DIR, 'base_mannequin.glb'));
  const femaleGltf = await parseGlbBuffer(path.join(BUNDLED_DIR, 'base_mannequin_female.glb'));
  const male = inspectMannequin(maleGltf, 'base_mannequin.glb');
  const female = inspectMannequin(femaleGltf, 'base_mannequin_female.glb');
  console.log('[MANNEQUINS OK] Male & Female verified (11 muscles, 3 morphs, 21 bones)');

  const clipFiles = fs.readdirSync(CLIPS_DIR).filter((f) => f.endsWith('.glb')).sort();
  if (clipFiles.length !== 100) {
    throw new Error(`Expected 100 clips, found ${clipFiles.length}`);
  }

  let passCount = 0;
  const failures = [];

  for (const fname of clipFiles) {
    const code = fname.replace(/\.glb$/i, '').toUpperCase();
    const clipGltf = await parseGlbBuffer(path.join(CLIPS_DIR, fname));
    const equipRoot = clipGltf.scene;
    const equipMeshes = [];
    equipRoot.traverse((obj) => {
      if (obj.isMesh) {
        if (obj.name.startsWith('Mesh_Muscle_') || obj.name.startsWith('Body_')) {
          throw new Error(`${fname}: van con human mesh '${obj.name}'`);
        }
        equipMeshes.push(obj);
      }
    });

    const clipsByName = new Map((clipGltf.animations || []).map((c) => [c.name, c]));
    const handGripMeta = clipGltf.scene?.userData?.hand_grip;
    const physicsStats = {};
    const sampledPositions = {};
    const geomErrors = [];
    if (typeof handGripMeta !== 'number' || handGripMeta < 0 || handGripMeta > 1) {
      geomErrors.push(`missing/invalid scene.userData.hand_grip=${handGripMeta}`);
    }

    for (const clipName of ['Anim_GoodForm', 'Anim_BadForm']) {
      const sourceClip = clipsByName.get(clipName);
      if (!sourceClip || !(sourceClip.duration > 0.5)) {
        throw new Error(`${fname}: missing or short clip ${clipName} (dur=${sourceClip?.duration})`);
      }

      // 1. Male (scale = 1.0) — 50 evenly spaced samples for Biomechanical Physics Gate + sync anchors
      const NUM_SAMPLES = 50;
      const maleHandPos = [];
      const maleEquipCenters = [];
      const syncIndices = [0, 24, 49];

      let maxElbowStep = 0;
      let maxKneeStep = 0;
      let minElbow = 180;
      let minKnee = 180;
      let maxFootY = -Infinity;
      let minFootY = Infinity;
      let minPelvisY = Infinity;
      let maxPelvisY = -Infinity;
      let minSpine03Y = Infinity;
      let maxSpine03Y = -Infinity;
      let maxShTwist = 0;
      let maxClavRoll = 0;
      let minElbDot = 1;
      let maxElbTwist = 0;
      let maxWrTwist = 0;
      let maxKneeDot = -1;
      let minHeadY = Infinity;
      let minElbY = Infinity;
      let pierceHit = null;
      let maxGripGap = 0;
      let prevElbL = null;
      let prevElbR = null;
      let prevKneeL = null;
      let prevKneeR = null;
      const posMatrix = [];

      restoreRest(male);
      equipRoot.scale.setScalar(1.0);
      male.root.updateMatrixWorld(true);
      const sp3RestM4 = male.bones.get('Spine_03').matrixWorld.clone();
      const sp3RestInv = sp3RestM4.clone().invert();
      const clavRestRel = {
        L: sp3RestInv.clone().multiply(male.bones.get('Clavicle_L').matrixWorld),
        R: sp3RestInv.clone().multiply(male.bones.get('Clavicle_R').matrixWorld),
      };
      const mClipMale = retargetClip(sourceClip, male.bones, 1.0);
      const mMixerMale = new THREE.AnimationMixer(male.root);
      const eMixerMale = new THREE.AnimationMixer(equipRoot);
      const mActMale = mMixerMale.clipAction(mClipMale);
      const eActMale = eMixerMale.clipAction(sourceClip);
      mActMale.play();
      eActMale.play();

      const syncIdxSet = new Set(syncIndices);
      for (let i = 0; i < NUM_SAMPLES; i++) {
        const t = (i / (NUM_SAMPLES - 1)) * sourceClip.duration;
        mActMale.time = t;
        eActMale.time = t;
        mMixerMale.update(0);
        eMixerMale.update(0);
        male.root.updateMatrixWorld(true);
        equipRoot.updateMatrixWorld(true);

        const frameBones = new Map();
        for (const bName of REQUIRED_BONES) {
          const b = male.bones.get(bName);
          assertFiniteMatrix(b.matrixWorld, `${fname}/${clipName}/male/${bName}`);
          const wp = new THREE.Vector3();
          b.getWorldPosition(wp);
          frameBones.set(bName, wp);
        }
        posMatrix.push(frameBones);

        const elbL = jointAngleDeg(frameBones.get('UpperArm_L'), frameBones.get('Forearm_L'), frameBones.get('Hand_L'));
        const elbR = jointAngleDeg(frameBones.get('UpperArm_R'), frameBones.get('Forearm_R'), frameBones.get('Hand_R'));
        const kneeL = jointAngleDeg(frameBones.get('Thigh_L'), frameBones.get('Calf_L'), frameBones.get('Foot_L'));
        const kneeR = jointAngleDeg(frameBones.get('Thigh_R'), frameBones.get('Calf_R'), frameBones.get('Foot_R'));

        minElbow = Math.min(minElbow, elbL, elbR);
        minKnee = Math.min(minKnee, kneeL, kneeR);
        if (prevElbL !== null) {
          maxElbowStep = Math.max(maxElbowStep, Math.abs(elbL - prevElbL), Math.abs(elbR - prevElbR));
          maxKneeStep = Math.max(maxKneeStep, Math.abs(kneeL - prevKneeL), Math.abs(kneeR - prevKneeR));
        }
        prevElbL = elbL;
        prevElbR = elbR;
        prevKneeL = kneeL;
        prevKneeR = kneeR;

        const flY = frameBones.get('Foot_L').y;
        const frY = frameBones.get('Foot_R').y;
        minFootY = Math.min(minFootY, flY, frY);
        maxFootY = Math.max(maxFootY, flY, frY);
        const py = frameBones.get('Pelvis').y;
        const s3y = frameBones.get('Spine_03').y;
        minPelvisY = Math.min(minPelvisY, py);
        maxPelvisY = Math.max(maxPelvisY, py);
        minSpine03Y = Math.min(minSpine03Y, s3y);
        maxSpine03Y = Math.max(maxSpine03Y, s3y);

        const hdY = frameBones.get('Head').y;
        minHeadY = Math.min(minHeadY, hdY);
        minElbY = Math.min(minElbY, frameBones.get('Forearm_L').y, frameBones.get('Forearm_R').y);

        const sp3Cur = male.bones.get('Spine_03').matrixWorld;
        for (const s of ['L', 'R']) {
          const cl = getBoneAxes(male.bones.get('Clavicle_' + s));
          const expM = sp3Cur.clone().multiply(clavRestRel[s]);
          const expC = new THREE.Matrix3().setFromMatrix4(expM);
          const ey = new THREE.Vector3(0, 1, 0).applyMatrix3(expC).normalize();
          const ez = new THREE.Vector3(0, 0, 1).applyMatrix3(expC).normalize();
          maxClavRoll = Math.max(maxClavRoll, transportedTwistDeg(ey, ez, cl.y, cl.z));
          const ua = getBoneAxes(male.bones.get('UpperArm_' + s));
          const fa = getBoneAxes(male.bones.get('Forearm_' + s));
          const ha = getBoneAxes(male.bones.get('Hand_' + s));
          maxShTwist = Math.max(maxShTwist, transportedTwistDeg(cl.y, cl.z, ua.y, ua.z));
          maxElbTwist = Math.max(maxElbTwist, transportedTwistDeg(ua.y, ua.z, fa.y, fa.z));
          maxWrTwist = Math.max(maxWrTwist, transportedTwistDeg(fa.y, fa.z, ha.y, ha.z));
          const eAng = jointAngleDeg(ua.pos, fa.pos, ha.pos);
          if (eAng < 145.0) {
            const crease = ua.pos.clone().sub(fa.pos).normalize().add(ha.pos.clone().sub(fa.pos).normalize()).normalize();
            minElbDot = Math.min(minElbDot, ua.z.dot(crease));
          }
          const th = getBoneAxes(male.bones.get('Thigh_' + s));
          const ca = getBoneAxes(male.bones.get('Calf_' + s));
          const fo = getBoneAxes(male.bones.get('Foot_' + s));
          const kAng = jointAngleDeg(th.pos, ca.pos, fo.pos);
          if (kAng < 145.0) {
            const kCrease = th.pos.clone().sub(ca.pos).normalize().add(fo.pos.clone().sub(ca.pos).normalize()).normalize();
            maxKneeDot = Math.max(maxKneeDot, th.x.dot(kCrease));
          }
        }

        if (syncIdxSet.has(i) && equipMeshes.length > 0) {
          const pierceTris = extractEquipTris(equipRoot, ['Mat', 'Wall', 'Band', 'AnkleStrap']);
          if (pierceTris.length > 0 && !pierceHit) {
            const segs = [
              ['Spine', frameBones.get('Pelvis'), frameBones.get('Spine_03')],
              ['UpperArm_L', frameBones.get('UpperArm_L'), frameBones.get('Forearm_L')],
              ['UpperArm_R', frameBones.get('UpperArm_R'), frameBones.get('Forearm_R')],
              ['Forearm_L', frameBones.get('Forearm_L'), frameBones.get('Hand_L')],
              ['Forearm_R', frameBones.get('Forearm_R'), frameBones.get('Hand_R')],
              ['Thigh_L', frameBones.get('Thigh_L'), frameBones.get('Calf_L')],
              ['Thigh_R', frameBones.get('Thigh_R'), frameBones.get('Calf_R')],
              ['Calf_L', frameBones.get('Calf_L'), frameBones.get('Foot_L')],
              ['Calf_R', frameBones.get('Calf_R'), frameBones.get('Foot_R')],
            ];
            for (const [sn, p0, p1] of segs) {
              for (const [a, b, c, en] of pierceTris) {
                if (segTriHit(p0, p1, a, b, c)) {
                  pierceHit = `${sn}x${en}`;
                  break;
                }
              }
              if (pierceHit) break;
            }
          }
          if (clipName === 'Anim_GoodForm' && handGripMeta === 1.0 && code !== 'DRAGON_FLAG' && code !== 'CABLE_GLUTE_KICKBACK') {
            const gripTris = extractEquipTris(equipRoot, ['Mat', 'Wall']);
            if (gripTris.length > 0) {
              const sides = SINGLE_ARM_RIGHT_GRIP_CODES.has(code) ? ['R'] : ['L', 'R'];
              for (const s of sides) {
                const ha = getBoneAxes(male.bones.get('Hand_' + s));
                const palm = ha.pos.clone().addScaledVector(ha.y, 0.052);
                maxGripGap = Math.max(maxGripGap, minDistToTris(palm, gripTris));
              }
            }
          }
        }

        if (syncIdxSet.has(i)) {
          maleHandPos.push(frameBones.get('Hand_L').clone());
          if (equipMeshes.length > 0) {
            const eqBox = new THREE.Box3().setFromObject(equipRoot);
            if (eqBox.isEmpty()) throw new Error(`${fname}/${clipName}/male: empty equip Box3`);
            const eqCenter = new THREE.Vector3();
            eqBox.getCenter(eqCenter);
            if (!Number.isFinite(eqCenter.length())) {
              throw new Error(`${fname}/${clipName}/male: non-finite equip center`);
            }
            maleEquipCenters.push(eqCenter);
          }
        }
      }
      mMixerMale.uncacheRoot(male.root);
      eMixerMale.uncacheRoot(equipRoot);

      sampledPositions[clipName] = posMatrix;
      physicsStats[clipName] = {
        maxElbowStep,
        maxKneeStep,
        minElbow,
        minKnee,
        minFootY,
        maxFootY,
        footYRange: maxFootY - minFootY,
        pelvisRange: maxPelvisY - minPelvisY,
        spine03Range: maxSpine03Y - minSpine03Y,
        maxShTwist,
        maxClavRoll,
        minElbDot,
        maxElbTwist,
        maxWrTwist,
        maxKneeDot,
        minHeadY,
        minElbY,
        pierceHit,
        maxGripGap,
      };

      // 2. Female (scale = 1.66 / 1.78)
      restoreRest(female);
      equipRoot.scale.setScalar(FEMALE_SCALE);
      const mClipFemale = retargetClip(sourceClip, female.bones, FEMALE_SCALE);
      const mMixerFemale = new THREE.AnimationMixer(female.root);
      const eMixerFemale = new THREE.AnimationMixer(equipRoot);
      const mActFemale = mMixerFemale.clipAction(mClipFemale);
      const eActFemale = eMixerFemale.clipAction(sourceClip);
      mActFemale.play();
      eActFemale.play();

      for (let sIdx = 0; sIdx < syncIndices.length; sIdx++) {
        const i = syncIndices[sIdx];
        const t = (i / (NUM_SAMPLES - 1)) * sourceClip.duration;
        mActFemale.time = t;
        eActFemale.time = t;
        mMixerFemale.update(0);
        eMixerFemale.update(0);
        female.root.updateMatrixWorld(true);
        equipRoot.updateMatrixWorld(true);

        for (const bName of REQUIRED_BONES) {
          assertFiniteMatrix(female.bones.get(bName).matrixWorld, `${fname}/${clipName}/female/${bName}`);
        }
        const hlFemale = new THREE.Vector3();
        female.bones.get('Hand_L').getWorldPosition(hlFemale);
        const expectedHand = maleHandPos[sIdx].clone().multiplyScalar(FEMALE_SCALE);
        const handErr = hlFemale.distanceTo(expectedHand);
        if (handErr > 1e-3) {
          throw new Error(`${fname}/${clipName}: Female Hand_L mismatch ${handErr}`);
        }

        if (equipMeshes.length > 0) {
          const eqBoxFemale = new THREE.Box3().setFromObject(equipRoot);
          const eqCenterFemale = new THREE.Vector3();
          eqBoxFemale.getCenter(eqCenterFemale);
          const expectedEq = maleEquipCenters[sIdx].clone().multiplyScalar(FEMALE_SCALE);
          const eqErr = eqCenterFemale.distanceTo(expectedEq);
          if (eqErr > 1e-3) {
            throw new Error(`${fname}/${clipName}: Female equip mismatch ${eqErr}`);
          }
        }
      }
      mMixerFemale.uncacheRoot(female.root);
      eMixerFemale.uncacheRoot(equipRoot);
    }

    // 3. Biomechanical Physics & Anatomy Gates
    const clipErrors = [...geomErrors];
    for (const clipName of ['Anim_GoodForm', 'Anim_BadForm']) {
      const st = physicsStats[clipName];
      if (st.maxElbowStep > 28.0) {
        clipErrors.push(`${clipName}: C1 elbow jump ${st.maxElbowStep.toFixed(1)} deg > 28`);
      }
      if (st.maxKneeStep > 28.0) {
        clipErrors.push(`${clipName}: C1 knee jump ${st.maxKneeStep.toFixed(1)} deg > 28`);
      }
      if (st.minFootY < -0.06) {
        clipErrors.push(`${clipName}: floor penetration minFootY=${st.minFootY.toFixed(3)}m < -0.06`);
      }
      if (st.minElbow < 18.0) {
        clipErrors.push(`${clipName}: minElbow=${st.minElbow.toFixed(1)} deg < 18`);
      }
      if (st.minKnee < 22.0) {
        clipErrors.push(`${clipName}: minKnee=${st.minKnee.toFixed(1)} deg < 22`);
      }
      if (st.minElbDot < -0.08) {
        clipErrors.push(`${clipName}: ELB_FLIP minDot=${st.minElbDot.toFixed(2)} < -0.08`);
      }
      if (st.maxElbTwist > 85.0) {
        clipErrors.push(`${clipName}: ELB_TWIST=${st.maxElbTwist.toFixed(0)} deg > 85`);
      }
      if (st.maxWrTwist > 75.0) {
        clipErrors.push(`${clipName}: WR_TWIST=${st.maxWrTwist.toFixed(0)} deg > 75`);
      }
      if (!OVERHEAD_BEHIND_HEAD_CODES.has(code) && st.maxShTwist > 130.0) {
        clipErrors.push(`${clipName}: SH_TWIST=${st.maxShTwist.toFixed(0)} deg > 130`);
      }
      if (st.maxClavRoll > 24.0) {
        clipErrors.push(`${clipName}: CLAV_ROLL=${st.maxClavRoll.toFixed(1)} deg > 24`);
      }
      if (st.maxKneeDot > 0.12) {
        clipErrors.push(`${clipName}: KNEE_FLIP maxDot=${st.maxKneeDot.toFixed(2)} > 0.12`);
      }
      if (st.minElbY < 0.03) {
        clipErrors.push(`${clipName}: LOW_ELB minElbY=${st.minElbY.toFixed(3)}m < 0.03`);
      }
      if (st.minHeadY < 0.10) {
        clipErrors.push(`${clipName}: LOW_HEAD minHeadY=${st.minHeadY.toFixed(3)}m < 0.10`);
      }
      if (st.pierceHit) {
        clipErrors.push(`${clipName}: EQUIP_PIERCE=${st.pierceHit}`);
      }
      if (st.maxGripGap > 0.065) {
        clipErrors.push(`${clipName}: GRIP_GAP=${st.maxGripGap.toFixed(3)}m > 0.065`);
      }
    }

    let maxGoodBadDiff = 0;
    const goodPos = sampledPositions['Anim_GoodForm'];
    const badPos = sampledPositions['Anim_BadForm'];
    for (let i = 0; i < goodPos.length; i++) {
      for (const bName of REQUIRED_BONES) {
        const d = goodPos[i].get(bName).distanceTo(badPos[i].get(bName));
        if (d > maxGoodBadDiff) maxGoodBadDiff = d;
      }
    }
    if (maxGoodBadDiff < 0.025) {
      clipErrors.push(`Good vs Bad too close: maxDiff=${maxGoodBadDiff.toFixed(4)}m < 0.025m`);
    }

    // Specific regression gates for fixed 39 exercises
    if (code === 'PLANK' && physicsStats['Anim_BadForm'].pelvisRange > 0.09) {
      clipErrors.push(`PLANK BadForm pelvisRange=${physicsStats['Anim_BadForm'].pelvisRange.toFixed(3)}m > 0.09m`);
    }
    if (BICEP_CURL_CODES.has(code) && physicsStats['Anim_BadForm'].minElbow > 88.0) {
      clipErrors.push(`${code} BadForm minElbow=${physicsStats['Anim_BadForm'].minElbow.toFixed(1)} deg > 88 (elbow not curling)`);
    }
    if (code === 'ROMANIAN_DEADLIFT') {
      if (physicsStats['Anim_GoodForm'].minElbow < 145.0 || physicsStats['Anim_BadForm'].minElbow < 145.0) {
        clipErrors.push(
          `RDL straight-arm check failed: Good=${physicsStats['Anim_GoodForm'].minElbow.toFixed(1)}, Bad=${physicsStats['Anim_BadForm'].minElbow.toFixed(1)} < 145`,
        );
      }
    }
    if ((code === 'BARBELL_BENCH_PRESS' || code === 'CLOSE_GRIP_BENCH_PRESS') && physicsStats['Anim_BadForm'].spine03Range > 0.045) {
      clipErrors.push(`${code} BadForm Spine_03.y drift=${physicsStats['Anim_BadForm'].spine03Range.toFixed(3)}m > 0.045m`);
    }
    if (code === 'STANDING_CALF_RAISE') {
      const goodRange = physicsStats['Anim_GoodForm'].footYRange;
      const badRange = physicsStats['Anim_BadForm'].footYRange;
      if (physicsStats['Anim_GoodForm'].minFootY < 0.15 || physicsStats['Anim_BadForm'].minFootY < 0.15 || goodRange < badRange + 0.04) {
        clipErrors.push(`STANDING_CALF_RAISE ROM invalid: goodRange=${goodRange.toFixed(3)}m, badRange=${badRange.toFixed(3)}m`);
      }
    }

    if (clipErrors.length > 0) {
      failures.push({ code, errors: clipErrors, stats: physicsStats });
      console.log(`[FAIL] ${code}: ${clipErrors.join(' | ')}`);
    } else {
      passCount++;
      console.log(`[PASS ${passCount}/100] ${code} (equip=${equipMeshes.length}, diff=${maxGoodBadDiff.toFixed(3)}m)`);
    }
  }

  console.log(`\nSUMMARY: ${passCount}/100 PASSED, ${failures.length} FAILED`);
  if (failures.length > 0) {
    process.exit(1);
  }
  console.log('ALL 100/100 HYBRID CLIPS VERIFIED WITH THREE.JS 0.170.0 + BIOMECHANICAL PHYSICS GATE!');
}

main().catch((err) => {
  console.error('VERIFY FAILED:', err);
  process.exit(1);
});
