# [OWNER: M2] 39 Bai tap Hien co voi Anim_BadForm da duoc sua chuan Co sinh hoc (Hybrid Rig)
"""
Khac phuc triet de cac loi Anim_BadForm phi logic tren 39 bai tap cu va xuat truc tiep
duoi dang Hybrid glTF-Native (clips/*.glb, khong chua mesh than nguoi):
  - Bench Press / Close-Grip Bench Press: vai & dau dan chat mat ghe, chi nhom nhe hong <= 5.5 cm pha day.
  - Incline DB Press: khong day than bay khoi ghe, xoa SNAP_ELBOW.
  - Barbell / Cable / Hammer / Incline Bicep Curl: tay VAN cuon du bien do (~60-72 deg), loi that la ngả lung vung hong & troi khuyu ra truoc, duong cong muot C1.
  - Plank: tinh giu suy sup vong that lung (lumbar hyperlordosis) & rướn cổ, bo nhap nho mong 30cm.
  - Standing Calf Raise: mui chan bam co dinh tren be, nhon nhe C1 nong khong giat frame 25/75.
  - Romanian Deadlift: 2 tay giu thang doc theo trong luc (~165-175 deg), cong lung duoi & don xa ong dong.
  - Barbell / Goblet Squat: mui chan bam san, chi nhon nhe got <= 2.8 cm + Knee Valgus + Good-Morning lean.
  - Leg Press / Leg Extension / Lying & Seated Leg Curl: chan/tay bam dung vi tri, loi Butt Wink / nhom nhe hong / khoa cung goi thuc te.
  - Walking Lunge: 2 ta don luon treo thang duoi vai theo trong luc (khong bay ngang +20 cm).
  - Cable Chest Fly / Cable Tricep Pushdown / Kettlebell Swing / Hip Thrust / Hanging Leg Raise / Wide-Grip Pullup / Lateral Raise: loai bo gap khop nguoc / snap / vang truc qua da.
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

from mathutils import Matrix, Quaternion, Vector  # type: ignore

_SCRIPT_DIR = str(Path(__file__).resolve().parent)
if _SCRIPT_DIR not in sys.path:
    sys.path.insert(0, _SCRIPT_DIR)

import build_mvp_exercises as mvp
import build_remaining_8_exercises as rem8
import build_sprint2_exercises as s2
import hybrid_rig_core as hrc


def _pulse(frame: int, start: int = 52, end: int = 92) -> float:
    return hrc.smooth_pulse(float(frame), float(start), float(end))


# ---------------------------------------------------------------------------
# 1. Fixed Bench Press & Close-Grip Bench Press & Incline DB Press
# ---------------------------------------------------------------------------
def _pose_barbell_bench_press_fixed(arm_obj, frame: int, depth: float, bad_form: bool) -> None:
    s2._reset_pose(arm_obj)
    hip_lift = 0.052 * max(depth * 0.45, _pulse(frame, 52, 88)) if bad_form else 0.0
    hrc.pose_bench_supine_spine(arm_obj, pelvis_y=-0.34, bench_top_z=0.43, hip_bridge_z=hip_lift)

    for side, sx in (("L", 1.0), ("R", -1.0)):
        hrc.pose_standing_leg_ik(
            arm_obj,
            side,
            ankle_base_xy=(sx * 0.22, -0.68),
            knee_pole=Vector((sx * 0.28, -0.85, 0.55)),
            floor_z=0.0,
            toe_out_x=0.0,
        )

    bar_y = 0.08 + (0.055 * depth if bad_form else -0.02 * depth)
    bar_z = 1.01 - 0.35 * depth
    fists: list[Vector] = []
    for side, sx in (("L", 1.0), ("R", -1.0)):
        palm_pos = Vector((sx * 0.34, bar_y, bar_z))
        elbow_pole = Vector((sx * 0.92, 0.08, -0.28)) if bad_form else Vector((sx * 0.56, -0.68, -0.47))
        fist_pos = s2._solve_arm_grip_ik(
            arm_obj,
            side,
            palm_pos,
            Vector((0.0, 0.0, 1.0)),
            Vector((-sx * 1.0, 0.0, 0.0)),
            elbow_pole.normalized(),
            Vector((0.0, -1.0, 0.0)),
            Vector((-sx * 1.0, -0.4, 0.0)).normalized(),
        )
        fists.append(fist_pos)
    s2._set_bone_world_head(
        arm_obj,
        "Bone_Barbell",
        Vector((0.0, 0.5 * (fists[0].y + fists[1].y), max(0.65, 0.5 * (fists[0].z + fists[1].z)))),
    )


def _pose_close_grip_bench_fixed(arm_obj, frame: int, depth: float, bad_form: bool) -> None:
    s2._reset_pose(arm_obj)
    hip_lift = 0.050 * max(depth * 0.45, _pulse(frame, 52, 88)) if bad_form else 0.0
    hrc.pose_bench_supine_spine(arm_obj, pelvis_y=-0.34, bench_top_z=0.43, hip_bridge_z=hip_lift)

    for side, sx in (("L", 1.0), ("R", -1.0)):
        hrc.pose_standing_leg_ik(
            arm_obj,
            side,
            ankle_base_xy=(sx * 0.22, -0.68),
            knee_pole=Vector((sx * 0.28, -0.85, 0.55)),
            floor_z=0.0,
            toe_out_x=0.0,
        )

    bar_y = 0.05 + (0.075 * depth if bad_form else -0.07 * depth)
    bar_z = 1.03 - (0.31 * depth if bad_form else 0.35 * depth)
    grip_x = 0.115 if bad_form else 0.195
    fists: list[Vector] = []
    for side, sx in (("L", 1.0), ("R", -1.0)):
        palm_pos = Vector((sx * grip_x, bar_y, bar_z))
        elbow_pole = Vector((sx * 0.90, 0.08, -0.26)) if bad_form else Vector((sx * 0.24, -0.88, -0.44))
        fist_pos = s2._solve_arm_grip_ik(
            arm_obj,
            side,
            palm_pos,
            Vector((0.0, 0.0, 1.0)),
            Vector((-sx * 1.0, 0.0, 0.0)),
            elbow_pole.normalized(),
            Vector((0.0, -1.0, 0.0)),
            Vector((-sx * 0.6, -0.8, 0.0)).normalized(),
        )
        fists.append(fist_pos)
    s2._set_bone_world_head(
        arm_obj,
        "Bone_Barbell",
        Vector((0.0, 0.5 * (fists[0].y + fists[1].y), max(0.66, 0.5 * (fists[0].z + fists[1].z)))),
    )


def _pose_incline_dumbbell_press_fixed(arm_obj, frame: int, depth: float, bad_form: bool) -> None:
    s2._reset_pose(arm_obj)
    rad = math.radians(30.0)
    # Giu vai dan sat dem doc 30 deg, chi hoi uon that lung nhe (0.03m) khi bad_form
    pelvis_pos = Vector((0.0, -0.14 - (0.025 * depth if bad_form else 0.0), 0.56 + (0.015 * depth if bad_form else 0.0)))
    s2._set_bone_world_head(arm_obj, "Pelvis", pelvis_pos)
    p_ang = rad + (math.radians(-6.0 * depth) if bad_form else 0.0)
    s_ang = rad + (math.radians(4.0 * depth) if bad_form else 0.0)
    s2._aim_bone_world(arm_obj, "Pelvis", Vector((0.0, math.cos(p_ang), math.sin(p_ang))).normalized(), Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Spine_01", Vector((0.0, math.cos(s_ang), math.sin(s_ang))).normalized(), Vector((1.0, 0.0, 0.0)))
    for bname in ("Spine_02", "Spine_03"):
        s2._aim_bone_world(arm_obj, bname, Vector((0.0, math.cos(rad), math.sin(rad))).normalized(), Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Neck", Vector((0.0, 0.78, 0.63)).normalized(), Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Head", Vector((0.0, 0.62, 0.78)).normalized(), Vector((1.0, 0.0, 0.0)))

    for side, sx in (("L", 1.0), ("R", -1.0)):
        hrc.pose_standing_leg_ik(arm_obj, side, (sx * 0.22, -0.58), Vector((sx * 0.27, -0.82, 0.56)), toe_out_x=0.0)
        if bad_form:
            db_x = sx * (0.18 + 0.22 * depth)
            db_y = 0.06 + 0.11 * depth
            db_z = 1.37 - 0.40 * depth
            elbow_pole = Vector((sx * 0.90, 0.10, -0.38))
        else:
            db_x = sx * (0.15 + 0.17 * depth)
            db_y = 0.05 + 0.04 * depth
            db_z = 1.38 - 0.39 * depth
            elbow_pole = Vector((sx * 0.56, -0.68, -0.46))

        fist_pos = s2._solve_arm_grip_ik(
            arm_obj,
            side,
            Vector((db_x, db_y, db_z)),
            Vector((0.0, 0.0, 1.0)),
            Vector((-sx * 1.0, 0.0, 0.0)),
            elbow_pole.normalized(),
            Vector((0.0, -1.0, 0.0)),
            Vector((0.0, -1.0, 0.0)),
        )
        yaw = math.radians(-sx * 18.0)
        s2._set_bone_world_axes(
            arm_obj,
            f"Bone_Dumbbell_{side}",
            fist_pos,
            Vector((math.cos(yaw), math.sin(yaw), 0.0)),
            Vector((-math.sin(yaw), math.cos(yaw), 0.0)),
            Vector((0.0, 0.0, 1.0)),
        )


# ---------------------------------------------------------------------------
# 2. Fixed Bicep Curls (Barbell, Cable, Hammer, Incline) — tay cuon du bien do!
# ---------------------------------------------------------------------------
def _pose_standing_bicep_curl_common(
    arm_obj,
    frame: int,
    depth: float,
    bad_form: bool,
    mode: str,
    pulley_pos: Vector | None = None,
) -> None:
    s2._reset_pose(arm_obj)
    # Chu ky cur: depth=0 (dinh co co -> curl_deg=128) <-> depth=1 (duoi thang -> curl_deg=18)
    # Khi bad_form: pha keo len (concentric 55->100) nga lung ra sau lay da (-16 deg) & truot khuyu ra truoc
    mom = _pulse(frame, 55, 92) if bad_form else 0.0
    if bad_form:
        # Phat luc keo tu day: nga lung ra sau roi tro ve; pha ha tha nhanh muot
        lean_deg = -15.0 * mom + 7.0 * depth
        pelvis_y = 0.02 - 0.05 * mom + 0.03 * depth
    else:
        lean_deg = 1.5
        pelvis_y = 0.02

    s2._set_bone_world_head(arm_obj, "Pelvis", Vector((0.0, pelvis_y, 0.92)))
    torso_dir = Vector((0.0, -math.sin(math.radians(lean_deg)), math.cos(math.radians(lean_deg)))).normalized()
    s2._aim_bone_world(arm_obj, "Pelvis", torso_dir, Vector((1.0, 0.0, 0.0)))
    for bname in ("Spine_01", "Spine_02", "Spine_03"):
        s2._aim_bone_world(arm_obj, bname, torso_dir, Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Neck", Vector((0.0, -0.03, 1.0)).normalized(), Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Head", Vector((0.0, -0.02, 1.0)).normalized(), Vector((1.0, 0.0, 0.0)))

    for side, sx in (("L", 1.0), ("R", -1.0)):
        hrc.pose_standing_leg_ik(arm_obj, side, (sx * 0.16, 0.03), Vector((sx * 0.17, -0.85, 0.45)))

    # Tinh goc cuon cang tay luon dat dinh ~126 deg (khuyu gap sau ~54-65 deg)
    if mode == "hammer" and bad_form:
        # Tha roi nhanh hon o eccentric (C1 smooth) nhung van cuon du dinh ~122 deg
        u_fast = 1.0 - (1.0 - depth) ** 1.35 if frame < 50 else depth
        curl_deg = 124.0 - 104.0 * u_fast
    else:
        curl_deg = 128.0 - 106.0 * depth

    curl_rad = math.radians(curl_deg)
    forearm_dir = Vector((0.0, -math.sin(curl_rad), -math.cos(curl_rad))).normalized()

    # Lay vi tri vai thuc te de dat khuyu luon nam trong tam voi cua UpperArm (khong bi keo cang thang!)
    import bpy  # type: ignore
    bpy.context.view_layer.update()
    sh_l = (arm_obj.matrix_world @ arm_obj.pose.bones["UpperArm_L"].matrix).translation
    sh_r = (arm_obj.matrix_world @ arm_obj.pose.bones["UpperArm_R"].matrix).translation
    sh_mid = 0.5 * (sh_l + sh_r)

    if bad_form:
        # Khuyu truot ra truoc (-Y) 0.10m + hoi nhac nhe khi cuon
        elb_fwd = -0.05 - 0.09 * (1.0 - depth) - 0.04 * mom
        elbow_y = sh_mid.y + elb_fwd
        elbow_z = sh_mid.z - 0.255 + 0.03 * (1.0 - depth)
    else:
        elbow_y = sh_mid.y - 0.03
        elbow_z = sh_mid.z - 0.275

    if mode in ("barbell", "cable"):
        bar_pos = Vector((0.0, elbow_y, elbow_z)) + forearm_dir * 0.285
        roll_upper = Vector((0.0, -1.0, 0.15)).normalized()
        roll_lower = forearm_dir.cross(Vector((1.0, 0.0, 0.0))).normalized()
        grip_x = 0.22 if mode == "barbell" else 0.19
        fists: list[Vector] = []
        for side, sx in (("L", 1.0), ("R", -1.0)):
            palm_pos = bar_pos + Vector((sx * grip_x, 0.0, 0.0))
            side_pole = Vector((sx * 0.18, 0.85, -0.50)).normalized()
            fist_pos = s2._solve_arm_grip_ik(
                arm_obj, side, palm_pos, forearm_dir, Vector((sx * 1.0, 0.0, 0.0)), side_pole, roll_upper, roll_lower
            )
            fists.append(fist_pos)
        bar_mid = Vector((0.0, 0.5 * (fists[0].y + fists[1].y), 0.5 * (fists[0].z + fists[1].z)))
        if mode == "barbell":
            s2._set_bone_world_head(arm_obj, "Bone_Barbell", bar_mid)
        else:
            assert pulley_pos is not None
            cable_vec_bar = pulley_pos - bar_mid
            cable_dir = cable_vec_bar.normalized()
            bar_x = Vector((1.0, 0.0, 0.0))
            bar_y_ax = cable_dir.cross(bar_x).normalized()
            s2._set_bone_world_axes(arm_obj, "Bone_StraightBar", bar_mid, bar_x, bar_y_ax, cable_dir)
            bar_anchor = bar_mid + cable_dir * 0.036
            c_vec = bar_anchor - pulley_pos
            s2._set_bone_world_head(arm_obj, "Bone_Cable_Center", pulley_pos)
            s2._aim_bone_world(arm_obj, "Bone_Cable_Center", c_vec.normalized(), Vector((1.0, 0.0, 0.0)))
            arm_obj.pose.bones["Bone_Cable_Center"].scale = Vector((1.0, max(0.05, c_vec.length), 1.0))
    else:
        # Hammer curl
        hinge_inside = forearm_dir.cross(Vector((1.0, 0.0, 0.0))).normalized()
        for side, sx in (("L", 1.0), ("R", -1.0)):
            elbow_anchor = Vector((sx * 0.245, elbow_y, elbow_z))
            db_pos = elbow_anchor + forearm_dir * 0.285
            wrist_target = db_pos - forearm_dir * 0.048
            side_pole = Vector((sx * 0.22, 0.84, -0.50)).normalized()
            s2._solve_two_bone_ik_world(
                arm_obj,
                f"UpperArm_{side}",
                f"Forearm_{side}",
                wrist_target,
                side_pole,
                Vector((sx * 0.72, -0.68, 0.12)).normalized(),
                hinge_inside,
            )
            s2._aim_bone_world(arm_obj, f"Hand_{side}", forearm_dir, hinge_inside)
            fist_pos, _, _ = s2._get_posed_fist_center(arm_obj, side)
            db_x = hinge_inside
            db_y = Vector((1.0, 0.0, 0.0))
            db_z = db_x.cross(db_y).normalized()
            s2._set_bone_world_axes(arm_obj, f"Bone_Dumbbell_{side}", fist_pos, db_x, db_y, db_z)


def _pose_incline_dumbbell_curl_fixed(arm_obj, frame: int, depth: float, bad_form: bool) -> None:
    s2._reset_pose(arm_obj)
    s2._set_bone_world_head(arm_obj, "Pelvis", Vector((0.0, -0.06, 0.61)))
    # BadForm: hoi nho lung tren & co ve truoc khi cuon, khuyu truot ra truoc nhung van cuon du ~122 deg
    tilt_rad = math.radians(45.0 + (8.0 * (1.0 - depth) if bad_form else 0.0))
    torso_dir = Vector((0.0, math.cos(tilt_rad), math.sin(tilt_rad))).normalized()
    s2._aim_bone_world(arm_obj, "Pelvis", Vector((0.0, 0.7071, 0.7071)), Vector((1.0, 0.0, 0.0)))
    for bname in ("Spine_01", "Spine_02", "Spine_03"):
        s2._aim_bone_world(arm_obj, bname, torso_dir, Vector((1.0, 0.0, 0.0)))
    neck_dir = Vector((0.0, 0.30 if bad_form else 0.58, 0.95 if bad_form else 0.81)).normalized()
    head_dir = Vector((0.0, 0.18 if bad_form else 0.45, 0.98 if bad_form else 0.89)).normalized()
    s2._aim_bone_world(arm_obj, "Neck", neck_dir, Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Head", head_dir, Vector((1.0, 0.0, 0.0)))

    for side, sx in (("L", 1.0), ("R", -1.0)):
        hrc.pose_standing_leg_ik(arm_obj, side, (sx * 0.22, -0.52), Vector((sx * 0.25, -0.82, 0.56)), toe_out_x=0.0)

    import bpy  # type: ignore
    bpy.context.view_layer.update()
    curl_deg = 126.0 - 108.0 * depth
    curl_rad = math.radians(curl_deg)
    forearm_dir = Vector((0.0, -math.sin(curl_rad), -math.cos(curl_rad))).normalized()
    roll_upper = Vector((0.0, -1.0, 0.15)).normalized()
    roll_lower = forearm_dir.cross(Vector((1.0, 0.0, 0.0))).normalized()

    for side, sx in (("L", 1.0), ("R", -1.0)):
        sh_pos = (arm_obj.matrix_world @ arm_obj.pose.bones[f"UpperArm_{side}"].matrix).translation
        if bad_form:
            # Khuyu truot manh ve truoc (-Y) theo tay cuon, giu khoang cach khuyu-vai ~0.27m hop ly
            elbow_anchor = Vector((sx * 0.24, sh_pos.y - 0.14 * (1.0 - depth) + 0.02, sh_pos.z - 0.245))
            elbow_pole = Vector((sx * 0.22, 0.72, -0.65)).normalized()
        else:
            elbow_anchor = Vector((sx * 0.265, sh_pos.y + 0.03, sh_pos.z - 0.270))
            elbow_pole = Vector((sx * 0.18, 0.75, -0.64)).normalized()

        db_pos = elbow_anchor + forearm_dir * 0.285
        wrist_target = db_pos - forearm_dir * 0.048
        s2._solve_two_bone_ik_world(
            arm_obj, f"UpperArm_{side}", f"Forearm_{side}", wrist_target, elbow_pole, roll_upper, roll_lower
        )
        s2._aim_bone_world(arm_obj, f"Hand_{side}", forearm_dir, Vector((sx * 1.0, 0.0, 0.0)))
        fist_pos, _, _ = s2._get_posed_fist_center(arm_obj, side)
        db_x = Vector((1.0, 0.0, 0.0))
        db_y = roll_lower
        db_z = db_x.cross(db_y).normalized()
        s2._set_bone_world_axes(arm_obj, f"Bone_Dumbbell_{side}", fist_pos, db_x, db_y, db_z)


# ---------------------------------------------------------------------------
# 3. Fixed Plank, Calf Raise, RDL, Squat, Goblet Squat, Swing, Walking Lunge, Hip Thrust
# ---------------------------------------------------------------------------
def _pose_plank_fixed(arm_obj, frame: int, depth: float, bad_form: bool) -> None:
    s2._reset_pose(arm_obj)
    if bad_form:
        # Loi thuc te: sup vong that lung (lumbar hyperlordosis) & rươn cổ nhìn thẳng, chỉ lún thêm rất nhẹ 2.5cm theo nhịp thở/mỏi
        pelvis_z = 0.245 - 0.025 * depth
        s2._set_bone_world_head(arm_obj, "Pelvis", Vector((0.0, -0.05, pelvis_z)))
        s2._aim_bone_world(arm_obj, "Pelvis", Vector((0.0, -0.985, -0.17)).normalized(), Vector((1.0, 0.0, 0.0)))
        s2._aim_bone_world(arm_obj, "Spine_01", Vector((0.0, -0.995, 0.08)).normalized(), Vector((1.0, 0.0, 0.0)))
        s2._aim_bone_world(arm_obj, "Spine_02", Vector((0.0, -0.96, 0.28)).normalized(), Vector((1.0, 0.0, 0.0)))
        s2._aim_bone_world(arm_obj, "Spine_03", Vector((0.0, -0.93, 0.36)).normalized(), Vector((1.0, 0.0, 0.0)))
        s2._aim_bone_world(arm_obj, "Neck", Vector((0.0, -0.82, 0.57)).normalized(), Vector((1.0, 0.0, 0.0)))
        s2._aim_bone_world(arm_obj, "Head", Vector((0.0, -0.68, 0.73)).normalized(), Vector((1.0, 0.0, 0.0)))
    else:
        s2._set_bone_world_head(arm_obj, "Pelvis", Vector((0.0, -0.06, 0.285 + 0.014 * depth)))
        torso_dir = Vector((0.0, -math.cos(math.radians(9.0 + 1.0 * depth)), math.sin(math.radians(9.0 + 1.0 * depth)))).normalized()
        s2._aim_bone_world(arm_obj, "Pelvis", torso_dir, Vector((1.0, 0.0, 0.0)))
        for bname in ("Spine_01", "Spine_02", "Spine_03"):
            s2._aim_bone_world(arm_obj, bname, torso_dir, Vector((1.0, 0.0, 0.0)))
        s2._aim_bone_world(arm_obj, "Neck", Vector((0.0, -0.96, 0.28)).normalized(), Vector((1.0, 0.0, 0.0)))
        s2._aim_bone_world(arm_obj, "Head", Vector((0.0, -0.99, 0.14)).normalized(), Vector((1.0, 0.0, 0.0)))

    for side, sx in (("L", 1.0), ("R", -1.0)):
        ankle_target = Vector((sx * 0.13, 0.72, 0.182))
        s2._solve_two_bone_ik_world(
            arm_obj, f"Thigh_{side}", f"Calf_{side}", ankle_target, Vector((sx * 0.06, 0.0, -1.0)).normalized(),
            Vector((1.0, 0.0, 0.0)), Vector((1.0, 0.0, 0.0)),
        )
        s2._aim_bone_world(arm_obj, f"Foot_{side}", Vector((0.0, -0.62, -0.785)).normalized(), Vector((1.0, 0.0, 0.0)))
        wrist_target = Vector((sx * 0.18, -0.785, 0.075))
        s2._solve_two_bone_ik_world(
            arm_obj, f"UpperArm_{side}", f"Forearm_{side}", wrist_target, Vector((sx * 0.08, 0.85, -0.52)).normalized(),
            Vector((0.0, -1.0, 0.0)), Vector((0.0, 0.0, 1.0)),
        )
        s2._aim_bone_world(arm_obj, f"Hand_{side}", Vector((-sx * 0.08, -0.996, 0.0)).normalized(), Vector((0.0, 0.0, 1.0)))


def _pose_standing_calf_raise_fixed(arm_obj, frame: int, depth: float, bad_form: bool) -> None:
    import bpy  # type: ignore
    s2._reset_pose(arm_obj)
    if bad_form:
        # Nhun nong C1 muot: khong ha sau keo gian gan Achilles, chung nhe goi (~156 deg) & mui chan van co dinh tren be Z=0.16
        u = (frame - 1) / 99.0
        # Nhun nhanh 2 nhip nong tren duong cong sin^2
        bounce = 0.55 * (math.sin(2.0 * math.pi * u) ** 2)
        eff = min(0.55, 0.15 + bounce * 0.65)
        ankle_y = -0.03 + 0.02 * eff
        ankle_z = 0.305 - 0.075 * eff
        knee_drop = 0.025
        pelvis_z = ankle_z + 0.806 - knee_drop
        knee_pole_y = -0.82
        foot_z = -0.55 + 0.42 * eff
    else:
        eff = depth
        ankle_y = -0.035 + 0.050 * eff
        ankle_z = 0.330 - 0.155 * eff
        pelvis_z = ankle_z + 0.806
        knee_pole_y = -0.92
        foot_z = -0.70 + 0.94 * eff

    s2._set_bone_world_head(arm_obj, "Pelvis", Vector((0.0, 0.03, pelvis_z)))
    torso_dir = Vector((0.0, -0.02, 1.0)).normalized()
    s2._aim_bone_world(arm_obj, "Pelvis", torso_dir, Vector((1.0, 0.0, 0.0)))
    for bname in ("Spine_01", "Spine_02", "Spine_03"):
        s2._aim_bone_world(arm_obj, bname, torso_dir, Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Neck", Vector((0.0, -0.03, 1.0)).normalized(), Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Head", Vector((0.0, -0.02, 1.0)).normalized(), Vector((1.0, 0.0, 0.0)))

    # Giu mui chan luon bam be (khong bay ngang +8cm so voi GoodForm)
    foot_dir = Vector((0.0, -math.sqrt(max(0.15, 1.0 - foot_z * foot_z * 0.45)), foot_z * 0.68)).normalized()
    for side, sx in (("L", 1.0), ("R", -1.0)):
        ankle_target = Vector((sx * 0.14, ankle_y, ankle_z))
        knee_pole = Vector((sx * 0.14, knee_pole_y, 0.32)).normalized()
        s2._solve_two_bone_ik_world(
            arm_obj, f"Thigh_{side}", f"Calf_{side}", ankle_target, knee_pole,
            Vector((1.0, 0.0, 0.0)), Vector((1.0, 0.0, 0.0)),
        )
        s2._aim_bone_world(arm_obj, f"Foot_{side}", foot_dir, Vector((1.0, 0.0, 0.0)))

    bpy.context.view_layer.update()
    sp3_mat = arm_obj.matrix_world @ arm_obj.pose.bones["Spine_03"].matrix
    yoke_pos = Vector((0.0, sp3_mat.translation.y, sp3_mat.translation.z + 0.115))
    s2._set_bone_world_axes(arm_obj, "Bone_CalfYoke", yoke_pos, Vector((1.0, 0.0, 0.0)), Vector((0.0, 1.0, 0.0)), Vector((0.0, 0.0, 1.0)))
    for side, sx in (("L", 1.0), ("R", -1.0)):
        grip_pos = yoke_pos + Vector((sx * 0.21, -0.30, -0.02))
        s2._solve_arm_grip_ik(
            arm_obj, side, grip_pos, Vector((0.0, -0.65, -0.76)).normalized(),
            Vector((-sx * 1.0, 0.0, 0.0)), Vector((sx * 0.55, 0.80, -0.20)).normalized(),
            Vector((0.0, -1.0, 0.0)), Vector((0.0, -1.0, 0.0)),
        )


def _pose_romanian_deadlift_fixed(arm_obj, frame: int, depth: float, bad_form: bool) -> None:
    s2._reset_pose(arm_obj)
    hinge = depth ** 0.80
    if bad_form:
        # Cong tron lung duoi chu C (lumbar flexion) + gap goi qua nhieu + don troi xa ong dong (8-10cm),
        # NHUNG tay luon duoi thang theo trong luc (~165-175 deg)
        pelvis_y = 0.03 + 0.22 * hinge
        pelvis_z = 0.91 - 0.18 * hinge
        s2._set_bone_world_head(arm_obj, "Pelvis", Vector((0.0, pelvis_y, pelvis_z)))
        a1 = math.radians(2.0 + 48.0 * hinge)
        a2 = math.radians(2.0 + 68.0 * hinge)
        a3 = math.radians(2.0 + 82.0 * hinge)
        s2._aim_bone_world(arm_obj, "Pelvis", Vector((0.0, -math.sin(a1), math.cos(a1))).normalized(), Vector((1.0, 0.0, 0.0)))
        s2._aim_bone_world(arm_obj, "Spine_01", Vector((0.0, -math.sin(a1), math.cos(a1))).normalized(), Vector((1.0, 0.0, 0.0)))
        s2._aim_bone_world(arm_obj, "Spine_02", Vector((0.0, -math.sin(a2), math.cos(a2))).normalized(), Vector((1.0, 0.0, 0.0)))
        s2._aim_bone_world(arm_obj, "Spine_03", Vector((0.0, -math.sin(a3), math.cos(a3))).normalized(), Vector((1.0, 0.0, 0.0)))
        s2._aim_bone_world(arm_obj, "Neck", Vector((0.0, -0.78, 0.62)).normalized(), Vector((1.0, 0.0, 0.0)))
        s2._aim_bone_world(arm_obj, "Head", Vector((0.0, -0.58, 0.81)).normalized(), Vector((1.0, 0.0, 0.0)))
    else:
        pelvis_y = 0.03 + 0.27 * hinge
        pelvis_z = 0.91 - 0.14 * hinge
        s2._set_bone_world_head(arm_obj, "Pelvis", Vector((0.0, pelvis_y, pelvis_z)))
        torso_rad = math.radians(2.0 + 70.0 * hinge)
        torso_dir = Vector((0.0, -math.sin(torso_rad), math.cos(torso_rad))).normalized()
        s2._aim_bone_world(arm_obj, "Pelvis", torso_dir, Vector((1.0, 0.0, 0.0)))
        for bname in ("Spine_01", "Spine_02", "Spine_03"):
            s2._aim_bone_world(arm_obj, bname, torso_dir, Vector((1.0, 0.0, 0.0)))
        s2._aim_bone_world(arm_obj, "Neck", Vector((0.0, -math.sin(math.radians(2.0 + 56.0 * hinge)), math.cos(math.radians(2.0 + 56.0 * hinge)))).normalized(), Vector((1.0, 0.0, 0.0)))
        s2._aim_bone_world(arm_obj, "Head", Vector((0.0, -math.sin(math.radians(2.0 + 44.0 * hinge)), math.cos(math.radians(2.0 + 44.0 * hinge)))).normalized(), Vector((1.0, 0.0, 0.0)))

    for side, sx in (("L", 1.0), ("R", -1.0)):
        hrc.pose_standing_leg_ik(
            arm_obj, side, (sx * 0.14, 0.02),
            Vector((sx * 0.14, -0.92, 0.22 if bad_form else 0.35)), toe_out_x=0.0,
        )

    import bpy  # type: ignore
    bpy.context.view_layer.update()
    sh_l = (arm_obj.matrix_world @ arm_obj.pose.bones["UpperArm_L"].matrix).translation
    sh_r = (arm_obj.matrix_world @ arm_obj.pose.bones["UpperArm_R"].matrix).translation
    sh_mid = 0.5 * (sh_l + sh_r)

    if bad_form:
        # Thanh don troi ra truoc xa ong dong + cong lung duoi, nhung tay luon duoi thang theo trong luc (~165-178 deg)
        bar_y = sh_mid.y - 0.14 - 0.06 * depth
        dz = math.sqrt(max(0.04, 0.585 * 0.585 - (bar_y - sh_mid.y) ** 2))
        bar_z = max(0.30, sh_mid.z - dz)
    else:
        bar_y = sh_mid.y - 0.03 - 0.02 * depth
        dz = math.sqrt(max(0.04, 0.585 * 0.585 - (bar_y - sh_mid.y) ** 2))
        bar_z = max(0.30, sh_mid.z - dz)

    bar_pos = Vector((0.0, bar_y, bar_z))
    fists: list[Vector] = []
    for side, sx in (("L", 1.0), ("R", -1.0)):
        palm_pos = bar_pos + Vector((sx * 0.26, 0.0, 0.0))
        fist_pos = s2._solve_arm_grip_ik(
            arm_obj, side, palm_pos, Vector((0.0, 0.08, -0.996)).normalized(),
            Vector((-sx * 1.0, 0.0, 0.0)), Vector((sx * 0.24, 0.86, 0.18)).normalized(),
            Vector((0.0, -0.95, 0.0)).normalized(), Vector((0.0, -0.95, 0.0)).normalized(),
        )
        fists.append(fist_pos)
    s2._set_bone_world_head(arm_obj, "Bone_Barbell", Vector((0.0, 0.5 * (fists[0].y + fists[1].y), 0.5 * (fists[0].z + fists[1].z))))


def _pose_barbell_squat_fixed(arm_obj, frame: int, depth: float, bad_form: bool) -> None:
    import bpy  # type: ignore
    s2._reset_pose(arm_obj)
    if bad_form:
        pelvis_y = 0.02 + 0.23 * depth
        pelvis_z = 0.90 - 0.34 * depth
        s2._set_bone_world_head(arm_obj, "Pelvis", Vector((0.0, pelvis_y, pelvis_z)))
        a_pel = math.radians(5.0 + 30.0 * depth)
        a_sp1 = math.radians(5.0 + 36.0 * depth)
        a_sp2 = math.radians(5.0 + 42.0 * depth)
        a_sp3 = math.radians(5.0 + 48.0 * depth)
        s2._aim_bone_world(arm_obj, "Pelvis", Vector((0.0, -math.sin(a_pel), math.cos(a_pel))).normalized(), Vector((1.0, 0.0, 0.0)))
        s2._aim_bone_world(arm_obj, "Spine_01", Vector((0.0, -math.sin(a_sp1), math.cos(a_sp1))).normalized(), Vector((1.0, 0.0, 0.0)))
        s2._aim_bone_world(arm_obj, "Spine_02", Vector((0.0, -math.sin(a_sp2), math.cos(a_sp2))).normalized(), Vector((1.0, 0.0, 0.0)))
        s2._aim_bone_world(arm_obj, "Spine_03", Vector((0.0, -math.sin(a_sp3), math.cos(a_sp3))).normalized(), Vector((1.0, 0.0, 0.0)))
        s2._aim_bone_world(arm_obj, "Neck", Vector((0.0, -0.45, 0.89)).normalized(), Vector((1.0, 0.0, 0.0)))
        s2._aim_bone_world(arm_obj, "Head", Vector((0.0, -0.25, 0.97)).normalized(), Vector((1.0, 0.0, 0.0)))
    else:
        pelvis_y = 0.02 + 0.24 * depth
        pelvis_z = 0.90 - 0.44 * depth
        s2._set_bone_world_head(arm_obj, "Pelvis", Vector((0.0, pelvis_y, pelvis_z)))
        torso_rad = math.radians(4.0 + 24.0 * depth)
        torso_dir = Vector((0.0, -math.sin(torso_rad), math.cos(torso_rad))).normalized()
        s2._aim_bone_world(arm_obj, "Pelvis", torso_dir, Vector((1.0, 0.0, 0.0)))
        for bname in ("Spine_01", "Spine_02", "Spine_03"):
            s2._aim_bone_world(arm_obj, bname, torso_dir, Vector((1.0, 0.0, 0.0)))
        s2._aim_bone_world(arm_obj, "Neck", Vector((0.0, -math.sin(math.radians(5.0 + 15.0 * depth)), math.cos(math.radians(5.0 + 15.0 * depth)))).normalized(), Vector((1.0, 0.0, 0.0)))
        s2._aim_bone_world(arm_obj, "Head", Vector((0.0, -math.sin(math.radians(3.0 + 9.0 * depth)), math.cos(math.radians(3.0 + 9.0 * depth)))).normalized(), Vector((1.0, 0.0, 0.0)))

    for side, sx in (("L", 1.0), ("R", -1.0)):
        if bad_form:
            hrc.pose_standing_leg_ik(
                arm_obj, side, (sx * 0.175, 0.06 - 0.02 * depth),
                Vector((-sx * 0.62 * depth, -0.78, 0.10)),
                heel_lift_m=0.026 * depth, toe_out_x=0.14,
            )
        else:
            hrc.pose_standing_leg_ik(
                arm_obj, side, (sx * 0.175, 0.06),
                Vector((sx * 0.28, -0.95, 0.14)),
                heel_lift_m=0.0, toe_out_x=0.16,
            )

    bpy.context.view_layer.update()
    sp3_mat = arm_obj.matrix_world @ arm_obj.pose.bones["Spine_03"].matrix
    bar_pos = sp3_mat.translation + sp3_mat.col[1].to_3d().normalized() * 0.105 + sp3_mat.col[0].to_3d().normalized() * (0.070 if bad_form else 0.078)
    s2._set_bone_world_head(arm_obj, "Bone_Barbell", bar_pos)
    for side, sx in (("L", 1.0), ("R", -1.0)):
        s2._solve_arm_grip_ik(
            arm_obj, side, bar_pos + Vector((sx * 0.35, -0.01, -0.01)),
            Vector((-sx * 0.10, -0.82, 0.56)).normalized(), Vector((-sx * 1.0, 0.0, 0.0)),
            Vector((sx * 0.42, 0.86, -0.28)).normalized(), Vector((0.0, 1.0, 0.0)), Vector((0.0, 1.0, 0.0)),
        )


def _pose_goblet_squat_fixed(arm_obj, frame: int, depth: float, bad_form: bool) -> None:
    import bpy  # type: ignore
    s2._reset_pose(arm_obj)
    if bad_form:
        pelvis_pos = Vector((0.0, 0.02 + 0.17 * depth, 0.90 - 0.33 * depth))
        s2._set_bone_world_head(arm_obj, "Pelvis", pelvis_pos)
        a_pel = math.radians(6.0 + 22.0 * depth)
        a_sp1 = math.radians(6.0 + 30.0 * depth)
        a_sp2 = math.radians(6.0 + 38.0 * depth)
        a_sp3 = math.radians(6.0 + 44.0 * depth)
        s2._aim_bone_world(arm_obj, "Pelvis", Vector((0.0, -math.sin(a_pel), math.cos(a_pel))).normalized(), Vector((1.0, 0.0, 0.0)))
        s2._aim_bone_world(arm_obj, "Spine_01", Vector((0.0, -math.sin(a_sp1), math.cos(a_sp1))).normalized(), Vector((1.0, 0.0, 0.0)))
        s2._aim_bone_world(arm_obj, "Spine_02", Vector((0.0, -math.sin(a_sp2), math.cos(a_sp2))).normalized(), Vector((1.0, 0.0, 0.0)))
        s2._aim_bone_world(arm_obj, "Spine_03", Vector((0.0, -math.sin(a_sp3), math.cos(a_sp3))).normalized(), Vector((1.0, 0.0, 0.0)))
        s2._aim_bone_world(arm_obj, "Neck", Vector((0.0, -0.40 * depth, 0.92)).normalized(), Vector((1.0, 0.0, 0.0)))
        s2._aim_bone_world(arm_obj, "Head", Vector((0.0, -0.22 * depth, 0.97)).normalized(), Vector((1.0, 0.0, 0.0)))
    else:
        pelvis_pos = Vector((0.0, 0.02 + 0.14 * depth, 0.90 - 0.40 * depth))
        s2._set_bone_world_head(arm_obj, "Pelvis", pelvis_pos)
        torso_rad = math.radians(5.0 + 16.0 * depth)
        torso_dir = Vector((0.0, -math.sin(torso_rad), math.cos(torso_rad))).normalized()
        s2._aim_bone_world(arm_obj, "Pelvis", torso_dir, Vector((1.0, 0.0, 0.0)))
        for bname in ("Spine_01", "Spine_02", "Spine_03"):
            s2._aim_bone_world(arm_obj, bname, torso_dir, Vector((1.0, 0.0, 0.0)))
        s2._aim_bone_world(arm_obj, "Neck", Vector((0.0, -0.18 * depth, 0.98)).normalized(), Vector((1.0, 0.0, 0.0)))
        s2._aim_bone_world(arm_obj, "Head", Vector((0.0, -0.08 * depth, 0.996)).normalized(), Vector((1.0, 0.0, 0.0)))

    for side, sx in (("L", 1.0), ("R", -1.0)):
        if bad_form:
            hrc.pose_standing_leg_ik(
                arm_obj, side, (sx * 0.21, 0.04 - 0.015 * depth),
                Vector((-sx * 0.56 * depth, -0.82, 0.18)),
                heel_lift_m=0.025 * depth, toe_out_x=0.14,
            )
        else:
            hrc.pose_standing_leg_ik(
                arm_obj, side, (sx * 0.21, 0.04),
                Vector((sx * 0.34, -0.92, 0.16)),
                heel_lift_m=0.0, toe_out_x=0.18,
            )

    bpy.context.view_layer.update()
    sp3_mat = arm_obj.matrix_world @ arm_obj.pose.bones["Spine_03"].matrix
    sp3_head = sp3_mat.translation
    sp3_fwd = (-sp3_mat.col[0].to_3d()).normalized()
    db_pos = sp3_head + sp3_fwd * (0.25 if bad_form else 0.20) + Vector((0.0, 0.0, -0.05 if bad_form else 0.02))
    s2._set_bone_world_axes(arm_obj, "Bone_Dumbbell", db_pos, Vector((0.0, 0.0, 1.0)), Vector((1.0, 0.0, 0.0)), Vector((0.0, 1.0, 0.0)))

    for side, sx in (("L", 1.0), ("R", -1.0)):
        palm_pos = db_pos + Vector((sx * 0.075, -0.01, 0.055))
        s2._solve_arm_grip_ik(
            arm_obj, side, palm_pos, Vector((-sx * 0.70, 0.35, 0.62)).normalized(),
            Vector((0.0, 1.0, 0.0)), Vector((sx * (0.80 if bad_form else 0.36), -0.52, -0.35)).normalized(),
            Vector((0.0, -1.0, 0.0)), Vector((0.0, -1.0, 0.0)),
        )


def _pose_kettlebell_swing_fixed(arm_obj, frame: int, depth: float, bad_form: bool) -> None:
    import bpy  # type: ignore
    s2._reset_pose(arm_obj)
    if bad_form:
        # Loi: Squat ha goi sau (~105 deg) thay vi Hip Hinge + dùng tay kéo ta qua cao (nhưng mượt C1 không SNAP_ELBOW)
        pelvis_y = -0.01 + 0.09 * depth
        pelvis_z = 0.90 - 0.26 * depth
        s2._set_bone_world_head(arm_obj, "Pelvis", Vector((0.0, pelvis_y, pelvis_z)))
        lean_deg = -10.0 + 34.0 * depth
        a1 = math.radians(lean_deg)
        a2 = math.radians(lean_deg + 14.0 * depth)
        s2._aim_bone_world(arm_obj, "Pelvis", Vector((0.0, -math.sin(a1), math.cos(a1))).normalized(), Vector((1.0, 0.0, 0.0)))
        s2._aim_bone_world(arm_obj, "Spine_01", Vector((0.0, -math.sin(a1), math.cos(a1))).normalized(), Vector((1.0, 0.0, 0.0)))
        s2._aim_bone_world(arm_obj, "Spine_02", Vector((0.0, -math.sin(a2), math.cos(a2))).normalized(), Vector((1.0, 0.0, 0.0)))
        s2._aim_bone_world(arm_obj, "Spine_03", Vector((0.0, -math.sin(a2), math.cos(a2))).normalized(), Vector((1.0, 0.0, 0.0)))
        s2._aim_bone_world(arm_obj, "Neck", Vector((0.0, -0.15 * depth, 0.99)).normalized(), Vector((1.0, 0.0, 0.0)))
        s2._aim_bone_world(arm_obj, "Head", Vector((0.0, -0.06 * depth, 0.998)).normalized(), Vector((1.0, 0.0, 0.0)))
    else:
        hinge = depth ** 0.85
        pelvis_y = 0.01 + 0.29 * hinge
        pelvis_z = 0.91 - 0.14 * hinge
        s2._set_bone_world_head(arm_obj, "Pelvis", Vector((0.0, pelvis_y, pelvis_z)))
        torso_rad = math.radians(2.0 + 58.0 * hinge)
        torso_dir = Vector((0.0, -math.sin(torso_rad), math.cos(torso_rad))).normalized()
        s2._aim_bone_world(arm_obj, "Pelvis", torso_dir, Vector((1.0, 0.0, 0.0)))
        for bname in ("Spine_01", "Spine_02", "Spine_03"):
            s2._aim_bone_world(arm_obj, bname, torso_dir, Vector((1.0, 0.0, 0.0)))
        s2._aim_bone_world(arm_obj, "Neck", Vector((0.0, -0.38 * hinge, 0.92)).normalized(), Vector((1.0, 0.0, 0.0)))
        s2._aim_bone_world(arm_obj, "Head", Vector((0.0, -0.24 * hinge, 0.97)).normalized(), Vector((1.0, 0.0, 0.0)))

    for side, sx in (("L", 1.0), ("R", -1.0)):
        hrc.pose_standing_leg_ik(arm_obj, side, (sx * 0.26, 0.04), Vector((sx * 0.34, -0.92, 0.22)), toe_out_x=0.15)

    bpy.context.view_layer.update()
    sh_l = (arm_obj.matrix_world @ arm_obj.pose.bones["UpperArm_L"].matrix).translation
    sh_r = (arm_obj.matrix_world @ arm_obj.pose.bones["UpperArm_R"].matrix).translation
    sh_mid = 0.5 * (sh_l + sh_r)

    if bad_form:
        # Giu quy dao cung muot tu qua dau (swing_deg=105) -> xuong (swing_deg=-18), khuyu gap nhe (~135 deg) do dung tay keo
        swing_rad = math.radians(102.0 - 118.0 * depth)
        arm_dir = Vector((0.0, -math.sin(swing_rad), -math.cos(swing_rad))).normalized()
        arm_len = 0.495 + 0.045 * depth
        grip_mid = sh_mid + arm_dir * arm_len
        elbow_pole_base = Vector((0.0, 0.65, -0.75))
        kb_z = (sh_mid - grip_mid).normalized()
    else:
        swing_rad = math.radians(82.0 - 110.0 * depth)
        arm_dir = Vector((0.0, -math.sin(swing_rad), -math.cos(swing_rad))).normalized()
        grip_mid = sh_mid + arm_dir * 0.555
        elbow_pole_base = Vector((0.0, -arm_dir.z * 0.5, arm_dir.y * 0.5)).normalized()
        kb_z = (-arm_dir).normalized()

    kb_x = Vector((1.0, 0.0, 0.0))
    kb_y = kb_z.cross(kb_x).normalized()
    kb_z = kb_x.cross(kb_y).normalized()
    s2._set_bone_world_axes(arm_obj, "Bone_Kettlebell", grip_mid, kb_x, kb_y, kb_z)

    fists: list[Vector] = []
    for side, sx in (("L", 1.0), ("R", -1.0)):
        palm_pos = grip_mid + Vector((sx * 0.048, 0.0, 0.0))
        pole_v = Vector((sx * (0.48 if bad_form else 0.15), elbow_pole_base.y, elbow_pole_base.z)).normalized()
        roll_arm = Vector((-sx * 1.0, 0.0, 0.0))
        fists.append(
            s2._solve_arm_grip_ik(arm_obj, side, palm_pos, (-kb_z).normalized(), roll_arm, pole_v, roll_arm, roll_arm)
        )
    s2._set_bone_world_head(arm_obj, "Bone_Kettlebell", Vector((0.0, 0.5 * (fists[0].y + fists[1].y), 0.5 * (fists[0].z + fists[1].z))))


def _pose_walking_lunge_fixed(arm_obj, frame: int, depth: float, bad_form: bool) -> None:
    import bpy  # type: ignore
    s2._reset_pose(arm_obj)
    if bad_form:
        # Loi: buoc ngan, goi truoc lao qua mui chan + Knee Valgus + do lung 24 deg; NHUNG 2 ta don treo thang duoi vai!
        pelvis_pos = Vector((0.0, -0.02 - 0.12 * depth, 0.80 - 0.24 * depth))
        s2._set_bone_world_head(arm_obj, "Pelvis", pelvis_pos)
        torso_rad = math.radians(6.0 + 20.0 * depth)
        torso_dir = Vector((0.0, -math.sin(torso_rad), math.cos(torso_rad))).normalized()
        s2._aim_bone_world(arm_obj, "Pelvis", torso_dir, Vector((1.0, 0.0, 0.0)))
        for bname in ("Spine_01", "Spine_02", "Spine_03"):
            s2._aim_bone_world(arm_obj, bname, torso_dir, Vector((1.0, 0.0, 0.0)))
        s2._aim_bone_world(arm_obj, "Neck", Vector((0.0, -0.22, 0.975)).normalized(), Vector((1.0, 0.0, 0.0)))
        s2._aim_bone_world(arm_obj, "Head", Vector((0.0, -0.12, 0.99)).normalized(), Vector((1.0, 0.0, 0.0)))

        hrc.pose_standing_leg_ik(arm_obj, "L", (0.135, -0.23), Vector((-0.55 * depth, -0.82, 0.10)), heel_lift_m=0.022 * depth, toe_out_x=0.0)
        s2._solve_two_bone_ik_world(arm_obj, "Thigh_R", "Calf_R", Vector((-0.135, 0.28, 0.172)), Vector((-0.08, -0.88, -0.46)).normalized(), Vector((1.0, 0.0, 0.0)), Vector((1.0, 0.0, 0.0)))
        s2._aim_bone_world(arm_obj, "Foot_R", Vector((0.0, -0.60, -0.80)).normalized(), Vector((1.0, 0.0, 0.0)))
    else:
        pelvis_pos = Vector((0.0, -0.02, 0.80 - 0.29 * depth))
        s2._set_bone_world_head(arm_obj, "Pelvis", pelvis_pos)
        torso_dir = Vector((0.0, -math.sin(math.radians(6.0)), math.cos(math.radians(6.0)))).normalized()
        s2._aim_bone_world(arm_obj, "Pelvis", torso_dir, Vector((1.0, 0.0, 0.0)))
        for bname in ("Spine_01", "Spine_02", "Spine_03"):
            s2._aim_bone_world(arm_obj, bname, torso_dir, Vector((1.0, 0.0, 0.0)))
        s2._aim_bone_world(arm_obj, "Neck", Vector((0.0, -0.08, 0.996)).normalized(), Vector((1.0, 0.0, 0.0)))
        s2._aim_bone_world(arm_obj, "Head", Vector((0.0, -0.05, 0.998)).normalized(), Vector((1.0, 0.0, 0.0)))

        hrc.pose_standing_leg_ik(arm_obj, "L", (0.145, -0.34), Vector((0.12, -0.98, 0.14)), toe_out_x=0.0)
        s2._solve_two_bone_ik_world(arm_obj, "Thigh_R", "Calf_R", Vector((-0.145, 0.34, 0.172)), Vector((-0.08, -0.88, -0.46)).normalized(), Vector((1.0, 0.0, 0.0)), Vector((1.0, 0.0, 0.0)))
        s2._aim_bone_world(arm_obj, "Foot_R", Vector((0.0, -0.60, -0.80)).normalized(), Vector((1.0, 0.0, 0.0)))

    # 2 ta don luon treo thang dung ngay duoi 2 khop vai (theo trong luc!)
    bpy.context.view_layer.update()
    for side, sx in (("L", 1.0), ("R", -1.0)):
        sh_pos = (arm_obj.matrix_world @ arm_obj.pose.bones[f"UpperArm_{side}"].matrix).translation
        db_pos = Vector((sx * max(0.25, abs(sh_pos.x) + 0.045), sh_pos.y - 0.02, sh_pos.z - 0.545))
        wrist_target = db_pos + Vector((0.0, 0.0, 0.045))
        roll_arm = Vector((0.0, -0.85, 0.52)).normalized()
        s2._solve_two_bone_ik_world(arm_obj, f"UpperArm_{side}", f"Forearm_{side}", wrist_target, Vector((sx * 0.55, 0.80, 0.22)).normalized(), roll_arm, roll_arm)
        s2._aim_bone_world(arm_obj, f"Hand_{side}", Vector((0.0, 0.0, -1.0)), Vector((0.0, -1.0, 0.0)))
        fist_pos, _, _ = s2._get_posed_fist_center(arm_obj, side)
        s2._set_bone_world_axes(arm_obj, f"Bone_Dumbbell_{side}", fist_pos, Vector((0.0, 1.0, 0.0)), Vector((-sx * 1.0, 0.0, 0.0)), Vector((0.0, 0.0, 1.0)))


def _pose_barbell_hip_thrust_fixed(arm_obj, frame: int, depth: float, bad_form: bool) -> None:
    import bpy  # type: ignore
    s2._reset_pose(arm_obj)
    if bad_form:
        # Loi: uon vong qua muc that lung o dinh (Lumbar Hyperextension) & ngua dau nhin tran
        pelvis_pos = Vector((0.0, 0.02 - 0.02 * depth, 0.25 + 0.29 * depth))
        s2._set_bone_world_head(arm_obj, "Pelvis", pelvis_pos)
        a_pel = math.radians(30.0 - 20.0 * depth)
        a_sp1 = math.radians(30.0 - 30.0 * depth)
        a_sp2 = math.radians(30.0 - 38.0 * depth)
        a_sp3 = math.radians(30.0 - 44.0 * depth)
        s2._aim_bone_world(arm_obj, "Pelvis", Vector((0.0, math.cos(a_pel), math.sin(a_pel))).normalized(), Vector((1.0, 0.0, 0.0)))
        s2._aim_bone_world(arm_obj, "Spine_01", Vector((0.0, math.cos(a_sp1), math.sin(a_sp1))).normalized(), Vector((1.0, 0.0, 0.0)))
        s2._aim_bone_world(arm_obj, "Spine_02", Vector((0.0, math.cos(a_sp2), math.sin(a_sp2))).normalized(), Vector((1.0, 0.0, 0.0)))
        s2._aim_bone_world(arm_obj, "Spine_03", Vector((0.0, math.cos(a_sp3), math.sin(a_sp3))).normalized(), Vector((1.0, 0.0, 0.0)))
        s2._aim_bone_world(arm_obj, "Neck", Vector((0.0, 0.96, 0.24)).normalized(), Vector((1.0, 0.0, 0.0)))
        s2._aim_bone_world(arm_obj, "Head", Vector((0.0, 0.90, 0.42)).normalized(), Vector((1.0, 0.0, 0.0)))
    else:
        pelvis_pos = Vector((0.0, 0.02 - 0.02 * depth, 0.25 + 0.23 * depth))
        s2._set_bone_world_head(arm_obj, "Pelvis", pelvis_pos)
        torso_rad = math.radians(30.0 * (1.0 - depth) + 2.0 * depth)
        torso_dir = Vector((0.0, math.cos(torso_rad), math.sin(torso_rad))).normalized()
        s2._aim_bone_world(arm_obj, "Pelvis", torso_dir, Vector((1.0, 0.0, 0.0)))
        for bname in ("Spine_01", "Spine_02", "Spine_03"):
            s2._aim_bone_world(arm_obj, bname, torso_dir, Vector((1.0, 0.0, 0.0)))
        s2._aim_bone_world(arm_obj, "Neck", Vector((0.0, math.cos(math.radians(52.0 - 10.0 * depth)), math.sin(math.radians(52.0 - 10.0 * depth)))).normalized(), Vector((1.0, 0.0, 0.0)))
        s2._aim_bone_world(arm_obj, "Head", Vector((0.0, math.cos(math.radians(74.0 - 8.0 * depth)), math.sin(math.radians(74.0 - 8.0 * depth)))).normalized(), Vector((1.0, 0.0, 0.0)))

    # Chan dat hoi gan (-0.30 thay vi -0.22 de khong gap goi kich kim 42 deg bat tu nhien)
    ankle_y = -0.30 if bad_form else -0.40
    for side, sx in (("L", 1.0), ("R", -1.0)):
        hrc.pose_standing_leg_ik(arm_obj, side, (sx * 0.165, ankle_y), Vector((sx * 0.20, -0.35, 0.92)), toe_out_x=0.0)

    bpy.context.view_layer.update()
    pel_mat = arm_obj.matrix_world @ arm_obj.pose.bones["Pelvis"].matrix
    bar_pos = pel_mat.translation + (-pel_mat.col[0].to_3d()).normalized() * 0.120 + pel_mat.col[1].to_3d().normalized() * 0.025
    fists: list[Vector] = []
    for side, sx in (("L", 1.0), ("R", -1.0)):
        fists.append(
            s2._solve_arm_grip_ik(
                arm_obj, side, bar_pos + Vector((sx * 0.30, 0.0, 0.0)),
                Vector((0.0, -0.62, -0.78)).normalized(), Vector((-sx * 1.0, 0.0, 0.0)),
                Vector((sx * 0.55, 0.65, -0.52)).normalized(), Vector((0.0, 1.0, 0.0)), Vector((0.0, 1.0, 0.0)),
            )
        )
    s2._set_bone_world_head(arm_obj, "Bone_Barbell", Vector((0.0, 0.5 * (fists[0].y + fists[1].y), max(bar_pos.z, 0.5 * (fists[0].z + fists[1].z)))))


# ---------------------------------------------------------------------------
# 4. Fixed Machines (Leg Press, Leg Ext, Lying/Seated Leg Curl) + Fly + Tricep + Pullup/Hanging + Lateral
# ---------------------------------------------------------------------------
def _pose_leg_press_fixed(arm_obj, frame: int, depth: float, bad_form: bool) -> None:
    s2._reset_pose(arm_obj)
    ang40 = math.radians(40.0)
    track_dir = Vector((0.0, -math.cos(ang40), math.sin(ang40))).normalized()
    plate_up = Vector((0.0, math.sin(ang40), math.cos(ang40))).normalized()
    track_origin = Vector((0.0, 0.34, 0.36))

    if bad_form:
        # Loi: khoa cung goi o dinh (s=0.91 -> goi ~177 deg), cuon xuong cut (Butt Wink) nhe o day (<= 4.5cm), chum goi trong (Valgus), tay VAN bam tay nam!
        s = 0.905 - 0.385 * depth
        butt_wink = Vector((0.0, -0.025 * depth, 0.042 * depth))
        s2._set_bone_world_head(arm_obj, "Pelvis", Vector((0.0, 0.34, 0.35)) + butt_wink)
        a_pel = math.radians(35.0 - 15.0 * depth)
        a_sp1 = math.radians(35.0 - 7.0 * depth)
        s2._aim_bone_world(arm_obj, "Pelvis", Vector((0.0, math.cos(a_pel), math.sin(a_pel))).normalized(), Vector((1.0, 0.0, 0.0)))
        s2._aim_bone_world(arm_obj, "Spine_01", Vector((0.0, math.cos(a_sp1), math.sin(a_sp1))).normalized(), Vector((1.0, 0.0, 0.0)))
        for bname in ("Spine_02", "Spine_03"):
            s2._aim_bone_world(arm_obj, bname, Vector((0.0, math.cos(math.radians(35.0)), math.sin(math.radians(35.0)))).normalized(), Vector((1.0, 0.0, 0.0)))
    else:
        s = 0.870 - 0.255 * depth
        s2._set_bone_world_head(arm_obj, "Pelvis", Vector((0.0, 0.34, 0.35)))
        back_dir = Vector((0.0, math.cos(math.radians(35.0)), math.sin(math.radians(35.0)))).normalized()
        for bname in ("Pelvis", "Spine_01", "Spine_02", "Spine_03"):
            s2._aim_bone_world(arm_obj, bname, back_dir, Vector((1.0, 0.0, 0.0)))

    s2._aim_bone_world(arm_obj, "Neck", Vector((0.0, math.cos(math.radians(52.0)), math.sin(math.radians(52.0)))).normalized(), Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Head", Vector((0.0, math.cos(math.radians(66.0)), math.sin(math.radians(66.0)))).normalized(), Vector((1.0, 0.0, 0.0)))

    sled_pos = track_origin + track_dir * s
    s2._set_bone_world_axes(arm_obj, "Bone_LegPressSled", sled_pos, Vector((1.0, 0.0, 0.0)), plate_up, track_dir)
    foot_dir = (plate_up * 0.94 + track_dir * 0.34).normalized()

    for side, sx in (("L", 1.0), ("R", -1.0)):
        ankle_target = sled_pos + Vector((sx * 0.165, 0.0, 0.0)) - track_dir * 0.085 - plate_up * 0.03
        knee_pole = Vector((-sx * 0.48 * depth, plate_up.y, plate_up.z)).normalized() if bad_form else Vector((sx * 0.18, plate_up.y, plate_up.z)).normalized()
        s2._solve_two_bone_ik_world(arm_obj, f"Thigh_{side}", f"Calf_{side}", ankle_target, knee_pole, Vector((1.0, 0.0, 0.0)), Vector((1.0, 0.0, 0.0)))
        s2._aim_bone_world(arm_obj, f"Foot_{side}", foot_dir, Vector((1.0, 0.0, 0.0)))
        # Tay LUON nam chat tay nam ghe
        s2._solve_two_bone_ik_world(
            arm_obj, f"UpperArm_{side}", f"Forearm_{side}",
            Vector((sx * 0.26, 0.24, 0.355)), Vector((sx * 0.50, 0.80, -0.32)).normalized(),
            Vector((0.0, 1.0, 0.0)), Vector((0.0, 1.0, 0.0)),
        )
        s2._aim_bone_world(arm_obj, f"Hand_{side}", Vector((-sx * 0.30, -0.35, -0.89)).normalized(), Vector((0.0, 0.0, 1.0)))


def _pose_leg_extension_fixed(arm_obj, frame: int, depth: float, bad_form: bool) -> None:
    s2._reset_pose(arm_obj)
    pivot_pos = Vector((0.0, -0.37, 0.56))
    if bad_form:
        # Nhom nhe mong 3.5cm + ngả giật thân về sau nhẹ khi đá vọt, tay VẪN giữ chặt tay nắm bên hông!
        surge = _pulse(frame, 50, 92)
        _p = Vector((0.0, 0.06 - 0.04 * surge, 0.56 + 0.035 * surge))
        s2._set_bone_world_head(arm_obj, "Pelvis", _p)
        back_rad = math.radians(80.0 - 15.0 * surge)
        torso_dir = Vector((0.0, math.cos(back_rad), math.sin(back_rad))).normalized()
    else:
        s2._set_bone_world_head(arm_obj, "Pelvis", Vector((0.0, 0.06, 0.56)))
        torso_dir = Vector((0.0, math.cos(math.radians(80.0)), math.sin(math.radians(80.0)))).normalized()

    for bname in ("Pelvis", "Spine_01", "Spine_02", "Spine_03"):
        s2._aim_bone_world(arm_obj, bname, torso_dir, Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Neck", Vector((0.0, 0.08, 0.996)).normalized(), Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Head", Vector((0.0, -0.06, 0.998)).normalized(), Vector((1.0, 0.0, 0.0)))

    ang_rad = math.radians(84.0 * (1.0 - depth) + (1.0 if bad_form else 4.0) * depth)
    down_dir = Vector((0.0, -math.cos(ang_rad), -math.sin(ang_rad))).normalized()
    front_normal = Vector((0.0, -math.sin(ang_rad), math.cos(ang_rad))).normalized()
    axis_x = Vector((1.0, 0.0, 0.0))
    s2._set_bone_world_axes(arm_obj, "Bone_LegExtArm", pivot_pos, axis_x, down_dir, axis_x.cross(down_dir).normalized())
    foot_dir = (front_normal * 0.94 + down_dir * 0.34).normalized()

    for side, sx in (("L", 1.0), ("R", -1.0)):
        knee_center = Vector((sx * 0.138, pivot_pos.y + 0.015, pivot_pos.z - 0.005))
        s2._solve_two_bone_ik_world(
            arm_obj, f"Thigh_{side}", f"Calf_{side}", knee_center + down_dir * 0.402,
            Vector((sx * 0.10, -0.70, 0.70)).normalized(), axis_x, axis_x,
        )
        s2._aim_bone_world(arm_obj, f"Foot_{side}", foot_dir, axis_x)
        roll_arm = Vector((-sx * 0.85, 0.0, -0.52)).normalized()
        s2._solve_two_bone_ik_world(
            arm_obj, f"UpperArm_{side}", f"Forearm_{side}",
            Vector((sx * 0.26, -0.04, 0.545)), Vector((sx * 0.52, 0.80, -0.28)).normalized(),
            roll_arm, roll_arm,
        )
        s2._aim_bone_world(arm_obj, f"Hand_{side}", Vector((0.0, -0.88, -0.47)).normalized(), Vector((0.0, 0.0, 1.0)))


def _pose_leg_curl_machine_fixed(arm_obj, frame: int, depth: float, bad_form: bool) -> None:
    s2._reset_pose(arm_obj)
    pivot_pos = Vector((0.0, 0.47, 0.49))
    if bad_form:
        # Nhom hong thuc te <= 4.8cm kem vong that lung (khong nhom 10.5cm bay nguoi)
        s2._set_bone_world_head(arm_obj, "Pelvis", Vector((0.0, 0.055, 0.545 + 0.048 * depth)))
        s2._aim_bone_world(arm_obj, "Pelvis", Vector((0.0, -math.cos(math.radians(-11.0 * depth)), math.sin(math.radians(-11.0 * depth)))).normalized(), Vector((1.0, 0.0, 0.0)))
        s2._aim_bone_world(arm_obj, "Spine_01", Vector((0.0, -math.cos(math.radians(-7.0 * depth)), math.sin(math.radians(-7.0 * depth)))).normalized(), Vector((1.0, 0.0, 0.0)))
        s2._aim_bone_world(arm_obj, "Spine_02", Vector((0.0, -math.cos(math.radians(-3.0 * depth)), math.sin(math.radians(-3.0 * depth)))).normalized(), Vector((1.0, 0.0, 0.0)))
        s2._aim_bone_world(arm_obj, "Spine_03", Vector((0.0, -1.0, 0.02)).normalized(), Vector((1.0, 0.0, 0.0)))
    else:
        s2._set_bone_world_head(arm_obj, "Pelvis", Vector((0.0, 0.055, 0.545)))
        for bname in ("Pelvis", "Spine_01", "Spine_02", "Spine_03"):
            s2._aim_bone_world(arm_obj, bname, Vector((0.0, -1.0, 0.0)), Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Neck", Vector((0.0, -0.96, 0.28)).normalized(), Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Head", Vector((0.0, -0.82, 0.57)).normalized(), Vector((1.0, 0.0, 0.0)))

    curl_rad = math.radians(8.0 * (1.0 - depth) + (92.0 if bad_form else 102.0) * depth)
    calf_dir = Vector((0.0, math.cos(curl_rad), math.sin(curl_rad))).normalized()
    axis_x = Vector((1.0, 0.0, 0.0))
    s2._set_bone_world_axes(arm_obj, "Bone_LyingCurlArm", pivot_pos, axis_x, calf_dir, axis_x.cross(calf_dir).normalized())
    foot_dir = (calf_dir.cross(axis_x).normalized() * 0.94 + calf_dir * 0.34).normalized()

    for side, sx in (("L", 1.0), ("R", -1.0)):
        knee_anchor = Vector((sx * 0.135, pivot_pos.y, pivot_pos.z + 0.012))
        s2._solve_two_bone_ik_world(arm_obj, f"Thigh_{side}", f"Calf_{side}", knee_anchor + calf_dir * 0.402, Vector((sx * 0.05, 0.0, -1.0)).normalized(), axis_x, axis_x)
        s2._aim_bone_world(arm_obj, f"Foot_{side}", foot_dir, axis_x)
        s2._solve_two_bone_ik_world(arm_obj, f"UpperArm_{side}", f"Forearm_{side}", Vector((sx * 0.245, -0.495, 0.395)), Vector((sx * 0.72, 0.35, 0.59)).normalized(), Vector((0.0, 1.0, 0.0)), Vector((0.0, 1.0, 0.0)))
        s2._aim_bone_world(arm_obj, f"Hand_{side}", Vector((-sx * 0.45, -0.35, -0.82)).normalized(), Vector((-sx * 1.0, 0.0, 0.0)))


def _pose_seated_leg_curl_fixed(arm_obj, frame: int, depth: float, bad_form: bool) -> None:
    s2._reset_pose(arm_obj)
    pivot_pos = Vector((0.0, -0.37, 0.56))
    if bad_form:
        # Giu hong ap ghe, chi nhom vai/gu lung nhe ve truoc 15 deg khi moc ta, tay VAN nam chat thanh khoa dui!
        s2._set_bone_world_head(arm_obj, "Pelvis", Vector((0.0, 0.05, 0.56)))
        s2._aim_bone_world(arm_obj, "Pelvis", Vector((0.0, math.cos(math.radians(82.0)), math.sin(math.radians(82.0)))).normalized(), Vector((1.0, 0.0, 0.0)))
        for bname, ang in (("Spine_01", 86.0), ("Spine_02", 94.0), ("Spine_03", 98.0)):
            r = math.radians(80.0 + (ang - 80.0) * depth)
            s2._aim_bone_world(arm_obj, bname, Vector((0.0, math.cos(r), math.sin(r))).normalized(), Vector((1.0, 0.0, 0.0)))
    else:
        s2._set_bone_world_head(arm_obj, "Pelvis", Vector((0.0, 0.06, 0.56)))
        torso_dir = Vector((0.0, math.cos(math.radians(80.0)), math.sin(math.radians(80.0)))).normalized()
        for bname in ("Pelvis", "Spine_01", "Spine_02", "Spine_03"):
            s2._aim_bone_world(arm_obj, bname, torso_dir, Vector((1.0, 0.0, 0.0)))

    s2._aim_bone_world(arm_obj, "Neck", Vector((0.0, 0.02 - 0.16 * depth if bad_form else 0.06, 0.99)).normalized(), Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Head", Vector((0.0, -0.08 - 0.10 * depth if bad_form else -0.06, 0.99)).normalized(), Vector((1.0, 0.0, 0.0)))

    ang_rad = math.radians(8.0 * (1.0 - depth) + (90.0 if bad_form else 96.0) * depth)
    down_dir = Vector((0.0, -math.cos(ang_rad), -math.sin(ang_rad))).normalized()
    axis_x = Vector((1.0, 0.0, 0.0))
    s2._set_bone_world_axes(arm_obj, "Bone_SeatedCurlArm", pivot_pos, axis_x, down_dir, axis_x.cross(down_dir).normalized())
    foot_dir = (down_dir.cross(axis_x).normalized() * 0.94 + down_dir * 0.34).normalized()

    for side, sx in (("L", 1.0), ("R", -1.0)):
        knee_center = Vector((sx * 0.138, pivot_pos.y + 0.015, pivot_pos.z - 0.005))
        s2._solve_two_bone_ik_world(arm_obj, f"Thigh_{side}", f"Calf_{side}", knee_center + down_dir * 0.402, Vector((sx * 0.08, -0.70, 0.70)).normalized(), axis_x, axis_x)
        s2._aim_bone_world(arm_obj, f"Foot_{side}", foot_dir, axis_x)
        s2._solve_two_bone_ik_world(arm_obj, f"UpperArm_{side}", f"Forearm_{side}", Vector((sx * 0.19, -0.22, 0.755)), Vector((sx * 0.65, 0.50, -0.55)).normalized(), Vector((0.0, 1.0, 0.0)), Vector((0.0, 1.0, 0.0)))
        s2._aim_bone_world(arm_obj, f"Hand_{side}", Vector((0.0, -0.65, -0.76)).normalized(), Vector((-sx * 1.0, 0.0, 0.0)))


def _pose_cable_chest_fly_fixed(arm_obj, frame: int, depth: float, bad_form: bool, pulley_l: Vector, pulley_r: Vector) -> None:
    import bpy  # type: ignore
    s2._reset_pose(arm_obj)
    # BadForm: choom than gù vai về trước + mở cánh tay quá sâu sau mặt phẳng vai với khuỷu khóa gần thẳng (~162 deg) ở đáy (depth=1)
    lean_deg = 14.0 + (18.0 * (1.0 - depth) if bad_form else 2.0 * (1.0 - depth))
    lean_rad = math.radians(lean_deg)
    pelvis_y = -0.05 - (0.04 * (1.0 - depth) if bad_form else 0.01)
    pelvis_z = 0.87
    s2._set_bone_world_head(arm_obj, "Pelvis", Vector((0.0, pelvis_y, pelvis_z)))
    s2._aim_bone_world(arm_obj, "Pelvis", Vector((0.0, -math.sin(lean_rad), math.cos(lean_rad))).normalized(), Vector((1.0, 0.0, 0.0)))
    for idx, bname in enumerate(("Spine_01", "Spine_02", "Spine_03")):
        extra = math.radians(6.0 * (idx + 1) * (1.0 - depth)) if bad_form else 0.0
        ang = lean_rad + extra
        s2._aim_bone_world(arm_obj, bname, Vector((0.0, -math.sin(ang), math.cos(ang))).normalized(), Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Neck", Vector((0.0, -0.22, 0.97)).normalized(), Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Head", Vector((0.0, -0.10, 0.99)).normalized(), Vector((1.0, 0.0, 0.0)))

    s2._solve_two_bone_ik_world(arm_obj, "Thigh_L", "Calf_L", Vector((0.17, -0.24, 0.092)), Vector((0.18, -0.95, 0.15)), Vector((1.0, 0.0, 0.0)), Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Foot_L", Vector((0.0, -0.94, -0.34)), Vector((1.0, 0.0, 0.0)))
    s2._solve_two_bone_ik_world(arm_obj, "Thigh_R", "Calf_R", Vector((-0.17, 0.25, 0.092)), Vector((-0.18, -0.90, 0.15)), Vector((1.0, 0.0, 0.0)), Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Foot_R", Vector((0.0, -0.88, -0.47)), Vector((1.0, 0.0, 0.0)))

    bpy.context.view_layer.update()
    sh_l = (arm_obj.matrix_world @ arm_obj.pose.bones["UpperArm_L"].matrix).translation
    sh_y, sh_z = sh_l.y, sh_l.z

    for side, sx, pulley_pos in (("L", 1.0, pulley_l), ("R", -1.0, pulley_r)):
        if bad_form:
            # Mo tay rong qua sau vai (+Y) voi sai tay dai 0.56m khoa cung khuyu
            theta = math.radians(14.0 + 96.0 * depth)
            hand_pos = Vector((sx * (0.10 + 0.56 * math.sin(theta)), sh_y - 0.50 * math.cos(theta), sh_z - 0.06 + 0.08 * depth))
            elbow_pole = Vector((sx * 0.70, 0.50, -0.50)).normalized()
        else:
            theta = math.radians(10.0 + 72.0 * depth)
            hand_pos = Vector((sx * (0.08 + 0.54 * math.sin(theta)), sh_y - 0.50 * math.cos(theta), sh_z - 0.12 + 0.07 * depth))
            elbow_pole = Vector((sx * 0.65, 0.35, -0.55)).normalized()

        grip_dir = (Vector((0.0, hand_pos.y - 0.14, hand_pos.z)) - hand_pos).normalized()
        fist_pos = s2._solve_arm_grip_ik(arm_obj, side, hand_pos, grip_dir, Vector((0.0, 0.0, 1.0)), elbow_pole, Vector((0.0, 0.0, 1.0)), Vector((0.0, 0.0, 1.0)))

        cable_dir = (pulley_pos - fist_pos).normalized()
        hx = Vector((0.0, 0.0, 1.0)).cross(cable_dir)
        if hx.length < 1e-4:
            hx = Vector((1.0, 0.0, 0.0))
        hx.normalize()
        s2._set_bone_world_axes(arm_obj, f"Bone_Handle_{side}", fist_pos, hx, cable_dir, hx.cross(cable_dir).normalized())
        c_vec = (fist_pos + cable_dir * 0.105) - pulley_pos
        s2._set_bone_world_head(arm_obj, f"Bone_Cable_{side}", pulley_pos)
        s2._aim_bone_world(arm_obj, f"Bone_Cable_{side}", c_vec.normalized(), Vector((0.0, 0.0, 1.0)))
        arm_obj.pose.bones[f"Bone_Cable_{side}"].scale = Vector((1.0, max(0.05, c_vec.length), 1.0))


def _pose_cable_tricep_pushdown_fixed(arm_obj, frame: int, depth: float, bad_form: bool, pulley_pos: Vector) -> None:
    s2._reset_pose(arm_obj)
    lean_deg = (14.0 + 14.0 * (1.0 - depth)) if bad_form else 12.0
    s2._set_bone_world_head(arm_obj, "Pelvis", Vector((0.0, 0.05, 0.91)))
    torso_dir = Vector((0.0, -math.sin(math.radians(lean_deg)), math.cos(math.radians(lean_deg)))).normalized()
    for bname in ("Pelvis", "Spine_01", "Spine_02", "Spine_03"):
        s2._aim_bone_world(arm_obj, bname, torso_dir, Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Neck", Vector((0.0, -0.18, 0.98)).normalized(), Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Head", Vector((0.0, -0.10, 0.995)).normalized(), Vector((1.0, 0.0, 0.0)))

    for side, sx in (("L", 1.0), ("R", -1.0)):
        hrc.pose_standing_leg_ik(arm_obj, side, (sx * 0.15, 0.04), Vector((sx * 0.16, -0.82, 0.46)), toe_out_x=0.0)

    if bad_form:
        # Chồm vai ấn xuống & trượt khuỷu tay ra trước/lệch sườn (không văng ngang 114 deg phi thực tế)
        hand_x_abs = 0.21 - 0.10 * depth
        hand_y = -0.26 - 0.08 * depth
        hand_z = 0.88 + 0.42 * depth
    else:
        hand_x_abs = 0.24 - 0.13 * depth
        hand_y = -0.22 - 0.10 * depth
        hand_z = 0.86 + 0.38 * depth

    mid = Vector((0.0, hand_y, hand_z))
    to_pulley = (pulley_pos - mid).normalized()
    split_dist = math.sqrt(max(0.08 * 0.08, 0.36 * 0.36 - hand_x_abs * hand_x_abs))
    split_pos = mid + to_pulley * split_dist
    hub_x = Vector((1.0, 0.0, 0.0))
    s2._set_bone_world_axes(arm_obj, "Bone_RopeHub", split_pos, hub_x, to_pulley, hub_x.cross(to_pulley).normalized())

    c_vec = split_pos - pulley_pos
    s2._set_bone_world_head(arm_obj, "Bone_Cable_FacePull", pulley_pos)
    s2._aim_bone_world(arm_obj, "Bone_Cable_FacePull", c_vec.normalized(), Vector((1.0, 0.0, 0.0)))
    arm_obj.pose.bones["Bone_Cable_FacePull"].scale = Vector((1.0, max(0.05, c_vec.length), 1.0))

    for side, sx in (("L", 1.0), ("R", -1.0)):
        hand_pos = Vector((sx * hand_x_abs, hand_y, hand_z))
        if bad_form:
            elbow_anchor = Vector((sx * 0.27, -0.17 - 0.06 * depth, 1.15 + 0.09 * depth))
            elbow_pole = Vector((sx * 0.60, 0.72, -0.35)).normalized()
        else:
            elbow_anchor = Vector((sx * 0.21, -0.09, 1.13))
            elbow_pole = Vector((sx * 0.18, 0.85, -0.50)).normalized()
        forearm_dir = (hand_pos - elbow_anchor).normalized()
        hinge_inside = forearm_dir.cross(Vector((1.0, 0.0, 0.0))).normalized()
        s2._solve_two_bone_ik_world(arm_obj, f"UpperArm_{side}", f"Forearm_{side}", hand_pos - forearm_dir * 0.048, elbow_pole, Vector((0.0, -0.80, 0.20)).normalized(), hinge_inside)
        s2._aim_bone_world(arm_obj, f"Hand_{side}", forearm_dir, hinge_inside)
        fist_pos, _, _ = s2._get_posed_fist_center(arm_obj, side)
        b_vec = (fist_pos - (split_pos - fist_pos).normalized() * 0.030) - split_pos
        s2._set_bone_world_head(arm_obj, f"Bone_RopeBranch_{side}", split_pos)
        s2._aim_bone_world(arm_obj, f"Bone_RopeBranch_{side}", b_vec.normalized(), Vector((0.0, 1.0, 0.0)))
        arm_obj.pose.bones[f"Bone_RopeBranch_{side}"].scale = Vector((1.0, max(0.05, b_vec.length), 1.0))
        s2._set_bone_world_head(arm_obj, f"Bone_RopeKnob_{side}", fist_pos - (split_pos - fist_pos).normalized() * 0.030)


def _pose_hanging_leg_raise_fixed(arm_obj, frame: int, depth: float, bad_form: bool, bar_y: float = -0.02, bar_z: float = 2.28) -> None:
    import bpy  # type: ignore
    s2._reset_pose(arm_obj)
    if bad_form:
        # Giu con lac kipping vua phai (<= 16cm quanh truc treo, thay vi 40cm phi vat ly) + gap goi cau tha nua bien do
        pelvis_pos = Vector((0.0, 0.07 - 0.16 * depth, 1.17 + 0.04 * depth))
        s2._set_bone_world_head(arm_obj, "Pelvis", pelvis_pos)
        a_torso = math.radians(10.0 - 24.0 * depth)
        torso_dir = Vector((0.0, -math.sin(a_torso), math.cos(a_torso))).normalized()
        for bname in ("Pelvis", "Spine_01", "Spine_02", "Spine_03"):
            s2._aim_bone_world(arm_obj, bname, torso_dir, Vector((1.0, 0.0, 0.0)))
        s2._aim_bone_world(arm_obj, "Neck", Vector((0.0, -0.08, 0.996)).normalized(), Vector((1.0, 0.0, 0.0)))
        s2._aim_bone_world(arm_obj, "Head", Vector((0.0, -0.10, 0.995)).normalized(), Vector((1.0, 0.0, 0.0)))

        for side, sx in (("L", 1.0), ("R", -1.0)):
            ankle_target = Vector((sx * 0.12, 0.24 - 0.62 * depth, 0.44 + 0.50 * depth))
            s2._solve_two_bone_ik_world(arm_obj, f"Thigh_{side}", f"Calf_{side}", ankle_target, Vector((sx * 0.18, -0.96, 0.15)).normalized(), Vector((1.0, 0.0, 0.0)), Vector((1.0, 0.0, 0.0)))
            bpy.context.view_layer.update()
            calf_y = (arm_obj.matrix_world @ arm_obj.pose.bones[f"Calf_{side}"].matrix).col[1].to_3d().normalized()
            foot_dir = (calf_y.cross(Vector((1.0, 0.0, 0.0))).normalized() * 0.55 + calf_y * 0.83).normalized()
            s2._aim_bone_world(arm_obj, f"Foot_{side}", foot_dir, Vector((1.0, 0.0, 0.0)))
    else:
        pelvis_pos = Vector((0.0, -0.05 * depth, 1.18 + 0.03 * depth))
        s2._set_bone_world_head(arm_obj, "Pelvis", pelvis_pos)
        for bname, deg in (("Pelvis", -2.0 - 22.0 * depth), ("Spine_01", -2.0 - 12.0 * depth), ("Spine_02", -2.0 - 4.0 * depth), ("Spine_03", 2.0)):
            r = math.radians(deg)
            s2._aim_bone_world(arm_obj, bname, Vector((0.0, -math.sin(r), math.cos(r))).normalized(), Vector((1.0, 0.0, 0.0)))
        s2._aim_bone_world(arm_obj, "Neck", Vector((0.0, -0.04, 0.999)).normalized(), Vector((1.0, 0.0, 0.0)))
        s2._aim_bone_world(arm_obj, "Head", Vector((0.0, -0.08, 0.996)).normalized(), Vector((1.0, 0.0, 0.0)))

        ang_rad = math.radians(-86.0 * (1.0 - depth) + 14.0 * depth)
        leg_r = 0.802 - 0.042 * depth
        for side, sx in (("L", 1.0), ("R", -1.0)):
            ankle_target = Vector((sx * 0.115, pelvis_pos.y - leg_r * math.cos(ang_rad), pelvis_pos.z + leg_r * math.sin(ang_rad)))
            s2._solve_two_bone_ik_world(arm_obj, f"Thigh_{side}", f"Calf_{side}", ankle_target, Vector((sx * 0.08, -0.82, 0.56)).normalized(), Vector((1.0, 0.0, 0.0)), Vector((1.0, 0.0, 0.0)))
            bpy.context.view_layer.update()
            calf_y = (arm_obj.matrix_world @ arm_obj.pose.bones[f"Calf_{side}"].matrix).col[1].to_3d().normalized()
            foot_dir = (calf_y.cross(Vector((1.0, 0.0, 0.0))).normalized() * 0.55 + calf_y * 0.83).normalized()
            s2._aim_bone_world(arm_obj, f"Foot_{side}", foot_dir, Vector((1.0, 0.0, 0.0)))

    for side, sx in (("L", 1.0), ("R", -1.0)):
        roll_arm = Vector((0.0, -0.75, 0.66)).normalized()
        s2._solve_arm_grip_ik(arm_obj, side, Vector((sx * 0.24, bar_y, bar_z)), Vector((0.0, -0.35, 0.94)).normalized(), Vector((-sx * 1.0, 0.0, 0.0)), Vector((sx * 0.72, 0.16, -0.67)).normalized(), roll_arm, roll_arm)


def _pose_wide_grip_pullup_fixed(arm_obj, frame: int, depth: float, bad_form: bool, bar_y: float = -0.04, bar_z: float = 2.24) -> None:
    import bpy  # type: ignore
    s2._reset_pose(arm_obj)
    phase = 2.0 * math.pi * (frame - 1) / 99.0
    kip_y = -0.075 * math.sin(phase) if bad_form else 0.0
    eff_depth = min(1.0, 0.28 + 0.72 * depth) if bad_form else depth

    pelvis_z = 1.62 - 0.40 * eff_depth
    pelvis_y = 0.09 - 0.08 * eff_depth + kip_y
    s2._set_bone_world_head(arm_obj, "Pelvis", Vector((0.0, pelvis_y, pelvis_z)))
    torso_tilt_y = (0.15 - 0.13 * eff_depth) + (0.14 * math.sin(phase) if bad_form else 0.0)
    torso_dir = Vector((0.0, torso_tilt_y, 1.0)).normalized()
    for bname in ("Pelvis", "Spine_01", "Spine_02", "Spine_03"):
        s2._aim_bone_world(arm_obj, bname, torso_dir, Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Neck", Vector((0.0, torso_tilt_y - 0.05, 1.0)).normalized(), Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Head", Vector((0.0, -0.14 if bad_form else -0.05, 1.0)).normalized(), Vector((1.0, 0.0, 0.0)))

    leg_kick = 0.65 * math.sin(phase) if bad_form else 0.0
    for side, sx in (("L", 1.0), ("R", -1.0)):
        s2._aim_bone_world(arm_obj, f"Thigh_{side}", Vector((sx * 0.06, -0.22 - 0.40 * max(0.0, leg_kick), -0.96)).normalized(), Vector((1.0, 0.0, 0.0)))
        s2._aim_bone_world(arm_obj, f"Calf_{side}", Vector((-sx * 0.08, 0.62 - 0.30 * leg_kick, -0.78)).normalized(), Vector((1.0, 0.0, 0.0)))
        s2._aim_bone_world(arm_obj, f"Foot_{side}", Vector((0.0, -0.65, -0.76)), Vector((1.0, 0.0, 0.0)))

    for side, sx in (("L", 1.0), ("R", -1.0)):
        s2._solve_arm_grip_ik(
            arm_obj, side, Vector((sx * 0.38, bar_y, bar_z)), Vector((0.0, -0.35, 0.94)).normalized(),
            Vector((-sx * 1.0, 0.0, 0.0)), Vector((sx * 0.84, 0.12, -0.52)),
            Vector((0.0, -0.65, 0.76)).normalized(), Vector((0.0, -0.82, 0.57)).normalized(),
        )


def _pose_dumbbell_lateral_raise_fixed(arm_obj, frame: int, depth: float, bad_form: bool) -> None:
    s2._reset_pose(arm_obj)
    # BadForm: vung hong nhe giat da (8cm, thay vi 18cm) + xoay trong vai thumb-down & nhun qua 95 deg voi khuyu gap ~80 deg
    if bad_form:
        u = (1.0 - depth)
        s2._set_bone_world_head(arm_obj, "Pelvis", Vector((0.0, -0.03 + 0.07 * u, 0.92)))
        lean_deg = 12.0 - 22.0 * u
        torso_dir = Vector((0.0, -math.sin(math.radians(lean_deg)), math.cos(math.radians(lean_deg)))).normalized()
        for bname in ("Pelvis", "Spine_01", "Spine_02", "Spine_03"):
            s2._aim_bone_world(arm_obj, bname, torso_dir, Vector((1.0, 0.0, 0.0)))
    else:
        s2._set_bone_world_head(arm_obj, "Pelvis", Vector((0.0, 0.02, 0.92)))
        torso_dir = Vector((0.0, -0.14, 0.99)).normalized()
        for bname in ("Pelvis", "Spine_01", "Spine_02", "Spine_03"):
            s2._aim_bone_world(arm_obj, bname, torso_dir, Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Neck", Vector((0.0, -0.12, 0.99)).normalized(), Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Head", Vector((0.0, -0.06, 0.998)).normalized(), Vector((1.0, 0.0, 0.0)))

    for side, sx in (("L", 1.0), ("R", -1.0)):
        hrc.pose_standing_leg_ik(arm_obj, side, (sx * 0.16, 0.02), Vector((sx * 0.17, -0.85, 0.45)), toe_out_x=0.0)

    import bpy  # type: ignore
    bpy.context.view_layer.update()
    for side, sx in (("L", 1.0), ("R", -1.0)):
        sh_pos = (arm_obj.matrix_world @ arm_obj.pose.bones[f"UpperArm_{side}"].matrix).translation
        elev = (1.0 - depth)
        if bad_form:
            # Nhun cau vai qua cao >105 deg voi khuyu gap 80 deg va thumb-down internal rotation
            ang = math.radians(-12.0 + 114.0 * elev)
            reach = 0.44 - 0.06 * elev
            db_pos = sh_pos + Vector((sx * reach * math.cos(ang), -0.05 * elev, reach * math.sin(ang)))
            elbow_pole = Vector((sx * 0.45, 0.45, 0.77)).normalized()
            f_dir = Vector((0.0, 0.0, -1.0)) if elev < 0.2 else Vector((sx * 0.40, -0.35, -0.84)).normalized()
        else:
            # Dang ngang mat phang ba vai (Scaption +30 deg ve truoc), tam vai ~82 deg (khong vuot 90 deg)
            ang = math.radians(-78.0 + 72.0 * elev)
            reach = 0.54
            db_pos = sh_pos + Vector((sx * reach * math.cos(ang) * 0.90, -0.14 - 0.10 * elev, reach * math.sin(ang)))
            elbow_pole = Vector((sx * 0.25, 0.78, 0.58)).normalized()
            f_dir = Vector((0.0, -0.30, -0.95)).normalized()

        s2._solve_arm_grip_ik(arm_obj, side, db_pos, f_dir, Vector((-sx * 1.0, 0.0, 0.0)), elbow_pole, Vector((0.0, -1.0, 0.0)), Vector((0.0, -1.0, 0.0)))
        fist_pos, _, _ = s2._get_posed_fist_center(arm_obj, side)
        s2._set_bone_world_axes(arm_obj, f"Bone_Dumbbell_{side}", fist_pos, Vector((0.0, 1.0, 0.0)), Vector((-sx * 1.0, 0.0, 0.0)), Vector((0.0, 0.0, 1.0)))


# ---------------------------------------------------------------------------
# Hybrid Scene Wrapper Builders cho ca 39 bai hien co
# ---------------------------------------------------------------------------
def _make_hybrid_from_s2_pose(
    setup_fn,
    pose_fn,
    frames: list[int] | None = None,
    key_scale: bool = False,
):
    def _builder(export_paths: list[Path]) -> dict:
        col, arm_obj = hrc.init_hybrid_rig_scene()
        ctx = setup_fn(col, arm_obj)
        hrc.bake_dual_clip_frames(arm_obj, lambda arm, f, d, bad: pose_fn(arm, f, d, bad, ctx), frames=frames, key_scale=key_scale)
        hrc.export_hybrid_clip_glb(arm_obj, export_paths)
        return {"frames": 100}
    return _builder


def _setup_barbell_bench(col, arm_obj):
    s2._add_ctrl_bone(arm_obj, "Bone_Barbell")
    s2._build_flat_bench_object(col, "Equip_Bench")
    barbell = s2._build_barbell_object(col, "Equip_Barbell")
    s2._parent_equip_to_bone(barbell, arm_obj, "Bone_Barbell")


def _setup_incline_db_bench(col, arm_obj, angle_deg: float = 30.0):
    s2._add_ctrl_bone(arm_obj, "Bone_Dumbbell_L")
    s2._add_ctrl_bone(arm_obj, "Bone_Dumbbell_R")
    s2._build_incline_bench_object(col, "Equip_Bench_Incline", angle_deg=angle_deg)
    for side in ("L", "R"):
        s2._parent_equip_to_bone(s2._build_dumbbell_object(col, f"Equip_Dumbbell_{side}"), arm_obj, f"Bone_Dumbbell_{side}")


def _setup_barbell_only(col, arm_obj):
    s2._add_ctrl_bone(arm_obj, "Bone_Barbell")
    s2._parent_equip_to_bone(s2._build_barbell_object(col, "Equip_Barbell"), arm_obj, "Bone_Barbell")


def _setup_two_dumbbells(col, arm_obj):
    for side in ("L", "R"):
        s2._add_ctrl_bone(arm_obj, f"Bone_Dumbbell_{side}")
        s2._parent_equip_to_bone(s2._build_dumbbell_object(col, f"Equip_Dumbbell_{side}"), arm_obj, f"Bone_Dumbbell_{side}")


def _setup_cable_crossover(col, arm_obj):
    p_l = Vector((1.10, 0.30, 1.38))
    p_r = Vector((-1.10, 0.30, 1.38))
    for side in ("L", "R"):
        s2._add_ctrl_bone(arm_obj, f"Bone_Handle_{side}")
        s2._add_ctrl_bone(arm_obj, f"Bone_Cable_{side}")
    _, handles, cables = s2._build_cable_crossover_machine(col, pulley_l=p_l, pulley_r=p_r)
    s2._parent_equip_to_bone(handles["L"], arm_obj, "Bone_Handle_L")
    s2._parent_equip_to_bone(handles["R"], arm_obj, "Bone_Handle_R")
    s2._parent_equip_to_bone(cables["L"], arm_obj, "Bone_Cable_L")
    s2._parent_equip_to_bone(cables["R"], arm_obj, "Bone_Cable_R")
    return (p_l, p_r)


def _setup_cable_rope_station(col, arm_obj, pulley_z: float):
    pulley_pos = Vector((0.0, -0.92, pulley_z))
    for bname in ("Bone_Cable_FacePull", "Bone_RopeHub", "Bone_RopeBranch_L", "Bone_RopeBranch_R", "Bone_RopeKnob_L", "Bone_RopeKnob_R"):
        s2._add_ctrl_bone(arm_obj, bname)
    _, hub, cab, branches, knobs = s2._build_cable_rope_station(col, pulley_pos=pulley_pos)
    s2._parent_equip_to_bone(cab, arm_obj, "Bone_Cable_FacePull")
    s2._parent_equip_to_bone(hub, arm_obj, "Bone_RopeHub")
    s2._parent_equip_to_bone(branches["L"], arm_obj, "Bone_RopeBranch_L")
    s2._parent_equip_to_bone(branches["R"], arm_obj, "Bone_RopeBranch_R")
    s2._parent_equip_to_bone(knobs["L"], arm_obj, "Bone_RopeKnob_L")
    s2._parent_equip_to_bone(knobs["R"], arm_obj, "Bone_RopeKnob_R")
    return pulley_pos


def _setup_single_cable_tower(col, arm_obj, pulley_pos: Vector):
    s2._add_ctrl_bone(arm_obj, "Bone_StraightBar")
    s2._add_ctrl_bone(arm_obj, "Bone_Cable_Center")
    _, bar, cab = s2._build_single_cable_tower(col, pulley_pos=pulley_pos)
    s2._parent_equip_to_bone(bar, arm_obj, "Bone_StraightBar")
    s2._parent_equip_to_bone(cab, arm_obj, "Bone_Cable_Center")
    return pulley_pos


def build_push_up(export_paths: list[Path]) -> dict:
    col, arm_obj = hrc.init_hybrid_rig_scene()
    mvp._build_mat_object(col, "Equip_Mat")
    hrc.bake_dual_clip_frames(arm_obj, lambda arm, f, d, bad: mvp._pose_push_up(arm, d, bad))
    hrc.export_hybrid_clip_glb(arm_obj, export_paths)
    return {"frames": 100}


def build_barbell_bench_press(export_paths: list[Path]) -> dict:
    col, arm_obj = hrc.init_hybrid_rig_scene()
    _setup_barbell_bench(col, arm_obj)
    hrc.bake_dual_clip_frames(arm_obj, _pose_barbell_bench_press_fixed)
    hrc.export_hybrid_clip_glb(arm_obj, export_paths)
    return {"frames": 100}


def build_close_grip_bench_press(export_paths: list[Path]) -> dict:
    col, arm_obj = hrc.init_hybrid_rig_scene()
    _setup_barbell_bench(col, arm_obj)
    hrc.bake_dual_clip_frames(arm_obj, _pose_close_grip_bench_fixed)
    hrc.export_hybrid_clip_glb(arm_obj, export_paths)
    return {"frames": 100}


def build_incline_dumbbell_press(export_paths: list[Path]) -> dict:
    col, arm_obj = hrc.init_hybrid_rig_scene()
    _setup_incline_db_bench(col, arm_obj, 30.0)
    hrc.bake_dual_clip_frames(arm_obj, _pose_incline_dumbbell_press_fixed)
    hrc.export_hybrid_clip_glb(arm_obj, export_paths)
    return {"frames": 100}


def build_cable_chest_fly(export_paths: list[Path]) -> dict:
    col, arm_obj = hrc.init_hybrid_rig_scene()
    pl, pr = _setup_cable_crossover(col, arm_obj)
    hrc.bake_dual_clip_frames(arm_obj, lambda arm, f, d, bad: _pose_cable_chest_fly_fixed(arm, f, d, bad, pl, pr), key_scale=True)
    hrc.export_hybrid_clip_glb(arm_obj, export_paths)
    return {"frames": 100}


def build_wide_grip_pullup(export_paths: list[Path]) -> dict:
    col, arm_obj = hrc.init_hybrid_rig_scene()
    s2._build_pullup_rack_object(col, bar_y=-0.04, bar_z=2.24, name="Equip_PullupRack")
    hrc.bake_dual_clip_frames(arm_obj, lambda arm, f, d, bad: _pose_wide_grip_pullup_fixed(arm, f, d, bad, -0.04, 2.24), frames=[1, 12, 25, 38, 45, 50, 55, 68, 82, 92, 100])
    hrc.export_hybrid_clip_glb(arm_obj, export_paths)
    return {"frames": 100}


def build_lat_pulldown(export_paths: list[Path]) -> dict:
    col, arm_obj = hrc.init_hybrid_rig_scene()
    pulley_pos = Vector((0.0, -0.08, 2.02))
    s2._add_ctrl_bone(arm_obj, "Bone_LatBar")
    s2._add_ctrl_bone(arm_obj, "Bone_Cable_Lat")
    _, lat_bar, cab = s2._build_lat_pulldown_machine(col, pulley_pos=pulley_pos)
    s2._parent_equip_to_bone(lat_bar, arm_obj, "Bone_LatBar")
    s2._parent_equip_to_bone(cab, arm_obj, "Bone_Cable_Lat")
    hrc.bake_dual_clip_frames(arm_obj, lambda arm, f, d, bad: s2._pose_lat_pulldown(arm, d, bad, pulley_pos=pulley_pos), key_scale=True)
    hrc.export_hybrid_clip_glb(arm_obj, export_paths)
    return {"frames": 100}


def build_straight_arm_cable_pulldown(export_paths: list[Path]) -> dict:
    col, arm_obj = hrc.init_hybrid_rig_scene()
    pulley_pos = _setup_single_cable_tower(col, arm_obj, Vector((0.0, -0.92, 1.88)))
    hrc.bake_dual_clip_frames(arm_obj, lambda arm, f, d, bad: s2._pose_straight_arm_cable_pulldown(arm, d, bad, pulley_pos=pulley_pos), key_scale=True)
    hrc.export_hybrid_clip_glb(arm_obj, export_paths)
    return {"frames": 100}


def build_barbell_bent_over_row(export_paths: list[Path]) -> dict:
    col, arm_obj = hrc.init_hybrid_rig_scene()
    _setup_barbell_only(col, arm_obj)
    hrc.bake_dual_clip_frames(arm_obj, lambda arm, f, d, bad: s2._pose_barbell_bent_over_row(arm, d, bad))
    hrc.export_hybrid_clip_glb(arm_obj, export_paths)
    return {"frames": 100}


def build_seated_cable_row(export_paths: list[Path]) -> dict:
    col, arm_obj = hrc.init_hybrid_rig_scene()
    pulley_pos = Vector((0.0, -0.82, 0.62))
    s2._add_ctrl_bone(arm_obj, "Bone_VHandle")
    s2._add_ctrl_bone(arm_obj, "Bone_Cable_Row")
    _, vh, cab = s2._build_seated_row_machine(col, pulley_pos=pulley_pos)
    s2._parent_equip_to_bone(vh, arm_obj, "Bone_VHandle")
    s2._parent_equip_to_bone(cab, arm_obj, "Bone_Cable_Row")
    hrc.bake_dual_clip_frames(arm_obj, lambda arm, f, d, bad: s2._pose_seated_cable_row(arm, d, bad, pulley_pos=pulley_pos), key_scale=True)
    hrc.export_hybrid_clip_glb(arm_obj, export_paths)
    return {"frames": 100}


def build_barbell_deadlift(export_paths: list[Path]) -> dict:
    col, arm_obj = hrc.init_hybrid_rig_scene()
    _setup_barbell_only(col, arm_obj)
    hrc.bake_dual_clip_frames(arm_obj, lambda arm, f, d, bad: s2._pose_barbell_deadlift(arm, d, bad))
    hrc.export_hybrid_clip_glb(arm_obj, export_paths)
    return {"frames": 100}


def build_dumbbell_shoulder_press(export_paths: list[Path]) -> dict:
    col, arm_obj = hrc.init_hybrid_rig_scene()
    _setup_incline_db_bench(col, arm_obj, 80.0)
    hrc.bake_dual_clip_frames(arm_obj, lambda arm, f, d, bad: s2._pose_dumbbell_shoulder_press(arm, d, bad))
    hrc.export_hybrid_clip_glb(arm_obj, export_paths)
    return {"frames": 100}


def build_dumbbell_lateral_raise(export_paths: list[Path]) -> dict:
    col, arm_obj = hrc.init_hybrid_rig_scene()
    _setup_two_dumbbells(col, arm_obj)
    hrc.bake_dual_clip_frames(arm_obj, _pose_dumbbell_lateral_raise_fixed)
    hrc.export_hybrid_clip_glb(arm_obj, export_paths)
    return {"frames": 100}


def build_cable_face_pull(export_paths: list[Path]) -> dict:
    col, arm_obj = hrc.init_hybrid_rig_scene()
    pulley_pos = _setup_cable_rope_station(col, arm_obj, 1.56)
    hrc.bake_dual_clip_frames(arm_obj, lambda arm, f, d, bad: s2._pose_cable_face_pull(arm, d, bad, pulley_pos=pulley_pos), key_scale=True)
    hrc.export_hybrid_clip_glb(arm_obj, export_paths)
    return {"frames": 100}


def build_barbell_bicep_curl(export_paths: list[Path]) -> dict:
    col, arm_obj = hrc.init_hybrid_rig_scene()
    _setup_barbell_only(col, arm_obj)
    hrc.bake_dual_clip_frames(arm_obj, lambda arm, f, d, bad: _pose_standing_bicep_curl_common(arm, f, d, bad, "barbell"))
    hrc.export_hybrid_clip_glb(arm_obj, export_paths)
    return {"frames": 100}


def build_dumbbell_hammer_curl(export_paths: list[Path]) -> dict:
    col, arm_obj = hrc.init_hybrid_rig_scene()
    _setup_two_dumbbells(col, arm_obj)
    hrc.bake_dual_clip_frames(arm_obj, lambda arm, f, d, bad: _pose_standing_bicep_curl_common(arm, f, d, bad, "hammer"))
    hrc.export_hybrid_clip_glb(arm_obj, export_paths)
    return {"frames": 100}


def build_cable_bicep_curl(export_paths: list[Path]) -> dict:
    col, arm_obj = hrc.init_hybrid_rig_scene()
    pulley_pos = _setup_single_cable_tower(col, arm_obj, Vector((0.0, -0.88, 0.18)))
    hrc.bake_dual_clip_frames(arm_obj, lambda arm, f, d, bad: _pose_standing_bicep_curl_common(arm, f, d, bad, "cable", pulley_pos), key_scale=True)
    hrc.export_hybrid_clip_glb(arm_obj, export_paths)
    return {"frames": 100}


def build_incline_dumbbell_curl(export_paths: list[Path]) -> dict:
    col, arm_obj = hrc.init_hybrid_rig_scene()
    _setup_incline_db_bench(col, arm_obj, 45.0)
    hrc.bake_dual_clip_frames(arm_obj, _pose_incline_dumbbell_curl_fixed)
    hrc.export_hybrid_clip_glb(arm_obj, export_paths)
    return {"frames": 100}


def build_cable_tricep_pushdown(export_paths: list[Path]) -> dict:
    col, arm_obj = hrc.init_hybrid_rig_scene()
    pulley_pos = _setup_cable_rope_station(col, arm_obj, 1.98)
    hrc.bake_dual_clip_frames(arm_obj, lambda arm, f, d, bad: _pose_cable_tricep_pushdown_fixed(arm, f, d, bad, pulley_pos), key_scale=True)
    hrc.export_hybrid_clip_glb(arm_obj, export_paths)
    return {"frames": 100}


def build_skull_crusher(export_paths: list[Path]) -> dict:
    col, arm_obj = hrc.init_hybrid_rig_scene()
    _setup_barbell_bench(col, arm_obj)
    hrc.bake_dual_clip_frames(arm_obj, lambda arm, f, d, bad: s2._pose_skull_crusher(arm, d, bad))
    hrc.export_hybrid_clip_glb(arm_obj, export_paths)
    return {"frames": 100}


def build_overhead_dumbbell_tricep_ext(export_paths: list[Path]) -> dict:
    col, arm_obj = hrc.init_hybrid_rig_scene()
    s2._add_ctrl_bone(arm_obj, "Bone_Dumbbell")
    s2._parent_equip_to_bone(s2._build_dumbbell_object(col, "Equip_Dumbbell"), arm_obj, "Bone_Dumbbell")
    hrc.bake_dual_clip_frames(arm_obj, lambda arm, f, d, bad: s2._pose_overhead_dumbbell_tricep_ext(arm, d, bad))
    hrc.export_hybrid_clip_glb(arm_obj, export_paths)
    return {"frames": 100}


def build_barbell_squat(export_paths: list[Path]) -> dict:
    col, arm_obj = hrc.init_hybrid_rig_scene()
    s2._add_ctrl_bone(arm_obj, "Bone_Barbell")
    s2._build_squat_rack_object(col, "Equip_SquatRack")
    s2._parent_equip_to_bone(s2._build_barbell_object(col, "Equip_Barbell"), arm_obj, "Bone_Barbell")
    hrc.bake_dual_clip_frames(arm_obj, _pose_barbell_squat_fixed)
    hrc.export_hybrid_clip_glb(arm_obj, export_paths)
    return {"frames": 100}


def build_leg_press(export_paths: list[Path]) -> dict:
    col, arm_obj = hrc.init_hybrid_rig_scene()
    s2._add_ctrl_bone(arm_obj, "Bone_LegPressSled")
    _, sled = s2._build_leg_press_machine(col)
    s2._parent_equip_to_bone(sled, arm_obj, "Bone_LegPressSled")
    hrc.bake_dual_clip_frames(arm_obj, _pose_leg_press_fixed)
    hrc.export_hybrid_clip_glb(arm_obj, export_paths)
    return {"frames": 100}


def build_leg_extension(export_paths: list[Path]) -> dict:
    col, arm_obj = hrc.init_hybrid_rig_scene()
    s2._add_ctrl_bone(arm_obj, "Bone_LegExtArm")
    _, lever = s2._build_leg_extension_machine(col, pivot_pos=Vector((0.0, -0.37, 0.56)))
    s2._parent_equip_to_bone(lever, arm_obj, "Bone_LegExtArm")
    hrc.bake_dual_clip_frames(arm_obj, _pose_leg_extension_fixed)
    hrc.export_hybrid_clip_glb(arm_obj, export_paths)
    return {"frames": 100}


def build_romanian_deadlift(export_paths: list[Path]) -> dict:
    col, arm_obj = hrc.init_hybrid_rig_scene()
    _setup_barbell_only(col, arm_obj)
    hrc.bake_dual_clip_frames(arm_obj, _pose_romanian_deadlift_fixed)
    hrc.export_hybrid_clip_glb(arm_obj, export_paths)
    return {"frames": 100}


def build_leg_curl_machine(export_paths: list[Path]) -> dict:
    col, arm_obj = hrc.init_hybrid_rig_scene()
    s2._add_ctrl_bone(arm_obj, "Bone_LyingCurlArm")
    _, curl_arm = s2._build_lying_leg_curl_machine(col, pivot_pos=Vector((0.0, 0.47, 0.49)))
    s2._parent_equip_to_bone(curl_arm, arm_obj, "Bone_LyingCurlArm")
    hrc.bake_dual_clip_frames(arm_obj, _pose_leg_curl_machine_fixed)
    hrc.export_hybrid_clip_glb(arm_obj, export_paths)
    return {"frames": 100}


def build_seated_leg_curl(export_paths: list[Path]) -> dict:
    col, arm_obj = hrc.init_hybrid_rig_scene()
    s2._add_ctrl_bone(arm_obj, "Bone_SeatedCurlArm")
    _, curl_arm = s2._build_seated_leg_curl_machine(col, pivot_pos=Vector((0.0, -0.37, 0.56)))
    s2._parent_equip_to_bone(curl_arm, arm_obj, "Bone_SeatedCurlArm")
    hrc.bake_dual_clip_frames(arm_obj, _pose_seated_leg_curl_fixed)
    hrc.export_hybrid_clip_glb(arm_obj, export_paths)
    return {"frames": 100}


def build_barbell_hip_thrust(export_paths: list[Path]) -> dict:
    col, arm_obj = hrc.init_hybrid_rig_scene()
    s2._add_ctrl_bone(arm_obj, "Bone_Barbell")
    s2._build_hip_thrust_bench_object(col, "Equip_HipThrustBench")
    s2._parent_equip_to_bone(s2._build_barbell_object(col, "Equip_Barbell"), arm_obj, "Bone_Barbell")
    hrc.bake_dual_clip_frames(arm_obj, _pose_barbell_hip_thrust_fixed)
    hrc.export_hybrid_clip_glb(arm_obj, export_paths)
    return {"frames": 100}


def build_walking_lunge(export_paths: list[Path]) -> dict:
    col, arm_obj = hrc.init_hybrid_rig_scene()
    _setup_two_dumbbells(col, arm_obj)
    hrc.bake_dual_clip_frames(arm_obj, _pose_walking_lunge_fixed)
    hrc.export_hybrid_clip_glb(arm_obj, export_paths)
    return {"frames": 100}


def build_cable_glute_kickback(export_paths: list[Path]) -> dict:
    col, arm_obj = hrc.init_hybrid_rig_scene()
    pulley_pos = Vector((0.0, -0.78, 0.16))
    s2._add_ctrl_bone(arm_obj, "Bone_AnkleStrap")
    s2._add_ctrl_bone(arm_obj, "Bone_Cable_Kickback")
    _, strap, cab = s2._build_cable_kickback_station(col, pulley_pos=pulley_pos)
    s2._parent_equip_to_bone(strap, arm_obj, "Bone_AnkleStrap")
    s2._parent_equip_to_bone(cab, arm_obj, "Bone_Cable_Kickback")
    hrc.bake_dual_clip_frames(arm_obj, lambda arm, f, d, bad: s2._pose_cable_glute_kickback(arm, d, bad, pulley_pos=pulley_pos), key_scale=True)
    hrc.export_hybrid_clip_glb(arm_obj, export_paths)
    return {"frames": 100}


def build_hanging_leg_raise(export_paths: list[Path]) -> dict:
    col, arm_obj = hrc.init_hybrid_rig_scene()
    s2._build_pullup_rack_object(col, bar_y=-0.02, bar_z=2.28, name="Equip_PullupRack")
    hrc.bake_dual_clip_frames(arm_obj, lambda arm, f, d, bad: _pose_hanging_leg_raise_fixed(arm, f, d, bad, -0.02, 2.28))
    hrc.export_hybrid_clip_glb(arm_obj, export_paths)
    return {"frames": 100}


def build_cable_crunch(export_paths: list[Path]) -> dict:
    col, arm_obj = hrc.init_hybrid_rig_scene()
    pulley_pos = Vector((0.0, -0.92, 1.98))
    for bname in ("Bone_Cable_FacePull", "Bone_RopeHub", "Bone_RopeBranch_L", "Bone_RopeBranch_R", "Bone_RopeKnob_L", "Bone_RopeKnob_R"):
        s2._add_ctrl_bone(arm_obj, bname)
    _, hub, cab, branches, knobs = s2._build_cable_rope_station(col, pulley_pos=pulley_pos)
    s2._parent_equip_to_bone(cab, arm_obj, "Bone_Cable_FacePull")
    s2._parent_equip_to_bone(hub, arm_obj, "Bone_RopeHub")
    s2._parent_equip_to_bone(branches["L"], arm_obj, "Bone_RopeBranch_L")
    s2._parent_equip_to_bone(branches["R"], arm_obj, "Bone_RopeBranch_R")
    s2._parent_equip_to_bone(knobs["L"], arm_obj, "Bone_RopeKnob_L")
    s2._parent_equip_to_bone(knobs["R"], arm_obj, "Bone_RopeKnob_R")
    s2._build_kneeling_mat_object(col, "Equip_Mat")
    hrc.bake_dual_clip_frames(arm_obj, lambda arm, f, d, bad: s2._pose_cable_crunch(arm, d, bad, pulley_pos=pulley_pos), key_scale=True)
    hrc.export_hybrid_clip_glb(arm_obj, export_paths)
    return {"frames": 100}


def build_plank(export_paths: list[Path]) -> dict:
    col, arm_obj = hrc.init_hybrid_rig_scene()
    s2._build_kneeling_mat_object(col, "Equip_Mat_Plank", length_y=1.80)
    hrc.bake_dual_clip_frames(arm_obj, _pose_plank_fixed)
    hrc.export_hybrid_clip_glb(arm_obj, export_paths)
    return {"frames": 100}


def build_barbell_overhead_press(export_paths: list[Path]) -> dict:
    col, arm_obj = hrc.init_hybrid_rig_scene()
    _setup_barbell_only(col, arm_obj)
    hrc.bake_dual_clip_frames(arm_obj, lambda arm, f, d, bad: rem8._pose_barbell_overhead_press(arm, d, bad))
    hrc.export_hybrid_clip_glb(arm_obj, export_paths)
    return {"frames": 100}


def build_one_arm_dumbbell_row(export_paths: list[Path]) -> dict:
    col, arm_obj = hrc.init_hybrid_rig_scene()
    s2._add_ctrl_bone(arm_obj, "Bone_Dumbbell_R")
    s2._build_flat_bench_object(col, "Equip_Bench")
    s2._parent_equip_to_bone(s2._build_dumbbell_object(col, "Equip_Dumbbell_R"), arm_obj, "Bone_Dumbbell_R")
    hrc.bake_dual_clip_frames(arm_obj, lambda arm, f, d, bad: rem8._pose_one_arm_dumbbell_row(arm, d, bad))
    hrc.export_hybrid_clip_glb(arm_obj, export_paths)
    return {"frames": 100}


def build_goblet_squat(export_paths: list[Path]) -> dict:
    col, arm_obj = hrc.init_hybrid_rig_scene()
    s2._add_ctrl_bone(arm_obj, "Bone_Dumbbell")
    s2._parent_equip_to_bone(s2._build_dumbbell_object(col, "Equip_Dumbbell"), arm_obj, "Bone_Dumbbell")
    hrc.bake_dual_clip_frames(arm_obj, _pose_goblet_squat_fixed)
    hrc.export_hybrid_clip_glb(arm_obj, export_paths)
    return {"frames": 100}


def build_kettlebell_swing(export_paths: list[Path]) -> dict:
    col, arm_obj = hrc.init_hybrid_rig_scene()
    s2._add_ctrl_bone(arm_obj, "Bone_Kettlebell")
    s2._parent_equip_to_bone(rem8._build_kettlebell_object(col, "Equip_Kettlebell"), arm_obj, "Bone_Kettlebell")
    hrc.bake_dual_clip_frames(arm_obj, _pose_kettlebell_swing_fixed)
    hrc.export_hybrid_clip_glb(arm_obj, export_paths)
    return {"frames": 100}


def build_machine_chest_press(export_paths: list[Path]) -> dict:
    col, arm_obj = hrc.init_hybrid_rig_scene()
    pivot_pos = Vector((0.0, 0.08, 1.54))
    s2._add_ctrl_bone(arm_obj, "Bone_PressArms")
    _, arms = rem8._build_chest_press_machine(col, pivot_pos=pivot_pos)
    s2._parent_equip_to_bone(arms, arm_obj, "Bone_PressArms")
    hrc.bake_dual_clip_frames(arm_obj, lambda arm, f, d, bad: rem8._pose_machine_chest_press(arm, d, bad, pivot_pos=pivot_pos))
    hrc.export_hybrid_clip_glb(arm_obj, export_paths)
    return {"frames": 100}


def build_standing_calf_raise(export_paths: list[Path]) -> dict:
    col, arm_obj = hrc.init_hybrid_rig_scene()
    s2._add_ctrl_bone(arm_obj, "Bone_CalfYoke")
    _, yoke = rem8._build_standing_calf_machine(col)
    s2._parent_equip_to_bone(yoke, arm_obj, "Bone_CalfYoke")
    frames = [1, 10, 20, 30, 40, 45, 50, 55, 65, 75, 85, 92, 100]
    hrc.bake_dual_clip_frames(arm_obj, _pose_standing_calf_raise_fixed, frames=frames)
    hrc.export_hybrid_clip_glb(arm_obj, export_paths)
    return {"frames": 100}


FIXED_39_BUILDERS = {
    "BARBELL_BENCH_PRESS": build_barbell_bench_press,
    "INCLINE_DUMBBELL_PRESS": build_incline_dumbbell_press,
    "PUSH_UP": build_push_up,
    "CABLE_CHEST_FLY": build_cable_chest_fly,
    "MACHINE_CHEST_PRESS": build_machine_chest_press,
    "BARBELL_DEADLIFT": build_barbell_deadlift,
    "BARBELL_BENT_OVER_ROW": build_barbell_bent_over_row,
    "LAT_PULLDOWN": build_lat_pulldown,
    "SEATED_CABLE_ROW": build_seated_cable_row,
    "ONE_ARM_DUMBBELL_ROW": build_one_arm_dumbbell_row,
    "BARBELL_OVERHEAD_PRESS": build_barbell_overhead_press,
    "DUMBBELL_LATERAL_RAISE": build_dumbbell_lateral_raise,
    "CABLE_FACE_PULL": build_cable_face_pull,
    "DUMBBELL_SHOULDER_PRESS": build_dumbbell_shoulder_press,
    "BARBELL_BICEP_CURL": build_barbell_bicep_curl,
    "DUMBBELL_HAMMER_CURL": build_dumbbell_hammer_curl,
    "CABLE_BICEP_CURL": build_cable_bicep_curl,
    "CABLE_TRICEP_PUSHDOWN": build_cable_tricep_pushdown,
    "OVERHEAD_DUMBBELL_TRICEP_EXT": build_overhead_dumbbell_tricep_ext,
    "CLOSE_GRIP_BENCH_PRESS": build_close_grip_bench_press,
    "BARBELL_SQUAT": build_barbell_squat,
    "GOBLET_SQUAT": build_goblet_squat,
    "ROMANIAN_DEADLIFT": build_romanian_deadlift,
    "LEG_PRESS": build_leg_press,
    "WALKING_LUNGE": build_walking_lunge,
    "LEG_CURL_MACHINE": build_leg_curl_machine,
    "STANDING_CALF_RAISE": build_standing_calf_raise,
    "PLANK": build_plank,
    "HANGING_LEG_RAISE": build_hanging_leg_raise,
    "KETTLEBELL_SWING": build_kettlebell_swing,
    "WIDE_GRIP_PULLUP": build_wide_grip_pullup,
    "STRAIGHT_ARM_CABLE_PULLDOWN": build_straight_arm_cable_pulldown,
    "INCLINE_DUMBBELL_CURL": build_incline_dumbbell_curl,
    "SKULL_CRUSHER": build_skull_crusher,
    "LEG_EXTENSION": build_leg_extension,
    "SEATED_LEG_CURL": build_seated_leg_curl,
    "BARBELL_HIP_THRUST": build_barbell_hip_thrust,
    "CABLE_GLUTE_KICKBACK": build_cable_glute_kickback,
    "CABLE_CRUNCH": build_cable_crunch,
}
