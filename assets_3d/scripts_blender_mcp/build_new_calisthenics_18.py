# [OWNER: M2] 18 Bai tap Calisthenics / Bodyweight (Hybrid glTF-Native + BadForm Chuan Y hoc The thao)
"""
18 bai tap Calisthenics moi (`equipment_type = "BODYWEIGHT"`):
  Day than tren (6): CHEST_DIP, TRICEP_BENCH_DIP, DIAMOND_PUSH_UP, DECLINE_PUSH_UP, PIKE_PUSH_UP, ARCHER_PUSH_UP
  Keo than tren (3): CHIN_UP, INVERTED_ROW, MUSCLE_UP
  Than duoi (5): BODYWEIGHT_SQUAT, PISTOL_SQUAT, GLUTE_BRIDGE, NORDIC_HAMSTRING_CURL, WALL_SIT
  Tinh loi & lung (4): SIDE_PLANK, HOLLOW_BODY_HOLD, L_SIT_HOLD, SUPERMAN_BACK_EXTENSION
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
# 1. CHEST DIP & 2. TRICEP BENCH DIP
# ---------------------------------------------------------------------------
def _pose_chest_dip(arm_obj, frame: int, depth: float, bad_form: bool) -> None:
    s2._reset_pose(arm_obj)
    # Tay cam xa kep Z=1.20, X=+-0.28. Nang pelvis_z=1.24..1.00 de khuyu luon o TREN xa (Z>=1.44), cang tay dung, vai khong bao gio cham thanh xa.
    dip_drop = (0.28 if bad_form else 0.24) * depth
    pelvis_z = 1.24 - dip_drop
    lean_deg = 6.0 if bad_form else (20.0 + 6.0 * depth)
    s2._set_bone_world_head(arm_obj, "Pelvis", Vector((0.0, 0.12, pelvis_z)))
    t_dir = Vector((0.0, -math.sin(math.radians(lean_deg)), math.cos(math.radians(lean_deg)))).normalized()
    for bname in ("Pelvis", "Spine_01", "Spine_02", "Spine_03"):
        s2._aim_bone_world(arm_obj, bname, t_dir, Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Neck", Vector((0.0, -0.22, 0.975)).normalized(), Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Head", Vector((0.0, -0.14, 0.99)).normalized(), Vector((1.0, 0.0, 0.0)))

    for side, sx in (("L", 1.0), ("R", -1.0)):
        s2._aim_bone_world(arm_obj, f"Thigh_{side}", Vector((sx * 0.06, -0.28, -0.96)).normalized(), Vector((1.0, 0.0, 0.0)))
        s2._aim_bone_world(arm_obj, f"Calf_{side}", Vector((-sx * 0.04, 0.96, -0.28)).normalized(), Vector((1.0, 0.0, 0.0)))
        s2._aim_bone_world(arm_obj, f"Foot_{side}", Vector((0.0, 0.85, -0.52)).normalized(), Vector((1.0, 0.0, 0.0)))
        elbow_pole = Vector((sx * (0.82 if bad_form else 0.28), 0.88, 0.32)).normalized()
        s2._solve_arm_grip_ik(
            arm_obj,
            side,
            Vector((sx * 0.28, -0.02, 1.21)),
            Vector((0.0, -0.88, -0.47)).normalized(),
            Vector((-sx * 0.85, -0.52, 0.0)).normalized(),
            elbow_pole,
            Vector((0.0, -1.0, 0.0)),
            Vector((0.0, -1.0, 0.0)),
            max_wrist_bend_deg=70.0,
        )


def build_chest_dip(export_paths: list[Path]) -> dict:
    col, arm_obj = hrc.init_hybrid_rig_scene()
    hrc._build_dip_bars_object(col, "Equip_DipStation")
    hrc.bake_dual_clip_frames(arm_obj, _pose_chest_dip)
    hrc.export_hybrid_clip_glb(arm_obj, export_paths)
    return {"frames": 100}


def _pose_tricep_bench_dip(arm_obj, frame: int, depth: float, bad_form: bool) -> None:
    s2._reset_pose(arm_obj)
    # Tay chong mep tren PlyoBox Z=0.51, Y=-0.35; Bad: troi hong ra xa ghe + xoe khuyu & sup vai
    pelvis_y = (-0.58 - 0.12 * depth) if bad_form else -0.50
    pelvis_z = 0.56 - (0.24 if bad_form else 0.19) * depth
    s2._set_bone_world_head(arm_obj, "Pelvis", Vector((0.0, pelvis_y, pelvis_z)))
    t_dir = Vector((0.0, 0.14 if bad_form else 0.04, 0.99)).normalized()
    for bname in ("Pelvis", "Spine_01", "Spine_02", "Spine_03"):
        s2._aim_bone_world(arm_obj, bname, t_dir, Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Neck", Vector((0.0, -0.08, 0.996)).normalized(), Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Head", Vector((0.0, -0.04, 0.999)).normalized(), Vector((1.0, 0.0, 0.0)))

    for side, sx in (("L", 1.0), ("R", -1.0)):
        hrc.pose_standing_leg_ik(arm_obj, side, (sx * 0.14, -1.16), Vector((sx * 0.14, -0.50, 0.85)), floor_z=0.0, toe_out_x=0.0)
        elbow_pole = Vector((sx * (0.85 if bad_form else 0.25), 0.85, 0.35)).normalized()
        s2._solve_arm_grip_ik(
            arm_obj, side, Vector((sx * (0.30 if bad_form else 0.24), -0.35, 0.51)),
            Vector((0.0, -0.95, -0.31)).normalized(), Vector((-sx * 1.0, 0.0, 0.0)), elbow_pole,
            Vector((0.0, -1.0, 0.0)), Vector((0.0, -1.0, 0.0)),
            max_wrist_bend_deg=82.0,
        )


def build_tricep_bench_dip(export_paths: list[Path]) -> dict:
    col, arm_obj = hrc.init_hybrid_rig_scene()
    hrc._build_plyo_box_object(col, "Equip_PlyoBox", center=(0.0, -0.15, 0.25), size=(0.64, 0.44, 0.50))
    hrc.bake_dual_clip_frames(arm_obj, _pose_tricep_bench_dip)
    hrc.export_hybrid_clip_glb(arm_obj, export_paths)
    return {"frames": 100}


# ---------------------------------------------------------------------------
# 3. DIAMOND PUSH-UP, 4. DECLINE PUSH-UP, 5. PIKE PUSH-UP, 6. ARCHER PUSH-UP
# ---------------------------------------------------------------------------
def _pose_pushup_variant(arm_obj, frame: int, depth: float, bad_form: bool, variant: str) -> None:
    s2._reset_pose(arm_obj)
    if variant == "pike":
        # Chu V nguoc day vai: mong cao Z=1.06..0.94, tay chong thap phang tai Z=0.048, dau cach san >= 0.22m
        pelvis_y = 0.08 - 0.08 * depth
        pelvis_z = 1.06 - 0.12 * depth
        s2._set_bone_world_head(arm_obj, "Pelvis", Vector((0.0, pelvis_y, pelvis_z)))
        t_dir = Vector((0.0, -0.56, -0.83)).normalized()
        for bname in ("Pelvis", "Spine_01", "Spine_02", "Spine_03"):
            s2._aim_bone_world(arm_obj, bname, t_dir, Vector((1.0, 0.0, 0.0)))
        s2._aim_bone_world(arm_obj, "Neck", Vector((0.0, -0.52, -0.85)).normalized(), Vector((1.0, 0.0, 0.0)))
        s2._aim_bone_world(arm_obj, "Head", Vector((0.0, -0.45, -0.89)).normalized(), Vector((1.0, 0.0, 0.0)))
        for side, sx in (("L", 1.0), ("R", -1.0)):
            hrc.pose_standing_leg_ik(arm_obj, side, (sx * 0.16, 0.48), Vector((sx * 0.16, -0.92, 0.22)), heel_lift_m=0.02, toe_out_x=0.0)
            wrist = Vector((sx * (0.32 if bad_form else 0.24), -0.56, 0.048))
            pole = Vector((sx * (0.90 if bad_form else 0.34), 0.62, 0.70)).normalized()
            s2._solve_two_bone_ik_world(arm_obj, f"UpperArm_{side}", f"Forearm_{side}", wrist, pole, Vector((0.0, 0.0, 1.0)), Vector((0.0, 0.0, 1.0)))
            s2._aim_bone_world(arm_obj, f"Hand_{side}", Vector((0.0, -1.0, 0.0)), Vector((-sx * 1.0, 0.0, 0.0)), max_wrist_bend_deg=85.0)
        return

    plank_deg = 2.0 - 11.0 * depth if variant == "decline" else 16.0 - 11.0 * depth
    plank_rad = math.radians(plank_deg)
    pelvis_y = 0.72 - 0.80 * math.cos(plank_rad)
    pelvis_z = (0.44 if variant == "decline" else 0.14) + 0.80 * math.sin(plank_rad) - (0.045 * depth if bad_form else 0.0)
    s2._set_bone_world_head(arm_obj, "Pelvis", Vector((0.0, pelvis_y, pelvis_z)))
    torso_dir = Vector((0.0, -math.cos(plank_rad), math.sin(plank_rad))).normalized()
    s2._aim_bone_world(arm_obj, "Pelvis", torso_dir, Vector((1.0, 0.0, 0.0)))
    if bad_form and depth > 0.02:
        s2._aim_bone_world(arm_obj, "Spine_01", Vector((0.0, -0.99, 0.05)).normalized(), Vector((1.0, 0.0, 0.0)))
        s2._aim_bone_world(arm_obj, "Spine_02", Vector((0.0, -0.98, 0.22)).normalized(), Vector((1.0, 0.0, 0.0)))
        s2._aim_bone_world(arm_obj, "Spine_03", Vector((0.0, -0.95, 0.30)).normalized(), Vector((1.0, 0.0, 0.0)))
    else:
        for bname in ("Spine_01", "Spine_02", "Spine_03"):
            s2._aim_bone_world(arm_obj, bname, torso_dir, Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Neck", Vector((0.0, -0.94, 0.34)).normalized(), Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Head", Vector((0.0, -0.88, 0.48)).normalized(), Vector((1.0, 0.0, 0.0)))

    foot_z = 0.50 if variant == "decline" else 0.175
    foot_y = 0.86 if variant == "decline" else 0.72
    for side, sx in (("L", 1.0), ("R", -1.0)):
        s2._solve_two_bone_ik_world(arm_obj, f"Thigh_{side}", f"Calf_{side}", Vector((sx * 0.13, foot_y, foot_z)), Vector((sx * 0.06, 0.0, -1.0)).normalized(), Vector((1.0, 0.0, 0.0)), Vector((1.0, 0.0, 0.0)))
        s2._aim_bone_world(arm_obj, f"Foot_{side}", Vector((0.0, -0.60, -0.80)).normalized(), Vector((1.0, 0.0, 0.0)))

        if variant == "diamond":
            hx = 0.16 if bad_form else 0.095
        elif variant == "archer":
            # Tay L tru chiu tai, tay R duoi rong tro giup
            hx = 0.24 if side == "L" else (0.50 if not bad_form else 0.32)
        else:
            hx = 0.31 if bad_form else 0.24
        shift_x = 0.14 * depth if (variant == "archer" and not bad_form) else 0.0
        wrist = Vector((sx * hx + shift_x, -0.52, 0.048))
        pole = Vector((sx * 0.94, 0.15, 0.25)) if bad_form else Vector((sx * 0.45, 0.85, 0.28))
        s2._solve_two_bone_ik_world(arm_obj, f"UpperArm_{side}", f"Forearm_{side}", wrist, pole.normalized(), Vector((0.0, 0.0, 1.0)), Vector((0.0, 0.0, 1.0)))
        s2._aim_bone_world(arm_obj, f"Hand_{side}", Vector((0.0, -1.0, 0.0)), Vector((-sx * 1.0, 0.0, 0.0)), max_wrist_bend_deg=85.0)


def build_diamond_push_up(export_paths: list[Path]) -> dict:
    col, arm_obj = hrc.init_hybrid_rig_scene()
    mvp._build_mat_object(col, "Equip_Mat")
    hrc.bake_dual_clip_frames(arm_obj, lambda a, f, d, bad: _pose_pushup_variant(a, f, d, bad, "diamond"))
    hrc.export_hybrid_clip_glb(arm_obj, export_paths)
    return {"frames": 100}


def build_decline_push_up(export_paths: list[Path]) -> dict:
    col, arm_obj = hrc.init_hybrid_rig_scene()
    hrc._build_plyo_box_object(col, "Equip_PlyoBox", center=(0.0, 0.88, 0.21), size=(0.56, 0.44, 0.42))
    mvp._build_mat_object(col, "Equip_Mat")
    hrc.bake_dual_clip_frames(arm_obj, lambda a, f, d, bad: _pose_pushup_variant(a, f, d, bad, "decline"))
    hrc.export_hybrid_clip_glb(arm_obj, export_paths)
    return {"frames": 100}


def build_pike_push_up(export_paths: list[Path]) -> dict:
    col, arm_obj = hrc.init_hybrid_rig_scene()
    mvp._build_mat_object(col, "Equip_Mat")
    hrc.bake_dual_clip_frames(arm_obj, lambda a, f, d, bad: _pose_pushup_variant(a, f, d, bad, "pike"))
    hrc.export_hybrid_clip_glb(arm_obj, export_paths)
    return {"frames": 100}


def build_archer_push_up(export_paths: list[Path]) -> dict:
    col, arm_obj = hrc.init_hybrid_rig_scene()
    mvp._build_mat_object(col, "Equip_Mat")
    hrc.bake_dual_clip_frames(arm_obj, lambda a, f, d, bad: _pose_pushup_variant(a, f, d, bad, "archer"))
    hrc.export_hybrid_clip_glb(arm_obj, export_paths)
    return {"frames": 100}


# ---------------------------------------------------------------------------
# 7. CHIN-UP, 8. INVERTED ROW, 9. MUSCLE-UP
# ---------------------------------------------------------------------------
def build_chin_up(export_paths: list[Path]) -> dict:
    col, arm_obj = hrc.init_hybrid_rig_scene()
    s2._build_pullup_rack_object(col, bar_y=-0.04, bar_z=2.24, name="Equip_PullupRack")
    def _pose_chin(arm, frame, depth, bad):
        from build_fixed_39_exercises import _pose_wide_grip_pullup_fixed
        _pose_wide_grip_pullup_fixed(arm, frame, depth, bad, -0.04, 2.24)
        # Chin-up: nam ngua supinated hep bang vai (X=+-0.20), khuyu tay keo VE TRUOC (-Y) & xuong (-Z) khong day ra sau lung!
        for side, sx in (("L", 1.0), ("R", -1.0)):
            s2._solve_arm_grip_ik(
                arm,
                side,
                Vector((sx * 0.20, -0.04, 2.24)),
                Vector((0.0, 0.22, 0.975)).normalized(),
                Vector((sx * 1.0, 0.0, 0.0)),
                Vector((sx * 0.24, -0.82, -0.52)).normalized(),
                Vector((0.0, -1.0, 0.0)),
                Vector((0.0, -1.0, 0.0)),
            )
    hrc.bake_dual_clip_frames(arm_obj, _pose_chin, frames=[1, 12, 25, 38, 45, 50, 55, 68, 82, 92, 100])
    hrc.export_hybrid_clip_glb(arm_obj, export_paths)
    return {"frames": 100}


def _pose_inverted_row(arm_obj, frame: int, depth: float, bad_form: bool) -> None:
    s2._reset_pose(arm_obj)
    # Nguoi nam ngua duoi thanh xa thap Z=0.92, got chan tua san Y=-0.85, keo nguc cham xa. Bad: vong sup hong + khong len het bien do
    pull = 1.0 - depth
    eff = pull * 0.72 if bad_form else pull
    sag = -0.14 * (1.0 - depth * 0.3) if bad_form else 0.0
    pelvis_z = 0.44 + 0.16 * eff + sag
    s2._set_bone_world_head(arm_obj, "Pelvis", Vector((0.0, -0.18, pelvis_z)))
    ang_deg = 22.0 + 18.0 * eff - (14.0 if bad_form else 0.0)
    t_dir = Vector((0.0, math.cos(math.radians(ang_deg)), math.sin(math.radians(ang_deg)))).normalized()
    for bname in ("Pelvis", "Spine_01", "Spine_02", "Spine_03"):
        s2._aim_bone_world(arm_obj, bname, t_dir, Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Neck", Vector((0.0, 0.32, 0.94)).normalized(), Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Head", Vector((0.0, 0.20, 0.98)).normalized(), Vector((1.0, 0.0, 0.0)))

    for side, sx in (("L", 1.0), ("R", -1.0)):
        s2._solve_two_bone_ik_world(arm_obj, f"Thigh_{side}", f"Calf_{side}", Vector((sx * 0.14, -0.96, 0.092)), Vector((sx * 0.14, -0.5, 0.85)).normalized(), Vector((1.0, 0.0, 0.0)), Vector((1.0, 0.0, 0.0)))
        s2._aim_bone_world(arm_obj, f"Foot_{side}", Vector((0.0, 0.35, 0.94)).normalized(), Vector((1.0, 0.0, 0.0)))
        s2._solve_arm_grip_ik(arm_obj, side, Vector((sx * 0.32, -0.05, 0.92)), Vector((0.0, 0.25, 0.96)).normalized(), Vector((-sx * 1.0, 0.0, 0.0)), Vector((sx * 0.65, -0.45, -0.60)).normalized(), Vector((0.0, -1.0, 0.0)), Vector((0.0, -1.0, 0.0)))


def build_inverted_row(export_paths: list[Path]) -> dict:
    col, arm_obj = hrc.init_hybrid_rig_scene()
    hrc._build_low_bar_rack_object(col, bar_z=0.92, name="Equip_LowBarRack")
    hrc.bake_dual_clip_frames(arm_obj, _pose_inverted_row)
    hrc.export_hybrid_clip_glb(arm_obj, export_paths)
    return {"frames": 100}


def _pose_muscle_up(arm_obj, frame: int, depth: float, bad_form: bool) -> None:
    s2._reset_pose(arm_obj)
    # bar_z = 2.15; depth=1 -> treo duoi xa (pelvis Z=1.16); depth=0 -> chom qua xa day thang (pelvis Z=1.88)
    up = 1.0 - depth
    asym = 0.03 * math.sin(math.pi * up) if bad_form else 0.0
    pelvis_z = 1.16 + 0.72 * up
    # Vong chu C quanh xa (lui +Y 22cm khi transition) de khuyu luon mo >= 40 deg
    pelvis_y = 0.22 * math.sin(math.pi * up) - 0.06 * up
    s2._set_bone_world_head(arm_obj, "Pelvis", Vector((0.35 * asym if bad_form else 0.0, pelvis_y, pelvis_z)))
    tilt_x = 0.08 * math.sin(math.pi * up) if bad_form else 0.0
    t_dir = Vector((tilt_x, 0.06 - 0.28 * up, 1.0)).normalized()
    for bname in ("Pelvis", "Spine_01", "Spine_02", "Spine_03"):
        s2._aim_bone_world(arm_obj, bname, t_dir, Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Neck", Vector((0.0, -0.10, 0.995)).normalized(), Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Head", Vector((0.0, -0.05, 0.998)).normalized(), Vector((1.0, 0.0, 0.0)))

    for side, sx in (("L", 1.0), ("R", -1.0)):
        kick = -0.35 * math.sin(math.pi * up) if bad_form else -0.12 * up
        s2._aim_bone_world(arm_obj, f"Thigh_{side}", Vector((sx * 0.05, kick, -0.95)).normalized(), Vector((1.0, 0.0, 0.0)))
        s2._aim_bone_world(arm_obj, f"Calf_{side}", Vector((0.0, 0.25 if bad_form else 0.12, -0.96)).normalized(), Vector((1.0, 0.0, 0.0)))
        s2._aim_bone_world(arm_obj, f"Foot_{side}", Vector((0.0, -0.60, -0.80)).normalized(), Vector((1.0, 0.0, 0.0)))
        palm_z = 2.15 + (0.02 if (bad_form and side == "L" and 0.2 < up < 0.8) else 0.0)
        p_fwd = Vector((0.0, -0.35, math.cos(math.pi * up))).normalized()
        s2._solve_arm_grip_ik(
            arm_obj, side, Vector((sx * 0.34, -0.04, palm_z)), p_fwd,
            Vector((-sx * 1.0, 0.0, 0.0)), Vector((sx * 0.72, 0.58, 0.18)).normalized(), Vector((0.0, -0.7, 0.7)).normalized(), Vector((0.0, -0.7, 0.7)).normalized(),
        )


def build_muscle_up(export_paths: list[Path]) -> dict:
    col, arm_obj = hrc.init_hybrid_rig_scene()
    s2._build_pullup_rack_object(col, bar_y=-0.04, bar_z=2.15, name="Equip_PullupRack")
    hrc.bake_dual_clip_frames(arm_obj, _pose_muscle_up, frames=[1, 13, 25, 38, 45, 50, 55, 68, 80, 90, 100])
    hrc.export_hybrid_clip_glb(arm_obj, export_paths)
    return {"frames": 100}


# ---------------------------------------------------------------------------
# 10..14. THAN DUOI CALISTHENICS: BODYWEIGHT_SQUAT, PISTOL_SQUAT, GLUTE_BRIDGE, NORDIC_CURL, WALL_SIT
# ---------------------------------------------------------------------------
def _pose_bodyweight_squat(arm_obj, frame: int, depth: float, bad_form: bool) -> None:
    s2._reset_pose(arm_obj)
    pelvis_y = 0.02 + 0.20 * depth
    pelvis_z = 0.90 - (0.35 if bad_form else 0.43) * depth
    s2._set_bone_world_head(arm_obj, "Pelvis", Vector((0.0, pelvis_y, pelvis_z)))
    t_rad = math.radians(4.0 + (46.0 if bad_form else 22.0) * depth)
    t_dir = Vector((0.0, -math.sin(t_rad), math.cos(t_rad))).normalized()
    for bname in ("Pelvis", "Spine_01", "Spine_02", "Spine_03"):
        s2._aim_bone_world(arm_obj, bname, t_dir, Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Neck", Vector((0.0, -0.20 * depth, 0.98)).normalized(), Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Head", Vector((0.0, -0.10 * depth, 0.995)).normalized(), Vector((1.0, 0.0, 0.0)))
    for side, sx in (("L", 1.0), ("R", -1.0)):
        kp = Vector((-sx * 0.56 * depth, -0.82, 0.14)) if bad_form else Vector((sx * 0.28, -0.95, 0.16))
        hrc.pose_standing_leg_ik(arm_obj, side, (sx * 0.18, 0.05), kp, heel_lift_m=0.025 * depth if bad_form else 0.0, toe_out_x=0.14)
        # Hai tay dua ra truoc giu thang bang (Bad: buong thong xuong)
        w_tgt = Vector((sx * 0.20, -0.45 * depth - 0.10, 0.98 - 0.30 * depth)) if not bad_form else Vector((sx * 0.24, -0.15, 0.65 - 0.18 * depth))
        s2._solve_arm_grip_ik(arm_obj, side, w_tgt, Vector((0.0, -1.0, 0.0)), Vector((-sx * 1.0, 0.0, 0.0)), Vector((sx * 0.35, 0.72, -0.58)).normalized(), Vector((0.0, -1.0, 0.0)), Vector((0.0, -1.0, 0.0)))


def build_bodyweight_squat(export_paths: list[Path]) -> dict:
    col, arm_obj = hrc.init_hybrid_rig_scene()
    hrc.bake_dual_clip_frames(arm_obj, _pose_bodyweight_squat)
    hrc.export_hybrid_clip_glb(arm_obj, export_paths)
    return {"frames": 100}


def _pose_pistol_squat(arm_obj, frame: int, depth: float, bad_form: bool) -> None:
    s2._reset_pose(arm_obj)
    # Tru chan L, chan R duoi thang ra truoc (-Y). Bad: nhon got L + Knee Valgus L + gu lung tron + chan R roi cham san
    pelvis_y = 0.04 + 0.16 * depth
    pelvis_z = 0.88 - (0.34 if bad_form else 0.42) * depth
    s2._set_bone_world_head(arm_obj, "Pelvis", Vector((0.04, pelvis_y, pelvis_z)))
    t_rad = math.radians(10.0 + (48.0 if bad_form else 26.0) * depth)
    t_dir = Vector((0.0, -math.sin(t_rad), math.cos(t_rad))).normalized()
    for bname in ("Pelvis", "Spine_01", "Spine_02", "Spine_03"):
        s2._aim_bone_world(arm_obj, bname, t_dir, Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Neck", Vector((0.0, -0.25 * depth, 0.97)).normalized(), Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Head", Vector((0.0, -0.12 * depth, 0.99)).normalized(), Vector((1.0, 0.0, 0.0)))

    kp_l = Vector((-0.48 * depth, -0.84, 0.12)) if bad_form else Vector((0.12, -0.96, 0.14))
    hrc.pose_standing_leg_ik(arm_obj, "L", (0.10, 0.02), kp_l, heel_lift_m=0.028 * depth if bad_form else 0.0, toe_out_x=0.0)
    # Chan R gio ngang truoc (-Y)
    rz = (0.14 if bad_form else 0.46) * depth + 0.14 * (1.0 - depth)
    s2._solve_two_bone_ik_world(arm_obj, "Thigh_R", "Calf_R", Vector((-0.14, -0.68 * depth - 0.15, rz)), Vector((-0.14, 0.25, 0.95)).normalized(), Vector((1.0, 0.0, 0.0)), Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Foot_R", Vector((0.0, -0.6, 0.8)).normalized(), Vector((1.0, 0.0, 0.0)))
    for side, sx in (("L", 1.0), ("R", -1.0)):
        s2._solve_arm_grip_ik(arm_obj, side, Vector((sx * 0.20, -0.52, pelvis_z + 0.25)), Vector((0.0, -1.0, 0.0)), Vector((-sx * 1.0, 0.0, 0.0)), Vector((sx * 0.35, 0.72, -0.58)).normalized(), Vector((0.0, -1.0, 0.0)), Vector((0.0, -1.0, 0.0)))


def build_pistol_squat(export_paths: list[Path]) -> dict:
    col, arm_obj = hrc.init_hybrid_rig_scene()
    mvp._build_mat_object(col, "Equip_Mat")
    hrc.bake_dual_clip_frames(arm_obj, _pose_pistol_squat)
    hrc.export_hybrid_clip_glb(arm_obj, export_paths)
    return {"frames": 100}


def _pose_glute_bridge(arm_obj, frame: int, depth: float, bad_form: bool) -> None:
    s2._reset_pose(arm_obj)
    # depth=0 -> dinh day hong len cao; depth=1 -> ha hong xuong tham Z=0.16
    up = 1.0 - depth
    pelvis_z = 0.16 + (0.34 if bad_form else 0.25) * up
    s2._set_bone_world_head(arm_obj, "Pelvis", Vector((0.0, -0.10, pelvis_z)))
    # Bad: vong that lung qua muc (hyperlordosis) o dinh thay vi duoi hong thang
    if bad_form:
        a1 = math.radians(18.0 * up - 14.0)
        a2 = math.radians(8.0 * up - 10.0)
        a3 = math.radians(-4.0 * up)
        s2._aim_bone_world(arm_obj, "Pelvis", Vector((0.0, math.cos(a1), math.sin(a1))).normalized(), Vector((1.0, 0.0, 0.0)))
        s2._aim_bone_world(arm_obj, "Spine_01", Vector((0.0, math.cos(a2), math.sin(a2))).normalized(), Vector((1.0, 0.0, 0.0)))
        s2._aim_bone_world(arm_obj, "Spine_02", Vector((0.0, math.cos(a3), math.sin(a3))).normalized(), Vector((1.0, 0.0, 0.0)))
        s2._aim_bone_world(arm_obj, "Spine_03", Vector((0.0, 0.99, -0.06)).normalized(), Vector((1.0, 0.0, 0.0)))
    else:
        ang = math.radians(24.0 * up)
        t_dir = Vector((0.0, math.cos(ang), -math.sin(ang))).normalized()
        for bname in ("Pelvis", "Spine_01", "Spine_02", "Spine_03"):
            s2._aim_bone_world(arm_obj, bname, t_dir, Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Neck", Vector((0.0, 0.96, 0.28)).normalized(), Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Head", Vector((0.0, 0.88, 0.48)).normalized(), Vector((1.0, 0.0, 0.0)))

    for side, sx in (("L", 1.0), ("R", -1.0)):
        hrc.pose_standing_leg_ik(arm_obj, side, (sx * 0.16, -0.52), Vector((sx * 0.18, -0.35, 0.92)), floor_z=0.02, toe_out_x=0.0)
        s2._solve_arm_grip_ik(arm_obj, side, Vector((sx * 0.28, -0.02, 0.055)), Vector((0.0, -1.0, 0.0)), Vector((-sx * 1.0, 0.0, 0.0)), Vector((sx * 0.90, 0.35, -0.18)).normalized(), Vector((0.0, -1.0, 0.0)), Vector((0.0, -1.0, 0.0)), max_wrist_bend_deg=80.0)


def build_glute_bridge(export_paths: list[Path]) -> dict:
    col, arm_obj = hrc.init_hybrid_rig_scene()
    mvp._build_mat_object(col, "Equip_Mat")
    hrc.bake_dual_clip_frames(arm_obj, _pose_glute_bridge)
    hrc.export_hybrid_clip_glb(arm_obj, export_paths)
    return {"frames": 100}


def _pose_nordic_hamstring_curl(arm_obj, frame: int, depth: float, bad_form: bool) -> None:
    s2._reset_pose(arm_obj)
    # Quy goi tai (Y=+0.15, Z=0.11). depth=0 -> dung thang tu goi len; depth=1 -> do nguoi ve -Y (gan san)
    # Bad: gap gap o khop hong (Hip Flexion piking) thay vi giu thang tu goi den vai!
    lean_deg = 8.0 + 48.0 * depth
    hip_flex = math.radians(42.0 * depth if bad_form else 4.0 * depth)
    r_leg = 0.412
    knee_pt = Vector((0.0, 0.15, 0.11))
    pelvis_y = knee_pt.y - r_leg * math.sin(math.radians(lean_deg))
    pelvis_z = knee_pt.z + r_leg * math.cos(math.radians(lean_deg))
    s2._set_bone_world_head(arm_obj, "Pelvis", Vector((0.0, pelvis_y, pelvis_z)))
    t_rad = math.radians(lean_deg) + hip_flex
    t_dir = Vector((0.0, -math.sin(t_rad), math.cos(t_rad))).normalized()
    for bname in ("Pelvis", "Spine_01", "Spine_02", "Spine_03"):
        s2._aim_bone_world(arm_obj, bname, t_dir, Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Neck", t_dir, Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Head", t_dir, Vector((1.0, 0.0, 0.0)))

    for side, sx in (("L", 1.0), ("R", -1.0)):
        s2._solve_two_bone_ik_world(arm_obj, f"Thigh_{side}", f"Calf_{side}", Vector((sx * 0.14, 0.56, 0.11)), Vector((sx * 0.14, -0.96, -0.25)).normalized(), Vector((1.0, 0.0, 0.0)), Vector((1.0, 0.0, 0.0)))
        s2._aim_bone_world(arm_obj, f"Foot_{side}", Vector((0.0, 0.0, 1.0)), Vector((1.0, 0.0, 0.0)))
        s2._solve_arm_grip_ik(arm_obj, side, Vector((sx * 0.22, pelvis_y - 0.35, max(0.10, pelvis_z - 0.05))), Vector((0.0, -0.6, -0.8)).normalized(), Vector((-sx * 1.0, 0.0, 0.0)), Vector((sx * 0.4, 0.7, 0.5)).normalized(), Vector((0.0, -1.0, 0.0)), Vector((0.0, -1.0, 0.0)), max_wrist_bend_deg=80.0)


def build_nordic_hamstring_curl(export_paths: list[Path]) -> dict:
    col, arm_obj = hrc.init_hybrid_rig_scene()
    s2._build_kneeling_mat_object(col, "Equip_Mat")
    hrc.bake_dual_clip_frames(arm_obj, _pose_nordic_hamstring_curl)
    hrc.export_hybrid_clip_glb(arm_obj, export_paths)
    return {"frames": 100}


def _pose_wall_sit(arm_obj, frame: int, depth: float, bad_form: bool) -> None:
    from build_new_gym_25 import _sit_upright_torso
    s2._reset_pose(arm_obj)
    # Tua lung sat tuong Y=+0.34, goi gap 90 deg; Bad: tut cao (nua voi) + Knee Valgus + tay chong ty manh len dui
    pelvis_z = (0.64 - 0.04 * depth) if bad_form else (0.50 + 0.012 * depth)
    _sit_upright_torso(arm_obj, Vector((0.0, 0.20, pelvis_z)), back_deg=88.0, lean_fwd_deg=12.0 if bad_form else 0.0)
    for side, sx in (("L", 1.0), ("R", -1.0)):
        kp = Vector((-sx * 0.42, -0.85, 0.45)) if bad_form else Vector((sx * 0.16, -0.95, 0.42))
        hrc.pose_standing_leg_ik(arm_obj, side, (sx * 0.16, -0.34), kp, toe_out_x=0.0)
        hand_tgt = Vector((sx * 0.16, -0.22, pelvis_z + 0.08)) if bad_form else Vector((sx * 0.24, 0.12, pelvis_z - 0.08))
        s2._solve_arm_grip_ik(arm_obj, side, hand_tgt, Vector((0.0, -0.5 if bad_form else 0.0, -0.86 if bad_form else -1.0)).normalized(), Vector((0.0, -1.0, 0.0)), Vector((sx * 0.55, 0.80, -0.20)).normalized(), Vector((0.0, -1.0, 0.0)), Vector((0.0, -1.0, 0.0)), max_wrist_bend_deg=80.0)


def build_wall_sit(export_paths: list[Path]) -> dict:
    col, arm_obj = hrc.init_hybrid_rig_scene()
    hrc._build_wall_panel_object(col, y_pos=0.34, name="Equip_Wall")
    hrc.bake_dual_clip_frames(arm_obj, _pose_wall_sit)
    hrc.export_hybrid_clip_glb(arm_obj, export_paths)
    return {"frames": 100}


# ---------------------------------------------------------------------------
# 15..18. TINH LOI & LUNG: SIDE_PLANK, HOLLOW_BODY_HOLD, L_SIT_HOLD, SUPERMAN
# ---------------------------------------------------------------------------
def _pose_side_plank(arm_obj, frame: int, depth: float, bad_form: bool) -> None:
    s2._reset_pose(arm_obj)
    # Nghieng phai (-X duoi san, cang tay R chong tren tham khuyu tai Z>=0.07m). Bad: sup hong & xoay do vai ve truoc
    pelvis_z = (0.24 - 0.03 * depth) if bad_form else (0.38 + 0.015 * depth)
    s2._set_bone_world_head(arm_obj, "Pelvis", Vector((0.05, 0.0, pelvis_z)))
    slope_z = -0.12 if bad_form else 0.12
    for bname in ("Pelvis", "Spine_01", "Spine_02", "Spine_03"):
        s2._aim_bone_world(arm_obj, bname, Vector((-0.98, 0.0, slope_z)).normalized(), Vector((0.0, -1.0 if bad_form else 0.0, 1.0 if not bad_form else 0.4)).normalized())
    s2._aim_bone_world(arm_obj, "Neck", Vector((-0.98, 0.0, 0.14)).normalized(), Vector((0.0, 0.0, 1.0)))
    s2._aim_bone_world(arm_obj, "Head", Vector((-0.98, 0.0, 0.18)).normalized(), Vector((0.0, 0.0, 1.0)))

    for side, sz in (("L", 0.22), ("R", 0.12)):
        s2._solve_two_bone_ik_world(arm_obj, f"Thigh_{side}", f"Calf_{side}", Vector((0.86, 0.0, sz)), Vector((0.0, -1.0, 0.0)), Vector((0.0, 0.0, 1.0)), Vector((0.0, 0.0, 1.0)))
        s2._aim_bone_world(arm_obj, f"Foot_{side}", Vector((0.0, -0.9, -0.4)).normalized(), Vector((0.0, 0.0, 1.0)))

    s2._solve_arm_grip_ik(arm_obj, "R", Vector((-0.46, -0.32, 0.075)), Vector((0.0, -1.0, 0.0)), Vector((0.0, 0.0, 1.0)), Vector((-0.45, 0.72, 0.40)).normalized(), Vector((0.0, 0.0, 1.0)), Vector((0.0, 0.0, 1.0)), max_wrist_bend_deg=70.0)
    s2._solve_arm_grip_ik(arm_obj, "L", Vector((0.05, 0.0, pelvis_z + 0.14)) if bad_form else Vector((-0.42, 0.0, 0.94)), Vector((0.0, 0.0, 1.0)), Vector((1.0, 0.0, 0.0)), Vector((0.5, 0.5, 0.6)).normalized(), Vector((0.0, -1.0, 0.0)), Vector((0.0, -1.0, 0.0)))


def build_side_plank(export_paths: list[Path]) -> dict:
    col, arm_obj = hrc.init_hybrid_rig_scene()
    mat_obj = s2._build_kneeling_mat_object(col, "Equip_Mat", length_y=1.80)
    mat_obj.rotation_euler = (0.0, 0.0, math.pi * 0.5)
    hrc.bake_dual_clip_frames(arm_obj, _pose_side_plank)
    hrc.export_hybrid_clip_glb(arm_obj, export_paths)
    return {"frames": 100}


def _pose_hollow_body_hold(arm_obj, frame: int, depth: float, bad_form: bool) -> None:
    s2._reset_pose(arm_obj)
    # Nam ngua mat. Bad: vong that lung ho mat tham (hyperlordosis) & ha vai nam bet, chan roi thap
    pelvis_z = (0.14 + 0.025 * depth) if bad_form else 0.11
    s2._set_bone_world_head(arm_obj, "Pelvis", Vector((0.0, 0.0, pelvis_z)))
    if bad_form:
        s2._aim_bone_world(arm_obj, "Pelvis", Vector((0.0, 0.99, -0.14)).normalized(), Vector((1.0, 0.0, 0.0)))
        s2._aim_bone_world(arm_obj, "Spine_01", Vector((0.0, 0.99, -0.05)).normalized(), Vector((1.0, 0.0, 0.0)))
        s2._aim_bone_world(arm_obj, "Spine_02", Vector((0.0, 0.99, 0.05)).normalized(), Vector((1.0, 0.0, 0.0)))
        s2._aim_bone_world(arm_obj, "Spine_03", Vector((0.0, 0.99, 0.10)).normalized(), Vector((1.0, 0.0, 0.0)))
    else:
        for bname, s_z in (("Pelvis", 0.06), ("Spine_01", 0.14), ("Spine_02", 0.24), ("Spine_03", 0.36)):
            s2._aim_bone_world(arm_obj, bname, Vector((0.0, 0.96, s_z)).normalized(), Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Neck", Vector((0.0, 0.85, 0.52)).normalized(), Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Head", Vector((0.0, 0.72, 0.68)).normalized(), Vector((1.0, 0.0, 0.0)))

    for side, sx in (("L", 1.0), ("R", -1.0)):
        lz = 0.20 if bad_form else (0.34 + 0.04 * depth)
        s2._solve_two_bone_ik_world(arm_obj, f"Thigh_{side}", f"Calf_{side}", Vector((sx * 0.12, -0.78, lz)), Vector((sx * 0.12, 0.0, 1.0)).normalized(), Vector((1.0, 0.0, 0.0)), Vector((1.0, 0.0, 0.0)))
        s2._aim_bone_world(arm_obj, f"Foot_{side}", Vector((0.0, -0.96, 0.25)).normalized(), Vector((1.0, 0.0, 0.0)))
        s2._solve_arm_grip_ik(arm_obj, side, Vector((sx * 0.18, 0.96, 0.44 if not bad_form else 0.24)), Vector((0.0, 1.0, 0.15)).normalized(), Vector((-sx * 1.0, 0.0, 0.0)), Vector((sx * 0.35, -0.35, 0.86)).normalized(), Vector((0.0, -1.0, 0.0)), Vector((0.0, -1.0, 0.0)))


def build_hollow_body_hold(export_paths: list[Path]) -> dict:
    col, arm_obj = hrc.init_hybrid_rig_scene()
    s2._build_kneeling_mat_object(col, "Equip_Mat", length_y=1.90)
    hrc.bake_dual_clip_frames(arm_obj, _pose_hollow_body_hold)
    hrc.export_hybrid_clip_glb(arm_obj, export_paths)
    return {"frames": 100}


def _pose_l_sit_hold(arm_obj, frame: int, depth: float, bad_form: bool) -> None:
    s2._reset_pose(arm_obj)
    # Chong 2 tay len xa kep Z=1.20. Bad: sup vai rut co + chung goi chan roi xuong
    pelvis_z = (1.20 if bad_form else 1.26) + 0.015 * depth
    s2._set_bone_world_head(arm_obj, "Pelvis", Vector((0.0, 0.05, pelvis_z)))
    t_dir = Vector((0.0, 0.14 if bad_form else 0.02, 0.99)).normalized()
    for bname in ("Pelvis", "Spine_01", "Spine_02", "Spine_03"):
        s2._aim_bone_world(arm_obj, bname, t_dir, Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Neck", Vector((0.0, -0.10, 0.995)).normalized(), Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Head", Vector((0.0, -0.05, 0.998)).normalized(), Vector((1.0, 0.0, 0.0)))

    for side, sx in (("L", 1.0), ("R", -1.0)):
        az = pelvis_z - (0.34 if bad_form else 0.04)
        ay = -0.58 if bad_form else -0.76
        s2._solve_two_bone_ik_world(arm_obj, f"Thigh_{side}", f"Calf_{side}", Vector((sx * 0.12, ay, az)), Vector((sx * 0.12, 0.0, 1.0)).normalized(), Vector((1.0, 0.0, 0.0)), Vector((1.0, 0.0, 0.0)))
        s2._aim_bone_world(arm_obj, f"Foot_{side}", Vector((0.0, -0.95, 0.28)).normalized(), Vector((1.0, 0.0, 0.0)))
        s2._solve_arm_grip_ik(arm_obj, side, Vector((sx * 0.28, 0.05, 1.21)), Vector((0.0, -0.85, -0.52)).normalized(), Vector((-sx * 1.0, 0.0, 0.0)), Vector((sx * 0.65, 0.70, 0.25)).normalized(), Vector((0.0, -1.0, 0.0)), Vector((0.0, -1.0, 0.0)), max_wrist_bend_deg=70.0)


def build_l_sit_hold(export_paths: list[Path]) -> dict:
    col, arm_obj = hrc.init_hybrid_rig_scene()
    hrc._build_dip_bars_object(col, "Equip_DipStation")
    hrc.bake_dual_clip_frames(arm_obj, _pose_l_sit_hold)
    hrc.export_hybrid_clip_glb(arm_obj, export_paths)
    return {"frames": 100}


def _pose_superman_back_extension(arm_obj, frame: int, depth: float, bad_form: bool) -> None:
    s2._reset_pose(arm_obj)
    up = 1.0 - depth
    s2._set_bone_world_head(arm_obj, "Pelvis", Vector((0.0, 0.0, 0.11)))
    # Bad: uon qua muc dot song co/that lung (+42 deg) giat manh; Good: uon em ~20 deg siet mong & lung duoi
    arch_deg = (38.0 if bad_form else 20.0) * up
    for bname, w in (("Pelvis", 0.3), ("Spine_01", 0.5), ("Spine_02", 0.75), ("Spine_03", 1.0)):
        r = math.radians(arch_deg * w)
        s2._aim_bone_world(arm_obj, bname, Vector((0.0, -math.cos(r), math.sin(r))).normalized(), Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Neck", Vector((0.0, -0.82 if bad_form else -0.96, 0.57 if bad_form else 0.28)).normalized(), Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Head", Vector((0.0, -0.65 if bad_form else -0.94, 0.76 if bad_form else 0.34)).normalized(), Vector((1.0, 0.0, 0.0)))

    for side, sx in (("L", 1.0), ("R", -1.0)):
        lz = 0.09 + (0.36 if bad_form else 0.22) * up
        s2._solve_two_bone_ik_world(arm_obj, f"Thigh_{side}", f"Calf_{side}", Vector((sx * 0.14, 0.80, lz)), Vector((sx * 0.14, 0.0, -1.0)).normalized(), Vector((1.0, 0.0, 0.0)), Vector((1.0, 0.0, 0.0)))
        s2._aim_bone_world(arm_obj, f"Foot_{side}", Vector((0.0, 0.92, -0.35)).normalized(), Vector((1.0, 0.0, 0.0)))
        s2._solve_arm_grip_ik(arm_obj, side, Vector((sx * 0.20, -0.92, 0.12 + (0.42 if bad_form else 0.26) * up)), Vector((0.0, -1.0, 0.2)).normalized(), Vector((-sx * 1.0, 0.0, 0.0)), Vector((sx * 0.4, 0.5, 0.7)).normalized(), Vector((0.0, 0.0, 1.0)), Vector((0.0, 0.0, 1.0)))


def build_superman_back_extension(export_paths: list[Path]) -> dict:
    col, arm_obj = hrc.init_hybrid_rig_scene()
    s2._build_kneeling_mat_object(col, "Equip_Mat", length_y=1.90)
    hrc.bake_dual_clip_frames(arm_obj, _pose_superman_back_extension)
    hrc.export_hybrid_clip_glb(arm_obj, export_paths)
    return {"frames": 100}


NEW_CALISTHENICS_18_BUILDERS = {
    "CHEST_DIP": build_chest_dip,
    "TRICEP_BENCH_DIP": build_tricep_bench_dip,
    "DIAMOND_PUSH_UP": build_diamond_push_up,
    "DECLINE_PUSH_UP": build_decline_push_up,
    "PIKE_PUSH_UP": build_pike_push_up,
    "ARCHER_PUSH_UP": build_archer_push_up,
    "CHIN_UP": build_chin_up,
    "INVERTED_ROW": build_inverted_row,
    "MUSCLE_UP": build_muscle_up,
    "BODYWEIGHT_SQUAT": build_bodyweight_squat,
    "PISTOL_SQUAT": build_pistol_squat,
    "GLUTE_BRIDGE": build_glute_bridge,
    "NORDIC_HAMSTRING_CURL": build_nordic_hamstring_curl,
    "WALL_SIT": build_wall_sit,
    "SIDE_PLANK": build_side_plank,
    "HOLLOW_BODY_HOLD": build_hollow_body_hold,
    "L_SIT_HOLD": build_l_sit_hold,
    "SUPERMAN_BACK_EXTENSION": build_superman_back_extension,
}
