# [OWNER: M2] Core Hybrid Rig & Modular Equipment Builders cho 100 Bai tap 3D (Blender 5.3)
"""
Tang toc 50x khi xuat 100 bai tap Hybrid glTF-Native:
- Chi dung Armature_GymHuman (21 xuong) + 4 Empty Sockets + Equip_* meshes (KHONG dung 13.7k-tri mesh than nguoi).
- Cung cap cac ham co sinh hoc chong phi logic:
  + smooth_pulse(u, start, end): duong cong C1 sin^2 giup chuyen dong & loi sai khong giat cuc.
  + pose_bench_supine_spine(...): giu vai & dau dan chat mat ghe khi nam day nguc, chi nhom hong thuc te <= 5.5 cm.
  + pose_standing_leg_ik(..., heel_lift_m): giu mui chan bam san, chi nhon got <= 3 cm khi squat sai.
- Bo sung 14 bo dung cu low-poly moi cho Gym, Calisthenics, Cardio/HIIT & Day khang luc.
"""

from __future__ import annotations

import math
import shutil
import sys
from pathlib import Path
from typing import Callable

from mathutils import Euler, Matrix, Quaternion, Vector  # type: ignore

_SCRIPT_DIR = str(Path(__file__).resolve().parent)
if _SCRIPT_DIR not in sys.path:
    sys.path.insert(0, _SCRIPT_DIR)

import build_base_mannequin as base_mod
import build_mvp_exercises as mvp
import build_remaining_8_exercises as rem8
import build_sprint2_exercises as s2

BAND_BLUE_COLOR = (0.10, 0.45, 0.90, 1.0)
WOOD_PLYO_COLOR = (0.52, 0.36, 0.20, 1.0)
ROPE_YELLOW_COLOR = (0.88, 0.68, 0.12, 1.0)
WALL_MAT_COLOR = (0.12, 0.14, 0.18, 1.0)


def smoothstep(t: float) -> float:
    x = max(0.0, min(1.0, t))
    return x * x * (3.0 - 2.0 * x)


def smooth_pulse(u: float, start: float, end: float) -> float:
    """Duong cong hinh chuong C1 (0 o ngoai, 1 o giua), dao ham = 0 tai bien."""
    if u <= start or u >= end or end <= start:
        return 0.0
    t = (u - start) / (end - start)
    s = math.sin(math.pi * t)
    return s * s


def init_hybrid_rig_scene():
    """Khoi tao Armature_GymHuman + 4 Sockets sieu nhanh (khong dung mesh than nguoi)."""
    import bpy  # type: ignore

    base_mod.clear_scene_safely()
    root_col = bpy.context.scene.collection
    col = bpy.data.collections.new("VigorAI_Mannequin")
    root_col.children.link(col)
    arm_obj = base_mod._create_armature(col, height_scale=1.0)
    base_mod._create_sockets(col, arm_obj, height_scale=1.0)
    bpy.context.view_layer.update()
    return col, arm_obj


def bake_dual_clip_frames(
    arm_obj,
    pose_fn: Callable[[object, int, float, bool], None],
    frames: list[int] | None = None,
    rep_peak: tuple[int, int, int, int] = (1, 45, 55, 100),
    key_scale: bool = False,
) -> None:
    """Bake 2 NLA tracks Anim_GoodForm & Anim_BadForm cho arm_obj."""
    import bpy  # type: ignore

    f_list = frames or [1, 14, 28, 45, 50, 55, 72, 86, 100]
    scene = bpy.context.scene
    scene.render.fps = 30
    scene.frame_start = f_list[0]
    scene.frame_end = f_list[-1]

    f0, f1, f2, f3 = rep_peak
    for clip_name, is_bad in (("Anim_GoodForm", False), ("Anim_BadForm", True)):
        s2._begin_action(arm_obj, clip_name)
        for f in f_list:
            d = s2._rep_curve(f, f0, f1, f2, f3)
            pose_fn(arm_obj, f, d, is_bad)
            s2._key_all_pose_bones(arm_obj, f, key_scale=key_scale)
        s2._push_action_to_nla(arm_obj, clip_name, f_list[0], f_list[-1])


FLAT_HAND_EXERCISES = {
    "PUSH_UP",
    "DIAMOND_PUSH_UP",
    "DECLINE_PUSH_UP",
    "PIKE_PUSH_UP",
    "ARCHER_PUSH_UP",
    "PLANK",
    "SIDE_PLANK",
    "BURPEE",
    "MOUNTAIN_CLIMBER",
    "BEAR_CRAWL",
    "BIRD_DOG",
    "DEAD_BUG",
    "HOLLOW_BODY_HOLD",
    "SUPERMAN_BACK_EXTENSION",
    "GLUTE_BRIDGE",
    "BICYCLE_CRUNCH",
    "NORDIC_HAMSTRING_CURL",
    "WALL_SIT",
}

PARTIAL_EDGE_GRIP_EXERCISES = {
    "TRICEP_BENCH_DIP": 0.35,
}

SOFT_FIST_BODYWEIGHT_EXERCISES = {
    "BODYWEIGHT_SQUAT",
    "PISTOL_SQUAT",
    "JUMPING_JACK",
    "HIGH_KNEES",
    "JUMP_SQUAT",
    "BOX_JUMP",
    "SKATER_JUMP",
    "RUSSIAN_TWIST",
}


def get_hand_grip_weight(code: str) -> float:
    """Muc cuon ngon tay (0.0=mo phang chong san, 0.45=nam ho, 1.0=nam chat dung cu/xa)."""
    norm = code.strip().upper()
    if norm in FLAT_HAND_EXERCISES:
        return 0.0
    if norm in PARTIAL_EDGE_GRIP_EXERCISES:
        return PARTIAL_EDGE_GRIP_EXERCISES[norm]
    if norm in SOFT_FIST_BODYWEIGHT_EXERCISES:
        return 0.45
    return 1.0


def export_hybrid_clip_glb(arm_obj, export_paths: list[Path], hand_grip: float | None = None) -> None:
    """Xuat thang file .glb Hybrid (Armature + NLA Clips + Equip_* meshes + scene.userData.hand_grip)."""
    import bpy  # type: ignore

    s2._reset_pose(arm_obj)
    if not export_paths:
        return
    if hand_grip is None:
        hand_grip = get_hand_grip_weight(export_paths[0].stem)
    bpy.context.scene["hand_grip"] = float(hand_grip)

    first_out = export_paths[0]
    first_out.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=str(first_out),
        export_format="GLB",
        export_draco_mesh_compression_enable=False,
        export_texcoords=False,
        export_tangents=False,
        export_normals=True,
        export_morph=False,
        export_animations=True,
        export_animation_mode="NLA_TRACKS",
        export_force_sampling=False,
        export_skins=True,
        export_def_bones=False,
        export_apply=False,
        export_extras=True,
    )
    for extra in export_paths[1:]:
        extra.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(first_out, extra)


# ---------------------------------------------------------------------------
# Biomechanical Pose Helpers (Chong bay lo lung / truot chan / gay khop)
# ---------------------------------------------------------------------------

def pose_bench_supine_spine(
    arm_obj,
    pelvis_y: float = -0.34,
    bench_top_z: float = 0.43,
    hip_bridge_z: float = 0.0,
) -> None:
    """Nam ngua tren ghe: giu VAI (Spine_03) & DAU dan chat mat ghe, chi nhom hong <= 0.055m."""
    base_pelvis_z = bench_top_z + 0.13  # 0.56 tren ghe phang Z=0.43
    clamped_lift = max(0.0, min(0.055, hip_bridge_z))
    pelvis_head = Vector((0.0, pelvis_y, base_pelvis_z + clamped_lift))
    shoulder_anchor = Vector((0.0, pelvis_y + 0.43, base_pelvis_z + 0.01))

    s2._set_bone_world_head(arm_obj, "Pelvis", pelvis_head)
    chord = (shoulder_anchor - pelvis_head).normalized()

    # Tao duong cong tu nhien cua cot song tu hong nhom len ve vai nam bet tren ghe
    # Tai Spine_03 luon tiep xuc ngang mat ghe (+Y)
    p_dir = Vector((0.0, chord.y, max(-0.22, chord.z - 0.06 * (clamped_lift / 0.055 if clamped_lift > 0 else 0)))).normalized()
    s1_dir = chord
    s2_dir = chord.lerp(Vector((0.0, 1.0, 0.02)), 0.55).normalized()
    s3_dir = Vector((0.0, 1.0, 0.02)).normalized()

    s2._aim_bone_world(arm_obj, "Pelvis", p_dir, Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Spine_01", s1_dir, Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Spine_02", s2_dir, Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Spine_03", s3_dir, Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Neck", Vector((0.0, 0.99, 0.08)).normalized(), Vector((1.0, 0.0, 0.0)))
    s2._aim_bone_world(arm_obj, "Head", Vector((0.0, 0.99, 0.14)).normalized(), Vector((1.0, 0.0, 0.0)))


def pose_standing_leg_ik(
    arm_obj,
    side: str,
    ankle_base_xy: tuple[float, float],
    knee_pole: Vector,
    floor_z: float = 0.0,
    heel_lift_m: float = 0.0,
    toe_out_x: float = 0.08,
) -> None:
    """Dat chan dung vung tren san; neu nhon got (heel_lift_m), mui chan van bam mat san."""
    sx = 1.0 if side == "L" else -1.0
    lift = max(0.0, min(0.032, heel_lift_m))
    ankle_z = floor_z + 0.092 + lift
    ankle_target = Vector((ankle_base_xy[0], ankle_base_xy[1], ankle_z))
    s2._solve_two_bone_ik_world(
        arm_obj,
        f"Thigh_{side}",
        f"Calf_{side}",
        ankle_target,
        knee_pole.normalized(),
        Vector((1.0, 0.0, 0.0)),
        Vector((1.0, 0.0, 0.0)),
    )
    # Neu nhon got, ban chan chui mui xuong mat san de mui chan giu nguyen do cao ~floor_z+0.018
    foot_drop_z = -0.074 - lift
    foot_dir = Vector((sx * toe_out_x, -0.175, foot_drop_z)).normalized()
    s2._aim_bone_world(arm_obj, f"Foot_{side}", foot_dir, Vector((1.0, 0.0, 0.0)))


# ---------------------------------------------------------------------------
# 14 Modular Equipment Builders Moi (Low-Poly <= 1,500 tris/bai)
# ---------------------------------------------------------------------------

def _build_decline_bench_object(collection, name: str = "Equip_Bench_Decline"):
    """Ghe Decline Bench doc xuong -15 deg (ban dau phia +Y thap hon, hong +0.44, co cho ke chan o -Y)."""
    import bpy  # type: ignore
    import bmesh  # type: ignore

    mat_frame = base_mod._create_pbr_material("Mat_Equip_Frame", s2.BENCH_FRAME_COLOR, roughness=0.40, metallic=0.75)
    mat_pad = base_mod._create_pbr_material("Mat_Equip_Pad", s2.PAD_COLOR, roughness=0.72, metallic=0.05)

    bm = bmesh.new()
    ang = math.radians(-15.0)
    up_dir = Vector((0.0, math.cos(ang), math.sin(ang)))
    pad_n = Vector((0.0, -math.sin(ang), math.cos(ang)))
    hip_pt = Vector((0.0, -0.34, 0.48))
    mid_pad = hip_pt + up_dir * 0.36 - pad_n * 0.035

    pad_faces = s2._create_equip_box(bm, tuple(mid_pad), (0.30, 1.06, 0.07), Matrix.Rotation(ang, 4, "X"))
    # Con lan khoa co chan phia tren mui chan (-Y) cao hon mat ghe
    pad_faces |= s2._create_equip_cylinder(bm, Vector((-0.22, -0.68, 0.62)), Vector((0.22, -0.68, 0.62)), 0.052, 10)
    frame_faces = set()
    frame_faces |= s2._create_equip_box(bm, (0.0, -0.52, 0.25), (0.07, 0.07, 0.46))
    frame_faces |= s2._create_equip_box(bm, (0.0, 0.34, 0.16), (0.07, 0.07, 0.28))
    frame_faces |= s2._create_equip_box(bm, (0.0, -0.52, 0.025), (0.48, 0.10, 0.05))
    frame_faces |= s2._create_equip_box(bm, (0.0, 0.34, 0.025), (0.48, 0.10, 0.05))
    frame_faces |= s2._create_equip_box(bm, (0.0, -0.64, 0.48), (0.06, 0.26, 0.06))

    s2._assign_bmesh_materials(bm, [(frame_faces, 0), (pad_faces, 1)])
    obj = s2._bmesh_to_object(bm, collection, name, [mat_frame, mat_pad])
    obj.parent = bpy.data.objects.get("Floor_Origin")
    return obj


def _build_dip_bars_object(collection, name: str = "Equip_DipStation"):
    """Khung xa kep Dip Bars song song (tay cam cao Z=1.20, X=+-0.28)."""
    import bpy  # type: ignore
    import bmesh  # type: ignore

    mat_frame = base_mod._create_pbr_material("Mat_Equip_Frame", s2.BENCH_FRAME_COLOR, roughness=0.40, metallic=0.75)
    mat_pad = base_mod._create_pbr_material("Mat_Equip_Pad", s2.PAD_COLOR, roughness=0.72, metallic=0.05)

    bm = bmesh.new()
    frame_faces = set()
    grip_faces = set()
    for sx in (-1.0, 1.0):
        bx = sx * 0.28
        frame_faces |= s2._create_equip_box(bm, (bx, 0.12, 0.025), (0.08, 0.86, 0.05))
        frame_faces |= s2._create_equip_cylinder(bm, Vector((bx, 0.28, 0.04)), Vector((bx, 0.28, 1.20)), 0.025, 8)
        frame_faces |= s2._create_equip_cylinder(bm, Vector((bx, -0.18, 0.04)), Vector((bx, -0.18, 0.65)), 0.025, 8)
        frame_faces |= s2._create_equip_cylinder(bm, Vector((bx, -0.18, 0.65)), Vector((bx, -0.18, 1.20)), 0.022, 8)
        grip_faces |= s2._create_equip_cylinder(bm, Vector((bx, -0.24, 1.20)), Vector((bx, 0.34, 1.20)), 0.024, 10)
    frame_faces |= s2._create_equip_box(bm, (0.0, 0.42, 0.025), (0.64, 0.08, 0.05))
    frame_faces |= s2._create_equip_cylinder(bm, Vector((-0.28, 0.28, 0.28)), Vector((0.28, 0.28, 0.28)), 0.022, 8)

    s2._assign_bmesh_materials(bm, [(frame_faces, 0), (grip_faces, 1)])
    obj = s2._bmesh_to_object(bm, collection, name, [mat_frame, mat_pad])
    obj.parent = bpy.data.objects.get("Floor_Origin")
    return obj


def _build_preacher_bench_object(collection, name: str = "Equip_PreacherBench"):
    """Ghe Preacher Curl: ghe ngoi + dem nghieng 45 deg do mat sau bap tay."""
    import bpy  # type: ignore
    import bmesh  # type: ignore

    mat_frame = base_mod._create_pbr_material("Mat_Equip_Frame", s2.BENCH_FRAME_COLOR, roughness=0.40, metallic=0.75)
    mat_pad = base_mod._create_pbr_material("Mat_Equip_Pad", s2.PAD_COLOR, roughness=0.72, metallic=0.05)

    bm = bmesh.new()
    frame_faces = set()
    pad_faces = set()
    frame_faces |= s2._create_equip_box(bm, (0.0, 0.0, 0.025), (0.58, 0.96, 0.05))
    frame_faces |= s2._create_equip_box(bm, (0.0, 0.24, 0.25), (0.07, 0.07, 0.42))
    pad_faces |= s2._create_equip_box(bm, (0.0, 0.24, 0.48), (0.30, 0.32, 0.07))
    # Tru & dem tua tay doc 45 deg tai Y = -0.22, dinh Z = 1.04
    frame_faces |= s2._create_equip_box(bm, (0.0, -0.26, 0.46), (0.07, 0.07, 0.84))
    pad_faces |= s2._create_equip_box(
        bm, (0.0, -0.22, 0.89), (0.52, 0.34, 0.065), Matrix.Rotation(math.radians(48.0), 4, "X")
    )
    frame_faces |= s2._create_equip_cylinder(bm, Vector((-0.24, -0.34, 0.68)), Vector((0.24, -0.34, 0.68)), 0.018, 8)

    s2._assign_bmesh_materials(bm, [(frame_faces, 0), (pad_faces, 1)])
    obj = s2._bmesh_to_object(bm, collection, name, [mat_frame, mat_pad])
    obj.parent = bpy.data.objects.get("Floor_Origin")
    return obj


def _add_ctrl_bone_ht(arm_obj, bone_name: str, head, tail) -> None:
    """Them bone dieu khien theo cap head/tail world-space cho thiet bi moi."""
    import bpy  # type: ignore

    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm_obj.data.edit_bones
    b = eb.new(bone_name)
    b.head = Vector(head)
    b.tail = Vector(tail)
    b.parent = eb["Root"]
    b.use_connect = False
    b.align_roll(Vector((0.0, 0.0, 1.0)))
    bpy.ops.object.mode_set(mode="OBJECT")


def _build_pec_deck_machine(collection, arm_obj):
    """May Pec Deck + 2 tay don xoay Equip_PecArm_L/R gan Bone_PecArm_L/R."""
    import bpy  # type: ignore
    import bmesh  # type: ignore

    mat_frame = base_mod._create_pbr_material("Mat_Equip_Frame", s2.BENCH_FRAME_COLOR, roughness=0.40, metallic=0.75)
    mat_steel = base_mod._create_pbr_material("Mat_Equip_Steel", s2.STEEL_COLOR, roughness=0.25, metallic=0.85)
    mat_pad = base_mod._create_pbr_material("Mat_Equip_Pad", s2.PAD_COLOR, roughness=0.72, metallic=0.05)

    bm = bmesh.new()
    frame_faces = set()
    pad_faces = set()
    steel_faces = set()
    frame_faces |= s2._create_equip_box(bm, (0.0, 0.26, 0.025), (0.74, 1.08, 0.05))
    frame_faces |= s2._create_equip_box(bm, (0.0, 0.48, 0.85), (0.12, 0.12, 1.65))
    frame_faces |= s2._create_equip_box(bm, (0.0, 0.66, 0.82), (0.34, 0.24, 1.48))
    frame_faces |= s2._create_equip_box(bm, (0.0, 0.22, 1.66), (0.86, 0.56, 0.08))
    pad_faces |= s2._create_equip_box(bm, (0.0, 0.06, 0.46), (0.32, 0.34, 0.07))
    pad_faces |= s2._create_equip_box(
        bm, (0.0, 0.22, 0.88), (0.28, 0.07, 0.72), Matrix.Rotation(math.radians(-6.0), 4, "X")
    )
    steel_faces |= s2._create_equip_cylinder(bm, Vector((-0.40, 0.14, 1.64)), Vector((0.40, 0.14, 1.64)), 0.024, 10)
    s2._assign_bmesh_materials(bm, [(frame_faces, 0), (pad_faces, 1), (steel_faces, 2)])
    base = s2._bmesh_to_object(bm, collection, "Equip_PecDeckMachine", [mat_frame, mat_pad, mat_steel])
    base.parent = bpy.data.objects.get("Floor_Origin")

    for side, sx in (("L", 1.0), ("R", -1.0)):
        pivot = Vector((sx * 0.38, 0.14, 1.62))
        _add_ctrl_bone_ht(arm_obj, f"Bone_PecArm_{side}", pivot, pivot + Vector((0.0, -0.35, 0.0)))
        bm_a = bmesh.new()
        st = s2._create_equip_cylinder(bm_a, Vector((0.0, 0.0, 0.0)), Vector((sx * 0.16, -0.38, -0.30)), 0.022, 8)
        st |= s2._create_equip_cylinder(bm_a, Vector((sx * 0.16, -0.38, -0.30)), Vector((sx * 0.16, -0.38, -0.66)), 0.022, 8)
        pd = s2._create_equip_cylinder(bm_a, Vector((sx * 0.16, -0.38, -0.44)), Vector((sx * 0.16, -0.38, -0.64)), 0.032, 10)
        s2._assign_bmesh_materials(bm_a, [(st, 0), (pd, 1)])
        arm_mesh = s2._bmesh_to_object(bm_a, collection, f"Equip_PecArm_{side}", [mat_steel, mat_pad])
        s2._parent_equip_to_bone(arm_mesh, arm_obj, f"Bone_PecArm_{side}")


def _build_tbar_row_object(collection, arm_obj):
    """Landmine & thanh T-Bar + tay cam V gan Bone_TBar (origin tai khop san (0, -0.95, 0.06))."""
    import bpy  # type: ignore
    import bmesh  # type: ignore

    mat_frame = base_mod._create_pbr_material("Mat_Equip_Frame", s2.BENCH_FRAME_COLOR, roughness=0.40, metallic=0.75)
    mat_steel = base_mod._create_pbr_material("Mat_Equip_Steel", s2.STEEL_COLOR, roughness=0.25, metallic=0.85)
    mat_iron = base_mod._create_pbr_material("Mat_Equip_Iron", s2.PLATE_IRON_COLOR, roughness=0.45, metallic=0.80)

    bm_base = bmesh.new()
    ff = s2._create_equip_box(bm_base, (0.0, -0.96, 0.025), (0.36, 0.36, 0.05))
    ff |= s2._create_equip_cylinder(bm_base, Vector((0.0, -0.96, 0.05)), Vector((0.0, -0.96, 0.12)), 0.032, 10)
    s2._assign_bmesh_materials(bm_base, [(ff, 0)])
    anchor = s2._bmesh_to_object(bm_base, collection, "Equip_LandmineBase", [mat_frame])
    anchor.parent = bpy.data.objects.get("Floor_Origin")

    pivot = Vector((0.0, -0.96, 0.09))
    s2._add_ctrl_bone(arm_obj, "Bone_TBar")
    bm_bar = bmesh.new()
    sf = s2._create_equip_cylinder(bm_bar, Vector((0.0, 0.0, 0.0)), Vector((0.0, 1.12, 0.0)), 0.016, 10)
    sf |= s2._create_equip_cylinder(bm_bar, Vector((-0.14, 1.06, 0.08)), Vector((0.14, 1.06, 0.08)), 0.015, 8)
    sf |= s2._create_equip_cylinder(bm_bar, Vector((0.0, 1.06, 0.0)), Vector((0.0, 1.06, 0.08)), 0.014, 8)
    pf = s2._create_equip_cylinder(bm_bar, Vector((0.0, 0.82, 0.0)), Vector((0.0, 0.88, 0.0)), 0.155, 14)
    s2._assign_bmesh_materials(bm_bar, [(sf, 0), (pf, 1)])
    tbar = s2._bmesh_to_object(bm_bar, collection, "Equip_TBar", [mat_steel, mat_iron])
    s2._parent_equip_to_bone(tbar, arm_obj, "Bone_TBar")


def _build_hack_squat_machine(collection, arm_obj):
    """May Hack Squat 45 deg + xe truot vai gan Bone_HackSled."""
    import bpy  # type: ignore
    import bmesh  # type: ignore

    mat_frame = base_mod._create_pbr_material("Mat_Equip_Frame", s2.BENCH_FRAME_COLOR, roughness=0.40, metallic=0.75)
    mat_steel = base_mod._create_pbr_material("Mat_Equip_Steel", s2.STEEL_COLOR, roughness=0.25, metallic=0.85)
    mat_pad = base_mod._create_pbr_material("Mat_Equip_Pad", s2.PAD_COLOR, roughness=0.72, metallic=0.05)

    bm = bmesh.new()
    ff = set()
    sf = set()
    pf = set()
    ang = math.radians(48.0)
    rail_dir = Vector((0.0, math.cos(ang), math.sin(ang)))
    ff |= s2._create_equip_box(bm, (0.0, 0.18, 0.025), (0.88, 1.65, 0.05))
    # Ban dap chan doc 35 deg o phia -Y
    pf |= s2._create_equip_box(
        bm, (0.0, -0.26, 0.24), (0.58, 0.42, 0.06), Matrix.Rotation(math.radians(-38.0), 4, "X")
    )
    # 2 thanh ray truot doc 48 deg
    for sx in (-1.0, 1.0):
        p0 = Vector((sx * 0.28, -0.10, 0.14))
        p1 = p0 + rail_dir * 1.95
        sf |= s2._create_equip_cylinder(bm, p0, p1, 0.022, 10)
        ff |= s2._create_equip_box(bm, (sx * 0.28, p1.y, p1.z * 0.5), (0.06, 0.06, p1.z))
    s2._assign_bmesh_materials(bm, [(ff, 0), (pf, 1), (sf, 2)])
    base = s2._bmesh_to_object(bm, collection, "Equip_HackSquatMachine", [mat_frame, mat_pad, mat_steel])
    base.parent = bpy.data.objects.get("Floor_Origin")

    s2._add_ctrl_bone(arm_obj, "Bone_HackSled")
    bm_s = bmesh.new()
    # Trong local cua Bone_HackSled: +Y la doc ray len tren, +Z la phap tuyen huong ra phia lung nguoi tap
    s_pf = s2._create_equip_box(bm_s, (0.0, 0.24, -0.05), (0.42, 0.68, 0.07))
    s_pf |= s2._create_equip_box(bm_s, (-0.17, 0.54, 0.11), (0.10, 0.10, 0.22))
    s_pf |= s2._create_equip_box(bm_s, (0.17, 0.54, 0.11), (0.10, 0.10, 0.22))
    s_sf = s2._create_equip_cylinder(bm_s, Vector((-0.29, 0.54, 0.20)), Vector((-0.22, 0.54, 0.20)), 0.016, 8)
    s_sf |= s2._create_equip_cylinder(bm_s, Vector((0.22, 0.54, 0.20)), Vector((0.29, 0.54, 0.20)), 0.016, 8)
    s2._assign_bmesh_materials(bm_s, [(s_pf, 0), (s_sf, 1)])
    sled = s2._bmesh_to_object(bm_s, collection, "Equip_HackSled", [mat_pad, mat_steel])
    s2._parent_equip_to_bone(sled, arm_obj, "Bone_HackSled")


def _build_seated_calf_machine(collection, arm_obj):
    """May Seated Calf Raise: ghe ngoi + don ta ty tren dui gan Bone_CalfArm."""
    import bpy  # type: ignore
    import bmesh  # type: ignore

    mat_frame = base_mod._create_pbr_material("Mat_Equip_Frame", s2.BENCH_FRAME_COLOR, roughness=0.40, metallic=0.75)
    mat_steel = base_mod._create_pbr_material("Mat_Equip_Steel", s2.STEEL_COLOR, roughness=0.25, metallic=0.85)
    mat_pad = base_mod._create_pbr_material("Mat_Equip_Pad", s2.PAD_COLOR, roughness=0.72, metallic=0.05)

    bm = bmesh.new()
    ff = s2._create_equip_box(bm, (0.0, -0.10, 0.025), (0.64, 1.12, 0.05))
    ff |= s2._create_equip_box(bm, (0.0, 0.28, 0.26), (0.08, 0.08, 0.44))
    ff |= s2._create_equip_box(bm, (0.0, -0.45, 0.26), (0.08, 0.08, 0.44))
    pf = s2._create_equip_box(bm, (0.0, 0.28, 0.50), (0.34, 0.36, 0.07))
    # Be dat mui chan tai Y = -0.38, Z = 0.11
    sf = s2._create_equip_box(bm, (0.0, -0.38, 0.08), (0.44, 0.12, 0.06))
    s2._assign_bmesh_materials(bm, [(ff, 0), (pf, 1), (sf, 2)])
    base = s2._bmesh_to_object(bm, collection, "Equip_SeatedCalfMachine", [mat_frame, mat_pad, mat_steel])
    base.parent = bpy.data.objects.get("Floor_Origin")

    pivot = Vector((0.0, -0.45, 0.48))
    _add_ctrl_bone_ht(arm_obj, "Bone_CalfArm", pivot, pivot + Vector((0.0, 0.30, 0.08)))
    bm_a = bmesh.new()
    a_sf = s2._create_equip_box(bm_a, (0.0, 0.18, 0.08), (0.07, 0.36, 0.05))
    a_pf = s2._create_equip_box(bm_a, (-0.15, 0.20, 0.14), (0.12, 0.18, 0.08))
    a_pf |= s2._create_equip_box(bm_a, (0.15, 0.20, 0.14), (0.12, 0.18, 0.08))
    s2._assign_bmesh_materials(bm_a, [(a_sf, 0), (a_pf, 1)])
    arm_m = s2._bmesh_to_object(bm_a, collection, "Equip_SeatedCalfArm", [mat_steel, mat_pad])
    s2._parent_equip_to_bone(arm_m, arm_obj, "Bone_CalfArm")


def _build_plyo_box_object(collection, name: str = "Equip_PlyoBox", center=(0.0, -0.58, 0.25), size=(0.56, 0.46, 0.50)):
    import bpy  # type: ignore
    import bmesh  # type: ignore

    mat_wood = base_mod._create_pbr_material("Mat_Equip_Wood", WOOD_PLYO_COLOR, roughness=0.68, metallic=0.05)
    mat_pad = base_mod._create_pbr_material("Mat_Equip_Pad", s2.PAD_COLOR, roughness=0.72, metallic=0.05)

    bm = bmesh.new()
    wf = s2._create_equip_box(bm, center, (size[0], size[1], size[2] - 0.02))
    pf = s2._create_equip_box(bm, (center[0], center[1], center[2] + size[2] * 0.5 - 0.01), (size[0] + 0.01, size[1] + 0.01, 0.02))
    s2._assign_bmesh_materials(bm, [(wf, 0), (pf, 1)])
    obj = s2._bmesh_to_object(bm, collection, name, [mat_wood, mat_pad])
    obj.parent = bpy.data.objects.get("Floor_Origin")
    return obj


def _build_ab_wheel_object(collection, arm_obj):
    import bmesh  # type: ignore

    mat_iron = base_mod._create_pbr_material("Mat_Equip_Iron", s2.PLATE_IRON_COLOR, roughness=0.45, metallic=0.80)
    mat_steel = base_mod._create_pbr_material("Mat_Equip_Steel", s2.STEEL_COLOR, roughness=0.25, metallic=0.85)

    s2._add_ctrl_bone(arm_obj, "Bone_AbWheel")
    bm = bmesh.new()
    wf = s2._create_equip_cylinder(bm, Vector((-0.028, 0.0, 0.0)), Vector((0.028, 0.0, 0.0)), 0.105, 16)
    sf = s2._create_equip_cylinder(bm, Vector((-0.18, 0.0, 0.0)), Vector((0.18, 0.0, 0.0)), 0.016, 10)
    s2._assign_bmesh_materials(bm, [(wf, 0), (sf, 1)])
    wheel = s2._bmesh_to_object(bm, collection, "Equip_AbWheel", [mat_iron, mat_steel])
    s2._parent_equip_to_bone(wheel, arm_obj, "Bone_AbWheel")


def _build_jump_rope_object(collection, arm_obj):
    import bmesh  # type: ignore

    mat_steel = base_mod._create_pbr_material("Mat_Equip_Steel", s2.STEEL_COLOR, roughness=0.25, metallic=0.85)
    mat_cable = base_mod._create_pbr_material("Mat_Equip_Cable", s2.CABLE_COLOR, roughness=0.50, metallic=0.20)

    # 2 tay cam doc theo truc grip + day nhay parabol X=-0.34..+0.34 gan truc tiep vao 2 tay
    for side in ("L", "R"):
        s2._add_ctrl_bone(arm_obj, f"Bone_JumpHandle_{side}")
        bm_h = bmesh.new()
        hf = s2._create_equip_cylinder(bm_h, Vector((0.0, -0.065, 0.0)), Vector((0.0, 0.065, 0.0)), 0.016, 10)
        s2._assign_bmesh_materials(bm_h, [(hf, 0)])
        h_obj = s2._bmesh_to_object(bm_h, collection, f"Equip_JumpHandle_{side}", [mat_steel])
        s2._parent_equip_to_bone(h_obj, arm_obj, f"Bone_JumpHandle_{side}")

    s2._add_ctrl_bone(arm_obj, "Bone_JumpRope")
    bm = bmesh.new()
    rf = set()
    pts = []
    segs = 14
    for i in range(segs + 1):
        u = (i / segs) * 2.0 - 1.0  # -1 .. +1
        x = u * 0.34
        z = -0.92 * (1.0 - u * u)
        pts.append(Vector((x, 0.0, z)))
    for i in range(segs):
        rf |= s2._create_equip_cylinder(bm, pts[i], pts[i + 1], 0.008, 6)
    s2._assign_bmesh_materials(bm, [(rf, 0)])
    rope = s2._bmesh_to_object(bm, collection, "Equip_JumpRope", [mat_cable])
    s2._parent_equip_to_bone(rope, arm_obj, "Bone_JumpRope")


def _build_battle_ropes_object(collection, arm_obj):
    import bpy  # type: ignore
    import bmesh  # type: ignore

    mat_frame = base_mod._create_pbr_material("Mat_Equip_Frame", s2.BENCH_FRAME_COLOR, roughness=0.40, metallic=0.75)
    mat_rope = base_mod._create_pbr_material("Mat_Equip_Rope", ROPE_YELLOW_COLOR, roughness=0.65, metallic=0.05)

    bm_a = bmesh.new()
    ff = s2._create_equip_box(bm_a, (0.0, -1.65, 0.04), (0.45, 0.30, 0.08))
    ff |= s2._create_equip_cylinder(bm_a, Vector((-0.08, -1.65, 0.04)), Vector((0.08, -1.65, 0.14)), 0.025, 8)
    s2._assign_bmesh_materials(bm_a, [(ff, 0)])
    anchor = s2._bmesh_to_object(bm_a, collection, "Equip_RopeAnchor", [mat_frame])
    anchor.parent = bpy.data.objects.get("Floor_Origin")

    # Moi soi day dung doc +Y (0 -> 1) voi do chùng nhe o giua; 2 dau y=0 & y=1 nam tai X=0, Z=0 de bam dung tay
    for side in ("L", "R"):
        s2._add_ctrl_bone(arm_obj, f"Bone_Rope_{side}")
        bm_r = bmesh.new()
        rf = set()
        segs = 8
        pts = [
            Vector((0.0, i / segs, -0.08 * math.sin(math.pi * (i / segs))))
            for i in range(segs + 1)
        ]
        for i in range(segs):
            rf |= s2._create_equip_cylinder(bm_r, pts[i], pts[i + 1], 0.021, 8)
        s2._assign_bmesh_materials(bm_r, [(rf, 0)])
        rp = s2._bmesh_to_object(bm_r, collection, f"Equip_BattleRope_{side}", [mat_rope])
        s2._parent_equip_to_bone(rp, arm_obj, f"Bone_Rope_{side}")


def _build_resistance_band_object(collection, arm_obj, anchor_world: Vector | None = None):
    """Day khang luc co gian gan Bone_Band_Center (anchor_world != None cho Pallof Press, None cho Pull-Apart)."""
    import bpy  # type: ignore
    import bmesh  # type: ignore

    mat_band = base_mod._create_pbr_material("Mat_Equip_Band", BAND_BLUE_COLOR, roughness=0.42, metallic=0.10)
    mat_frame = base_mod._create_pbr_material("Mat_Equip_Frame", s2.BENCH_FRAME_COLOR, roughness=0.40, metallic=0.75)

    if anchor_world is not None:
        bm_post = bmesh.new()
        pf = s2._create_equip_box(bm_post, (anchor_world.x, anchor_world.y, 0.90), (0.09, 0.09, 1.80))
        pf |= s2._create_equip_box(bm_post, (anchor_world.x, anchor_world.y, 0.025), (0.42, 0.42, 0.05))
        s2._assign_bmesh_materials(bm_post, [(pf, 0)])
        post = s2._bmesh_to_object(bm_post, collection, "Equip_BandAnchorPost", [mat_frame])
        post.parent = bpy.data.objects.get("Floor_Origin")

    _add_ctrl_bone_ht(arm_obj, "Bone_Band", Vector((0.0, -0.45, 1.25)), Vector((0.0, -0.45, 1.40)))
    bm_b = bmesh.new()
    bf = s2._create_equip_box(bm_b, (0.0, 0.0, 0.0), (1.0, 0.014, 0.032))
    s2._assign_bmesh_materials(bm_b, [(bf, 0)])
    band = s2._bmesh_to_object(bm_b, collection, "Equip_ResistanceBand", [mat_band])
    s2._parent_equip_to_bone(band, arm_obj, "Bone_Band")


def _build_low_bar_rack_object(collection, bar_z: float = 0.92, name: str = "Equip_LowBarRack"):
    import bpy  # type: ignore
    import bmesh  # type: ignore

    mat_frame = base_mod._create_pbr_material("Mat_Equip_Frame", s2.BENCH_FRAME_COLOR, roughness=0.40, metallic=0.75)
    mat_steel = base_mod._create_pbr_material("Mat_Equip_Steel", s2.STEEL_COLOR, roughness=0.25, metallic=0.85)
    bm = bmesh.new()
    ff = set()
    for sx in (-1.0, 1.0):
        ff |= s2._create_equip_box(bm, (sx * 0.56, -0.05, 0.025), (0.08, 0.85, 0.05))
        ff |= s2._create_equip_box(bm, (sx * 0.56, -0.05, bar_z * 0.5), (0.06, 0.06, bar_z))
    sf = s2._create_equip_cylinder(bm, Vector((-0.58, -0.05, bar_z)), Vector((0.58, -0.05, bar_z)), 0.017, 10)
    s2._assign_bmesh_materials(bm, [(ff, 0), (sf, 1)])
    obj = s2._bmesh_to_object(bm, collection, name, [mat_frame, mat_steel])
    obj.parent = bpy.data.objects.get("Floor_Origin")
    return obj


def _build_wall_panel_object(collection, y_pos: float = 0.34, name: str = "Equip_Wall"):
    import bpy  # type: ignore
    import bmesh  # type: ignore

    mat_wall = base_mod._create_pbr_material("Mat_Equip_Wall", WALL_MAT_COLOR, roughness=0.82, metallic=0.05)
    bm = bmesh.new()
    wf = s2._create_equip_box(bm, (0.0, y_pos, 0.95), (1.10, 0.08, 1.90))
    s2._assign_bmesh_materials(bm, [(wf, 0)])
    obj = s2._bmesh_to_object(bm, collection, name, [mat_wall])
    obj.parent = bpy.data.objects.get("Floor_Origin")
    return obj
