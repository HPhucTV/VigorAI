# [OWNER: M2] 18 Bai tap Core (6) + Day Khang Luc (2) + Cardio/HIIT (10) (Hybrid glTF-Native + BadForm Chuan Y hoc The thao)
"""
18 bai tap moi:
  Core (6): AB_WHEEL_ROLLOUT, DEAD_BUG, BIRD_DOG, RUSSIAN_TWIST, BICYCLE_CRUNCH, DRAGON_FLAG
  Band (2): BAND_PULL_APART, BAND_PALLOF_PRESS
  Cardio/HIIT (10): BURPEE, MOUNTAIN_CLIMBER, JUMPING_JACK, HIGH_KNEES, JUMP_SQUAT, BOX_JUMP, SKATER_JUMP, JUMP_ROPE, BATTLE_ROPE_WAVE, BEAR_CRAWL
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

from mathutils import Vector  # type: ignore

_SCRIPT_DIR = str(Path(__file__).resolve().parent)
if _SCRIPT_DIR not in sys.path:
    sys.path.insert(0, _SCRIPT_DIR)

import build_mvp_exercises as mvp
import build_sprint2_exercises as s2
import hybrid_rig_core as hrc


# ---------------------------------------------------------------------------
# A. 6 BAI CORE STABILITY
# ---------------------------------------------------------------------------
def _pose_ab_wheel_rollout(arm_obj, frame: int, depth: float, bad_form: bool) -> None:
    s2._reset_pose(arm_obj)
    # Quy goi: ban chan o Y=0.60, Z=0.11; hong lui ve truoc trong tam voi 0.58m cua vai den banh xe Z=0.11
    wy = -0.26 - 0.42 * depth
    hip_y = 0.16 - 0.28 * depth
    hip_z = 0.46 - (0.21 if bad_form else 0.17) * depth
    s2._set_bone_world_head(arm_obj, "Pelvis", Vector((0.0, hip_y, hip_z)))

    if bad_form and depth > 0.1:
        s2._aim_bone_world(arm_obj, "Pelvis", Vector((0.0, -0.96, -0.24 * depth)).normalized(), Vector((1.0, 0.0, 0.0)))
        s2._aim_bone_world(arm_obj, "Spine_01", Vector((0.0, -0.99, 0.05)).normalized(), Vector((1.0, 0.0, 0.0)))
        s2._aim_bone_world(arm_obj, "Spine_02", Vector((0.0, -0.97, 0.22)).normalized(), Vector((1.0, 0.0, 0.0)))
        s2._aim_bone_world(arm_obj, "Spine_03", Vector((0.0, -0.95, 0.30)).normalized(), Vector((1.0, 0.0, 0.0)))
    else:
        pitch = math.radians(22.0 - 12.0 * depth)
        t_dir = Vector((0.0, -math.cos(pitch), math.sin(pitch))).normalized()
        for bname in ("Pelvis", "Spine_01", "Spine_02", "Spine_03"):
            s2._aim_bone_world(arm_obj, bname, t_dir, Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Neck", Vector((0.0, -0.95, 0.30)).normalized(), Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Head", Vector((0.0, -0.88, 0.48)).normalized(), Vector((1.0, 0.0, 0.0)))

    fists = []
    for side, sx in (("L", 1.0), ("R", -1.0)):
        s2._solve_two_bone_ik_world(arm_obj, f"Thigh_{side}", f"Calf_{side}", Vector((sx * 0.14, 0.60, 0.11)), Vector((sx * 0.14, -0.96, -0.25)).normalized(), Vector((1.0, 0.0, 0.0)), Vector((1.0, 0.0, 0.0)))
        s2._aim_bone_world(arm_obj, f"Foot_{side}", Vector((0.0, 0.25, 0.96)).normalized(), Vector((1.0, 0.0, 0.0)))
        fists.append(
            s2._solve_arm_grip_ik(
                arm_obj, side, Vector((sx * 0.14, wy, 0.11)), Vector((0.0, -0.5, -0.86)).normalized(),
                Vector((-sx * 1.0, 0.0, 0.0)), Vector((sx * 0.3, 0.7, 0.6)).normalized(),
                Vector((0.0, 0.0, 1.0)), Vector((0.0, 0.0, 1.0)), max_wrist_bend_deg=45.0,
            )
        )

    s2._set_bone_world_head(arm_obj, "Bone_AbWheel", Vector((0.0, 0.5 * (fists[0].y + fists[1].y), 0.5 * (fists[0].z + fists[1].z))))


def build_ab_wheel_rollout(export_paths: list[Path]) -> dict:
    col, arm_obj = hrc.init_hybrid_rig_scene()
    s2._build_kneeling_mat_object(col, "Equip_Mat", length_y=1.90)
    hrc._build_ab_wheel_object(col, arm_obj)
    hrc.bake_dual_clip_frames(arm_obj, _pose_ab_wheel_rollout)
    hrc.export_hybrid_clip_glb(arm_obj, export_paths)
    return {"frames": 100}


def _pose_dead_bug(arm_obj, frame: int, depth: float, bad_form: bool) -> None:
    s2._reset_pose(arm_obj)
    # Nam ngua mat. ph = sin(2*pi*(frame-1)/99) luan phien L/R. Bad: vong ho lung duoi khoi san (+4.5cm)
    ph = math.sin(2.0 * math.pi * (frame - 1) / 99.0)
    arch_z = 0.045 * (ph * ph) if bad_form else 0.0
    s2._set_bone_world_head(arm_obj, "Pelvis", Vector((0.0, 0.0, 0.11 + arch_z)))
    s2._aim_bone_world(arm_obj, "Pelvis", Vector((0.0, 0.99, -0.14 if bad_form else 0.02)).normalized(), Vector((1.0, 0.0, 0.0)))
    for bname in ("Spine_01", "Spine_02", "Spine_03"):
        s2._aim_bone_world(arm_obj, bname, Vector((0.0, 1.0, 0.0)).normalized(), Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Neck", Vector((0.0, 0.98, 0.18)).normalized(), Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Head", Vector((0.0, 0.94, 0.34)).normalized(), Vector((1.0, 0.0, 0.0)))

    for side, sx, leg_ext, arm_ext in (
        ("L", 1.0, hrc.smoothstep(max(0.0, ph)), hrc.smoothstep(max(0.0, -ph))),
        ("R", -1.0, hrc.smoothstep(max(0.0, -ph)), hrc.smoothstep(max(0.0, ph))),
    ):
        ankle = Vector((sx * 0.15, -0.35 - 0.45 * leg_ext, 0.56 - 0.36 * leg_ext))
        s2._solve_two_bone_ik_world(arm_obj, f"Thigh_{side}", f"Calf_{side}", ankle, Vector((sx * 0.15, -0.45, 0.89)).normalized(), Vector((1.0, 0.0, 0.0)), Vector((1.0, 0.0, 0.0)))
        s2._aim_bone_world(arm_obj, f"Foot_{side}", Vector((0.0, -0.8, 0.6)).normalized(), Vector((1.0, 0.0, 0.0)))
        hand = Vector((sx * 0.22, 0.44 + 0.36 * arm_ext, 0.62 - 0.36 * arm_ext))
        s2._solve_arm_grip_ik(arm_obj, side, hand, Vector((0.0, 0.3, 0.95)).normalized(), Vector((-sx * 1.0, 0.0, 0.0)), Vector((sx * 0.3, 0.2, 0.92)).normalized(), Vector((0.0, -1.0, 0.0)), Vector((0.0, -1.0, 0.0)))


def build_dead_bug(export_paths: list[Path]) -> dict:
    col, arm_obj = hrc.init_hybrid_rig_scene()
    s2._build_kneeling_mat_object(col, "Equip_Mat", length_y=1.90)
    hrc.bake_dual_clip_frames(arm_obj, _pose_dead_bug, frames=[1, 7, 13, 19, 25, 31, 38, 44, 50, 56, 63, 69, 75, 81, 88, 94, 100])
    hrc.export_hybrid_clip_glb(arm_obj, export_paths)
    return {"frames": 100}


def _pose_bird_dog(arm_obj, frame: int, depth: float, bad_form: bool) -> None:
    s2._reset_pose(arm_obj)
    ph = math.sin(2.0 * math.pi * (frame - 1) / 99.0)
    s2._set_bone_world_head(arm_obj, "Pelvis", Vector((0.0, 0.16, 0.50 - (0.04 * abs(ph) if bad_form else 0.0))))
    arch_z = -0.16 * abs(ph) if bad_form else 0.0
    for bname in ("Pelvis", "Spine_01", "Spine_02", "Spine_03"):
        s2._aim_bone_world(arm_obj, bname, Vector((0.05 * ph if bad_form else 0.0, -0.99, arch_z)).normalized(), Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Neck", Vector((0.0, -0.94, 0.34 if bad_form else 0.06)).normalized(), Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Head", Vector((0.0, -0.82, 0.56 if bad_form else 0.08)).normalized(), Vector((1.0, 0.0, 0.0)))

    for side, sx, leg_ext, arm_ext in (("L", 1.0, max(0.0, ph), max(0.0, -ph)), ("R", -1.0, max(0.0, -ph), max(0.0, ph))):
        if leg_ext > 0.02:
            # Bad: da chan qua cao (Z=0.82 -> vong lung); Good: duoi ngang hong (Z=0.50)
            lz = (0.14 + (0.68 if bad_form else 0.38) * leg_ext)
            s2._solve_two_bone_ik_world(arm_obj, f"Thigh_{side}", f"Calf_{side}", Vector((sx * 0.13, 0.25 + 0.65 * leg_ext, lz)), Vector((sx * 0.13, 0.0, -1.0)).normalized(), Vector((1.0, 0.0, 0.0)), Vector((1.0, 0.0, 0.0)))
        else:
            s2._solve_two_bone_ik_world(arm_obj, f"Thigh_{side}", f"Calf_{side}", Vector((sx * 0.14, 0.56, 0.11)), Vector((sx * 0.14, -0.96, -0.25)).normalized(), Vector((1.0, 0.0, 0.0)), Vector((1.0, 0.0, 0.0)))
        s2._aim_bone_world(arm_obj, f"Foot_{side}", Vector((0.0, 0.4, -0.9)).normalized(), Vector((1.0, 0.0, 0.0)))

        if arm_ext > 0.02:
            s2._solve_arm_grip_ik(arm_obj, side, Vector((sx * 0.18, -0.38 - 0.52 * arm_ext, 0.08 + 0.52 * arm_ext)), Vector((0.0, -1.0, 0.2)).normalized(), Vector((-sx * 1.0, 0.0, 0.0)), Vector((sx * 0.4, 0.4, 0.8)).normalized(), Vector((0.0, 0.0, 1.0)), Vector((0.0, 0.0, 1.0)))
        else:
            s2._solve_two_bone_ik_world(arm_obj, f"UpperArm_{side}", f"Forearm_{side}", Vector((sx * 0.20, -0.38, 0.06)), Vector((sx * 0.3, 0.85, 0.4)).normalized(), Vector((0.0, 0.0, 1.0)), Vector((0.0, 0.0, 1.0)))
            s2._aim_bone_world(arm_obj, f"Hand_{side}", Vector((0.0, -1.0, 0.0)), Vector((-sx * 1.0, 0.0, 0.0)), max_wrist_bend_deg=85.0)


def build_bird_dog(export_paths: list[Path]) -> dict:
    col, arm_obj = hrc.init_hybrid_rig_scene()
    s2._build_kneeling_mat_object(col, "Equip_Mat", length_y=1.90)
    hrc.bake_dual_clip_frames(arm_obj, _pose_bird_dog, frames=[1, 13, 25, 38, 50, 63, 75, 88, 100])
    hrc.export_hybrid_clip_glb(arm_obj, export_paths)
    return {"frames": 100}


def _pose_russian_twist(arm_obj, frame: int, depth: float, bad_form: bool) -> None:
    s2._reset_pose(arm_obj)
    tw = math.sin(2.0 * math.pi * (frame - 1) / 99.0)
    s2._set_bone_world_head(arm_obj, "Pelvis", Vector((0.0, 0.12, 0.12)))
    # Bad: gu tron lung duoi & van manh tu dot song that lung; Good: giu lung thang ~48 deg, xoay em o nguc (Spine_02/03)
    for bname, ang_x, w_tw in (("Pelvis", 42.0 if bad_form else 46.0, 0.45 if bad_form else 0.05), ("Spine_01", 28.0 if bad_form else 46.0, 0.65 if bad_form else 0.25), ("Spine_02", 18.0 if bad_form else 46.0, 0.85 if bad_form else 0.65), ("Spine_03", 12.0 if bad_form else 46.0, 1.0)):
        r = math.radians(ang_x)
        yaw = (50.0 if bad_form else 36.0) * tw * w_tw
        yr = math.radians(yaw)
        t_dir = Vector((math.sin(yr) * 0.25, math.cos(r), math.sin(r))).normalized()
        roll_x = Vector((math.cos(yr), math.sin(yr), 0.0)).normalized()
        s2._aim_bone_world(arm_obj, bname, t_dir, roll_x)
    s2._aim_bone_world(arm_obj, "Neck", Vector((0.0, 0.35, 0.94)).normalized(), Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Head", Vector((0.0, 0.22, 0.97)).normalized(), Vector((1.0, 0.0, 0.0)))

    for side, sx in (("L", 1.0), ("R", -1.0)):
        s2._solve_two_bone_ik_world(arm_obj, f"Thigh_{side}", f"Calf_{side}", Vector((sx * 0.14, -0.58, 0.24)), Vector((sx * 0.14, -0.45, 0.88)).normalized(), Vector((1.0, 0.0, 0.0)), Vector((1.0, 0.0, 0.0)))
        s2._aim_bone_world(arm_obj, f"Foot_{side}", Vector((0.0, -0.85, 0.52)).normalized(), Vector((1.0, 0.0, 0.0)))
        hand_pos = Vector((0.36 * tw + sx * 0.06, -0.18 + 0.10 * abs(tw), 0.42))
        s2._solve_arm_grip_ik(arm_obj, side, hand_pos, Vector((0.0, -1.0, 0.0)), Vector((-sx * 1.0, 0.0, 0.0)), Vector((sx * 0.5, 0.6, -0.6)).normalized(), Vector((0.0, -1.0, 0.0)), Vector((0.0, -1.0, 0.0)))


def build_russian_twist(export_paths: list[Path]) -> dict:
    col, arm_obj = hrc.init_hybrid_rig_scene()
    s2._build_kneeling_mat_object(col, "Equip_Mat", length_y=1.80)
    hrc.bake_dual_clip_frames(arm_obj, _pose_russian_twist, frames=[1, 13, 25, 38, 50, 63, 75, 88, 100])
    hrc.export_hybrid_clip_glb(arm_obj, export_paths)
    return {"frames": 100}


def _pose_bicycle_crunch(arm_obj, frame: int, depth: float, bad_form: bool) -> None:
    s2._reset_pose(arm_obj)
    ph = math.sin(2.0 * math.pi * (frame - 1) / 99.0)
    s2._set_bone_world_head(arm_obj, "Pelvis", Vector((0.0, 0.0, 0.11)))
    s2._aim_bone_world(arm_obj, "Pelvis", Vector((0.0, 0.96, 0.25)).normalized(), Vector((1.0, 0.0, 0.0)))
    for bname, sz in (("Spine_01", 0.28), ("Spine_02", 0.42), ("Spine_03", 0.56)):
        yr = math.radians(32.0 * ph)
        s2._aim_bone_world(arm_obj, bname, Vector((0.15 * ph, 0.88, sz)).normalized(), Vector((math.cos(yr), math.sin(yr), 0.0)).normalized())
    # Bad: giat co gap sat cam (cervical strain) + khuỷu tay khép chặt kéo đầu thay vì xoay vai
    s2._aim_bone_world(arm_obj, "Neck", Vector((0.0, 0.45 if bad_form else 0.78, 0.89 if bad_form else 0.62)).normalized(), Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Head", Vector((0.0, 0.25 if bad_form else 0.72, 0.96 if bad_form else 0.69)).normalized(), Vector((1.0, 0.0, 0.0)))

    for side, sx, sgn in (("L", 1.0, 1.0), ("R", -1.0, -1.0)):
        t = 0.5 + 0.5 * sgn * ph
        ankle = Vector((sx * 0.14, -0.35 - 0.42 * t, 0.48 - 0.22 * t))
        s2._solve_two_bone_ik_world(arm_obj, f"Thigh_{side}", f"Calf_{side}", ankle, Vector((sx * 0.14, -0.35, 0.92)).normalized(), Vector((1.0, 0.0, 0.0)), Vector((1.0, 0.0, 0.0)))
        s2._aim_bone_world(arm_obj, f"Foot_{side}", Vector((0.0, -0.85, 0.52)).normalized(), Vector((1.0, 0.0, 0.0)))
        # Tay cham nhe thai duong (Bad: khep khuyu vao mat keo co)
        s2._solve_arm_grip_ik(arm_obj, side, Vector((sx * 0.12, 0.42, 0.46)), Vector((0.0, 0.2, 0.98)).normalized(), Vector((-sx * 1.0, 0.0, 0.0)), Vector((sx * (0.20 if bad_form else 0.85), -0.45, 0.45)).normalized(), Vector((0.0, -1.0, 0.0)), Vector((0.0, -1.0, 0.0)))


def build_bicycle_crunch(export_paths: list[Path]) -> dict:
    col, arm_obj = hrc.init_hybrid_rig_scene()
    s2._build_kneeling_mat_object(col, "Equip_Mat", length_y=1.85)
    hrc.bake_dual_clip_frames(arm_obj, _pose_bicycle_crunch, frames=[1, 13, 25, 38, 50, 63, 75, 88, 100])
    hrc.export_hybrid_clip_glb(arm_obj, export_paths)
    return {"frames": 100}


def _pose_dragon_flag(arm_obj, frame: int, depth: float, bad_form: bool) -> None:
    s2._reset_pose(arm_obj)
    # Vai & tay nam dau ghe bench (Y=+0.50, Z=0.45). depth=0 -> giu thang nguoi cheo 65 deg len cao; depth=1 -> ha thang xuong gan mat ghe
    # Bad: gap khop hong thanh hinh chu V (piking) va vong lung duoi xuong dem
    up = 1.0 - depth
    ang = math.radians(16.0 + 48.0 * up)
    # Shoulder anchor co dinh tren dau ghe (0, 0.36, 0.50), tay bam mep ghe phia sau dau (Y=+0.74)
    sh_anchor = Vector((0.0, 0.36, 0.50))
    pelvis_pos = sh_anchor + Vector((0.0, -0.42 * math.cos(ang), 0.42 * math.sin(ang)))
    s2._set_bone_world_head(arm_obj, "Pelvis", pelvis_pos)
    t_dir = Vector((0.0, math.cos(ang), -math.sin(ang))).normalized()
    for bname in ("Pelvis", "Spine_01", "Spine_02", "Spine_03"):
        s2._aim_bone_world(arm_obj, bname, t_dir, Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Neck", t_dir, Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Head", t_dir, Vector((1.0, 0.0, 0.0)))

    leg_ang = ang + (math.radians(38.0 * depth) if bad_form else 0.0)
    for side, sx in (("L", 1.0), ("R", -1.0)):
        ankle = pelvis_pos + Vector((sx * 0.10, -0.78 * math.cos(leg_ang), 0.78 * math.sin(leg_ang)))
        s2._solve_two_bone_ik_world(arm_obj, f"Thigh_{side}", f"Calf_{side}", ankle, Vector((sx * 0.10, -0.35, 0.90)).normalized(), Vector((1.0, 0.0, 0.0)), Vector((1.0, 0.0, 0.0)))
        s2._aim_bone_world(arm_obj, f"Foot_{side}", Vector((0.0, -0.9, 0.4)).normalized(), Vector((1.0, 0.0, 0.0)))
        s2._solve_arm_grip_ik(arm_obj, side, Vector((sx * 0.16, 0.62, 0.42)), Vector((-sx * 0.3, 0.0, -0.95)).normalized(), Vector((0.0, -1.0, 0.0)), Vector((sx * 0.5, 0.2, 0.84)).normalized(), Vector((0.0, -1.0, 0.0)), Vector((0.0, -1.0, 0.0)), max_wrist_bend_deg=60.0)


def build_dragon_flag(export_paths: list[Path]) -> dict:
    col, arm_obj = hrc.init_hybrid_rig_scene()
    s2._build_flat_bench_object(col, "Equip_Bench")
    hrc.bake_dual_clip_frames(arm_obj, _pose_dragon_flag)
    hrc.export_hybrid_clip_glb(arm_obj, export_paths)
    return {"frames": 100}


# ---------------------------------------------------------------------------
# B. 2 BAI DAY KHANG LUC (BAND)
# ---------------------------------------------------------------------------
def _pose_band_pull_apart(arm_obj, frame: int, depth: float, bad_form: bool) -> None:
    s2._reset_pose(arm_obj)
    s2._set_bone_world_head(arm_obj, "Pelvis", Vector((0.0, 0.02, 0.92)))
    # Bad: vong that lung ra sau (-10 deg) & nhun vai cao khi keo banh day; Good: giu core cung, khep ba vai
    lean = -10.0 * (1.0 - depth) if bad_form else 2.0
    t_dir = Vector((0.0, -math.sin(math.radians(lean)), math.cos(math.radians(lean)))).normalized()
    for bname in ("Pelvis", "Spine_01", "Spine_02", "Spine_03"):
        s2._aim_bone_world(arm_obj, bname, t_dir, Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Neck", Vector((0.0, -0.04, 1.0)).normalized(), Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Head", Vector((0.0, -0.02, 1.0)).normalized(), Vector((1.0, 0.0, 0.0)))
    for side, sx in (("L", 1.0), ("R", -1.0)):
        hrc.pose_standing_leg_ik(arm_obj, side, (sx * 0.16, 0.02), Vector((sx * 0.18, -0.88, 0.42)), toe_out_x=0.0)

    pull = 1.0 - depth
    ang = math.radians(15.0 + 75.0 * pull)
    fists = []
    for side, sx in (("L", 1.0), ("R", -1.0)):
        hz = 1.38 + (0.14 * pull if bad_form else -0.04)
        hand = Vector((sx * (0.14 + 0.46 * math.sin(ang)), -0.52 * math.cos(ang) - 0.08, hz))
        fists.append(s2._solve_arm_grip_ik(arm_obj, side, hand, Vector((0.0, 0.0, -1.0)), Vector((0.0, -1.0, 0.0)), Vector((sx * 0.4, 0.8, -0.4)).normalized(), Vector((0.0, -1.0, 0.0)), Vector((0.0, -1.0, 0.0))))
    mid = 0.5 * (fists[0] + fists[1])
    span = max(0.20, (fists[0] - fists[1]).length)
    b_dir = (fists[0] - fists[1]).normalized()
    s2._set_bone_world_axes(arm_obj, "Bone_Band", mid, b_dir, Vector((0.0, 1.0, 0.0)), b_dir.cross(Vector((0.0, 1.0, 0.0))).normalized())
    arm_obj.pose.bones["Bone_Band"].scale = Vector((span, 1.0, 1.0))


def build_band_pull_apart(export_paths: list[Path]) -> dict:
    col, arm_obj = hrc.init_hybrid_rig_scene()
    hrc._build_resistance_band_object(col, arm_obj, anchor_world=None)
    hrc.bake_dual_clip_frames(arm_obj, _pose_band_pull_apart, key_scale=True)
    hrc.export_hybrid_clip_glb(arm_obj, export_paths)
    return {"frames": 100}


def _pose_band_pallof_press(arm_obj, frame: int, depth: float, bad_form: bool) -> None:
    s2._reset_pose(arm_obj)
    # Neo day tai X=+0.95 (ben trai), nguoi dung giu chong xoay. Bad: de day keo xoay van than ve phia tru neo (+X)
    ext = 1.0 - depth
    twist = 24.0 * ext if bad_form else 0.0
    s2._set_bone_world_head(arm_obj, "Pelvis", Vector((0.0, 0.02, 0.90)))
    for bname in ("Pelvis", "Spine_01", "Spine_02", "Spine_03"):
        yr = math.radians(twist)
        s2._aim_bone_world(arm_obj, bname, Vector((0.12 * (twist / 24.0), -0.05, 0.99)).normalized(), Vector((math.cos(yr), math.sin(yr), 0.0)).normalized())
    s2._aim_bone_world(arm_obj, "Neck", Vector((0.0, -0.04, 1.0)).normalized(), Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Head", Vector((0.0, -0.02, 1.0)).normalized(), Vector((1.0, 0.0, 0.0)))
    for side, sx in (("L", 1.0), ("R", -1.0)):
        hrc.pose_standing_leg_ik(arm_obj, side, (sx * 0.22, 0.02), Vector((sx * 0.24, -0.88, 0.42)), toe_out_x=0.05)

    hx = 0.16 * (twist / 24.0) if bad_form else 0.0
    hy = -0.20 - 0.34 * ext
    hz = 1.24
    mid = Vector((hx, hy, hz))
    fists = []
    for side, sx in (("L", 1.0), ("R", -1.0)):
        fists.append(s2._solve_arm_grip_ik(arm_obj, side, mid + Vector((sx * 0.04, 0.0, 0.0)), Vector((0.0, -1.0, 0.0)), Vector((0.0, 0.0, 1.0)), Vector((sx * 0.6, 0.7, -0.35)).normalized(), Vector((0.0, -1.0, 0.0)), Vector((0.0, -1.0, 0.0))))
    mid_grip = 0.5 * (fists[0] + fists[1])
    anchor = Vector((0.95, -0.35, 1.24))
    b_dir = (mid_grip - anchor).normalized()
    band_end = mid_grip - b_dir * -0.05  # keo qua ca hai ban tay trai/phai
    vec = band_end - anchor
    s2._set_bone_world_axes(arm_obj, "Bone_Band", 0.5 * (anchor + band_end), b_dir, Vector((0.0, 1.0, 0.0)), b_dir.cross(Vector((0.0, 1.0, 0.0))).normalized())
    arm_obj.pose.bones["Bone_Band"].scale = Vector((max(0.1, vec.length), 1.0, 1.0))


def build_band_pallof_press(export_paths: list[Path]) -> dict:
    col, arm_obj = hrc.init_hybrid_rig_scene()
    hrc._build_resistance_band_object(col, arm_obj, anchor_world=Vector((0.95, -0.35, 0.0)))
    hrc.bake_dual_clip_frames(arm_obj, _pose_band_pallof_press, key_scale=True)
    hrc.export_hybrid_clip_glb(arm_obj, export_paths)
    return {"frames": 100}


# ---------------------------------------------------------------------------
# C. 10 BAI CARDIO & HIIT
# ---------------------------------------------------------------------------
def _pose_jumping_jack(arm_obj, frame: int, depth: float, bad_form: bool) -> None:
    s2._reset_pose(arm_obj)
    # u=0..1 chu ky bat nhay chan dang rong (t=0.5) roi khep chan (t=0,1)
    t = 0.5 - 0.5 * math.cos(2.0 * math.pi * (frame - 1) / 99.0)
    air = max(0.0, math.sin(2.0 * math.pi * (frame - 1) / 99.0) ** 2) * 0.09
    s2._set_bone_world_head(arm_obj, "Pelvis", Vector((0.0, 0.02, 0.89 + air - (0.04 * t if not bad_form else 0.0))))
    t_dir = Vector((0.0, -0.02, 1.0)).normalized()
    for bname in ("Pelvis", "Spine_01", "Spine_02", "Spine_03", "Neck", "Head"):
        s2._aim_bone_world(arm_obj, bname, t_dir, Vector((1.0, 0.0, 0.0)))

    for side, sx in (("L", 1.0), ("R", -1.0)):
        ax = sx * (0.11 + 0.24 * t)
        # Bad: tiep dat cung goi & chum goi vao trong (Knee Valgus)
        kp = Vector((-sx * 0.28 * t, -0.85, 0.35)) if bad_form else Vector((sx * (0.14 + 0.24 * t), -0.90, 0.35))
        hrc.pose_standing_leg_ik(arm_obj, side, (ax, 0.02), kp, floor_z=air, toe_out_x=0.10)
        ang = math.radians(15.0 + 145.0 * t)
        s2._solve_arm_grip_ik(arm_obj, side, Vector((sx * (0.22 + 0.32 * math.sin(ang)), 0.0, 1.40 - 0.52 * math.cos(ang))), Vector((sx * math.sin(ang), 0.0, -math.cos(ang))).normalized(), Vector((0.0, -1.0, 0.0)), Vector((sx * 0.3, 0.8, -0.3)).normalized(), Vector((0.0, -1.0, 0.0)), Vector((0.0, -1.0, 0.0)))


def build_jumping_jack(export_paths: list[Path]) -> dict:
    col, arm_obj = hrc.init_hybrid_rig_scene()
    hrc.bake_dual_clip_frames(arm_obj, _pose_jumping_jack, frames=[1, 13, 25, 38, 50, 63, 75, 88, 100])
    hrc.export_hybrid_clip_glb(arm_obj, export_paths)
    return {"frames": 100}


def _pose_high_knees(arm_obj, frame: int, depth: float, bad_form: bool) -> None:
    s2._reset_pose(arm_obj)
    ph = math.sin(2.0 * math.pi * (frame - 1) / 99.0)
    bounce = 0.04 * abs(ph)
    # Bad: nga lung ra sau (-16 deg) & nang goi thap + tiep dat cung chan
    lean_deg = -16.0 if bad_form else 6.0
    s2._set_bone_world_head(arm_obj, "Pelvis", Vector((0.0, 0.02, 0.90 + bounce)))
    t_dir = Vector((0.0, -math.sin(math.radians(lean_deg)), math.cos(math.radians(lean_deg)))).normalized()
    for bname in ("Pelvis", "Spine_01", "Spine_02", "Spine_03", "Neck", "Head"):
        s2._aim_bone_world(arm_obj, bname, t_dir, Vector((1.0, 0.0, 0.0)))

    for side, sx, sgn in (("L", 1.0, 1.0), ("R", -1.0, -1.0)):
        lift = max(0.0, sgn * ph)
        az = (0.24 if bad_form else 0.46) * lift
        ay = -0.22 * lift
        hrc.pose_standing_leg_ik(arm_obj, side, (sx * 0.14, ay), Vector((sx * 0.14, -0.90, 0.52)), floor_z=az, toe_out_x=0.0)
        arm_swing = -sgn * ph
        s2._solve_arm_grip_ik(arm_obj, side, Vector((sx * 0.24, -0.18 - 0.18 * arm_swing, 1.04 + 0.16 * arm_swing)), Vector((0.0, -0.7, 0.7)).normalized(), Vector((-sx * 1.0, 0.0, 0.0)), Vector((sx * 0.35, 0.80, -0.45)).normalized(), Vector((0.0, -1.0, 0.0)), Vector((0.0, -1.0, 0.0)))


def build_high_knees(export_paths: list[Path]) -> dict:
    col, arm_obj = hrc.init_hybrid_rig_scene()
    hrc.bake_dual_clip_frames(arm_obj, _pose_high_knees, frames=[1, 13, 25, 38, 50, 63, 75, 88, 100])
    hrc.export_hybrid_clip_glb(arm_obj, export_paths)
    return {"frames": 100}


def _pose_mountain_climber(arm_obj, frame: int, depth: float, bad_form: bool) -> None:
    s2._reset_pose(arm_obj)
    ph = math.sin(2.0 * math.pi * (frame - 1) / 99.0)
    # Bad: nhong cao mong (+0.22m) hoac vong lung duoi & lui vai ra sau co tay (+0.12m)
    pelvis_z = (0.48 + 0.06 * abs(ph)) if bad_form else 0.32
    s2._set_bone_world_head(arm_obj, "Pelvis", Vector((0.0, 0.04 if bad_form else -0.02, pelvis_z)))
    t_dir = Vector((0.0, -0.96, -0.15 if bad_form else 0.16)).normalized()
    for bname in ("Pelvis", "Spine_01", "Spine_02", "Spine_03"):
        s2._aim_bone_world(arm_obj, bname, t_dir, Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Neck", Vector((0.0, -0.94, 0.34)).normalized(), Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Head", Vector((0.0, -0.88, 0.48)).normalized(), Vector((1.0, 0.0, 0.0)))

    for side, sx, sgn in (("L", 1.0, 1.0), ("R", -1.0, -1.0)):
        drive = max(0.0, sgn * ph)
        ay = 0.72 - 0.52 * drive
        az = 0.165 + 0.055 * math.sin(math.pi * drive)
        s2._solve_two_bone_ik_world(arm_obj, f"Thigh_{side}", f"Calf_{side}", Vector((sx * 0.14, ay, az)), Vector((sx * 0.14, -0.45, -0.85)).normalized(), Vector((1.0, 0.0, 0.0)), Vector((1.0, 0.0, 0.0)))
        s2._aim_bone_world(arm_obj, f"Foot_{side}", Vector((0.0, -0.60, -0.80)).normalized(), Vector((1.0, 0.0, 0.0)))
        s2._solve_two_bone_ik_world(arm_obj, f"UpperArm_{side}", f"Forearm_{side}", Vector((sx * 0.22, -0.52, 0.05)), Vector((sx * 0.35, 0.85, 0.35)).normalized(), Vector((0.0, 0.0, 1.0)), Vector((0.0, 0.0, 1.0)))
        s2._aim_bone_world(arm_obj, f"Hand_{side}", Vector((0.0, -1.0, 0.0)), Vector((-sx * 1.0, 0.0, 0.0)), max_wrist_bend_deg=85.0)


def build_mountain_climber(export_paths: list[Path]) -> dict:
    col, arm_obj = hrc.init_hybrid_rig_scene()
    mvp._build_mat_object(col, "Equip_Mat")
    hrc.bake_dual_clip_frames(arm_obj, _pose_mountain_climber, frames=[1, 13, 25, 38, 50, 63, 75, 88, 100])
    hrc.export_hybrid_clip_glb(arm_obj, export_paths)
    return {"frames": 100}


def _pose_jump_squat(arm_obj, frame: int, depth: float, bad_form: bool) -> None:
    s2._reset_pose(arm_obj)
    # 1..40: ha squat (-0.40m); 45..70: bat nhay len khong (+0.28m); 75..100: tiep dat mem
    u = (frame - 1) / 99.0
    if u < 0.45:
        d = hrc.smoothstep(u / 0.45)
        air = 0.0
    elif u < 0.75:
        t = (u - 0.45) / 0.30
        d = max(0.0, 1.0 - t * 2.2)
        air = 0.26 * math.sin(math.pi * t)
    else:
        t = (u - 0.75) / 0.25
        d = 0.40 * math.sin(math.pi * t) * (0.3 if bad_form else 1.0)
        air = 0.0

    pelvis_z = 0.90 - 0.38 * d + air
    s2._set_bone_world_head(arm_obj, "Pelvis", Vector((0.0, 0.02 + 0.16 * d, pelvis_z)))
    t_rad = math.radians(4.0 + (42.0 if bad_form else 22.0) * d)
    t_dir = Vector((0.0, -math.sin(t_rad), math.cos(t_rad))).normalized()
    for bname in ("Pelvis", "Spine_01", "Spine_02", "Spine_03"):
        s2._aim_bone_world(arm_obj, bname, t_dir, Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Neck", Vector((0.0, -0.12 * d, 0.99)).normalized(), Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Head", Vector((0.0, -0.05 * d, 0.998)).normalized(), Vector((1.0, 0.0, 0.0)))

    for side, sx in (("L", 1.0), ("R", -1.0)):
        kp = Vector((-sx * 0.52 * max(d, 0.3 if (bad_form and u > 0.7) else 0.0), -0.82, 0.16)) if bad_form else Vector((sx * 0.24, -0.94, 0.18))
        hrc.pose_standing_leg_ik(arm_obj, side, (sx * 0.17, 0.04), kp, floor_z=air, toe_out_x=0.10)
        s2._solve_arm_grip_ik(arm_obj, side, Vector((sx * 0.24, -0.35 * d + 0.15 * (air > 0.05), pelvis_z + 0.10 - 0.10 * d)), Vector((0.0, -0.8, 0.6)).normalized(), Vector((-sx * 1.0, 0.0, 0.0)), Vector((sx * 0.35, 0.72, -0.58)).normalized(), Vector((0.0, -1.0, 0.0)), Vector((0.0, -1.0, 0.0)))


def build_jump_squat(export_paths: list[Path]) -> dict:
    col, arm_obj = hrc.init_hybrid_rig_scene()
    hrc.bake_dual_clip_frames(arm_obj, _pose_jump_squat, frames=[1, 15, 30, 45, 58, 70, 82, 92, 100])
    hrc.export_hybrid_clip_glb(arm_obj, export_paths)
    return {"frames": 100}


def _pose_box_jump(arm_obj, frame: int, depth: float, bad_form: bool) -> None:
    s2._reset_pose(arm_obj)
    # Dung sau box (Y=+0.15 -> nhay len box Y=-0.52, Z_top=0.50). Bad: goi chum trong & gu lung dap manh / tiep dat cung goi
    u = (frame - 1) / 99.0
    if u < 0.30:
        d = hrc.smoothstep(u / 0.30)
        py, pz = 0.16 + 0.08 * d, 0.90 - 0.30 * d
        fz = 0.0
    elif u < 0.70:
        t = (u - 0.30) / 0.40
        py = 0.16 - 0.68 * t
        arc = math.sin(math.pi * t)
        fz = 0.50 * hrc.smoothstep(t) + 0.16 * arc
        pz = 0.65 + 0.68 * hrc.smoothstep(t) + 0.28 * arc
        d = 0.45 * arc
    else:
        t = (u - 0.70) / 0.30
        py = -0.52
        fz = 0.50
        d = 0.35 * (1.0 - t) if not bad_form else 0.12
        pz = 0.90 + 0.50 - 0.30 * d

    s2._set_bone_world_head(arm_obj, "Pelvis", Vector((0.0, py, pz)))
    t_rad = math.radians(10.0 + (44.0 if bad_form else 22.0) * d)
    t_dir = Vector((0.0, -math.sin(t_rad), math.cos(t_rad))).normalized()
    for bname in ("Pelvis", "Spine_01", "Spine_02", "Spine_03"):
        s2._aim_bone_world(arm_obj, bname, t_dir, Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Neck", Vector((0.0, -0.15, 0.98)).normalized(), Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Head", Vector((0.0, -0.05, 0.998)).normalized(), Vector((1.0, 0.0, 0.0)))

    for side, sx in (("L", 1.0), ("R", -1.0)):
        kp = Vector((-sx * 0.45, -0.82, 0.25)) if bad_form else Vector((sx * 0.22, -0.94, 0.25))
        hrc.pose_standing_leg_ik(arm_obj, side, (sx * 0.16, py - 0.02), kp, floor_z=fz, toe_out_x=0.0)
        s2._solve_arm_grip_ik(arm_obj, side, Vector((sx * 0.24, py - 0.36, pz + 0.22)), Vector((0.0, -0.8, 0.6)).normalized(), Vector((-sx * 1.0, 0.0, 0.0)), Vector((sx * 0.35, 0.72, -0.58)).normalized(), Vector((0.0, -1.0, 0.0)), Vector((0.0, -1.0, 0.0)))


def build_box_jump(export_paths: list[Path]) -> dict:
    col, arm_obj = hrc.init_hybrid_rig_scene()
    hrc._build_plyo_box_object(col, "Equip_PlyoBox", center=(0.0, -0.52, 0.25), size=(0.64, 0.50, 0.50))
    hrc.bake_dual_clip_frames(arm_obj, _pose_box_jump, frames=[1, 15, 30, 45, 58, 70, 84, 100])
    hrc.export_hybrid_clip_glb(arm_obj, export_paths)
    return {"frames": 100}


def _pose_burpee(arm_obj, frame: int, depth: float, bad_form: bool) -> None:
    s2._reset_pose(arm_obj)
    # Noi suy muot C1 hoan toan (khong if/else nhay khop):
    # 0.00..0.24: Stand->Squat; 0.24..0.44: Squat->Plank; 0.44..0.56: Plank hold; 0.56..0.76: Plank->Squat; 0.76..1.00: Squat->Stand+Jump
    u = (frame - 1) / 99.0
    if u < 0.22:
        w_sq = hrc.smoothstep(u / 0.22)
        w_pl = 0.0
        w_jmp = 0.0
    elif u < 0.46:
        t = hrc.smoothstep((u - 0.22) / 0.24)
        w_pl = t
        w_sq = 1.0 - t
        w_jmp = 0.0
    elif u < 0.54:
        w_pl = 1.0
        w_sq = 0.0
        w_jmp = 0.0
    elif u < 0.78:
        t = hrc.smoothstep((u - 0.54) / 0.24)
        w_pl = 1.0 - t
        w_sq = t
        w_jmp = 0.0
    else:
        t = (u - 0.78) / 0.22
        w_sq = 1.0 - hrc.smoothstep(min(1.0, t / 0.65))
        w_pl = 0.0
        t_j = max(0.0, (t - 0.20) / 0.80)
        w_jmp = (1.0 - w_sq) * (math.sin(math.pi * t_j) ** 2)

    w_st = max(0.0, 1.0 - w_sq - w_pl)
    w_idle = max(0.0, 1.0 - w_pl - w_sq - w_jmp)
    air = 0.10 * w_jmp

    py = w_st * 0.02 + w_sq * 0.16 + w_pl * 0.0
    pz_pl = 0.35 if bad_form else 0.38
    pz = w_st * (0.90 + air) + w_sq * 0.44 + w_pl * pz_pl
    s2._set_bone_world_head(arm_obj, "Pelvis", Vector((0.0, py, pz)))

    lean_deg = w_st * 3.0 + w_sq * 44.0 + w_pl * (87.0 if bad_form else 80.0)
    tr = math.radians(lean_deg)
    t_dir = Vector((0.0, -math.sin(tr), math.cos(tr))).normalized()
    for bname in ("Pelvis", "Spine_01", "Spine_02", "Spine_03"):
        s2._aim_bone_world(arm_obj, bname, t_dir, Vector((1.0, 0.0, 0.0)))
    h_dir = Vector((0.0, -math.sin(tr * 0.78), math.cos(tr * 0.78))).normalized()
    s2._aim_bone_world(arm_obj, "Neck", h_dir, Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Head", h_dir, Vector((1.0, 0.0, 0.0)))

    for side, sx in (("L", 1.0), ("R", -1.0)):
        ax = sx * (w_st * 0.16 + w_sq * 0.18 + w_pl * 0.13)
        ay = w_st * 0.02 + w_sq * 0.04 + w_pl * 0.70
        az = w_st * (0.092 + air) + w_sq * 0.105 + w_pl * 0.165
        kp_x = sx * (-0.16 * w_sq + 0.18 * (1.0 - w_sq)) if bad_form else sx * 0.18
        kp_y = -0.92 * (1.0 - w_pl) - 0.35 * w_pl
        kp_z = 0.26 * (1.0 - w_pl) - 0.20 * w_pl
        s2._solve_two_bone_ik_world(
            arm_obj, f"Thigh_{side}", f"Calf_{side}", Vector((ax, ay, az)),
            Vector((kp_x, kp_y, kp_z)).normalized(), Vector((1.0, 0.0, 0.0)), Vector((1.0, 0.0, 0.0)),
        )
        fz = -(0.35 * (1.0 - w_pl) + 0.78 * w_pl)
        s2._aim_bone_world(arm_obj, f"Foot_{side}", Vector((0.0, -0.82, fz)).normalized(), Vector((1.0, 0.0, 0.0)))

        # Dung solver 2-bone IK + noi suy muot vi tri co tay giua Stand/Idle, Jump, Squat, Plank
        w_pos = (
            Vector((sx * 0.24, -0.06, pz - 0.08)) * w_idle
            + Vector((sx * 0.34, -0.32, pz + 0.08)) * w_jmp
            + Vector((sx * 0.25, -0.44, 0.24)) * w_sq
            + Vector((sx * 0.24, -0.50, 0.048)) * w_pl
        )
        pole_arm = (
            Vector((sx * 0.45, 0.85, 0.28)) * w_pl
            + Vector((sx * 0.40, 0.80, -0.40)) * (1.0 - w_pl)
        ).normalized()
        s2._solve_two_bone_ik_world(arm_obj, f"UpperArm_{side}", f"Forearm_{side}", w_pos, pole_arm, Vector((0.0, 0.0, 1.0)), Vector((0.0, 0.0, 1.0)))
        w_other = max(0.0, 1.0 - w_pl - w_jmp)
        h_dir = (
            Vector((0.0, -1.0, 0.0)) * w_pl
            + Vector((0.0, -0.3, 0.95)).normalized() * w_jmp
            + Vector((0.0, -0.4, -0.9)).normalized() * w_other
        ).normalized()
        s2._aim_bone_world(arm_obj, f"Hand_{side}", h_dir, Vector((-sx * 1.0, 0.0, 0.0)), max_wrist_bend_deg=82.0)


def build_burpee(export_paths: list[Path]) -> dict:
    col, arm_obj = hrc.init_hybrid_rig_scene()
    mvp._build_mat_object(col, "Equip_Mat")
    frames = list(range(1, 100, 2)) + [100]
    hrc.bake_dual_clip_frames(arm_obj, _pose_burpee, frames=frames)
    hrc.export_hybrid_clip_glb(arm_obj, export_paths)
    return {"frames": 100}


def _pose_skater_jump(arm_obj, frame: int, depth: float, bad_form: bool) -> None:
    s2._reset_pose(arm_obj)
    ph = math.sin(2.0 * math.pi * (frame - 1) / 99.0)
    px = 0.42 * ph
    pz = 0.78 + 0.08 * (1.0 - abs(ph))
    s2._set_bone_world_head(arm_obj, "Pelvis", Vector((px, 0.02, pz)))
    # Bad: Knee Valgus goi tru + gu tron lung khi tiep dat
    t_rad = math.radians(40.0 if bad_form else 22.0)
    t_dir = Vector((-0.12 * ph, -math.sin(t_rad), math.cos(t_rad))).normalized()
    for bname in ("Pelvis", "Spine_01", "Spine_02", "Spine_03", "Neck", "Head"):
        s2._aim_bone_world(arm_obj, bname, t_dir, Vector((1.0, 0.0, 0.0)))

    if ph >= 0:
        kp_l = Vector((px - (0.35 if bad_form else -0.10), -0.90, 0.25))
        hrc.pose_standing_leg_ik(arm_obj, "L", (px + 0.10, -0.04), kp_l, toe_out_x=0.0)
        hrc.pose_standing_leg_ik(arm_obj, "R", (px + 0.22, 0.34), Vector((px + 0.1, -0.85, 0.3)), floor_z=0.14, toe_out_x=0.0)
    else:
        kp_r = Vector((px + (0.35 if bad_form else -0.10), -0.90, 0.25))
        hrc.pose_standing_leg_ik(arm_obj, "R", (px - 0.10, -0.04), kp_r, toe_out_x=0.0)
        hrc.pose_standing_leg_ik(arm_obj, "L", (px - 0.22, 0.34), Vector((px - 0.1, -0.85, 0.3)), floor_z=0.14, toe_out_x=0.0)
    for side, sx in (("L", 1.0), ("R", -1.0)):
        s2._solve_arm_grip_ik(arm_obj, side, Vector((px - sx * 0.15 * ph + sx * 0.15, -0.25, pz + 0.15)), Vector((0.0, -0.8, -0.6)).normalized(), Vector((-sx * 1.0, 0.0, 0.0)), Vector((sx * 0.4, 0.7, -0.5)).normalized(), Vector((0.0, -1.0, 0.0)), Vector((0.0, -1.0, 0.0)))


def build_skater_jump(export_paths: list[Path]) -> dict:
    col, arm_obj = hrc.init_hybrid_rig_scene()
    hrc.bake_dual_clip_frames(arm_obj, _pose_skater_jump, frames=[1, 13, 25, 38, 50, 63, 75, 88, 100])
    hrc.export_hybrid_clip_glb(arm_obj, export_paths)
    return {"frames": 100}


def _pose_jump_rope(arm_obj, frame: int, depth: float, bad_form: bool) -> None:
    s2._reset_pose(arm_obj)
    ph = 2.0 * math.pi * (frame - 1) / 99.0
    # Nhay 2 vong/chu ky: bounce = sin^2(ph). Bad: nhay qua cao (+0.16m) cung goi + quay ca canh tay rong (arm windmill)
    hop = (math.sin(ph) ** 2) * (0.14 if bad_form else 0.045)
    s2._set_bone_world_head(arm_obj, "Pelvis", Vector((0.0, 0.0, 0.90 + hop)))
    t_dir = Vector((0.0, -0.03, 1.0)).normalized()
    for bname in ("Pelvis", "Spine_01", "Spine_02", "Spine_03", "Neck", "Head"):
        s2._aim_bone_world(arm_obj, bname, t_dir, Vector((1.0, 0.0, 0.0)))
    fists = []
    for side, sx in (("L", 1.0), ("R", -1.0)):
        hrc.pose_standing_leg_ik(arm_obj, side, (sx * 0.11, 0.0), Vector((sx * 0.11, -0.90, 0.42)), floor_z=hop, heel_lift_m=0.02, toe_out_x=0.0)
        hx = sx * (0.44 if bad_form else 0.34)
        hy = -0.14 - (0.14 * math.sin(ph * 2.0) if bad_form else 0.02 * math.sin(ph * 2.0))
        hz = 0.96 + (0.18 * math.cos(ph * 2.0) if bad_form else 0.02 * math.cos(ph * 2.0))
        h_dir = Vector((sx * 0.45, -0.6, -0.65)).normalized()
        fp = s2._solve_arm_grip_ik(arm_obj, side, Vector((hx, hy, hz)), h_dir, Vector((0.0, 0.0, 1.0)), Vector((sx * 0.5, 0.7, -0.4)).normalized(), Vector((0.0, -1.0, 0.0)), Vector((0.0, -1.0, 0.0)))
        fists.append(fp)
        s2._set_bone_world_axes(arm_obj, f"Bone_JumpHandle_{side}", fp, h_dir.cross(Vector((0.0, 0.0, 1.0))).normalized(), h_dir, Vector((0.0, 0.0, 1.0)))

    # Day nhay noi truc tiep giua 2 tay va quay quanh truc noi 2 nam tay
    rope_mid = 0.5 * (fists[0] + fists[1])
    ax_x = (fists[0] - fists[1]).normalized()
    up_hint = Vector((0.0, 0.0, 1.0))
    perp_y = ax_x.cross(up_hint).normalized()
    perp_z = ax_x.cross(perp_y).normalized()
    rot = ph * 2.0
    ax_y = (perp_y * math.cos(rot) + perp_z * math.sin(rot)).normalized()
    ax_z = ax_x.cross(ax_y).normalized()
    s2._set_bone_world_axes(arm_obj, "Bone_JumpRope", rope_mid, ax_x, ax_y, ax_z)
    arm_obj.pose.bones["Bone_JumpRope"].scale = Vector((max(0.5, (fists[0] - fists[1]).length / 0.68), 1.0, 1.0))


def build_jump_rope(export_paths: list[Path]) -> dict:
    col, arm_obj = hrc.init_hybrid_rig_scene()
    hrc._build_jump_rope_object(col, arm_obj)
    hrc.bake_dual_clip_frames(arm_obj, _pose_jump_rope, frames=[1, 13, 25, 38, 50, 63, 75, 88, 100], key_scale=True)
    hrc.export_hybrid_clip_glb(arm_obj, export_paths)
    return {"frames": 100}


def _pose_battle_rope_wave(arm_obj, frame: int, depth: float, bad_form: bool) -> None:
    s2._reset_pose(arm_obj)
    ph = math.sin(2.0 * math.pi * (frame - 1) / 99.0)
    # Bad: gu tron lung duoi + nhun vai cao len tai; Good: tan quarter-squat vung chac, lung phang 28 deg
    s2._set_bone_world_head(arm_obj, "Pelvis", Vector((0.0, 0.14, 0.80 if bad_form else 0.74)))
    if bad_form:
        for bname, deg in (("Pelvis", 25.0), ("Spine_01", 38.0), ("Spine_02", 48.0), ("Spine_03", 54.0)):
            r = math.radians(deg)
            s2._aim_bone_world(arm_obj, bname, Vector((0.0, -math.sin(r), math.cos(r))).normalized(), Vector((1.0, 0.0, 0.0)))
    else:
        t_dir = Vector((0.0, -math.sin(math.radians(28.0)), math.cos(math.radians(28.0)))).normalized()
        for bname in ("Pelvis", "Spine_01", "Spine_02", "Spine_03"):
            s2._aim_bone_world(arm_obj, bname, t_dir, Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Neck", Vector((0.0, -0.35, 0.94)).normalized(), Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Head", Vector((0.0, -0.20, 0.98)).normalized(), Vector((1.0, 0.0, 0.0)))

    for side, sx, sgn in (("L", 1.0, 1.0), ("R", -1.0, -1.0)):
        hrc.pose_standing_leg_ik(arm_obj, side, (sx * 0.22, 0.04), Vector((sx * 0.24, -0.92, 0.20)), toe_out_x=0.10)
        wave = sgn * ph
        hz = 0.88 + (0.28 if not bad_form else 0.18) * wave
        hand = Vector((sx * 0.22, -0.38, hz))
        fist = s2._solve_arm_grip_ik(arm_obj, side, hand, Vector((0.0, -0.8, 0.6)).normalized(), Vector((-sx * 1.0, 0.0, 0.0)), Vector((sx * 0.45, 0.75, -0.45)).normalized(), Vector((0.0, -1.0, 0.0)), Vector((0.0, -1.0, 0.0)))
        pivot = Vector((sx * 0.10, -1.62, 0.10))
        vec = fist - pivot
        r_dir = vec.normalized()
        rx = r_dir.cross(Vector((0.0, 0.0, 1.0))).normalized()
        s2._set_bone_world_axes(arm_obj, f"Bone_Rope_{side}", pivot, rx, r_dir, rx.cross(r_dir).normalized())
        arm_obj.pose.bones[f"Bone_Rope_{side}"].scale = Vector((1.0, max(0.2, vec.length), 1.0))


def build_battle_rope_wave(export_paths: list[Path]) -> dict:
    col, arm_obj = hrc.init_hybrid_rig_scene()
    hrc._build_battle_ropes_object(col, arm_obj)
    hrc.bake_dual_clip_frames(arm_obj, _pose_battle_rope_wave, frames=[1, 13, 25, 38, 50, 63, 75, 88, 100], key_scale=True)
    hrc.export_hybrid_clip_glb(arm_obj, export_paths)
    return {"frames": 100}


def _pose_bear_crawl(arm_obj, frame: int, depth: float, bad_form: bool) -> None:
    s2._reset_pose(arm_obj)
    ph = math.sin(2.0 * math.pi * (frame - 1) / 99.0)
    # Goi hover cach san 5cm (ankle Z=0.14), lung phang song song san. Bad: nhong cao mong (Z=0.66) & lac hong manh
    pz = (0.64 if bad_form else 0.48) + (0.05 * abs(ph) if bad_form else 0.01)
    s2._set_bone_world_head(arm_obj, "Pelvis", Vector((0.06 * ph if bad_form else 0.0, 0.16, pz)))
    t_dir = Vector((0.0, -0.99, -0.18 if bad_form else 0.04)).normalized()
    for bname in ("Pelvis", "Spine_01", "Spine_02", "Spine_03"):
        s2._aim_bone_world(arm_obj, bname, t_dir, Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Neck", Vector((0.0, -0.94, 0.34)).normalized(), Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Head", Vector((0.0, -0.88, 0.48)).normalized(), Vector((1.0, 0.0, 0.0)))

    for side, sx, sgn in (("L", 1.0, 1.0), ("R", -1.0, -1.0)):
        st = sgn * ph
        s2._solve_two_bone_ik_world(arm_obj, f"Thigh_{side}", f"Calf_{side}", Vector((sx * 0.16, 0.56 - 0.18 * st, 0.14 + 0.06 * max(0.0, st))), Vector((sx * 0.16, -0.96, -0.25)).normalized(), Vector((1.0, 0.0, 0.0)), Vector((1.0, 0.0, 0.0)))
        s2._aim_bone_world(arm_obj, f"Foot_{side}", Vector((0.0, -0.5, -0.86)).normalized(), Vector((1.0, 0.0, 0.0)))
        s2._solve_two_bone_ik_world(arm_obj, f"UpperArm_{side}", f"Forearm_{side}", Vector((sx * 0.22, -0.38 + 0.18 * st, 0.05 + 0.06 * max(0.0, -st))), Vector((sx * 0.35, 0.85, 0.35)).normalized(), Vector((0.0, 0.0, 1.0)), Vector((0.0, 0.0, 1.0)))
        s2._aim_bone_world(arm_obj, f"Hand_{side}", Vector((0.0, -1.0, 0.0)), Vector((-sx * 1.0, 0.0, 0.0)), max_wrist_bend_deg=85.0)


def build_bear_crawl(export_paths: list[Path]) -> dict:
    col, arm_obj = hrc.init_hybrid_rig_scene()
    mvp._build_mat_object(col, "Equip_Mat")
    hrc.bake_dual_clip_frames(arm_obj, _pose_bear_crawl, frames=[1, 13, 25, 38, 50, 63, 75, 88, 100])
    hrc.export_hybrid_clip_glb(arm_obj, export_paths)
    return {"frames": 100}


NEW_CORE_BAND_CARDIO_18_BUILDERS = {
    "AB_WHEEL_ROLLOUT": build_ab_wheel_rollout,
    "DEAD_BUG": build_dead_bug,
    "BIRD_DOG": build_bird_dog,
    "RUSSIAN_TWIST": build_russian_twist,
    "BICYCLE_CRUNCH": build_bicycle_crunch,
    "DRAGON_FLAG": build_dragon_flag,
    "BAND_PULL_APART": build_band_pull_apart,
    "BAND_PALLOF_PRESS": build_band_pallof_press,
    "BURPEE": build_burpee,
    "MOUNTAIN_CLIMBER": build_mountain_climber,
    "JUMPING_JACK": build_jumping_jack,
    "HIGH_KNEES": build_high_knees,
    "JUMP_SQUAT": build_jump_squat,
    "BOX_JUMP": build_box_jump,
    "SKATER_JUMP": build_skater_jump,
    "JUMP_ROPE": build_jump_rope,
    "BATTLE_ROPE_WAVE": build_battle_rope_wave,
    "BEAR_CRAWL": build_bear_crawl,
}
