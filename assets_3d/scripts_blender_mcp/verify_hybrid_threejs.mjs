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
  for (const req of ['Morph_Slim', 'Morph_BodyFat', 'Morph_MuscleMass']) {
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
    const physicsStats = {};
    const sampledPositions = {};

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
      let prevElbL = null;
      let prevElbR = null;
      let prevKneeL = null;
      let prevKneeR = null;
      const posMatrix = [];

      restoreRest(male);
      equipRoot.scale.setScalar(1.0);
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

    // 3. Biomechanical Physics Gate assertions
    const clipErrors = [];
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
