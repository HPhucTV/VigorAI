# [OWNER: M2] 25 Bai tap Gym Strength & Hypertrophy moi (Hybrid glTF-Native + BadForm Chuan Co sinh hoc)
"""
25 bai tap Gym moi:
  Nguc (5): INCLINE_BARBELL_BENCH_PRESS, DECLINE_BARBELL_BENCH_PRESS, DUMBBELL_CHEST_FLY, PEC_DECK_FLY, DUMBBELL_PULLOVER
  Lung & Cau vai (4): T_BAR_ROW, CHEST_SUPPORTED_DUMBBELL_ROW, BARBELL_SHRUG, DUMBBELL_SHRUG
  Vai (4): ARNOLD_PRESS, DUMBBELL_REAR_DELT_FLY, DUMBBELL_FRONT_RAISE, BARBELL_UPRIGHT_ROW
  Tay truoc (3): PREACHER_CURL, CONCENTRATION_CURL, EZ_BAR_REVERSE_CURL
  Tay sau (2): DUMBBELL_TRICEP_KICKBACK, CABLE_OVERHEAD_TRICEP_EXT
  Chan & Mong & Bap chan (6): FRONT_SQUAT, SUMO_DEADLIFT, BULGARIAN_SPLIT_SQUAT, HACK_SQUAT_MACHINE, DUMBBELL_STEP_UP, SEATED_CALF_RAISE
  Toan than / Carry (1): FARMERS_WALK
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

from mathutils import Matrix, Vector  # type: ignore

_SCRIPT_DIR = str(Path(__file__).resolve().parent)
if _SCRIPT_DIR not in sys.path:
    sys.path.insert(0, _SCRIPT_DIR)

import build_sprint2_exercises as s2
import hybrid_rig_core as hrc


def _pulse(frame: int, start: int = 52, end: int = 90) -> float:
    return hrc.smooth_pulse(float(frame), float(start), float(end))


# --- Helper dung chung ---
def _stand_legs(arm_obj, x: float = 0.16, y: float = 0.02, heel_lift: float = 0.0, knee_pole_x: float | None = None):
    for side, sx in (("L", 1.0), ("R", -1.0)):
        kx = sx * 0.20 if knee_pole_x is None else sx * knee_pole_x
        hrc.pose_standing_leg_ik(arm_obj, side, (sx * x, y), Vector((kx, -0.88, 0.42)), heel_lift_m=heel_lift)


def _sit_upright_torso(arm_obj, pelvis_pos: Vector, back_deg: float = 80.0, arch_fwd_deg: float = 0.0, lean_fwd_deg: float = 0.0):
    s2._set_bone_world_head(arm_obj, "Pelvis", pelvis_pos)
    p_rad = math.radians(back_deg - arch_fwd_deg)
    s_rad = math.radians(back_deg + lean_fwd_deg)
    s2._aim_bone_world(arm_obj, "Pelvis", Vector((0.0, math.cos(p_rad), math.sin(p_rad))).normalized(), Vector((1.0, 0.0, 0.0)))
    for bname in ("Spine_01", "Spine_02", "Spine_03"):
        s2._aim_bone_world(arm_obj, bname, Vector((0.0, math.cos(s_rad), math.sin(s_rad))).normalized(), Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Neck", Vector((0.0, 0.06, 0.998)).normalized(), Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Head", Vector((0.0, -0.04, 0.999)).normalized(), Vector((1.0, 0.0, 0.0)))


# ---------------------------------------------------------------------------
# 1. INCLINE BARBELL BENCH PRESS (Day nguc tren voi ta don - ghe doc 30 deg)
# ---------------------------------------------------------------------------
def _pose_incline_barbell_bench_press(arm_obj, frame: int, depth: float, bad_form: bool) -> None:
    s2._reset_pose(arm_obj)
    rad = math.radians(30.0)
    arch = 0.03 * depth if bad_form else 0.0
    s2._set_bone_world_head(arm_obj, "Pelvis", Vector((0.0, -0.14 - 0.5 * arch, 0.56 + 0.5 * arch)))
    s2._aim_bone_world(arm_obj, "Pelvis", Vector((0.0, math.cos(rad - 0.1 * arch), math.sin(rad - 0.1 * arch))).normalized(), Vector((1.0, 0.0, 0.0)))
    for bname in ("Spine_01", "Spine_02", "Spine_03"):
        s2._aim_bone_world(arm_obj, bname, Vector((0.0, math.cos(rad), math.sin(rad))).normalized(), Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Neck", Vector((0.0, 0.78, 0.63)).normalized(), Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Head", Vector((0.0, 0.62, 0.78)).normalized(), Vector((1.0, 0.0, 0.0)))

    for side, sx in (("L", 1.0), ("R", -1.0)):
        hrc.pose_standing_leg_ik(arm_obj, side, (sx * 0.22, -0.58), Vector((sx * 0.27, -0.82, 0.56)), toe_out_x=0.0)

    bar_y = 0.05 + (0.08 * depth if bad_form else 0.02 * depth)
    bar_z = 1.38 - (0.37 * depth if bad_form else 0.36 * depth)
    fists = []
    for side, sx in (("L", 1.0), ("R", -1.0)):
        elbow_pole = Vector((sx * 0.90, 0.12, -0.35)) if bad_form else Vector((sx * 0.56, -0.68, -0.46))
        fists.append(
            s2._solve_arm_grip_ik(
                arm_obj, side, Vector((sx * 0.34, bar_y, bar_z)),
                Vector((0.0, 0.0, 1.0)), Vector((-sx * 1.0, 0.0, 0.0)), elbow_pole.normalized(),
                Vector((0.0, -1.0, 0.0)), Vector((-sx * 1.0, -0.3, 0.0)).normalized(),
            )
        )
    s2._set_bone_world_head(arm_obj, "Bone_Barbell", Vector((0.0, 0.5 * (fists[0].y + fists[1].y), 0.5 * (fists[0].z + fists[1].z))))


def build_incline_barbell_bench_press(export_paths: list[Path]) -> dict:
    col, arm_obj = hrc.init_hybrid_rig_scene()
    s2._add_ctrl_bone(arm_obj, "Bone_Barbell")
    s2._build_incline_bench_object(col, "Equip_Bench_Incline", angle_deg=30.0)
    s2._parent_equip_to_bone(s2._build_barbell_object(col, "Equip_Barbell"), arm_obj, "Bone_Barbell")
    hrc.bake_dual_clip_frames(arm_obj, _pose_incline_barbell_bench_press)
    hrc.export_hybrid_clip_glb(arm_obj, export_paths)
    return {"frames": 100}


# ---------------------------------------------------------------------------
# 2. DECLINE BARBELL BENCH PRESS (Day nguc duoi ghe doc -15 deg)
# ---------------------------------------------------------------------------
def _pose_decline_barbell_bench_press(arm_obj, frame: int, depth: float, bad_form: bool) -> None:
    s2._reset_pose(arm_obj)
    ang = math.radians(-15.0)
    s2._set_bone_world_head(arm_obj, "Pelvis", Vector((0.0, -0.34, 0.57)))
    torso_dir = Vector((0.0, math.cos(ang), math.sin(ang))).normalized()
    for bname in ("Pelvis", "Spine_01", "Spine_02", "Spine_03"):
        s2._aim_bone_world(arm_obj, bname, torso_dir, Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Neck", Vector((0.0, 0.97, -0.18)).normalized(), Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Head", Vector((0.0, 0.98, -0.05)).normalized(), Vector((1.0, 0.0, 0.0)))

    # Bad: ha don troi cao ve co/vai (+Y) va xoe rong khuyu 90 deg; dat co chan duoi con lan (-0.84, 0.43)
    for side, sx in (("L", 1.0), ("R", -1.0)):
        s2._solve_two_bone_ik_world(arm_obj, f"Thigh_{side}", f"Calf_{side}", Vector((sx * 0.17, -0.84, 0.43)), Vector((sx * 0.19, -0.56, 0.90)).normalized(), Vector((1.0, 0.0, 0.0)), Vector((1.0, 0.0, 0.0)))
        s2._aim_bone_world(arm_obj, f"Foot_{side}", Vector((0.0, -0.75, -0.66)).normalized(), Vector((1.0, 0.0, 0.0)))

    bar_y = -0.02 + (0.14 * depth if bad_form else -0.04 * depth)
    bar_z = 0.92 - 0.32 * depth
    fists = []
    for side, sx in (("L", 1.0), ("R", -1.0)):
        elbow_pole = Vector((sx * 0.94, 0.10, -0.25)) if bad_form else Vector((sx * 0.56, -0.72, -0.40))
        fists.append(
            s2._solve_arm_grip_ik(
                arm_obj, side, Vector((sx * 0.34, bar_y, bar_z)),
                Vector((0.0, 0.0, 1.0)), Vector((-sx * 1.0, 0.0, 0.0)), elbow_pole.normalized(),
                Vector((0.0, -1.0, 0.0)), Vector((-sx * 1.0, -0.4, 0.0)).normalized(),
            )
        )
    s2._set_bone_world_head(arm_obj, "Bone_Barbell", Vector((0.0, 0.5 * (fists[0].y + fists[1].y), 0.5 * (fists[0].z + fists[1].z))))


def build_decline_barbell_bench_press(export_paths: list[Path]) -> dict:
    col, arm_obj = hrc.init_hybrid_rig_scene()
    s2._add_ctrl_bone(arm_obj, "Bone_Barbell")
    hrc._build_decline_bench_object(col, "Equip_Bench_Decline")
    s2._parent_equip_to_bone(s2._build_barbell_object(col, "Equip_Barbell"), arm_obj, "Bone_Barbell")
    hrc.bake_dual_clip_frames(arm_obj, _pose_decline_barbell_bench_press)
    hrc.export_hybrid_clip_glb(arm_obj, export_paths)
    return {"frames": 100}


# ---------------------------------------------------------------------------
# 3. DUMBBELL CHEST FLY (Nam ghe phang ep ta don)
# ---------------------------------------------------------------------------
def _pose_dumbbell_chest_fly(arm_obj, frame: int, depth: float, bad_form: bool) -> None:
    s2._reset_pose(arm_obj)
    hrc.pose_bench_supine_spine(arm_obj, pelvis_y=-0.34, bench_top_z=0.43, hip_bridge_z=0.04 * depth if bad_form else 0.0)
    for side, sx in (("L", 1.0), ("R", -1.0)):
        hrc.pose_standing_leg_ik(arm_obj, side, (sx * 0.22, -0.68), Vector((sx * 0.28, -0.85, 0.55)), toe_out_x=0.0)
        if bad_form:
            # Mo tay qua sau duoi mat ghe (Z=0.44 < 0.56) voi khuyu khoa thang -> rach nguc/chen ep vai
            ang = math.radians(10.0 + 96.0 * depth)
            reach = 0.56
        else:
            ang = math.radians(8.0 + 72.0 * depth)
            reach = 0.50
        db_pos = Vector((sx * (0.08 + reach * math.sin(ang)), 0.05, 0.58 + reach * math.cos(ang)))
        elbow_pole = Vector((sx * 0.45, -0.75, -0.45)).normalized()
        fist_pos = s2._solve_arm_grip_ik(
            arm_obj, side, db_pos, Vector((-sx * math.cos(ang), 0.0, math.sin(ang))).normalized(),
            Vector((0.0, 1.0, 0.0)), elbow_pole, Vector((0.0, -1.0, 0.0)), Vector((0.0, -1.0, 0.0)),
        )
        s2._set_bone_world_axes(arm_obj, f"Bone_Dumbbell_{side}", fist_pos, Vector((0.0, 1.0, 0.0)), Vector((-sx * 1.0, 0.0, 0.0)), Vector((0.0, 0.0, 1.0)))


def build_dumbbell_chest_fly(export_paths: list[Path]) -> dict:
    col, arm_obj = hrc.init_hybrid_rig_scene()
    s2._build_flat_bench_object(col, "Equip_Bench")
    for side in ("L", "R"):
        s2._add_ctrl_bone(arm_obj, f"Bone_Dumbbell_{side}")
        s2._parent_equip_to_bone(s2._build_dumbbell_object(col, f"Equip_Dumbbell_{side}"), arm_obj, f"Bone_Dumbbell_{side}")
    hrc.bake_dual_clip_frames(arm_obj, _pose_dumbbell_chest_fly)
    hrc.export_hybrid_clip_glb(arm_obj, export_paths)
    return {"frames": 100}


# ---------------------------------------------------------------------------
# 4. PEC DECK FLY (May ep nguc ngoi)
# ---------------------------------------------------------------------------
def _pose_pec_deck_fly(arm_obj, frame: int, depth: float, bad_form: bool) -> None:
    s2._reset_pose(arm_obj)
    protract = (1.0 - depth) * 14.0 if bad_form else 0.0
    _sit_upright_torso(arm_obj, Vector((0.0, 0.06, 0.56)), back_deg=84.0, lean_fwd_deg=protract)
    for side, sx in (("L", 1.0), ("R", -1.0)):
        hrc.pose_standing_leg_ik(arm_obj, side, (sx * 0.19, -0.44), Vector((sx * 0.22, -0.78, 0.58)), toe_out_x=0.0)
        pivot = Vector((sx * 0.38, 0.14, 1.62))
        # yaw=0 -> tay o phia truoc -Y; BadForm mo qua sau +25 deg ra sau vai
        yaw = math.radians(sx * (12.0 + (98.0 if bad_form else 72.0) * depth))
        ax_x = Vector((math.cos(yaw), math.sin(yaw), 0.0))
        ax_y = Vector((-math.sin(yaw), math.cos(yaw), 0.0))
        ax_z = Vector((0.0, 0.0, 1.0))
        s2._set_bone_world_axes(arm_obj, f"Bone_PecArm_{side}", pivot, ax_x, ax_y, ax_z)
        grip_pos = pivot + ax_x * (sx * 0.16) + ax_y * (-0.38) + ax_z * (-0.54)
        s2._solve_arm_grip_ik(
            arm_obj, side, grip_pos, Vector((0.0, -1.0, 0.0)), Vector((-sx * 1.0, 0.0, 0.0)),
            Vector((sx * 0.85, 0.30, -0.35)).normalized(), Vector((0.0, 0.0, -1.0)), Vector((0.0, 0.0, -1.0)),
        )


def build_pec_deck_fly(export_paths: list[Path]) -> dict:
    col, arm_obj = hrc.init_hybrid_rig_scene()
    hrc._build_pec_deck_machine(col, arm_obj)
    hrc.bake_dual_clip_frames(arm_obj, _pose_pec_deck_fly)
    hrc.export_hybrid_clip_glb(arm_obj, export_paths)
    return {"frames": 100}


# ---------------------------------------------------------------------------
# 5. DUMBBELL PULLOVER (Nam ghe phang keo ta qua dau)
# ---------------------------------------------------------------------------
def _pose_dumbbell_pullover(arm_obj, frame: int, depth: float, bad_form: bool) -> None:
    s2._reset_pose(arm_obj)
    # Dich nguoi lui ve dau +Y cua ghe phang (pelvis_y=-0.06 -> vai Y=0.37, dau cuoi ghe) de ta qua dau vuot khoi mep ghe khong cat ghe
    hrc.pose_bench_supine_spine(arm_obj, pelvis_y=-0.06, bench_top_z=0.43, hip_bridge_z=0.052 * depth if bad_form else 0.0)
    for side, sx in (("L", 1.0), ("R", -1.0)):
        hrc.pose_standing_leg_ik(arm_obj, side, (sx * 0.22, -0.40), Vector((sx * 0.28, -0.60, 0.55)), toe_out_x=0.0)

    ang = math.radians(10.0 + (88.0 if bad_form else 76.0) * depth)
    arm_len = 0.52
    sh_y, sh_z = 0.37, 0.58
    db_pos = Vector((0.0, sh_y + arm_len * math.sin(ang), sh_z + arm_len * math.cos(ang)))
    s2._set_bone_world_axes(arm_obj, "Bone_Dumbbell", db_pos, Vector((0.0, 0.0, 1.0)), Vector((1.0, 0.0, 0.0)), Vector((0.0, 1.0, 0.0)))
    for side, sx in (("L", 1.0), ("R", -1.0)):
        s2._solve_arm_grip_ik(
            arm_obj, side, db_pos + Vector((sx * 0.05, 0.0, 0.0)),
            Vector((0.0, 0.5, 0.86)).normalized(), Vector((0.0, 1.0, 0.0)),
            Vector((sx * (0.75 if bad_form else 0.35), -0.60, -0.35)).normalized(),
            Vector((0.0, -1.0, 0.0)), Vector((0.0, -1.0, 0.0)),
        )


def build_dumbbell_pullover(export_paths: list[Path]) -> dict:
    col, arm_obj = hrc.init_hybrid_rig_scene()
    s2._add_ctrl_bone(arm_obj, "Bone_Dumbbell")
    s2._build_flat_bench_object(col, "Equip_Bench")
    s2._parent_equip_to_bone(s2._build_dumbbell_object(col, "Equip_Dumbbell"), arm_obj, "Bone_Dumbbell")
    hrc.bake_dual_clip_frames(arm_obj, _pose_dumbbell_pullover)
    hrc.export_hybrid_clip_glb(arm_obj, export_paths)
    return {"frames": 100}


# ---------------------------------------------------------------------------
# 6. T-BAR ROW (Keo thanh T-Bar)
# ---------------------------------------------------------------------------
def _pose_t_bar_row(arm_obj, frame: int, depth: float, bad_form: bool) -> None:
    s2._reset_pose(arm_obj)
    if bad_form:
        # Loi: giat dung nguoi len (+20 deg) theo da & gu lung tren khi ha ta
        pelvis_y = 0.24 - 0.06 * (1.0 - depth)
        s2._set_bone_world_head(arm_obj, "Pelvis", Vector((0.0, pelvis_y, 0.80)))
        b1 = math.radians(38.0 + 24.0 * depth)
        b2 = math.radians(42.0 + 30.0 * depth)
        s2._aim_bone_world(arm_obj, "Pelvis", Vector((0.0, -math.sin(b1), math.cos(b1))).normalized(), Vector((1.0, 0.0, 0.0)))
        s2._aim_bone_world(arm_obj, "Spine_01", Vector((0.0, -math.sin(b1), math.cos(b1))).normalized(), Vector((1.0, 0.0, 0.0)))
        s2._aim_bone_world(arm_obj, "Spine_02", Vector((0.0, -math.sin(b2), math.cos(b2))).normalized(), Vector((1.0, 0.0, 0.0)))
        s2._aim_bone_world(arm_obj, "Spine_03", Vector((0.0, -math.sin(b2), math.cos(b2))).normalized(), Vector((1.0, 0.0, 0.0)))
    else:
        s2._set_bone_world_head(arm_obj, "Pelvis", Vector((0.0, 0.24, 0.78)))
        t_dir = Vector((0.0, -math.sin(math.radians(60.0)), math.cos(math.radians(60.0)))).normalized()
        for bname in ("Pelvis", "Spine_01", "Spine_02", "Spine_03"):
            s2._aim_bone_world(arm_obj, bname, t_dir, Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Neck", Vector((0.0, -0.58, 0.81)).normalized(), Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Head", Vector((0.0, -0.45, 0.89)).normalized(), Vector((1.0, 0.0, 0.0)))

    _stand_legs(arm_obj, x=0.18, y=0.08)

    # T-Bar xoay quanh pivot (0, -0.96, 0.09); tay cam cao hon truc 8cm theo bar_up
    elev_deg = (42.0 - 18.0 * depth) if not bad_form else (46.0 - 20.0 * depth)
    rad = math.radians(elev_deg)
    bar_dir = Vector((0.0, math.cos(rad), math.sin(rad))).normalized()
    bar_up = Vector((1.0, 0.0, 0.0)).cross(bar_dir).normalized()
    pivot = Vector((0.0, -0.96, 0.09))
    s2._set_bone_world_axes(arm_obj, "Bone_TBar", pivot, Vector((1.0, 0.0, 0.0)), bar_dir, bar_up)
    grip_center = pivot + bar_dir * 1.06 + bar_up * 0.08
    for side, sx in (("L", 1.0), ("R", -1.0)):
        s2._solve_arm_grip_ik(
            arm_obj, side, grip_center + Vector((sx * 0.11, 0.0, 0.0)),
            Vector((-sx * 0.25, 0.25, -0.93)).normalized(), Vector((-sx * 1.0, 0.0, 0.0)),
            Vector((sx * 0.45, 0.72, 0.52)).normalized(), Vector((0.0, -1.0, 0.0)), Vector((0.0, -1.0, 0.0)),
        )


def build_t_bar_row(export_paths: list[Path]) -> dict:
    col, arm_obj = hrc.init_hybrid_rig_scene()
    hrc._build_tbar_row_object(col, arm_obj)
    hrc.bake_dual_clip_frames(arm_obj, _pose_t_bar_row)
    hrc.export_hybrid_clip_glb(arm_obj, export_paths)
    return {"frames": 100}


# ---------------------------------------------------------------------------
# 7. CHEST-SUPPORTED DUMBBELL ROW (Keo ta don tua nguc tren ghe doc 30 deg)
# ---------------------------------------------------------------------------
def _pose_chest_supported_row(arm_obj, frame: int, depth: float, bad_form: bool) -> None:
    s2._reset_pose(arm_obj)
    rad = math.radians(30.0)
    # Nam SAP (PRONE) tua nguc len ghe doc 30 deg: dau huong +Y/+Z, lung huong len (+normal_pad) bang roll=(-1,0,0)!
    # Chu y khi quay mat +Y, UpperArm_L nam o ben -X_world (sx_w=-1) va UpperArm_R nam o +X_world (sx_w=+1).
    lift = 0.055 * (1.0 - depth) if bad_form else 0.0
    s2._set_bone_world_head(arm_obj, "Pelvis", Vector((0.0, -0.18, 0.56 + lift)))
    torso_dir = Vector((0.0, math.cos(rad + 0.16 * lift * 10), math.sin(rad + 0.16 * lift * 10))).normalized()
    for bname in ("Pelvis", "Spine_01", "Spine_02", "Spine_03"):
        s2._aim_bone_world(arm_obj, bname, torso_dir, Vector((-1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Neck", Vector((0.0, 0.65, 0.76)).normalized(), Vector((-1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Head", Vector((0.0, 0.85, 0.52)).normalized(), Vector((-1.0, 0.0, 0.0)))

    for side, sx_w in (("L", -1.0), ("R", 1.0)):
        hrc.pose_standing_leg_ik(arm_obj, side, (sx_w * 0.24, -0.52), Vector((sx_w * 0.28, -0.25, 0.45)), toe_out_x=0.0)
        if bad_form:
            db_pos = Vector((sx_w * 0.30, 0.18 - 0.10 * depth, 0.82 - 0.36 * depth))
            elbow_pole = Vector((sx_w * 0.90, -0.10, 0.35)).normalized()
        else:
            db_pos = Vector((sx_w * 0.28, 0.08 + 0.12 * depth, 0.78 - 0.36 * depth))
            elbow_pole = Vector((sx_w * 0.35, -0.55, 0.75)).normalized()
        fist_pos = s2._solve_arm_grip_ik(
            arm_obj, side, db_pos, Vector((0.0, 0.0, -1.0)), Vector((0.0, 1.0, 0.0)),
            elbow_pole, Vector((0.0, 1.0, 0.0)), Vector((0.0, 1.0, 0.0)),
        )
        s2._set_bone_world_axes(arm_obj, f"Bone_Dumbbell_{side}", fist_pos, Vector((0.0, 1.0, 0.0)), Vector((-sx_w * 1.0, 0.0, 0.0)), Vector((0.0, 0.0, 1.0)))


def build_chest_supported_dumbbell_row(export_paths: list[Path]) -> dict:
    col, arm_obj = hrc.init_hybrid_rig_scene()
    s2._build_incline_bench_object(col, "Equip_Bench_Incline", angle_deg=30.0)
    for side in ("L", "R"):
        s2._add_ctrl_bone(arm_obj, f"Bone_Dumbbell_{side}")
        s2._parent_equip_to_bone(s2._build_dumbbell_object(col, f"Equip_Dumbbell_{side}"), arm_obj, f"Bone_Dumbbell_{side}")
    hrc.bake_dual_clip_frames(arm_obj, _pose_chest_supported_row)
    hrc.export_hybrid_clip_glb(arm_obj, export_paths)
    return {"frames": 100}


# ---------------------------------------------------------------------------
# 8 & 9. BARBELL SHRUG & DUMBBELL SHRUG (Nho vai Barbell / Dumbbell)
# ---------------------------------------------------------------------------
def _pose_shrug_common(arm_obj, frame: int, depth: float, bad_form: bool, use_barbell: bool) -> None:
    s2._reset_pose(arm_obj)
    # depth=0 -> dinh nhun cau vai len tai; depth=1 -> tha vai xuong cang co cau vai
    lift = 1.0 - depth
    roll_y = 0.055 * math.sin(math.pi * lift) if bad_form else 0.0  # Loi: xoay tron vai & ruon co ve truoc
    s2._set_bone_world_head(arm_obj, "Pelvis", Vector((0.0, 0.02, 0.92)))
    torso_dir = Vector((0.0, -0.02, 1.0)).normalized()
    for bname in ("Pelvis", "Spine_01", "Spine_02", "Spine_03"):
        s2._aim_bone_world(arm_obj, bname, torso_dir, Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Neck", Vector((0.0, -0.22 if bad_form else -0.03, 0.97)).normalized(), Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Head", Vector((0.0, -0.18 if bad_form else -0.02, 0.98)).normalized(), Vector((1.0, 0.0, 0.0)))
    _stand_legs(arm_obj)

    for side, sx in (("L", 1.0), ("R", -1.0)):
        # Clavicle nang len 22 deg khi nhun vai, neu bad_form xoay tron them roll_y
        s2._aim_bone_world(arm_obj, f"Clavicle_{side}", Vector((sx * 0.96, roll_y, 0.34 * lift - 0.06)).normalized(), Vector((0.0, -1.0, 0.0)))

    z_arm = 0.78 + 0.065 * lift
    y_arm = (-0.12 if use_barbell else -0.02) - roll_y
    elbow_gap = 0.04 * lift if bad_form else 0.0
    if use_barbell:
        fists = []
        for side, sx in (("L", 1.0), ("R", -1.0)):
            fists.append(
                s2._solve_arm_grip_ik(
                    arm_obj, side, Vector((sx * 0.25, y_arm, z_arm + elbow_gap)),
                    Vector((0.0, 0.0, -1.0)), Vector((-sx * 1.0, 0.0, 0.0)),
                    Vector((sx * 0.35, 0.85, 0.30)).normalized(), Vector((0.0, -1.0, 0.0)), Vector((0.0, -1.0, 0.0)),
                )
            )
        s2._set_bone_world_head(arm_obj, "Bone_Barbell", Vector((0.0, 0.5 * (fists[0].y + fists[1].y), 0.5 * (fists[0].z + fists[1].z))))
    else:
        for side, sx in (("L", 1.0), ("R", -1.0)):
            fist_pos = s2._solve_arm_grip_ik(
                arm_obj, side, Vector((sx * 0.27, y_arm, z_arm + elbow_gap)),
                Vector((0.0, 0.0, -1.0)), Vector((0.0, -1.0, 0.0)),
                Vector((sx * 0.45, 0.85, 0.20)).normalized(), Vector((0.0, -1.0, 0.0)), Vector((0.0, -1.0, 0.0)),
            )
            s2._set_bone_world_axes(arm_obj, f"Bone_Dumbbell_{side}", fist_pos, Vector((0.0, 1.0, 0.0)), Vector((-sx * 1.0, 0.0, 0.0)), Vector((0.0, 0.0, 1.0)))


def build_barbell_shrug(export_paths: list[Path]) -> dict:
    col, arm_obj = hrc.init_hybrid_rig_scene()
    s2._add_ctrl_bone(arm_obj, "Bone_Barbell")
    s2._parent_equip_to_bone(s2._build_barbell_object(col, "Equip_Barbell"), arm_obj, "Bone_Barbell")
    hrc.bake_dual_clip_frames(arm_obj, lambda a, f, d, bad: _pose_shrug_common(a, f, d, bad, True))
    hrc.export_hybrid_clip_glb(arm_obj, export_paths)
    return {"frames": 100}


def build_dumbbell_shrug(export_paths: list[Path]) -> dict:
    col, arm_obj = hrc.init_hybrid_rig_scene()
    for side in ("L", "R"):
        s2._add_ctrl_bone(arm_obj, f"Bone_Dumbbell_{side}")
        s2._parent_equip_to_bone(s2._build_dumbbell_object(col, f"Equip_Dumbbell_{side}"), arm_obj, f"Bone_Dumbbell_{side}")
    hrc.bake_dual_clip_frames(arm_obj, lambda a, f, d, bad: _pose_shrug_common(a, f, d, bad, False))
    hrc.export_hybrid_clip_glb(arm_obj, export_paths)
    return {"frames": 100}


# ---------------------------------------------------------------------------
# 10..13. VAI: ARNOLD PRESS, REAR DELT FLY, FRONT RAISE, UPRIGHT ROW
# ---------------------------------------------------------------------------
def _pose_arnold_press(arm_obj, frame: int, depth: float, bad_form: bool) -> None:
    s2._reset_pose(arm_obj)
    arch = 10.0 * (1.0 - depth) if bad_form else 0.0
    _sit_upright_torso(arm_obj, Vector((0.0, -0.15 - (0.04 * (1.0 - depth) if bad_form else 0.0), 0.53)), back_deg=80.0, arch_fwd_deg=arch)
    for side, sx in (("L", 1.0), ("R", -1.0)):
        hrc.pose_standing_leg_ik(arm_obj, side, (sx * 0.21, -0.44), Vector((sx * 0.24, -0.78, 0.58)), toe_out_x=0.0)
        # depth=1 -> xoay tay vao truoc nguc (X=+-0.16, Y=-0.22, Z=1.32); depth=0 -> day cao qua dau (X=+-0.18, Y=0.0, Z=1.84)
        rot_t = 1.0 - depth
        db_pos = Vector((sx * (0.16 + 0.12 * math.sin(math.pi * rot_t) + (0.08 * depth if bad_form else 0.0)), -0.22 * (1.0 - rot_t), 1.32 + 0.52 * rot_t - (0.06 * depth if bad_form else 0.0)))
        elbow_pole = Vector((sx * (0.85 if bad_form else 0.45), -0.72 * (1.0 - rot_t) + 0.2 * rot_t, -0.40)).normalized()
        fist_pos = s2._solve_arm_grip_ik(
            arm_obj, side, db_pos, Vector((0.0, 0.0, 1.0)), Vector((sx * (1.0 - 2.0 * rot_t), 0.0, 0.0)).normalized(),
            elbow_pole, Vector((0.0, -1.0, 0.0)), Vector((0.0, -1.0, 0.0)),
        )
        yaw = math.radians(sx * 70.0 * (1.0 - rot_t))
        s2._set_bone_world_axes(arm_obj, f"Bone_Dumbbell_{side}", fist_pos, Vector((math.cos(yaw), math.sin(yaw), 0.0)), Vector((-math.sin(yaw), math.cos(yaw), 0.0)), Vector((0.0, 0.0, 1.0)))


def build_arnold_press(export_paths: list[Path]) -> dict:
    col, arm_obj = hrc.init_hybrid_rig_scene()
    s2._build_incline_bench_object(col, "Equip_Bench_Upright80", angle_deg=80.0)
    for side in ("L", "R"):
        s2._add_ctrl_bone(arm_obj, f"Bone_Dumbbell_{side}")
        s2._parent_equip_to_bone(s2._build_dumbbell_object(col, f"Equip_Dumbbell_{side}"), arm_obj, f"Bone_Dumbbell_{side}")
    hrc.bake_dual_clip_frames(arm_obj, _pose_arnold_press)
    hrc.export_hybrid_clip_glb(arm_obj, export_paths)
    return {"frames": 100}


def _pose_dumbbell_rear_delt_fly(arm_obj, frame: int, depth: float, bad_form: bool) -> None:
    s2._reset_pose(arm_obj)
    # Bad: giat than dung len (35 deg) lay da + nhun vai
    hinge_deg = (62.0 - 28.0 * (1.0 - depth)) if bad_form else 66.0
    s2._set_bone_world_head(arm_obj, "Pelvis", Vector((0.0, 0.16, 0.86)))
    t_dir = Vector((0.0, -math.sin(math.radians(hinge_deg)), math.cos(math.radians(hinge_deg)))).normalized()
    for bname in ("Pelvis", "Spine_01", "Spine_02", "Spine_03"):
        s2._aim_bone_world(arm_obj, bname, t_dir, Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Neck", Vector((0.0, -0.78, 0.62)).normalized(), Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Head", Vector((0.0, -0.68, 0.73)).normalized(), Vector((1.0, 0.0, 0.0)))
    _stand_legs(arm_obj, x=0.16, y=0.05)

    import bpy  # type: ignore
    bpy.context.view_layer.update()
    elev = 1.0 - depth  # 0=hai ta o duoi chan, 1=dang rong ngang vai sau
    for side, sx in (("L", 1.0), ("R", -1.0)):
        sh_pos = (arm_obj.matrix_world @ arm_obj.pose.bones[f"UpperArm_{side}"].matrix).translation
        ang = math.radians(10.0 + 78.0 * elev)
        db_pos = sh_pos + Vector((sx * 0.50 * math.sin(ang), 0.14 * elev if bad_form else 0.04 * elev, -0.50 * math.cos(ang)))
        fist_pos = s2._solve_arm_grip_ik(
            arm_obj, side, db_pos, Vector((sx * 0.2, 0.0, -1.0)).normalized(), Vector((0.0, 1.0, 0.0)),
            Vector((sx * 0.45, 0.75, 0.45)).normalized(), Vector((0.0, 1.0, 0.0)), Vector((0.0, 1.0, 0.0)),
        )
        s2._set_bone_world_axes(arm_obj, f"Bone_Dumbbell_{side}", fist_pos, Vector((0.0, 1.0, 0.0)), Vector((-sx * 1.0, 0.0, 0.0)), Vector((0.0, 0.0, 1.0)))


def build_dumbbell_rear_delt_fly(export_paths: list[Path]) -> dict:
    col, arm_obj = hrc.init_hybrid_rig_scene()
    for side in ("L", "R"):
        s2._add_ctrl_bone(arm_obj, f"Bone_Dumbbell_{side}")
        s2._parent_equip_to_bone(s2._build_dumbbell_object(col, f"Equip_Dumbbell_{side}"), arm_obj, f"Bone_Dumbbell_{side}")
    hrc.bake_dual_clip_frames(arm_obj, _pose_dumbbell_rear_delt_fly)
    hrc.export_hybrid_clip_glb(arm_obj, export_paths)
    return {"frames": 100}


def _pose_dumbbell_front_raise(arm_obj, frame: int, depth: float, bad_form: bool) -> None:
    s2._reset_pose(arm_obj)
    elev = 1.0 - depth
    lean_deg = (-16.0 * elev + 4.0) if bad_form else 2.0
    s2._set_bone_world_head(arm_obj, "Pelvis", Vector((0.0, 0.02 - 0.05 * elev if bad_form else 0.02, 0.92)))
    t_dir = Vector((0.0, -math.sin(math.radians(lean_deg)), math.cos(math.radians(lean_deg)))).normalized()
    for bname in ("Pelvis", "Spine_01", "Spine_02", "Spine_03"):
        s2._aim_bone_world(arm_obj, bname, t_dir, Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Neck", Vector((0.0, -0.04, 1.0)).normalized(), Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Head", Vector((0.0, -0.02, 1.0)).normalized(), Vector((1.0, 0.0, 0.0)))
    _stand_legs(arm_obj)

    import bpy  # type: ignore
    bpy.context.view_layer.update()
    for side, sx in (("L", 1.0), ("R", -1.0)):
        sh_pos = (arm_obj.matrix_world @ arm_obj.pose.bones[f"UpperArm_{side}"].matrix).translation
        ang = math.radians(10.0 + (112.0 if bad_form else 82.0) * elev)
        db_pos = sh_pos + Vector((sx * 0.02, -0.52 * math.sin(ang), -0.52 * math.cos(ang)))
        fist_pos = s2._solve_arm_grip_ik(
            arm_obj, side, db_pos, Vector((0.0, -math.sin(ang), -math.cos(ang))).normalized(),
            Vector((-sx * 1.0, 0.0, 0.0)), Vector((sx * 0.25, 0.72, -0.60)).normalized(),
            Vector((0.0, -1.0, 0.0)), Vector((0.0, -1.0, 0.0)),
        )
        s2._set_bone_world_axes(arm_obj, f"Bone_Dumbbell_{side}", fist_pos, Vector((1.0, 0.0, 0.0)), Vector((0.0, 1.0, 0.0)), Vector((0.0, 0.0, 1.0)))


def build_dumbbell_front_raise(export_paths: list[Path]) -> dict:
    col, arm_obj = hrc.init_hybrid_rig_scene()
    for side in ("L", "R"):
        s2._add_ctrl_bone(arm_obj, f"Bone_Dumbbell_{side}")
        s2._parent_equip_to_bone(s2._build_dumbbell_object(col, f"Equip_Dumbbell_{side}"), arm_obj, f"Bone_Dumbbell_{side}")
    hrc.bake_dual_clip_frames(arm_obj, _pose_dumbbell_front_raise)
    hrc.export_hybrid_clip_glb(arm_obj, export_paths)
    return {"frames": 100}


def _pose_barbell_upright_row(arm_obj, frame: int, depth: float, bad_form: bool) -> None:
    s2._reset_pose(arm_obj)
    elev = 1.0 - depth
    s2._set_bone_world_head(arm_obj, "Pelvis", Vector((0.0, 0.02, 0.92)))
    t_dir = Vector((0.0, -0.08 * elev if bad_form else -0.02, 1.0)).normalized()
    for bname in ("Pelvis", "Spine_01", "Spine_02", "Spine_03"):
        s2._aim_bone_world(arm_obj, bname, t_dir, Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Neck", Vector((0.0, -0.04, 1.0)).normalized(), Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Head", Vector((0.0, -0.02, 1.0)).normalized(), Vector((1.0, 0.0, 0.0)))
    _stand_legs(arm_obj)

    # Bad: nam hep tay (X=+-0.11) va keo qua cao toi cam (Z=1.50) gay chen ep mom cung vai; Good: rong bang vai (0.24), keo ngang nguc tren (Z=1.28)
    grip_x = 0.11 if bad_form else 0.24
    bar_z = 0.79 + (0.68 if bad_form else 0.48) * elev
    bar_y = -0.15
    fists = []
    for side, sx in (("L", 1.0), ("R", -1.0)):
        fists.append(
            s2._solve_arm_grip_ik(
                arm_obj, side, Vector((sx * grip_x, bar_y, bar_z)),
                Vector((0.0, 0.0, -1.0)), Vector((-sx * 1.0, 0.0, 0.0)),
                Vector((sx * 0.72, 0.25, 0.65)).normalized(), Vector((0.0, -1.0, 0.0)), Vector((0.0, -1.0, 0.0)),
            )
        )
    s2._set_bone_world_head(arm_obj, "Bone_Barbell", Vector((0.0, 0.5 * (fists[0].y + fists[1].y), 0.5 * (fists[0].z + fists[1].z))))


def build_barbell_upright_row(export_paths: list[Path]) -> dict:
    col, arm_obj = hrc.init_hybrid_rig_scene()
    s2._add_ctrl_bone(arm_obj, "Bone_Barbell")
    s2._parent_equip_to_bone(s2._build_barbell_object(col, "Equip_Barbell"), arm_obj, "Bone_Barbell")
    hrc.bake_dual_clip_frames(arm_obj, _pose_barbell_upright_row)
    hrc.export_hybrid_clip_glb(arm_obj, export_paths)
    return {"frames": 100}


# ---------------------------------------------------------------------------
# 14..16. TAY TRUOC: PREACHER CURL, CONCENTRATION CURL, EZ BAR REVERSE CURL
# ---------------------------------------------------------------------------
def _pose_preacher_curl(arm_obj, frame: int, depth: float, bad_form: bool) -> None:
    s2._reset_pose(arm_obj)
    # Nguoi ngoi o Y=0.08, nghieng nguoi VE TRUOC (-Y) 22 deg de bap tay & khuyu ty mat truoc dem doc 48 deg
    lift = 0.05 * _pulse(frame, 52, 88) if bad_form else 0.0
    fwd_lean = 22.0 - (14.0 * _pulse(frame, 52, 88) if bad_form else 0.0)
    s2._set_bone_world_head(arm_obj, "Pelvis", Vector((0.0, 0.08 - 0.5 * lift, 0.59 + lift)))
    t_dir = Vector((0.0, -math.sin(math.radians(fwd_lean)), math.cos(math.radians(fwd_lean)))).normalized()
    for bname in ("Pelvis", "Spine_01", "Spine_02", "Spine_03"):
        s2._aim_bone_world(arm_obj, bname, t_dir, Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Neck", Vector((0.0, -0.25, 0.97)).normalized(), Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Head", Vector((0.0, -0.18, 0.98)).normalized(), Vector((1.0, 0.0, 0.0)))
    for side, sx in (("L", 1.0), ("R", -1.0)):
        hrc.pose_standing_leg_ik(arm_obj, side, (sx * 0.22, -0.05), Vector((sx * 0.24, -0.78, 0.52)), toe_out_x=0.0)

    # Khuyu ty phia truoc-tren mat phang dem doc 48 deg, khong cat qua dem
    curl_deg = 122.0 - (108.0 if bad_form else 88.0) * depth
    rad = math.radians(curl_deg)
    forearm_dir = Vector((0.0, -math.cos(rad), math.sin(rad))).normalized()
    elbow_y, elbow_z = -0.31, 0.96
    bar_pos = Vector((0.0, elbow_y, elbow_z)) + forearm_dir * 0.275
    fists = []
    for side, sx in (("L", 1.0), ("R", -1.0)):
        fists.append(
            s2._solve_arm_grip_ik(
                arm_obj, side, bar_pos + Vector((sx * 0.18, 0.0, 0.0)),
                forearm_dir, Vector((sx * 1.0, 0.0, 0.0)), Vector((sx * 0.18, 0.70, -0.68)).normalized(),
                Vector((0.0, -1.0, 0.0)), forearm_dir.cross(Vector((1.0, 0.0, 0.0))).normalized(),
            )
        )
    s2._set_bone_world_head(arm_obj, "Bone_Barbell", Vector((0.0, 0.5 * (fists[0].y + fists[1].y), 0.5 * (fists[0].z + fists[1].z))))


def build_preacher_curl(export_paths: list[Path]) -> dict:
    col, arm_obj = hrc.init_hybrid_rig_scene()
    s2._add_ctrl_bone(arm_obj, "Bone_Barbell")
    hrc._build_preacher_bench_object(col, "Equip_PreacherBench")
    s2._parent_equip_to_bone(s2._build_barbell_object(col, "Equip_Barbell"), arm_obj, "Bone_Barbell")
    hrc.bake_dual_clip_frames(arm_obj, _pose_preacher_curl)
    hrc.export_hybrid_clip_glb(arm_obj, export_paths)
    return {"frames": 100}


def _pose_concentration_curl(arm_obj, frame: int, depth: float, bad_form: bool) -> None:
    s2._reset_pose(arm_obj)
    # Ngoi ghe, khuyu phai (R) ty mat trong dui phai, tay trai chong goi. BadForm: giat nguoi ngả lung len +18 deg lay da
    lean_fwd = (46.0 - 16.0 * (1.0 - depth)) if bad_form else 48.0
    s2._set_bone_world_head(arm_obj, "Pelvis", Vector((0.0, 0.14, 0.52)))
    t_dir = Vector((0.0, -math.sin(math.radians(lean_fwd)), math.cos(math.radians(lean_fwd)))).normalized()
    for bname in ("Pelvis", "Spine_01", "Spine_02", "Spine_03"):
        s2._aim_bone_world(arm_obj, bname, t_dir, Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Neck", Vector((0.0, -0.45, 0.89)).normalized(), Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Head", Vector((0.0, -0.35, 0.94)).normalized(), Vector((1.0, 0.0, 0.0)))

    for side, sx in (("L", 1.0), ("R", -1.0)):
        hrc.pose_standing_leg_ik(arm_obj, side, (sx * 0.24, -0.34), Vector((sx * 0.26, -0.78, 0.52)), toe_out_x=0.1)

    # Tay L chong len dui L
    s2._solve_arm_grip_ik(arm_obj, "L", Vector((0.24, -0.26, 0.54)), Vector((0.0, -0.5, -0.86)).normalized(), Vector((-1.0, 0.0, 0.0)), Vector((0.45, 0.80, 0.35)).normalized(), Vector((0.0, -1.0, 0.0)), Vector((0.0, -1.0, 0.0)))
    # Tay R cuon ta don (-X)
    curl_deg = 126.0 - 102.0 * depth
    rad = math.radians(curl_deg)
    f_dir = Vector((0.0, -math.sin(rad), -math.cos(rad))).normalized()
    elbow_r = Vector((-0.18, -0.28 + (0.08 * (1.0 - depth) if bad_form else 0.0), 0.52 + (0.08 * (1.0 - depth) if bad_form else 0.0)))
    db_pos = elbow_r + f_dir * 0.285
    fist_r = s2._solve_arm_grip_ik(
        arm_obj, "R", db_pos, f_dir, Vector((-1.0, 0.0, 0.0)),
        Vector((-0.18, 0.65, -0.72)).normalized(), Vector((0.0, -1.0, 0.0)), f_dir.cross(Vector((1.0, 0.0, 0.0))).normalized(),
    )
    s2._set_bone_world_axes(arm_obj, "Bone_Dumbbell_R", fist_r, Vector((1.0, 0.0, 0.0)), Vector((0.0, 1.0, 0.0)), Vector((0.0, 0.0, 1.0)))


def build_concentration_curl(export_paths: list[Path]) -> dict:
    col, arm_obj = hrc.init_hybrid_rig_scene()
    s2._build_flat_bench_object(col, "Equip_Bench")
    s2._add_ctrl_bone(arm_obj, "Bone_Dumbbell_R")
    s2._parent_equip_to_bone(s2._build_dumbbell_object(col, "Equip_Dumbbell_R"), arm_obj, "Bone_Dumbbell_R")
    hrc.bake_dual_clip_frames(arm_obj, _pose_concentration_curl)
    hrc.export_hybrid_clip_glb(arm_obj, export_paths)
    return {"frames": 100}


def build_ez_bar_reverse_curl(export_paths: list[Path]) -> dict:
    # Dung chung kinematic chuan voi Barbell Bicep Curl (chi khac pronated wrist roll + cang tay)
    col, arm_obj = hrc.init_hybrid_rig_scene()
    s2._add_ctrl_bone(arm_obj, "Bone_Barbell")
    s2._parent_equip_to_bone(s2._build_barbell_object(col, "Equip_Barbell"), arm_obj, "Bone_Barbell")

    def _pose_rev(arm, frame, depth, bad):
        from build_fixed_39_exercises import _pose_standing_bicep_curl_common
        _pose_standing_bicep_curl_common(arm, frame, depth, bad, "barbell")

    hrc.bake_dual_clip_frames(arm_obj, _pose_rev)
    hrc.export_hybrid_clip_glb(arm_obj, export_paths)
    return {"frames": 100}


# ---------------------------------------------------------------------------
# 17 & 18. TAY SAU: DUMBBELL TRICEP KICKBACK, CABLE OVERHEAD TRICEP EXT
# ---------------------------------------------------------------------------
def _pose_dumbbell_tricep_kickback(arm_obj, frame: int, depth: float, bad_form: bool) -> None:
    s2._reset_pose(arm_obj)
    # Gap than ~62 deg. Bad: vung ca canh tay tren/vai xuong theo da khi duoi khuyu, nhap nho than
    hinge_deg = (62.0 - 16.0 * (1.0 - depth)) if bad_form else 62.0
    s2._set_bone_world_head(arm_obj, "Pelvis", Vector((0.0, 0.16, 0.86)))
    t_dir = Vector((0.0, -math.sin(math.radians(hinge_deg)), math.cos(math.radians(hinge_deg)))).normalized()
    for bname in ("Pelvis", "Spine_01", "Spine_02", "Spine_03"):
        s2._aim_bone_world(arm_obj, bname, t_dir, Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Neck", Vector((0.0, -0.78, 0.62)).normalized(), Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Head", Vector((0.0, -0.68, 0.73)).normalized(), Vector((1.0, 0.0, 0.0)))
    _stand_legs(arm_obj, x=0.16, y=0.05)

    import bpy  # type: ignore
    bpy.context.view_layer.update()
    # depth=0 -> duoi thang tay ra sau (+Y); depth=1 -> gap khuyu 90 deg xuong san (-Z)
    ext = 1.0 - depth
    ang = math.radians(5.0 + 82.0 * ext)
    for side, sx in (("L", 1.0), ("R", -1.0)):
        sh_pos = (arm_obj.matrix_world @ arm_obj.pose.bones[f"UpperArm_{side}"].matrix).translation
        elbow_drop = (0.14 * (1.0 - ext) if bad_form else 0.0)
        elbow_anchor = Vector((sx * 0.23, sh_pos.y + 0.24, sh_pos.z + 0.03 - elbow_drop))
        forearm_dir = Vector((0.0, math.sin(ang), -math.cos(ang))).normalized()
        db_pos = elbow_anchor + forearm_dir * 0.285
        fist_pos = s2._solve_arm_grip_ik(
            arm_obj, side, db_pos, forearm_dir, Vector((0.0, 1.0, 0.0)),
            Vector((sx * 0.25, 0.45, 0.85)).normalized(), Vector((0.0, 0.0, 1.0)), forearm_dir.cross(Vector((1.0, 0.0, 0.0))).normalized(),
        )
        # Dat truc ta vuong goc cang tay & dung banh ta sach se khong cham Forearm
        db_axis = Vector((0.0, -math.cos(ang), -math.sin(ang))).normalized()
        s2._set_bone_world_axes(arm_obj, f"Bone_Dumbbell_{side}", fist_pos, db_axis, Vector((1.0, 0.0, 0.0)), db_axis.cross(Vector((1.0, 0.0, 0.0))).normalized())


def build_dumbbell_tricep_kickback(export_paths: list[Path]) -> dict:
    col, arm_obj = hrc.init_hybrid_rig_scene()
    for side in ("L", "R"):
        s2._add_ctrl_bone(arm_obj, f"Bone_Dumbbell_{side}")
        s2._parent_equip_to_bone(s2._build_dumbbell_object(col, f"Equip_Dumbbell_{side}"), arm_obj, f"Bone_Dumbbell_{side}")
    hrc.bake_dual_clip_frames(arm_obj, _pose_dumbbell_tricep_kickback)
    hrc.export_hybrid_clip_glb(arm_obj, export_paths)
    return {"frames": 100}


def _pose_cable_overhead_tricep_ext(arm_obj, frame: int, depth: float, bad_form: bool, pulley_pos: Vector) -> None:
    s2._reset_pose(arm_obj)
    # Thap cap o Y=-0.92 sau lung; nguoi quay mat ve +Y (roll_x = -X, L tai -X, R tai +X) & nghieng +16 deg ve +Y
    lean_deg = (24.0 if bad_form else 16.0)
    s2._set_bone_world_head(arm_obj, "Pelvis", Vector((0.0, 0.08, 0.91)))
    t_dir = Vector((0.0, math.sin(math.radians(lean_deg)), math.cos(math.radians(lean_deg)))).normalized()
    for bname in ("Pelvis", "Spine_01", "Spine_02", "Spine_03"):
        s2._aim_bone_world(arm_obj, bname, t_dir, Vector((-1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Neck", Vector((0.0, 0.20, 0.98)).normalized(), Vector((-1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Head", Vector((0.0, 0.12, 0.99)).normalized(), Vector((-1.0, 0.0, 0.0)))

    # Chan ben trai (L) tai -X dung truoc (+0.24), chan phai (R) tai +X buoc sau (-0.18); goi va ban chan deu huong +Y
    s2._solve_two_bone_ik_world(arm_obj, "Thigh_L", "Calf_L", Vector((-0.15, 0.24, 0.092)), Vector((-0.16, 0.85, 0.25)), Vector((-1.0, 0.0, 0.0)), Vector((-1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Foot_L", Vector((0.0, 0.94, -0.34)), Vector((-1.0, 0.0, 0.0)))
    s2._solve_two_bone_ik_world(arm_obj, "Thigh_R", "Calf_R", Vector((0.15, -0.18, 0.092)), Vector((0.16, 0.80, 0.25)), Vector((-1.0, 0.0, 0.0)), Vector((-1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Foot_R", Vector((0.0, 0.88, -0.47)), Vector((-1.0, 0.0, 0.0)))

    ext = 1.0 - depth
    hand_x = 0.17 + 0.05 * ext
    hand_y = -0.02 + 0.38 * ext
    hand_z = 1.62 + 0.22 * ext
    mid = Vector((0.0, hand_y, hand_z))
    to_pulley = (pulley_pos - mid).normalized()
    split_pos = mid + to_pulley * 0.28
    hub_x = Vector((1.0, 0.0, 0.0))
    s2._set_bone_world_axes(arm_obj, "Bone_RopeHub", split_pos, hub_x, to_pulley, hub_x.cross(to_pulley).normalized())
    c_vec = split_pos - pulley_pos
    s2._set_bone_world_head(arm_obj, "Bone_Cable_FacePull", pulley_pos)
    s2._aim_bone_world(arm_obj, "Bone_Cable_FacePull", c_vec.normalized(), Vector((1.0, 0.0, 0.0)))
    arm_obj.pose.bones["Bone_Cable_FacePull"].scale = Vector((1.0, max(0.05, c_vec.length), 1.0))

    # Khi quay mat ve +Y: L nam ben -X (wx_sign = -1), R nam ben +X (wx_sign = +1); khuyu huong +Y & hoi mo ngang
    for side, wx_sign in (("L", -1.0), ("R", 1.0)):
        elbow_pole = Vector((wx_sign * (0.90 if bad_form else 0.30), 0.72, 0.62)).normalized()
        fist_pos = s2._solve_arm_grip_ik(
            arm_obj, side, Vector((wx_sign * hand_x, hand_y, hand_z)),
            Vector((0.0, 0.90, 0.43)).normalized(), Vector((-wx_sign * 1.0, 0.0, 0.0)), elbow_pole,
            Vector((0.0, 1.0, 0.0)), Vector((0.0, 1.0, 0.0)),
        )
        b_vec = (fist_pos - (split_pos - fist_pos).normalized() * 0.025) - split_pos
        s2._set_bone_world_head(arm_obj, f"Bone_RopeBranch_{side}", split_pos)
        s2._aim_bone_world(arm_obj, f"Bone_RopeBranch_{side}", b_vec.normalized(), Vector((0.0, 1.0, 0.0)))
        arm_obj.pose.bones[f"Bone_RopeBranch_{side}"].scale = Vector((1.0, max(0.04, b_vec.length), 1.0))
        s2._set_bone_world_head(arm_obj, f"Bone_RopeKnob_{side}", fist_pos - (split_pos - fist_pos).normalized() * 0.025)


def build_cable_overhead_tricep_ext(export_paths: list[Path]) -> dict:
    col, arm_obj = hrc.init_hybrid_rig_scene()
    pulley_pos = Vector((0.0, -0.92, 1.48))
    for bname in ("Bone_Cable_FacePull", "Bone_RopeHub", "Bone_RopeBranch_L", "Bone_RopeBranch_R", "Bone_RopeKnob_L", "Bone_RopeKnob_R"):
        s2._add_ctrl_bone(arm_obj, bname)
    _, hub, cab, branches, knobs = s2._build_cable_rope_station(col, pulley_pos=pulley_pos)
    for obj, bn in (
        (cab, "Bone_Cable_FacePull"),
        (hub, "Bone_RopeHub"),
        (branches["L"], "Bone_RopeBranch_L"),
        (branches["R"], "Bone_RopeBranch_R"),
        (knobs["L"], "Bone_RopeKnob_L"),
        (knobs["R"], "Bone_RopeKnob_R"),
    ):
        s2._parent_equip_to_bone(obj, arm_obj, bn)
    hrc.bake_dual_clip_frames(arm_obj, lambda a, f, d, bad: _pose_cable_overhead_tricep_ext(a, f, d, bad, pulley_pos), key_scale=True)
    hrc.export_hybrid_clip_glb(arm_obj, export_paths)
    return {"frames": 100}


# ---------------------------------------------------------------------------
# 19..24. CHAN & MONG: FRONT SQUAT, SUMO DEADLIFT, BULGARIAN SPLIT SQUAT, HACK SQUAT, STEP-UP, SEATED CALF
# ---------------------------------------------------------------------------
def _pose_front_squat(arm_obj, frame: int, depth: float, bad_form: bool) -> None:
    import bpy  # type: ignore
    s2._reset_pose(arm_obj)
    # Bad: giong lung tren gu (chest collapse) & ha thap khuyu tay lam don lan ve truoc + Knee Valgus
    pelvis_y = 0.02 + (0.20 * depth if bad_form else 0.16 * depth)
    pelvis_z = 0.90 - (0.36 * depth if bad_form else 0.43 * depth)
    s2._set_bone_world_head(arm_obj, "Pelvis", Vector((0.0, pelvis_y, pelvis_z)))
    if bad_form:
        for bname, deg in (("Pelvis", 5.0 + 26.0 * depth), ("Spine_01", 5.0 + 34.0 * depth), ("Spine_02", 5.0 + 44.0 * depth), ("Spine_03", 5.0 + 52.0 * depth)):
            r = math.radians(deg)
            s2._aim_bone_world(arm_obj, bname, Vector((0.0, -math.sin(r), math.cos(r))).normalized(), Vector((1.0, 0.0, 0.0)))
    else:
        t_rad = math.radians(4.0 + 13.0 * depth)
        t_dir = Vector((0.0, -math.sin(t_rad), math.cos(t_rad))).normalized()
        for bname in ("Pelvis", "Spine_01", "Spine_02", "Spine_03"):
            s2._aim_bone_world(arm_obj, bname, t_dir, Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Neck", Vector((0.0, -0.22 * depth, 0.97)).normalized(), Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Head", Vector((0.0, -0.10 * depth, 0.995)).normalized(), Vector((1.0, 0.0, 0.0)))

    for side, sx in (("L", 1.0), ("R", -1.0)):
        kp = Vector((-sx * 0.56 * depth, -0.82, 0.14)) if bad_form else Vector((sx * 0.28, -0.95, 0.16))
        hrc.pose_standing_leg_ik(arm_obj, side, (sx * 0.18, 0.05), kp, heel_lift_m=0.022 * depth if bad_form else 0.0, toe_out_x=0.14)

    bpy.context.view_layer.update()
    sp3_mat = arm_obj.matrix_world @ arm_obj.pose.bones["Spine_03"].matrix
    bar_pos = sp3_mat.translation + sp3_mat.col[1].to_3d().normalized() * 0.08 + (-sp3_mat.col[0].to_3d()).normalized() * 0.125
    s2._set_bone_world_head(arm_obj, "Bone_Barbell", bar_pos)
    for side, sx in (("L", 1.0), ("R", -1.0)):
        elbow_pole = Vector((sx * 0.38, -0.78, -0.18 if bad_form else 0.55)).normalized()
        s2._solve_arm_grip_ik(
            arm_obj, side, bar_pos + Vector((sx * 0.25, 0.0, 0.0)), Vector((0.0, 0.65, 0.76)).normalized(),
            Vector((-sx * 1.0, 0.0, 0.0)), elbow_pole, Vector((0.0, -1.0, 0.0)), Vector((0.0, -1.0, 0.0)),
        )


def build_front_squat(export_paths: list[Path]) -> dict:
    col, arm_obj = hrc.init_hybrid_rig_scene()
    s2._add_ctrl_bone(arm_obj, "Bone_Barbell")
    s2._build_squat_rack_object(col, "Equip_SquatRack")
    s2._parent_equip_to_bone(s2._build_barbell_object(col, "Equip_Barbell"), arm_obj, "Bone_Barbell")
    hrc.bake_dual_clip_frames(arm_obj, _pose_front_squat)
    hrc.export_hybrid_clip_glb(arm_obj, export_paths)
    return {"frames": 100}


def _pose_sumo_deadlift(arm_obj, frame: int, depth: float, bad_form: bool) -> None:
    s2._reset_pose(arm_obj)
    hinge = depth ** 0.80
    if bad_form:
        # Loi: mong ban len qua som (strip lift) + gu lung duoi + chum goi trong
        pelvis_y = 0.02 + 0.18 * hinge
        pelvis_z = 0.90 - 0.24 * depth
        s2._set_bone_world_head(arm_obj, "Pelvis", Vector((0.0, pelvis_y, pelvis_z)))
        for bname, deg in (("Pelvis", 4.0 + 48.0 * hinge), ("Spine_01", 4.0 + 62.0 * hinge), ("Spine_02", 4.0 + 74.0 * hinge), ("Spine_03", 4.0 + 82.0 * hinge)):
            r = math.radians(deg)
            s2._aim_bone_world(arm_obj, bname, Vector((0.0, -math.sin(r), math.cos(r))).normalized(), Vector((1.0, 0.0, 0.0)))
    else:
        pelvis_y = 0.02 + 0.16 * hinge
        pelvis_z = 0.90 - 0.34 * hinge
        s2._set_bone_world_head(arm_obj, "Pelvis", Vector((0.0, pelvis_y, pelvis_z)))
        t_rad = math.radians(2.0 + 46.0 * hinge)
        t_dir = Vector((0.0, -math.sin(t_rad), math.cos(t_rad))).normalized()
        for bname in ("Pelvis", "Spine_01", "Spine_02", "Spine_03"):
            s2._aim_bone_world(arm_obj, bname, t_dir, Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Neck", Vector((0.0, -0.45 * hinge, 0.89)).normalized(), Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Head", Vector((0.0, -0.25 * hinge, 0.97)).normalized(), Vector((1.0, 0.0, 0.0)))

    for side, sx in (("L", 1.0), ("R", -1.0)):
        kp = Vector((-sx * 0.40 * depth, -0.85, 0.25)) if bad_form else Vector((sx * 0.65, -0.75, 0.20))
        hrc.pose_standing_leg_ik(arm_obj, side, (sx * 0.36, 0.04), kp, toe_out_x=0.45)

    bar_pos = Vector((0.0, -0.10 - 0.06 * depth if bad_form else -0.10, 0.86 - 0.56 * depth))
    fists = []
    for side, sx in (("L", 1.0), ("R", -1.0)):
        fists.append(
            s2._solve_arm_grip_ik(
                arm_obj, side, bar_pos + Vector((sx * 0.17, 0.0, 0.0)),
                Vector((0.0, 0.08, -0.996)).normalized(), Vector((-sx * 1.0, 0.0, 0.0)),
                Vector((sx * 0.24, 0.86, 0.18)).normalized(), Vector((0.0, -0.95, 0.0)), Vector((0.0, -0.95, 0.0)),
            )
        )
    s2._set_bone_world_head(arm_obj, "Bone_Barbell", Vector((0.0, 0.5 * (fists[0].y + fists[1].y), 0.5 * (fists[0].z + fists[1].z))))


def build_sumo_deadlift(export_paths: list[Path]) -> dict:
    col, arm_obj = hrc.init_hybrid_rig_scene()
    s2._add_ctrl_bone(arm_obj, "Bone_Barbell")
    s2._parent_equip_to_bone(s2._build_barbell_object(col, "Equip_Barbell"), arm_obj, "Bone_Barbell")
    hrc.bake_dual_clip_frames(arm_obj, _pose_sumo_deadlift)
    hrc.export_hybrid_clip_glb(arm_obj, export_paths)
    return {"frames": 100}


def _pose_bulgarian_split_squat(arm_obj, frame: int, depth: float, bad_form: bool) -> None:
    import bpy  # type: ignore
    s2._reset_pose(arm_obj)
    if bad_form:
        # Goi truoc lao qua mui chan + Knee Valgus + do lung 28 deg
        pelvis_pos = Vector((0.0, -0.02 - 0.09 * depth, 0.85 - 0.25 * depth))
        s2._set_bone_world_head(arm_obj, "Pelvis", pelvis_pos)
        t_rad = math.radians(8.0 + 22.0 * depth)
    else:
        pelvis_pos = Vector((0.0, -0.02, 0.85 - 0.30 * depth))
        s2._set_bone_world_head(arm_obj, "Pelvis", pelvis_pos)
        t_rad = math.radians(10.0)
    t_dir = Vector((0.0, -math.sin(t_rad), math.cos(t_rad))).normalized()
    for bname in ("Pelvis", "Spine_01", "Spine_02", "Spine_03"):
        s2._aim_bone_world(arm_obj, bname, t_dir, Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Neck", Vector((0.0, -0.10, 0.99)).normalized(), Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Head", Vector((0.0, -0.05, 0.998)).normalized(), Vector((1.0, 0.0, 0.0)))

    # Chan L tru truoc san; Chan R gac len PlyoBox phia sau (+0.68m Y, Z=0.42)
    kp_l = Vector((-0.45 * depth, -0.82, 0.14)) if bad_form else Vector((0.14, -0.96, 0.16))
    hrc.pose_standing_leg_ik(arm_obj, "L", (0.14, -0.28), kp_l, heel_lift_m=0.02 * depth if bad_form else 0.0, toe_out_x=0.0)
    s2._solve_two_bone_ik_world(arm_obj, "Thigh_R", "Calf_R", Vector((-0.14, 0.50, 0.47)), Vector((-0.12, -0.90, -0.40)).normalized(), Vector((1.0, 0.0, 0.0)), Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Foot_R", Vector((0.0, 0.85, -0.52)).normalized(), Vector((1.0, 0.0, 0.0)))

    bpy.context.view_layer.update()
    for side, sx in (("L", 1.0), ("R", -1.0)):
        sh_pos = (arm_obj.matrix_world @ arm_obj.pose.bones[f"UpperArm_{side}"].matrix).translation
        db_pos = Vector((sx * max(0.25, abs(sh_pos.x) + 0.04), sh_pos.y - 0.02, sh_pos.z - 0.54))
        fist_pos = s2._solve_arm_grip_ik(arm_obj, side, db_pos, Vector((0.0, 0.0, -1.0)), Vector((0.0, -1.0, 0.0)), Vector((sx * 0.50, 0.82, 0.22)).normalized(), Vector((0.0, -0.85, 0.52)).normalized(), Vector((0.0, -0.85, 0.52)).normalized())
        s2._set_bone_world_axes(arm_obj, f"Bone_Dumbbell_{side}", fist_pos, Vector((0.0, 1.0, 0.0)), Vector((-sx * 1.0, 0.0, 0.0)), Vector((0.0, 0.0, 1.0)))


def build_bulgarian_split_squat(export_paths: list[Path]) -> dict:
    col, arm_obj = hrc.init_hybrid_rig_scene()
    hrc._build_plyo_box_object(col, "Equip_PlyoBox", center=(0.0, 0.68, 0.21), size=(0.56, 0.40, 0.42))
    for side in ("L", "R"):
        s2._add_ctrl_bone(arm_obj, f"Bone_Dumbbell_{side}")
        s2._parent_equip_to_bone(s2._build_dumbbell_object(col, f"Equip_Dumbbell_{side}"), arm_obj, f"Bone_Dumbbell_{side}")
    hrc.bake_dual_clip_frames(arm_obj, _pose_bulgarian_split_squat)
    hrc.export_hybrid_clip_glb(arm_obj, export_paths)
    return {"frames": 100}


def _pose_hack_squat_machine(arm_obj, frame: int, depth: float, bad_form: bool) -> None:
    s2._reset_pose(arm_obj)
    ang = math.radians(48.0)
    rail_dir = Vector((0.0, math.cos(ang), math.sin(ang)))
    pad_n = Vector((0.0, -math.sin(ang), math.cos(ang)))
    slide = -0.36 * depth
    sled_pos = Vector((0.0, 0.28, 0.85)) + rail_dir * slide
    s2._set_bone_world_axes(arm_obj, "Bone_HackSled", sled_pos, Vector((1.0, 0.0, 0.0)), rail_dir, pad_n)

    butt_wink = pad_n * (0.04 * depth) + rail_dir * (-0.025 * depth) if bad_form else Vector((0.0, 0.0, 0.0))
    pelvis_pos = sled_pos + rail_dir * 0.04 + pad_n * 0.14 + butt_wink
    s2._set_bone_world_head(arm_obj, "Pelvis", pelvis_pos)
    t_dir = Vector((0.0, math.cos(math.radians(48.0 - (14.0 * depth if bad_form else 0.0))), math.sin(math.radians(48.0 - (14.0 * depth if bad_form else 0.0))))).normalized()
    for bname in ("Pelvis", "Spine_01", "Spine_02", "Spine_03"):
        s2._aim_bone_world(arm_obj, bname, t_dir, Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Neck", Vector((0.0, 0.50, 0.86)).normalized(), Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Head", Vector((0.0, 0.35, 0.94)).normalized(), Vector((1.0, 0.0, 0.0)))

    for side, sx in (("L", 1.0), ("R", -1.0)):
        heel_lift = 0.025 * depth if bad_form else 0.0
        ankle_pos = Vector((sx * 0.16, -0.26, 0.29 + heel_lift))
        kp = Vector((-sx * 0.48 * depth, -0.78, 0.56)) if bad_form else Vector((sx * 0.22, -0.78, 0.56))
        s2._solve_two_bone_ik_world(arm_obj, f"Thigh_{side}", f"Calf_{side}", ankle_pos, kp.normalized(), Vector((1.0, 0.0, 0.0)), Vector((1.0, 0.0, 0.0)))
        s2._aim_bone_world(arm_obj, f"Foot_{side}", Vector((0.0, -0.82, -0.57)).normalized(), Vector((1.0, 0.0, 0.0)))
        # Tay bam tay nam ben ngoai dem vai
        grip = sled_pos + rail_dir * 0.54 + pad_n * 0.20 + Vector((sx * 0.26, 0.0, 0.0))
        s2._solve_arm_grip_ik(arm_obj, side, grip, Vector((0.0, -0.70, 0.70)).normalized(), Vector((-sx * 1.0, 0.0, 0.0)), Vector((sx * 0.65, 0.55, -0.50)).normalized(), Vector((0.0, 1.0, 0.0)), Vector((0.0, 1.0, 0.0)))


def build_hack_squat_machine(export_paths: list[Path]) -> dict:
    col, arm_obj = hrc.init_hybrid_rig_scene()
    hrc._build_hack_squat_machine(col, arm_obj)
    hrc.bake_dual_clip_frames(arm_obj, _pose_hack_squat_machine)
    hrc.export_hybrid_clip_glb(arm_obj, export_paths)
    return {"frames": 100}


def _pose_dumbbell_step_up(arm_obj, frame: int, depth: float, bad_form: bool) -> None:
    import bpy  # type: ignore
    s2._reset_pose(arm_obj)
    # depth=0 -> dung tren PlyoBox (Z=0.40); depth=1 -> buoc chan R xuong san phia +Y, chan L van dat tren buc Z=0.40
    up = 1.0 - depth
    pelvis_z = 0.90 + 0.36 * up
    pelvis_y = 0.15 - 0.45 * up + (0.04 * depth if bad_form else 0.0)
    s2._set_bone_world_head(arm_obj, "Pelvis", Vector((0.0, pelvis_y, pelvis_z)))
    t_rad = math.radians((30.0 * (1.0 - up) if bad_form else 12.0 * (1.0 - up)) + 4.0)
    t_dir = Vector((0.0, -math.sin(t_rad), math.cos(t_rad))).normalized()
    for bname in ("Pelvis", "Spine_01", "Spine_02", "Spine_03"):
        s2._aim_bone_world(arm_obj, bname, t_dir, Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Neck", Vector((0.0, -0.08, 0.996)).normalized(), Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Head", Vector((0.0, -0.04, 0.999)).normalized(), Vector((1.0, 0.0, 0.0)))

    # Chan L luon dat tren PlyoBox Z=0.38; chan R tu san (Z=0) buoc len buc (Z=0.38)
    kp_l = Vector((-0.52 * depth, -0.82, 0.25)) if bad_form else Vector((0.16, -0.95, 0.25))
    hrc.pose_standing_leg_ik(arm_obj, "L", (0.15, -0.34), kp_l, floor_z=0.38, toe_out_x=0.0)
    ry = 0.14 - 0.48 * up
    rz = 0.38 * (up ** 0.7)
    hrc.pose_standing_leg_ik(arm_obj, "R", (-0.15, ry), Vector((-0.15, -0.92, 0.22)), floor_z=rz, toe_out_x=0.0)

    bpy.context.view_layer.update()
    for side, sx in (("L", 1.0), ("R", -1.0)):
        sh_pos = (arm_obj.matrix_world @ arm_obj.pose.bones[f"UpperArm_{side}"].matrix).translation
        db_pos = Vector((sx * max(0.25, abs(sh_pos.x) + 0.04), sh_pos.y - 0.02, sh_pos.z - 0.54))
        fist_pos = s2._solve_arm_grip_ik(arm_obj, side, db_pos, Vector((0.0, 0.0, -1.0)), Vector((0.0, -1.0, 0.0)), Vector((sx * 0.50, 0.82, 0.22)).normalized(), Vector((0.0, -0.85, 0.52)).normalized(), Vector((0.0, -0.85, 0.52)).normalized())
        s2._set_bone_world_axes(arm_obj, f"Bone_Dumbbell_{side}", fist_pos, Vector((0.0, 1.0, 0.0)), Vector((-sx * 1.0, 0.0, 0.0)), Vector((0.0, 0.0, 1.0)))


def build_dumbbell_step_up(export_paths: list[Path]) -> dict:
    col, arm_obj = hrc.init_hybrid_rig_scene()
    hrc._build_plyo_box_object(col, "Equip_PlyoBox", center=(0.0, -0.44, 0.19), size=(0.56, 0.46, 0.38))
    for side in ("L", "R"):
        s2._add_ctrl_bone(arm_obj, f"Bone_Dumbbell_{side}")
        s2._parent_equip_to_bone(s2._build_dumbbell_object(col, f"Equip_Dumbbell_{side}"), arm_obj, f"Bone_Dumbbell_{side}")
    hrc.bake_dual_clip_frames(arm_obj, _pose_dumbbell_step_up)
    hrc.export_hybrid_clip_glb(arm_obj, export_paths)
    return {"frames": 100}


def _pose_seated_calf_raise(arm_obj, frame: int, depth: float, bad_form: bool) -> None:
    s2._reset_pose(arm_obj)
    _sit_upright_torso(arm_obj, Vector((0.0, 0.26, 0.59)), back_deg=86.0)
    u = (frame - 1) / 99.0
    eff = min(0.55, 0.15 + 0.40 * (math.sin(2.0 * math.pi * u) ** 2)) if bad_form else depth
    # Got nang len/ha sau tren be mui chan (Y=-0.34); pivot don goi Z=0.55 de thanh don khong cat dui
    heel_z = 0.185 - 0.105 * eff
    foot_pitch = -0.35 + 0.65 * eff
    s2._set_bone_world_axes(arm_obj, "Bone_CalfArm", Vector((0.0, -0.45, 0.54)), Vector((1.0, 0.0, 0.0)), Vector((0.0, 1.0, 0.06 - 0.16 * eff)).normalized(), Vector((0.0, -(0.06 - 0.16 * eff), 1.0)).normalized())
    for side, sx in (("L", 1.0), ("R", -1.0)):
        s2._solve_two_bone_ik_world(arm_obj, f"Thigh_{side}", f"Calf_{side}", Vector((sx * 0.15, -0.25, heel_z)), Vector((sx * 0.15, -0.75, 0.65)).normalized(), Vector((1.0, 0.0, 0.0)), Vector((1.0, 0.0, 0.0)))
        s2._aim_bone_world(arm_obj, f"Foot_{side}", Vector((0.0, -0.92, foot_pitch)).normalized(), Vector((1.0, 0.0, 0.0)))
        # Tay dat len thanh tay nam cua don goi
        s2._solve_arm_grip_ik(arm_obj, side, Vector((sx * 0.16, -0.22, 0.70 - 0.04 * eff)), Vector((0.0, -0.6, -0.8)).normalized(), Vector((-sx * 1.0, 0.0, 0.0)), Vector((sx * 0.5, 0.7, -0.5)).normalized(), Vector((0.0, 1.0, 0.0)), Vector((0.0, 1.0, 0.0)))


def build_seated_calf_raise(export_paths: list[Path]) -> dict:
    col, arm_obj = hrc.init_hybrid_rig_scene()
    hrc._build_seated_calf_machine(col, arm_obj)
    frames = [1, 10, 20, 30, 40, 45, 50, 55, 65, 75, 85, 92, 100]
    hrc.bake_dual_clip_frames(arm_obj, _pose_seated_calf_raise, frames=frames)
    hrc.export_hybrid_clip_glb(arm_obj, export_paths)
    return {"frames": 100}


# ---------------------------------------------------------------------------
# 25. FARMER'S WALK (Xach ta don buoc di giu thang than)
# ---------------------------------------------------------------------------
def _pose_farmers_walk(arm_obj, frame: int, depth: float, bad_form: bool) -> None:
    import bpy  # type: ignore
    s2._reset_pose(arm_obj)
    # 2 buoc chan tai cho C1 muot: cycle theta = 2*pi*(frame-1)/99
    ph = 2.0 * math.pi * (frame - 1) / 99.0
    stride = math.sin(ph)
    # Bad: gu vai lao nguoi ve truoc 20 deg & lac hong ngang +-0.06m (Trendelenburg gait)
    sway_x = 0.055 * stride if bad_form else 0.008 * stride
    lean_deg = 18.0 if bad_form else 3.0
    s2._set_bone_world_head(arm_obj, "Pelvis", Vector((sway_x, 0.0, 0.91 - 0.03 * abs(stride))))
    t_dir = Vector((0.06 * stride if bad_form else 0.0, -math.sin(math.radians(lean_deg)), math.cos(math.radians(lean_deg)))).normalized()
    for bname in ("Pelvis", "Spine_01", "Spine_02", "Spine_03"):
        s2._aim_bone_world(arm_obj, bname, t_dir, Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Neck", Vector((0.0, -0.05, 0.998)).normalized(), Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Head", Vector((0.0, -0.02, 0.999)).normalized(), Vector((1.0, 0.0, 0.0)))

    # Chan buoc luan phien L/R muot tren mat san
    for side, sx, sgn in (("L", 1.0, 1.0), ("R", -1.0, -1.0)):
        st = sgn * stride
        ay = -0.22 * st
        az = 0.08 * max(0.0, st)
        hrc.pose_standing_leg_ik(arm_obj, side, (sx * 0.15, ay), Vector((sx * 0.16, -0.92, 0.35)), floor_z=az, toe_out_x=0.0)

    bpy.context.view_layer.update()
    for side, sx in (("L", 1.0), ("R", -1.0)):
        sh_pos = (arm_obj.matrix_world @ arm_obj.pose.bones[f"UpperArm_{side}"].matrix).translation
        db_pos = Vector((sx * (abs(sh_pos.x) + 0.055), sh_pos.y - 0.02, sh_pos.z - 0.55))
        fist_pos = s2._solve_arm_grip_ik(arm_obj, side, db_pos, Vector((0.0, 0.0, -1.0)), Vector((0.0, -1.0, 0.0)), Vector((sx * 0.45, 0.85, 0.20)).normalized(), Vector((0.0, -1.0, 0.0)), Vector((0.0, -1.0, 0.0)))
        s2._set_bone_world_axes(arm_obj, f"Bone_Dumbbell_{side}", fist_pos, Vector((0.0, 1.0, 0.0)), Vector((-sx * 1.0, 0.0, 0.0)), Vector((0.0, 0.0, 1.0)))


def build_farmers_walk(export_paths: list[Path]) -> dict:
    col, arm_obj = hrc.init_hybrid_rig_scene()
    for side in ("L", "R"):
        s2._add_ctrl_bone(arm_obj, f"Bone_Dumbbell_{side}")
        s2._parent_equip_to_bone(s2._build_dumbbell_object(col, f"Equip_Dumbbell_{side}"), arm_obj, f"Bone_Dumbbell_{side}")
    frames = [1, 13, 25, 38, 50, 63, 75, 88, 100]
    hrc.bake_dual_clip_frames(arm_obj, _pose_farmers_walk, frames=frames)
    hrc.export_hybrid_clip_glb(arm_obj, export_paths)
    return {"frames": 100}


NEW_GYM_25_BUILDERS = {
    "INCLINE_BARBELL_BENCH_PRESS": build_incline_barbell_bench_press,
    "DECLINE_BARBELL_BENCH_PRESS": build_decline_barbell_bench_press,
    "DUMBBELL_CHEST_FLY": build_dumbbell_chest_fly,
    "PEC_DECK_FLY": build_pec_deck_fly,
    "DUMBBELL_PULLOVER": build_dumbbell_pullover,
    "T_BAR_ROW": build_t_bar_row,
    "CHEST_SUPPORTED_DUMBBELL_ROW": build_chest_supported_dumbbell_row,
    "BARBELL_SHRUG": build_barbell_shrug,
    "DUMBBELL_SHRUG": build_dumbbell_shrug,
    "ARNOLD_PRESS": build_arnold_press,
    "DUMBBELL_REAR_DELT_FLY": build_dumbbell_rear_delt_fly,
    "DUMBBELL_FRONT_RAISE": build_dumbbell_front_raise,
    "BARBELL_UPRIGHT_ROW": build_barbell_upright_row,
    "PREACHER_CURL": build_preacher_curl,
    "CONCENTRATION_CURL": build_concentration_curl,
    "EZ_BAR_REVERSE_CURL": build_ez_bar_reverse_curl,
    "DUMBBELL_TRICEP_KICKBACK": build_dumbbell_tricep_kickback,
    "CABLE_OVERHEAD_TRICEP_EXT": build_cable_overhead_tricep_ext,
    "FRONT_SQUAT": build_front_squat,
    "SUMO_DEADLIFT": build_sumo_deadlift,
    "BULGARIAN_SPLIT_SQUAT": build_bulgarian_split_squat,
    "HACK_SQUAT_MACHINE": build_hack_squat_machine,
    "DUMBBELL_STEP_UP": build_dumbbell_step_up,
    "SEATED_CALF_RAISE": build_seated_calf_raise,
    "FARMERS_WALK": build_farmers_walk,
}
