# [OWNER: M2] Script chuan hoa Blender 5.3 / Blender MCP dung base_mannequin.glb (T-M2-01)
"""
Chay trong live Blender MCP (`execute_blender_code`) hoac Blender 5.3 CLI `--background --python`.
LUU Y: Tuyet doi KHONG goi `bpy.ops.wm.read_factory_settings(...)` de khong ngat ket noi Blender MCP.

Nguon hinh hoc: Blender Studio official CC0 Human Base Meshes (`GEO-body_male_realistic`).
Tu dong hoa qua bpy:
- Chuan hoa chieu cao 1.78m, ban chan cham Z=0.0, huong mat -Y (glTF +Z)
- Decimate doi xung X sang phong cach Low-Poly Anatomical Faceted (flat-shaded)
- Phan vung chinh xac 11 Mesh & Material co bap doc lap (`Mesh_Muscle_*` / `Mat_Muscle_*`)
- 2 Mesh khung trung tinh (`Body_Head_Neck`, `Body_Joints_Hands_Feet` -> `Mat_Body_Neutral`)
- Gan xuong tu dong (Automatic Heat Weights) tren luoi lien khoi truoc khi tach de 0 ho khop
- Bo xuong `Armature_GymHuman` + 4 Empty Sockets (`Socket_Hand_L/R`, `Socket_Back_Barbell`, `Floor_Origin`)
- Xuat `.glb` nen Draco level 6 (`<= 25,000 triangles`, `<= 2.0 MB`)
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Iterable

MUSCLE_MESH_MATERIAL_PAIRS = [
    ("Mesh_Muscle_Chest", "Mat_Muscle_Chest"),
    ("Mesh_Muscle_Shoulders", "Mat_Muscle_Shoulders"),
    ("Mesh_Muscle_Biceps", "Mat_Muscle_Biceps"),
    ("Mesh_Muscle_Triceps", "Mat_Muscle_Triceps"),
    ("Mesh_Muscle_Back_Lats", "Mat_Muscle_Back_Lats"),
    ("Mesh_Muscle_Traps", "Mat_Muscle_Traps"),
    ("Mesh_Muscle_Abs_Core", "Mat_Muscle_Abs_Core"),
    ("Mesh_Muscle_Glutes", "Mat_Muscle_Glutes"),
    ("Mesh_Muscle_Quads", "Mat_Muscle_Quads"),
    ("Mesh_Muscle_Hamstrings", "Mat_Muscle_Hamstrings"),
    ("Mesh_Muscle_Calves", "Mat_Muscle_Calves"),
]

ARMATURE_NAME = "Armature_GymHuman"
REQUIRED_SOCKETS = [
    "Socket_Hand_L",
    "Socket_Hand_R",
    "Socket_Back_Barbell",
    "Floor_Origin",
]
REQUIRED_CLIPS = ["Anim_GoodForm", "Anim_BadForm"]

DEFAULT_BUNDLE_PATH = Path(
    r"D:\human-base-meshes-bundle-v1.4.1\human_base_meshes_bundle.blend"
)
LEGACY_BUNDLE_PATH = Path(
    r"C:\Users\tranh\Downloads\human-base-meshes-bundle-v1.4.1\human_base_meshes_bundle.blend"
)


def resolve_bundle_path(bundle_path: str | Path | None = None) -> Path:
    """Resolve human_base_meshes_bundle.blend path from arg, env, or known local paths."""
    candidates: list[Path] = []
    if bundle_path is not None:
        candidates.append(Path(bundle_path))
    env_path = os.environ.get("VIGORAI_HUMAN_BUNDLE_PATH")
    if env_path:
        candidates.append(Path(env_path))
    candidates.extend([DEFAULT_BUNDLE_PATH, LEGACY_BUNDLE_PATH])
    for candidate in candidates:
        if candidate.exists():
            return candidate
    raise FileNotFoundError(
        f"Khong tim thay human_base_meshes_bundle.blend tai cac duong dan: {[str(c) for c in candidates]}"
    )

# Linear RGBA conversions for VigorAI PBR colors
COLOR_MUSCLE_GREY = (0.341, 0.341, 0.341, 1.0)  # sRGB #9E9E9E
COLOR_BODY_NEUTRAL = (0.089, 0.105, 0.130, 1.0)  # sRGB #545B66

# Preview heatmap palette for visual inspection of muscle regions
HEATMAP_PREVIEW_COLORS = {
    "Mat_Muscle_Chest": (0.78, 0.04, 0.04, 1.0),       # Red #E53935
    "Mat_Muscle_Quads": (0.78, 0.04, 0.04, 1.0),       # Red #E53935
    "Mat_Muscle_Shoulders": (0.95, 0.26, 0.00, 1.0),   # Orange #FB8C00
    "Mat_Muscle_Triceps": (0.90, 0.12, 0.52, 1.0),     # Magenta preview tint (distinct from Shoulders)
    "Mat_Muscle_Hamstrings": (0.85, 0.20, 0.02, 1.0),  # Amber-Orange
    "Mat_Muscle_Abs_Core": (0.98, 0.68, 0.03, 1.0),    # Yellow #FDD835
    "Mat_Muscle_Biceps": (0.08, 0.42, 0.80, 1.0),      # Blue tint
    "Mat_Muscle_Back_Lats": (0.04, 0.45, 0.35, 1.0),   # Teal tint
    "Mat_Muscle_Traps": (0.32, 0.18, 0.65, 1.0),       # Purple tint
    "Mat_Muscle_Glutes": (0.78, 0.08, 0.28, 1.0),      # Crimson-Rose tint
    "Mat_Muscle_Calves": (0.06, 0.50, 0.18, 1.0),      # Green tint
}


def clear_scene_safely() -> None:
    """Xoa sach scene bang bpy.data.* ma khong reset Addon / Blender MCP socket."""
    import bpy  # type: ignore

    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for col in list(bpy.data.collections):
        if col != bpy.context.scene.collection:
            bpy.data.collections.remove(col)
    for bc in (
        bpy.data.meshes,
        bpy.data.armatures,
        bpy.data.materials,
        bpy.data.actions,
        bpy.data.cameras,
        bpy.data.lights,
        bpy.data.images,
    ):
        for item in list(bc):
            try:
                bc.remove(item, do_unlink=True)
            except Exception:
                pass


def _ensure_collection(name: str):
    import bpy  # type: ignore

    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(col)
    return col


def _create_pbr_material(
    name: str,
    rgba: tuple[float, float, float, float],
    roughness: float = 0.55,
    metallic: float = 0.05,
):
    import bpy  # type: ignore

    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name=name)
    if not getattr(mat, "use_nodes", True):
        mat.use_nodes = True
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None:
        nt.nodes.clear()
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    return mat


def _curl_fingers_into_grip_pose(me, height_scale: float = 1.0) -> None:
    """Cuon 5 ngon tay vao tu the nam tu nhien (Grip Pose) dua tren .sculpt_face_set cua mesh goc."""
    import math
    from mathutils import Quaternion, Vector  # type: ignore

    fs = me.attributes.get(".sculpt_face_set")
    if fs is None:
        return

    poly_sids = [fs.data[i].value for i in range(len(me.polygons))]
    vert_sids: list[set[int]] = [set() for _ in range(len(me.vertices))]
    for p, sid in zip(me.polygons, poly_sids):
        for vi in p.vertices:
            vert_sids[vi].add(sid)

    def avg_pts(v_indices: set[int]) -> Vector:
        pts = [me.vertices[vi].co for vi in v_indices]
        return sum(pts, Vector((0.0, 0.0, 0.0))) / max(1, len(pts))

    side_specs = [
        (1.0, 9, [(64, 65, 66, 67), (68, 69, 70, 71), (72, 73, 74, 75), (76, 77, 78, 79)], (80, 81, 82, 83)),
        (-1.0, 10, [(88, 89, 90, 91), (92, 93, 94, 95), (96, 97, 98, 99), (100, 101, 102, 103)], (84, 85, 86, 87)),
    ]

    for sx, palm_sid, fingers, thumb in side_specs:
        palm_in = Vector((-sx * 0.94, 0.05, -0.33)).normalized()
        for s_prox, s_mid, s_dist, s_nail in fingers:
            mcp_ring = {vi for vi, s in enumerate(vert_sids) if palm_sid in s and s_prox in s}
            pip_ring = {vi for vi, s in enumerate(vert_sids) if s_prox in s and s_mid in s}
            dip_ring = {vi for vi, s in enumerate(vert_sids) if s_mid in s and s_dist in s}
            if not (mcp_ring and pip_ring and dip_ring):
                continue

            p_mcp = avg_pts(mcp_ring)
            p_pip = avg_pts(pip_ring)
            f_dir = p_pip - p_mcp
            if f_dir.length < 1e-6:
                continue
            curl_axis = f_dir.normalized().cross(palm_in)
            if curl_axis.length < 1e-6:
                continue
            curl_axis.normalize()

            for ring, grp_sids, deg, inward_off in (
                (mcp_ring, {s_prox, s_mid, s_dist, s_nail}, 68.0, 0.004 * height_scale),
                (pip_ring, {s_mid, s_dist, s_nail}, 82.0, 0.003 * height_scale),
                (dip_ring, {s_dist, s_nail}, 52.0, 0.0),
            ):
                piv = avg_pts(ring) + palm_in * inward_off
                grp = {vi for vi, s in enumerate(vert_sids) if s & grp_sids}
                for vi in grp:
                    w = 0.45 if vi in ring else 1.0
                    q = Quaternion(curl_axis, math.radians(deg * w))
                    me.vertices[vi].co = piv + q @ (me.vertices[vi].co - piv)

        s_prox, s_mid, s_dist, s_nail = thumb
        mcp_ring = {vi for vi, s in enumerate(vert_sids) if palm_sid in s and s_prox in s}
        pip_ring = {vi for vi, s in enumerate(vert_sids) if s_prox in s and s_mid in s}
        dip_ring = {vi for vi, s in enumerate(vert_sids) if s_mid in s and s_dist in s}
        if mcp_ring and pip_ring and dip_ring:
            t_dir = (avg_pts(pip_ring) - avg_pts(mcp_ring)).normalized()
            thumb_in = Vector((-sx * 0.58, 0.74, -0.34)).normalized()
            t_axis = t_dir.cross(thumb_in)
            if t_axis.length >= 1e-6:
                t_axis.normalize()
                for ring, grp_sids, deg in (
                    (mcp_ring, {s_prox, s_mid, s_dist, s_nail}, 34.0),
                    (pip_ring, {s_mid, s_dist, s_nail}, 46.0),
                    (dip_ring, {s_dist, s_nail}, 32.0),
                ):
                    piv = avg_pts(ring)
                    grp = {vi for vi, s in enumerate(vert_sids) if s & grp_sids}
                    for vi in grp:
                        w = 0.45 if vi in ring else 1.0
                        q = Quaternion(t_axis, math.radians(deg * w))
                        me.vertices[vi].co = piv + q @ (me.vertices[vi].co - piv)

    me.update()


def _load_and_normalize_base_mesh(
    bundle_path: Path,
    collection,
    mesh_object_name: str = "GEO-body_male_realistic",
    target_height: float = 1.78,
    grip_hands: bool = False,
):
    import bpy  # type: ignore
    from mathutils import Vector  # type: ignore

    resolved = resolve_bundle_path(bundle_path)
    with bpy.data.libraries.load(str(resolved), link=False) as (df, dt):
        if mesh_object_name not in df.objects:
            raise ValueError(
                f"Khong tim thay '{mesh_object_name}' trong {resolved}"
            )
        dt.objects = [mesh_object_name]

    src_obj = dt.objects[0]
    collection.objects.link(src_obj)
    src_obj.name = "Mannequin_Unified"
    src_obj.modifiers.clear()
    src_obj.animation_data_clear()
    src_obj.data.materials.clear()

    # Clear drivers on object/mesh if any
    if src_obj.data.animation_data:
        src_obj.data.animation_data_clear()

    bpy.context.view_layer.objects.active = src_obj
    bpy.ops.object.select_all(action="DESELECT")
    src_obj.select_set(True)

    # Apply existing transform first, then center vertices strictly in mesh local space
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    me = src_obj.data
    xs = [v.co.x for v in me.vertices]
    ys = [v.co.y for v in me.vertices]
    zs = [v.co.z for v in me.vertices]
    h = max(zs) - min(zs)
    scale = target_height / h
    cx = 0.5 * (min(xs) + max(xs))
    cy = 0.5 * (min(ys) + max(ys))
    cz = min(zs)
    for v in me.vertices:
        v.co = Vector(((v.co.x - cx) * scale, (v.co.y - cy) * scale, (v.co.z - cz) * scale))
    me.update()
    if grip_hands:
        _curl_fingers_into_grip_pose(me, height_scale=target_height / 1.78)
    return src_obj


def _classify_polygon(
    sid: int,
    cx: float,
    cy: float,
    cz: float,
    nx: float,
    ny: float,
    nz: float,
    is_female: bool = False,
) -> str:
    """Phan loai tung mat da giac vao dung 11 vung co bap hoac 2 phan khung trung tinh."""
    ax = abs(cx)

    # 1. Head & Neck (all cranial/face face sets + neck column above clavicle/collar)
    if sid in {2, 3, 4, 5, 7, 8, 22}:
        return "Mat_Body_Head_Neck_Tmp"
    if sid == 17:
        if cz >= 1.495 or (ax < 0.065 and cy < 0.030):
            return "Mat_Body_Head_Neck_Tmp"
    if cz >= 1.525:
        return "Mat_Body_Head_Neck_Tmp"

    # 2. Feet & Toes (neutral dark slate)
    if sid in {13, 14} or (25 <= sid <= 63) or cz < 0.155:
        return "Mat_Body_Neutral"

    # 3. Hands & Fingers (neutral dark slate)
    if sid in {9, 10} or sid >= 64:
        return "Mat_Body_Neutral"

    # 4. Forearms (neutral dark slate)
    if sid in {11, 12}:
        return "Mat_Body_Neutral"

    # 5. Lower Legs -> Calves (posterior gastrocnemius bulge) vs Shins (neutral)
    if sid in {15, 16} or (0.155 <= cz < 0.465 and ax > 0.06):
        y_shin = 0.094 - 0.049 * max(0.0, min(1.0, (cz - 0.092) / 0.398))
        if 0.175 <= cz < 0.458 and cy > y_shin + 0.012 and ny > -0.15:
            return "Mat_Muscle_Calves"
        return "Mat_Body_Neutral"

    # 6. Knee cap / joint ring -> neutral dark slate
    if 0.462 <= cz < 0.515 and ax < 0.24:
        return "Mat_Body_Neutral"

    # 7. Thighs -> Quads (anterior/outer) vs Hamstrings (posterior), keep narrow central groin neutral
    if sid in {23, 24} or (0.515 <= cz < 0.875 and ax < 0.23):
        if ax < 0.046 and cz > 0.770:
            return "Mat_Body_Neutral"
        y_thigh = 0.045 - 0.033 * max(0.0, min(1.0, (cz - 0.490) / 0.412))
        if cy <= y_thigh + 0.012:
            return "Mat_Muscle_Quads"
        return "Mat_Muscle_Hamstrings"

    # 8. Upper Arms -> Shoulders (tapered deltoid cap) vs Biceps (anterior) vs Triceps (posterior)
    if sid in {20, 21}:
        shoulder_floor = 1.362 if is_female else 1.352
        deltoid_z_floor = shoulder_floor - 0.42 * max(0.0, ax - 0.180) + 0.018 * abs(cy - 0.015)
        if cz >= deltoid_z_floor:
            return "Mat_Muscle_Shoulders"
        if cz < 1.158:
            return "Mat_Body_Neutral"  # Elbow hinge
        if cy <= 0.028:
            return "Mat_Muscle_Biceps"
        return "Mat_Muscle_Triceps"

    # 9. Pelvis / Hips -> Glutes (posterior) vs V-line lower Abs (anterior) vs neutral briefs
    if sid == 18:
        glute_y_min = 0.014 if is_female else 0.022
        glute_z_min = 0.810 if is_female else 0.825
        if cy >= glute_y_min and cz >= glute_z_min:
            return "Mat_Muscle_Glutes"
        if cz >= 0.905 and cy < 0.005 and ax <= 0.095 * max(0.0, (cz - 0.865) / 0.140):
            return "Mat_Muscle_Abs_Core"
        return "Mat_Body_Neutral"

    # 10. Waist / Mid-Core (`FS 19`) -> eliminate awkward horizontal lower-back gap
    if sid == 19:
        if cy >= (0.026 if is_female else 0.035):
            if cz >= (1.045 if is_female else 1.035):
                return "Mat_Muscle_Back_Lats"
            return "Mat_Muscle_Glutes"
        return "Mat_Muscle_Abs_Core"

    # 11. Upper Torso (`FS 1` & collar overlap of `FS 17`)
    # Deltoid transition on outer shoulder shelf
    if ax >= (0.145 if is_female else 0.155) and cz >= (1.355 if is_female else 1.345):
        return "Mat_Muscle_Shoulders"

    # Upper Trapezius collar flanking neck (narrower & more graceful on female)
    trap_ax_max = 0.132 if is_female else 0.155
    if cz >= 1.438 and ax >= 0.052 and ax < trap_ax_max and cy >= -0.045:
        return "Mat_Muscle_Traps"

    # Anterior Torso -> Chest (below clavicle line) vs Abs
    if cy <= (0.016 if is_female else 0.012):
        chest_z_min = 1.215 if is_female else 1.245
        chest_z_max = 1.425 if is_female else 1.438
        if chest_z_min <= cz < chest_z_max:
            return "Mat_Muscle_Chest"
        if cz < chest_z_min:
            return "Mat_Muscle_Abs_Core"
        return "Mat_Body_Neutral"

    # Posterior Torso -> Traps (upper diamond + collar) vs Back Lats (V-taper wings)
    if cz >= 1.280:
        if cz <= 1.445:
            trap_half_w = 0.035 + (0.088 if is_female else 0.105) * ((cz - 1.280) / 0.165)
        else:
            max_w = 0.123 if is_female else 0.140
            trap_half_w = max_w - 0.058 * min(1.0, (cz - 1.445) / 0.080)
        if ax <= trap_half_w:
            return "Mat_Muscle_Traps"
    if cz >= 1.035:
        return "Mat_Muscle_Back_Lats"
    return "Mat_Body_Neutral"


def _smoothstep(edge0: float, edge1: float, x: float) -> float:
    if edge1 <= edge0:
        return 1.0 if x >= edge1 else 0.0
    t = max(0.0, min(1.0, (x - edge0) / (edge1 - edge0)))
    return t * t * (3.0 - 2.0 * t)


def _gauss_band(x: float, center: float, half_width: float) -> float:
    import math
    if half_width <= 1e-6:
        return 0.0
    d = (x - center) / half_width
    return math.exp(-d * d * 2.2)


def _add_anatomical_shape_keys(
    mesh_obj,
    orig_kd,
    orig_sids: list[int],
    height_scale: float = 1.0,
    is_female: bool = False,
    preset_bake_weights: tuple[float, float, float] | None = None,
    orig_hand_kd=None,
    orig_grip_deltas: list | None = None,
) -> None:
    """Tao 4 kenh bien dang giai phau (Morph_Slim, Morph_BodyFat, Morph_MuscleMass, Morph_HandGrip).
    Khoa tuyet doi Dau, Co tren, Ban tay, Co tay, Ban chan, Co chan cho 3 kenh hinh the,
    va chi cuon 5 ngon tay o kenh Morph_HandGrip.
    """
    from mathutils import Vector  # type: ignore

    me = mesh_obj.data
    n_verts = len(me.vertices)
    inv_scale = 1.0 / height_scale if height_scale > 0 else 1.0

    # Determine dominant material slot per vertex (for muscle-specific sculpting)
    vert_mats: list[str] = ["Mat_Body_Neutral"] * n_verts
    mat_names = [m.name if m else "Mat_Body_Neutral" for m in me.materials]
    for poly in me.polygons:
        mname = mat_names[poly.material_index] if poly.material_index < len(mat_names) else "Mat_Body_Neutral"
        for vi in poly.vertices:
            if mname.startswith("Mat_Muscle_"):
                vert_mats[vi] = mname

    # Build vertex adjacency for Laplacian smoothing of displacement fields
    adj: list[list[int]] = [[] for _ in range(n_verts)]
    for e in me.edges:
        a, b = e.vertices[0], e.vertices[1]
        adj[a].append(b)
        adj[b].append(a)

    slim_deltas = [Vector((0.0, 0.0, 0.0)) for _ in range(n_verts)]
    fat_deltas = [Vector((0.0, 0.0, 0.0)) for _ in range(n_verts)]
    mus_deltas = [Vector((0.0, 0.0, 0.0)) for _ in range(n_verts)]

    muscle_amp_male = {
        "Mat_Muscle_Chest": 0.022,
        "Mat_Muscle_Shoulders": 0.025,
        "Mat_Muscle_Biceps": 0.019,
        "Mat_Muscle_Triceps": 0.019,
        "Mat_Muscle_Back_Lats": 0.026,
        "Mat_Muscle_Traps": 0.015,
        "Mat_Muscle_Abs_Core": 0.009,
        "Mat_Muscle_Glutes": 0.018,
        "Mat_Muscle_Quads": 0.023,
        "Mat_Muscle_Hamstrings": 0.018,
        "Mat_Muscle_Calves": 0.014,
    }
    muscle_amp_female = {
        "Mat_Muscle_Chest": 0.008,
        "Mat_Muscle_Shoulders": 0.011,
        "Mat_Muscle_Biceps": 0.009,
        "Mat_Muscle_Triceps": 0.009,
        "Mat_Muscle_Back_Lats": 0.012,
        "Mat_Muscle_Traps": 0.003,
        "Mat_Muscle_Abs_Core": 0.006,
        "Mat_Muscle_Glutes": 0.028,
        "Mat_Muscle_Quads": 0.016,
        "Mat_Muscle_Hamstrings": 0.017,
        "Mat_Muscle_Calves": 0.010,
    }
    amp_table = muscle_amp_female if is_female else muscle_amp_male

    for vi, v in enumerate(me.vertices):
        _, orig_idx, _ = orig_kd.find(v.co)
        sid = orig_sids[orig_idx]
        nx_p = v.co.x * inv_scale
        ny_p = v.co.y * inv_scale
        nz_p = v.co.z * inv_scale
        ax = abs(nx_p)
        sx = 1.0 if nx_p >= 0.0 else -1.0

        # Lock Head/Neck, Hands/Wrists, Feet/Ankles cleanly with smoothstep falloff
        if sid in {2, 3, 4, 5, 7, 8, 22, 9, 10, 13, 14} or sid >= 25:
            if sid in {9, 10, 13, 14} or sid >= 25 or sid in {2, 3, 4, 5, 7, 8, 22}:
                continue
        head_lock = 1.0 - _smoothstep(1.430, 1.485, nz_p)
        foot_lock = _smoothstep(0.155, 0.215, nz_p)
        hand_lock = 1.0 - _smoothstep(0.305, 0.365, ax)
        if nz_p < 1.15 and ax > 0.26:
            hand_lock = 0.0  # Forearms/hands hanging beside thighs
        lock_w = head_lock * foot_lock * hand_lock
        if lock_w <= 1e-4:
            continue

        nrm = v.normal.normalized() if v.normal.length > 1e-6 else Vector((0.0, 0.0, 0.0))
        mname = vert_mats[vi]

        # ------------------------------------------------------------------
        # 1. Morph_Slim: radial slimming around local limb/torso centerline
        # ------------------------------------------------------------------
        s_vec = Vector((0.0, 0.0, 0.0))
        if 0.84 <= nz_p <= 1.44 and ax < 0.22:
            torso_w = _gauss_band(nz_p, 1.06, 0.30)
            s_vec.x = -nx_p * 0.14 * torso_w
            s_vec.y = -(ny_p - 0.015) * 0.16 * torso_w
        elif 0.20 <= nz_p < 0.86 and ax < 0.23:
            leg_cx = sx * 0.125
            leg_w = _smoothstep(0.18, 0.30, nz_p) * (1.0 - _smoothstep(0.78, 0.88, nz_p))
            s_vec.x = -(nx_p - leg_cx) * 0.16 * leg_w
            s_vec.y = -(ny_p - 0.03) * 0.16 * leg_w
        if sid in {20, 21} or (ax >= 0.175 and 1.12 <= nz_p <= 1.42):
            arm_cx = sx * (0.20 + 0.10 * max(0.0, min(1.0, (1.42 - nz_p) / 0.30)))
            arm_w = _smoothstep(1.12, 1.20, nz_p) * (1.0 - _smoothstep(1.38, 1.44, nz_p))
            s_vec.x = -(nx_p - arm_cx) * 0.15 * arm_w
            s_vec.y = -(ny_p - 0.02) * 0.15 * arm_w
        slim_deltas[vi] = s_vec * height_scale * lock_w

        # ------------------------------------------------------------------
        # 2. Morph_BodyFat: anatomical subcutaneous fat distribution
        # ------------------------------------------------------------------
        f_vec = Vector((0.0, 0.0, 0.0))
        # Belly & Waist / Love-handles
        if 0.82 <= nz_p <= 1.26 and ax < 0.22:
            belly_band = _gauss_band(nz_p, 1.01, 0.19)
            front_w = _smoothstep(0.02, -0.09, ny_p)
            side_w = _smoothstep(0.06, 0.15, ax)
            belly_proj = 0.054 if is_female else 0.068
            waist_flare = 0.044 if is_female else 0.040
            f_vec.y += -belly_proj * belly_band * front_w
            f_vec.x += sx * waist_flare * belly_band * side_w
            f_vec.y += 0.015 * belly_band * _smoothstep(0.01, 0.09, ny_p)
            f_vec.z += -0.007 * belly_band * front_w * _smoothstep(1.06, 0.92, nz_p)

        # Chest / Subcutaneous fullness
        if 1.19 <= nz_p <= 1.40 and ax < 0.19 and ny_p < 0.02:
            chest_band = _gauss_band(nz_p, 1.29, 0.10)
            chest_proj = 0.026 if is_female else 0.022
            f_vec.y += -chest_proj * chest_band * _smoothstep(0.02, -0.08, ny_p)
            f_vec.x += sx * 0.012 * chest_band

        # Hips, Glutes & Thighs
        if 0.48 <= nz_p <= 0.94 and ax < 0.24:
            hip_band = _gauss_band(nz_p, 0.85, 0.12)
            hip_x = 0.042 if is_female else 0.026
            glute_y = 0.040 if is_female else 0.028
            f_vec.x += sx * hip_x * hip_band * _smoothstep(0.08, 0.18, ax)
            f_vec.y += glute_y * hip_band * _smoothstep(0.02, 0.11, ny_p)

            thigh_band = _smoothstep(0.48, 0.62, nz_p) * (1.0 - _smoothstep(0.84, 0.94, nz_p))
            thigh_cx = sx * 0.118
            rad = Vector((nx_p - thigh_cx, ny_p - 0.02, 0.0))
            if rad.length > 1e-5:
                rad.normalize()
                thigh_thick = 0.030 if is_female else 0.025
                f_vec += rad * (thigh_thick * thigh_band)

        # Calves slight fullness
        if 0.19 <= nz_p < 0.45 and ax < 0.23:
            calf_band = _gauss_band(nz_p, 0.33, 0.11)
            f_vec += Vector((nrm.x, nrm.y, 0.0)) * (0.010 * calf_band)

        # Upper arms (subcutaneous tricep/arm fullness)
        if (sid in {20, 21} or (ax >= 0.175 and 1.12 <= nz_p <= 1.39)) and 1.12 <= nz_p <= 1.39:
            arm_band = _smoothstep(1.12, 1.20, nz_p) * (1.0 - _smoothstep(1.34, 1.40, nz_p))
            f_vec += Vector((nrm.x, nrm.y, 0.0)) * (0.015 * arm_band)

        fat_deltas[vi] = f_vec * height_scale * lock_w

        # ------------------------------------------------------------------
        # 3. Morph_MuscleMass: hypertrophy along surface normals per muscle
        # ------------------------------------------------------------------
        m_vec = Vector((0.0, 0.0, 0.0))
        amp = amp_table.get(mname, 0.002)
        m_vec += nrm * amp
        if mname == "Mat_Muscle_Chest":
            m_vec.y += (-0.008 if not is_female else -0.005)
        elif mname == "Mat_Muscle_Back_Lats":
            m_vec.x += sx * (0.014 if not is_female else 0.006)
        elif mname == "Mat_Muscle_Shoulders":
            m_vec.x += sx * (0.012 if not is_female else 0.005)
        elif mname == "Mat_Muscle_Glutes" and is_female:
            m_vec.y += 0.012
            m_vec.z += 0.006
        elif mname == "Mat_Muscle_Abs_Core":
            if is_female:
                m_vec.x += -sx * 0.008 * _gauss_band(nz_p, 1.05, 0.11)
            else:
                m_vec.x += -sx * 0.004 * _gauss_band(nz_p, 1.05, 0.11)
                m_vec.y += -0.005 * _smoothstep(0.01, -0.09, ny_p)

        mus_deltas[vi] = m_vec * height_scale * lock_w

    # Smooth displacement fields (2 Laplacian passes) for seamless organic curves
    for field in (slim_deltas, fat_deltas, mus_deltas):
        for _ in range(2):
            nxt = list(field)
            for vi in range(n_verts):
                nbrs = adj[vi]
                if not nbrs or field[vi].length_squared < 1e-12:
                    continue
                avg = sum((field[nb] for nb in nbrs), Vector((0.0, 0.0, 0.0))) / len(nbrs)
                nxt[vi] = field[vi] * 0.60 + avg * 0.40
            field[:] = nxt

    # Build Morph_HandGrip displacement field directly on preserved finger geometry
    grip_deltas = [Vector((0.0, 0.0, 0.0)) for _ in range(n_verts)]
    if orig_hand_kd is not None and orig_grip_deltas is not None:
        for vi, v in enumerate(me.vertices):
            _, orig_idx, _ = orig_kd.find(v.co)
            sid = orig_sids[orig_idx]
            if sid >= 64 or sid in {9, 10}:
                _, h_orig_idx, dist = orig_hand_kd.find(v.co)
                if dist < 0.015:
                    grip_deltas[vi] = orig_grip_deltas[h_orig_idx]

    if preset_bake_weights is not None:
        w_slim, w_fat, w_mus = preset_bake_weights
        for vi, v in enumerate(me.vertices):
            v.co = v.co + slim_deltas[vi] * w_slim + fat_deltas[vi] * w_fat + mus_deltas[vi] * w_mus
        me.update()
        return

    # Create Basis + 4 Shape Keys for glTF Morph Targets
    mesh_obj.shape_key_add(name="Basis", from_mix=False)
    for sk_name, field in (
        ("Morph_Slim", slim_deltas),
        ("Morph_BodyFat", fat_deltas),
        ("Morph_MuscleMass", mus_deltas),
        ("Morph_HandGrip", grip_deltas),
    ):
        sk = mesh_obj.shape_key_add(name=sk_name, from_mix=False)
        for vi, v in enumerate(me.vertices):
            sk.data[vi].co = v.co + field[vi]
    me.update()


def _create_armature(collection, height_scale: float = 1.0):
    import bpy  # type: ignore
    from mathutils import Vector  # type: ignore

    arm_data = bpy.data.armatures.new(ARMATURE_NAME)
    arm_data.display_type = "STICK"
    arm_obj = bpy.data.objects.new(ARMATURE_NAME, arm_data)
    collection.objects.link(arm_obj)

    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm_data.edit_bones

    def sc(pt: tuple[float, float, float]) -> Vector:
        return Vector((pt[0] * height_scale, pt[1] * height_scale, pt[2] * height_scale))

    def add_bone(
        name: str,
        head: tuple[float, float, float],
        tail: tuple[float, float, float],
        parent_name: str | None,
        connected: bool = False,
        roll_axis: tuple[float, float, float] = (1.0, 0.0, 0.0),
    ):
        b = eb.new(name)
        b.head = sc(head)
        b.tail = sc(tail)
        if parent_name:
            b.parent = eb[parent_name]
            b.use_connect = connected
        b.align_roll(Vector(roll_axis))
        return b

    # Spine & Head matching measured GEO-body_male_realistic landmarks
    add_bone("Root", (0.0, 0.0, 0.0), (0.0, 0.0, 0.16), None, False, (1.0, 0.0, 0.0))
    add_bone("Pelvis", (0.0, 0.024, 0.900), (0.0, 0.020, 1.040), "Root", False, (1.0, 0.0, 0.0))
    add_bone("Spine_01", (0.0, 0.020, 1.040), (0.0, 0.015, 1.185), "Pelvis", True, (1.0, 0.0, 0.0))
    add_bone("Spine_02", (0.0, 0.015, 1.185), (0.0, -0.005, 1.335), "Spine_01", True, (1.0, 0.0, 0.0))
    add_bone("Spine_03", (0.0, -0.005, 1.335), (0.0, 0.004, 1.481), "Spine_02", True, (1.0, 0.0, 0.0))
    add_bone("Neck", (0.0, 0.004, 1.481), (0.0, -0.020, 1.575), "Spine_03", True, (1.0, 0.0, 0.0))
    add_bone("Head", (0.0, -0.020, 1.575), (0.0, -0.040, 1.775), "Neck", True, (1.0, 0.0, 0.0))

    # Arms
    for side, sx in (("L", 1.0), ("R", -1.0)):
        add_bone(
            f"Clavicle_{side}",
            (sx * 0.035, -0.005, 1.435),
            (sx * 0.198, 0.027, 1.425),
            "Spine_03",
            False,
            (0.0, -1.0, 0.0),
        )
        add_bone(
            f"UpperArm_{side}",
            (sx * 0.198, 0.027, 1.425),
            (sx * 0.307, 0.035, 1.156),
            f"Clavicle_{side}",
            True,
            (0.0, -1.0, 0.0),
        )
        add_bone(
            f"Forearm_{side}",
            (sx * 0.307, 0.035, 1.156),
            (sx * 0.397, -0.036, 0.928),
            f"UpperArm_{side}",
            True,
            (0.0, -1.0, 0.0),
        )
        add_bone(
            f"Hand_{side}",
            (sx * 0.397, -0.036, 0.928),
            (sx * 0.432, -0.095, 0.810),
            f"Forearm_{side}",
            True,
            (0.0, -1.0, 0.0),
        )

    # Legs
    for side, sx in (("L", 1.0), ("R", -1.0)):
        add_bone(
            f"Thigh_{side}",
            (sx * 0.112, 0.012, 0.902),
            (sx * 0.132, 0.045, 0.490),
            "Pelvis",
            False,
            (1.0, 0.0, 0.0),
        )
        add_bone(
            f"Calf_{side}",
            (sx * 0.132, 0.045, 0.490),
            (sx * 0.160, 0.094, 0.092),
            f"Thigh_{side}",
            True,
            (1.0, 0.0, 0.0),
        )
        add_bone(
            f"Foot_{side}",
            (sx * 0.160, 0.094, 0.092),
            (sx * 0.162, -0.080, 0.018),
            f"Calf_{side}",
            True,
            (1.0, 0.0, 0.0),
        )

    bpy.ops.object.mode_set(mode="OBJECT")
    return arm_obj


def _create_sockets(collection, arm_obj, height_scale: float = 1.0) -> dict[str, object]:
    import bpy  # type: ignore
    from mathutils import Matrix  # type: ignore

    sockets = {}

    def add_socket(name: str, world_pos: tuple[float, float, float], bone_name: str | None):
        scaled = (
            world_pos[0] * height_scale,
            world_pos[1] * height_scale,
            world_pos[2] * height_scale,
        )
        empty = bpy.data.objects.new(name, None)
        empty.empty_display_type = "PLAIN_AXES"
        empty.empty_display_size = 0.06
        collection.objects.link(empty)
        if bone_name is not None:
            empty.parent = arm_obj
            empty.parent_type = "BONE"
            empty.parent_bone = bone_name
            bpy.context.view_layer.update()
            empty.matrix_world = Matrix.Translation(scaled)
        else:
            empty.location = scaled
        sockets[name] = empty
        return empty

    add_socket("Socket_Hand_L", (0.415, -0.078, 0.855), "Hand_L")
    add_socket("Socket_Hand_R", (-0.415, -0.078, 0.855), "Hand_R")
    add_socket("Socket_Back_Barbell", (0.0, 0.115, 1.445), "Spine_03")
    add_socket("Floor_Origin", (0.0, 0.0, 0.0), None)
    return sockets


def _ensure_fallback_weights(mesh_obj, arm_obj) -> int:
    """Bao dam 100% vertex co it nhat 1 bone weight hop le neu ARMATURE_AUTO bo sot."""
    from mathutils import Vector  # type: ignore

    me = mesh_obj.data
    bone_segments = []
    for b in arm_obj.data.bones:
        if b.name == "Root":
            continue
        p0 = arm_obj.matrix_world @ b.head_local
        p1 = arm_obj.matrix_world @ b.tail_local
        bone_segments.append((b.name, p0, p1))

    fixed = 0
    for v in me.vertices:
        total = sum(g.weight for g in v.groups)
        if total > 1e-4:
            continue
        pos = mesh_obj.matrix_world @ v.co
        best_bone = "Pelvis"
        best_dist = 1e9
        for bname, p0, p1 in bone_segments:
            seg = p1 - p0
            seg_len_sq = seg.length_squared
            t = 0.0 if seg_len_sq < 1e-9 else max(0.0, min(1.0, (pos - p0).dot(seg) / seg_len_sq))
            proj = p0 + seg * t
            d = (pos - proj).length
            if d < best_dist:
                best_dist = d
                best_bone = bname
        vg = mesh_obj.vertex_groups.get(best_bone) or mesh_obj.vertex_groups.new(name=best_bone)
        vg.add([v.index], 1.0, "REPLACE")
        fixed += 1
    return fixed


def _smooth_and_lock_skin_weights(
    mesh_obj,
    orig_kd,
    orig_sids: list[int],
    height_scale: float = 1.0,
) -> None:
    """Khoa weight ngon tay (Hand_L/R 100%) va lam muot Laplacian vung Vai / Co tay truoc khi tach Mesh."""
    me = mesh_obj.data
    inv_scale = 1.0 / height_scale if height_scale > 0 else 1.0
    vg_names = [vg.name for vg in mesh_obj.vertex_groups]
    vg_by_index = {vg.index: vg.name for vg in mesh_obj.vertex_groups}

    vert_sids: list[int] = []
    weights: list[dict[str, float]] = []
    for v in me.vertices:
        _, orig_idx, _ = orig_kd.find(v.co)
        vert_sids.append(orig_sids[orig_idx])
        wmap: dict[str, float] = {}
        for g in v.groups:
            if g.weight > 1e-5:
                bname = vg_by_index.get(g.group)
                if bname:
                    wmap[bname] = g.weight
        weights.append(wmap)

    # 1. Helper to purge A-pose ARMATURE_AUTO cross-limb bleed (chest<->biceps, abs<->thigh)
    def _sanitize_vertex_weights(vi: int, wmap: dict[str, float]) -> dict[str, float]:
        v = me.vertices[vi]
        sid = vert_sids[vi]
        nz = v.co.z * inv_scale
        ax = abs(v.co.x) * inv_scale
        cy = v.co.y * inv_scale
        side = "L" if v.co.x >= 0.0 else "R"
        opp = "R" if side == "L" else "L"
        out = dict(wmap)

        # Hands & Fingers strictly Hand_{side}
        if sid >= 64 or (sid in {9, 10} and nz < 0.908):
            if f"Hand_{side}" in vg_names:
                return {f"Hand_{side}": 1.0}

        # Forearms strictly Forearm/UpperArm/Hand of same side
        if sid in {11, 12}:
            allowed = {f"Forearm_{side}", f"UpperArm_{side}", f"Hand_{side}"}
            out = {b: w for b, w in out.items() if b in allowed and w > 1e-5}
            if not out and f"Forearm_{side}" in vg_names:
                return {f"Forearm_{side}": 1.0}
            return out

        # Upper Arms (Biceps, Triceps, Lateral Deltoid, Elbow): smooth blend across shoulder cap, NO Spine_02 below armpit
        if sid in {20, 21}:
            if nz < 1.25:
                allowed = {f"UpperArm_{side}", f"Forearm_{side}"}
            else:
                allowed = {f"UpperArm_{side}", f"Clavicle_{side}", f"Forearm_{side}", "Spine_02", "Spine_03"}
            out = {b: w for b, w in out.items() if b in allowed and w > 1e-5}
            if nz >= 1.25:
                tor_cap = 0.20 * (1.0 - _smoothstep(0.155, 0.205, ax)) * _smoothstep(1.25, 1.36, nz)
                for sk in ("Spine_02", "Spine_03"):
                    if sk in out and out[sk] > tor_cap:
                        ex = out[sk] - tor_cap
                        if tor_cap > 1e-4:
                            out[sk] = tor_cap
                        else:
                            del out[sk]
                        out[f"Clavicle_{side}"] = out.get(f"Clavicle_{side}", 0.0) + ex
            if not out and f"UpperArm_{side}" in vg_names:
                return {f"UpperArm_{side}": 1.0}
            return out

        # Upper Torso (sid == 1: Chest, Upper Lats, Traps, Inner Armpit)
        if sid == 1:
            banned = {
                "Forearm_L", "Forearm_R", "Hand_L", "Hand_R",
                "Thigh_L", "Thigh_R", "Calf_L", "Calf_R", "Foot_L", "Foot_R",
            }
            if ax > 0.03:
                banned |= {f"UpperArm_{opp}", f"Clavicle_{opp}"}
            out = {b: w for b, w in out.items() if b not in banned and w > 1e-5}
            ua_key = f"UpperArm_{side}"
            ua_cap = 0.45 * _smoothstep(1.24, 1.38, nz) * _smoothstep(0.135, 0.198, ax)
            w_ua = out.get(ua_key, 0.0)
            if w_ua > ua_cap:
                excess = w_ua - ua_cap
                if ua_cap > 1e-4:
                    out[ua_key] = ua_cap
                else:
                    out.pop(ua_key, None)
                out["Spine_02"] = out.get("Spine_02", 0.0) + 0.75 * excess
                out["Spine_03"] = out.get("Spine_03", 0.0) + 0.25 * excess
            cl_key = f"Clavicle_{side}"
            if ax < 0.175 and cl_key in out:
                cl_cap = 0.12 + 0.88 * _smoothstep(1.30, 1.44, nz)
                if out[cl_key] > cl_cap:
                    ex_c = out[cl_key] - cl_cap
                    out[cl_key] = cl_cap
                    out["Spine_02"] = out.get("Spine_02", 0.0) + 0.60 * ex_c
                    out["Spine_03"] = out.get("Spine_03", 0.0) + 0.40 * ex_c
            if not out and "Spine_02" in vg_names:
                return {"Spine_02": 1.0}
            return out

        # Waist / Mid-Core / Lower Lats (sid == 19)
        if sid == 19:
            banned = {
                "UpperArm_L", "UpperArm_R", "Forearm_L", "Forearm_R",
                "Hand_L", "Hand_R", "Clavicle_L", "Clavicle_R", "Head", "Neck",
            }
            if nz >= 0.96:
                thigh_ex = out.get("Thigh_L", 0.0) + out.get("Thigh_R", 0.0)
                banned |= {"Thigh_L", "Thigh_R", "Calf_L", "Calf_R", "Foot_L", "Foot_R"}
                out = {b: w for b, w in out.items() if b not in banned and w > 1e-5}
                if thigh_ex > 1e-5:
                    out["Pelvis"] = out.get("Pelvis", 0.0) + 0.5 * thigh_ex
                    out["Spine_01"] = out.get("Spine_01", 0.0) + 0.5 * thigh_ex
            else:
                out = {b: w for b, w in out.items() if b not in banned and w > 1e-5}
            if not out and "Spine_01" in vg_names:
                return {"Spine_01": 1.0}
            return out

        # Pelvis / Hips (sid == 18)
        if sid == 18:
            banned = {
                "UpperArm_L", "UpperArm_R", "Forearm_L", "Forearm_R",
                "Hand_L", "Hand_R", "Clavicle_L", "Clavicle_R", "Head", "Neck",
                "Calf_L", "Calf_R", "Foot_L", "Foot_R",
            }
            out = {b: w for b, w in out.items() if b not in banned and w > 1e-5}
            if nz >= 0.91 and cy < 0.0:
                th_cap = 0.0 if nz >= 0.96 else 0.10 * (1.0 - _smoothstep(0.91, 0.96, nz))
                for tk in ("Thigh_L", "Thigh_R"):
                    wt = out.get(tk, 0.0)
                    if wt > th_cap:
                        out["Pelvis"] = out.get("Pelvis", 0.0) + (wt - th_cap)
                        if th_cap > 1e-4:
                            out[tk] = th_cap
                        else:
                            del out[tk]
            if not out and "Pelvis" in vg_names:
                return {"Pelvis": 1.0}
            return out

        # Legs & Feet
        if sid in {23, 24, 15, 16, 13, 14} or (25 <= sid <= 63):
            banned = {
                "UpperArm_L", "UpperArm_R", "Forearm_L", "Forearm_R",
                "Hand_L", "Hand_R", "Clavicle_L", "Clavicle_R",
                "Spine_02", "Spine_03", "Neck", "Head",
            }
            if ax > 0.03:
                banned |= {f"Thigh_{opp}", f"Calf_{opp}", f"Foot_{opp}"}
            out = {b: w for b, w in out.items() if b not in banned and w > 1e-5}
            return out

        return out

    def _coarse_zone(vi: int) -> int:
        sid = vert_sids[vi]
        nz = me.vertices[vi].co.z * inv_scale
        if sid in {20, 21, 11, 12, 9, 10} or sid >= 64:
            return 0 if nz < 1.28 else 2
        if sid in {1, 19, 17}:
            return 1 if nz < 1.28 else 2
        return 3

    locked_verts: set[int] = set()
    for vi, v in enumerate(me.vertices):
        sid = vert_sids[vi]
        nz = v.co.z * inv_scale
        w_clean = _sanitize_vertex_weights(vi, weights[vi])
        tot_c = sum(w_clean.values())
        if tot_c > 1e-6:
            weights[vi] = {b: w / tot_c for b, w in w_clean.items()}
        if sid >= 64 or (sid in {9, 10} and nz < 0.908):
            locked_verts.add(vi)

    # 2. Build adjacency list and identify shoulder/clavicle/wrist smooth regions
    adj: list[list[int]] = [[] for _ in range(len(me.vertices))]
    for e in me.edges:
        a, b = e.vertices[0], e.vertices[1]
        adj[a].append(b)
        adj[b].append(a)

    smooth_verts: list[int] = []
    for vi, v in enumerate(me.vertices):
        if vi in locked_verts:
            continue
        nz = v.co.z * inv_scale
        if (1.10 <= nz <= 1.54) or (0.86 <= nz <= 0.98):
            smooth_verts.append(vi)

    # 3. 8 iterations of unconstrained Laplacian smoothing across shoulder & hip/waist seams (eliminates z-cliffs)
    for _ in range(8):
        next_weights = {}
        for vi in smooth_verts:
            nbrs = [nb for nb in adj[vi] if nb not in locked_verts]
            if not nbrs:
                continue
            accum: dict[str, float] = {}
            for b, w in weights[vi].items():
                accum[b] = accum.get(b, 0.0) + w * 0.50
            nbr_factor = 0.50 / len(nbrs)
            for nb in nbrs:
                for b, w in weights[nb].items():
                    accum[b] = accum.get(b, 0.0) + w * nbr_factor
            tot = sum(accum.values())
            if tot > 1e-6:
                next_weights[vi] = {b: w / tot for b, w in accum.items() if w / tot > 1e-4}
        for vi, nw in next_weights.items():
            weights[vi] = nw

    # 3b. Only strip impossible far-limb leaks & tiny noise after smoothing (preserve smooth gradient, NO cliff!)
    for vi in range(len(me.vertices)):
        if vi in locked_verts:
            continue
        sid = vert_sids[vi]
        nz = me.vertices[vi].co.z * inv_scale
        wmap = dict(weights[vi])
        if sid in {1, 19, 17}:
            for b_bad in ("Forearm_L", "Forearm_R", "Hand_L", "Hand_R", "Calf_L", "Calf_R", "Foot_L", "Foot_R"):
                wmap.pop(b_bad, None)
        elif sid in {20, 21} and nz < 1.25:
            for b_bad in ("Spine_01", "Spine_02", "Spine_03", "Pelvis", "Thigh_L", "Thigh_R"):
                wmap.pop(b_bad, None)
        wmap = {b: w for b, w in wmap.items() if w > 0.005}
        tot_c = sum(wmap.values())
        if tot_c > 1e-6:
            weights[vi] = {b: w / tot_c for b, w in wmap.items()}

    # 4. Write cleaned normalized weights back to vertex groups
    for vg in mesh_obj.vertex_groups:
        vg.remove(list(range(len(me.vertices))))
    vg_lookup = {vg.name: vg for vg in mesh_obj.vertex_groups}
    for vi, wmap in enumerate(weights):
        tot = sum(wmap.values())
        if tot <= 1e-6:
            continue
        for bname, w in wmap.items():
            vg = vg_lookup.get(bname)
            if vg is not None:
                vg.add([vi], w / tot, "REPLACE")


def set_heatmap_preview_colors(enabled: bool = True) -> None:
    """Doi mau 11 Mat_Muscle_* sang bang mau Heatmap mau (de kiem tra ranh gioi) hoac ve Xam chuan."""
    import bpy  # type: ignore

    for _, mat_name in MUSCLE_MESH_MATERIAL_PAIRS:
        mat = bpy.data.materials.get(mat_name)
        if mat and mat.node_tree:
            bsdf = next(
                (n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"),
                None,
            )
            if bsdf:
                rgba = HEATMAP_PREVIEW_COLORS[mat_name] if enabled else COLOR_MUSCLE_GREY
                bsdf.inputs["Base Color"].default_value = rgba


def build_mannequin(
    blend_path: str | Path | None = None,
    glb_paths: Iterable[str | Path] = (),
    bundle_path: Path | None = None,
    decimate_ratio: float = 0.65,
    keep_heatmap_preview: bool = False,
    mesh_object_name: str = "GEO-body_male_realistic",
    target_height: float = 1.78,
    use_draco: bool = False,
    grip_hands: bool = False,
    preset_bake_weights: tuple[float, float, float] | None = None,
    export_morph_targets: bool = True,
) -> dict:
    """Dung hoan chinh Base Mannequin Anatomical Smooth tu Blender Human Base Meshes."""
    import bpy  # type: ignore
    import bmesh  # type: ignore
    from mathutils.kdtree import KDTree  # type: ignore

    clear_scene_safely()
    col = _ensure_collection("VigorAI_Mannequin")

    scene = bpy.context.scene
    scene.render.fps = 30
    scene.frame_start = 1
    scene.frame_end = 90

    resolved_bundle = resolve_bundle_path(bundle_path)
    height_scale = target_height / 1.78
    is_female = "female" in mesh_object_name.lower()

    # 1. Load & normalize official Blender Human Base Mesh
    unified = _load_and_normalize_base_mesh(
        resolved_bundle,
        col,
        mesh_object_name=mesh_object_name,
        target_height=target_height,
        grip_hands=grip_hands,
    )
    orig_me = unified.data

    # Build KDTree of original polygon centers -> original .sculpt_face_set ID
    orig_fs = orig_me.attributes.get(".sculpt_face_set")
    kd = KDTree(len(orig_me.polygons))
    orig_sids = []
    orig_vert_sids: list[set[int]] = [set() for _ in range(len(orig_me.vertices))]
    for i, poly in enumerate(orig_me.polygons):
        kd.insert(poly.center, i)
        sid_val = orig_fs.data[i].value if orig_fs else 1
        orig_sids.append(sid_val)
        for vi in poly.vertices:
            orig_vert_sids[vi].add(sid_val)
    kd.balance()

    # Precompute finger curl deltas for Morph_HandGrip while keeping Basis open-handed
    orig_hand_kd = None
    orig_grip_deltas = None
    if export_morph_targets and not grip_hands:
        from mathutils import Vector as _Vec
        before_cos = [v.co.copy() for v in orig_me.vertices]
        _curl_fingers_into_grip_pose(orig_me, height_scale=height_scale)
        orig_grip_deltas = [v.co.copy() - before_cos[i] for i, v in enumerate(orig_me.vertices)]
        for i, v in enumerate(orig_me.vertices):
            v.co = before_cos[i]
        orig_me.update()
        orig_hand_kd = KDTree(len(orig_me.vertices))
        for i, co in enumerate(before_cos):
            orig_hand_kd.insert(co, i)
        orig_hand_kd.balance()

    # 2. Decimate symmetrically (~14.2k triangles), protecting curled-finger detail (sid >= 64)
    bpy.ops.object.select_all(action="DESELECT")
    unified.select_set(True)
    bpy.context.view_layer.objects.active = unified

    dec_vg = unified.vertex_groups.new(name="Decimate_Body")
    for vi, sids in enumerate(orig_vert_sids):
        if not any(s >= 64 for s in sids):
            dec_vg.add([vi], 1.0, "REPLACE")

    dec = unified.modifiers.new(name="Decimate_LowPoly", type="DECIMATE")
    dec.decimate_type = "COLLAPSE"
    dec.ratio = decimate_ratio
    dec.vertex_group = "Decimate_Body"
    dec.use_symmetry = True
    dec.symmetry_axis = "X"
    bpy.ops.object.modifier_apply(modifier=dec.name)
    vg_rem = unified.vertex_groups.get("Decimate_Body")
    if vg_rem is not None:
        unified.vertex_groups.remove(vg_rem)

    # Clean tiny seam duplicates & recalculate outward normals before skinning
    bm = bmesh.new()
    bm.from_mesh(unified.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0005)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(unified.data)
    bm.free()

    # Use Smooth Shading per separated muscle mesh: keeps 11 muscle borders crisp while body curves look organic
    me = unified.data
    if len(me.polygons) > 0:
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.update()

    # 3. Create all 11 muscle materials + temporary head/neck + neutral body material
    mat_slots_order = [mat_name for _, mat_name in MUSCLE_MESH_MATERIAL_PAIRS] + [
        "Mat_Body_Head_Neck_Tmp",
        "Mat_Body_Neutral",
    ]
    mat_name_to_obj = {}
    for mname in mat_slots_order:
        rgba = COLOR_BODY_NEUTRAL if "Body_" in mname else COLOR_MUSCLE_GREY
        mat_obj = _create_pbr_material(mname, rgba, roughness=0.52, metallic=0.04)
        me.materials.append(mat_obj)
        mat_name_to_obj[mname] = mat_obj

    slot_index = {mname: idx for idx, mname in enumerate(mat_slots_order)}

    # Assign each decimated polygon cleanly using original face-set + normalized anatomical rules
    inv_scale = 1.0 / height_scale if height_scale > 0 else 1.0
    for poly in me.polygons:
        _, orig_idx, _ = kd.find(poly.center)
        sid = orig_sids[orig_idx]
        c = poly.center
        n = poly.normal
        target_mat = _classify_polygon(
            sid,
            c.x * inv_scale,
            c.y * inv_scale,
            c.z * inv_scale,
            n.x,
            n.y,
            n.z,
            is_female=is_female,
        )
        poly.material_index = slot_index[target_mat]
    me.update()

    # 4. Create Armature_GymHuman and bind unified watertight mesh via Automatic Heat Weights
    arm_obj = _create_armature(col, height_scale=height_scale)
    bpy.ops.object.select_all(action="DESELECT")
    unified.select_set(True)
    arm_obj.select_set(True)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.parent_set(type="ARMATURE_AUTO")

    fixed_verts = _ensure_fallback_weights(unified, arm_obj)
    if fixed_verts > 0:
        print(f"[VigorAI] Fallback nearest-bone weights assigned to {fixed_verts} vertices")

    _smooth_and_lock_skin_weights(unified, kd, orig_sids, height_scale=height_scale)

    # 4b. Create anatomical Shape Keys (or bake preset) BEFORE mesh.separate(type="MATERIAL")
    _add_anatomical_shape_keys(
        unified,
        kd,
        orig_sids,
        height_scale=height_scale,
        is_female=is_female,
        preset_bake_weights=preset_bake_weights,
        orig_hand_kd=orig_hand_kd,
        orig_grip_deltas=orig_grip_deltas,
    )

    # 5. Separate unified skinned mesh by material into 13 seamless objects
    bpy.ops.object.select_all(action="DESELECT")
    unified.select_set(True)
    bpy.context.view_layer.objects.active = unified
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.separate(type="MATERIAL")
    bpy.ops.object.mode_set(mode="OBJECT")

    mat_to_mesh_name = {mat_name: mesh_name for mesh_name, mat_name in MUSCLE_MESH_MATERIAL_PAIRS}
    mat_to_mesh_name["Mat_Body_Head_Neck_Tmp"] = "Body_Head_Neck"
    mat_to_mesh_name["Mat_Body_Neutral"] = "Body_Joints_Hands_Feet"

    mat_neutral = mat_name_to_obj["Mat_Body_Neutral"]
    tmp_head_mat = mat_name_to_obj["Mat_Body_Head_Neck_Tmp"]

    for obj in list(bpy.data.objects):
        if obj.type != "MESH" or not obj.data.materials:
            continue
        obj.data.validate(verbose=False)
        obj.data.update()
        for mod in obj.modifiers:
            if mod.type == "ARMATURE":
                mod.use_deform_preserve_volume = True
        mname = obj.data.materials[0].name
        canonical = mat_to_mesh_name.get(mname)
        if canonical:
            obj.name = canonical
            obj.data.name = canonical
        if mname == "Mat_Body_Head_Neck_Tmp":
            obj.data.materials[0] = mat_neutral

    if tmp_head_mat.users == 0:
        bpy.data.materials.remove(tmp_head_mat)

    # 6. Create 4 Empty Sockets parented to bones
    _create_sockets(col, arm_obj, height_scale=height_scale)
    bpy.context.view_layer.update()

    total_tris = sum(
        sum(max(0, len(p.vertices) - 2) for p in obj.data.polygons)
        for obj in bpy.data.objects
        if obj.type == "MESH"
    )
    print(f"[VigorAI] Seamless Base Mannequin ({mesh_object_name}) built: {total_tris} triangles across {sum(1 for o in bpy.data.objects if o.type == 'MESH')} meshes")

    if keep_heatmap_preview:
        set_heatmap_preview_colors(True)
    else:
        set_heatmap_preview_colors(False)

    if blend_path is not None:
        blend_path = Path(blend_path)
        blend_path.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))
        print(f"[VigorAI] Saved .blend -> {blend_path}")

    for glb_out in glb_paths:
        export_draco_glb(
            str(glb_out),
            use_draco=use_draco,
            export_morph_targets=export_morph_targets,
        )

    return {"total_triangles": total_tris}


def export_draco_glb(
    filepath: str,
    use_draco: bool = False,
    export_morph_targets: bool = True,
) -> None:
    import bpy  # type: ignore

    out = Path(filepath)
    out.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=str(out),
        export_format="GLB",
        export_draco_mesh_compression_enable=use_draco,
        export_texcoords=False,
        export_tangents=False,
        export_normals=True,
        export_morph=export_morph_targets,
        export_morph_normal=export_morph_targets,
        export_animations=True,
        export_animation_mode="NLA_TRACKS",
        export_force_sampling=False,
        export_skins=True,
        export_apply=False,
    )
    print(f"[VigorAI] Exported Binary glTF .glb -> {out} ({out.stat().st_size} bytes)")


if __name__ == "__main__":
    repo_root = Path(__file__).resolve().parents[2]
    preview = bool(os.environ.get("VIGORAI_HEATMAP_PREVIEW"))

    # 1. Male Master (1.78m) with 3 Live Morph Targets (no Draco to preserve morph vertex indices)
    build_mannequin(
        blend_path=repo_root / "assets_3d" / "source_blend" / "base_mannequin.blend",
        glb_paths=[
            repo_root / "assets_3d" / "exported_glb" / "base_mannequin.glb",
            repo_root / "mobile" / "assets" / "3d_bundled" / "base_mannequin.glb",
        ],
        mesh_object_name="GEO-body_male_realistic",
        target_height=1.78,
        keep_heatmap_preview=preview,
        use_draco=False,
        preset_bake_weights=None,
        export_morph_targets=True,
    )

    # 2. Female Master (1.66m) with 3 Live Morph Targets
    build_mannequin(
        blend_path=repo_root / "assets_3d" / "source_blend" / "base_mannequin_female.blend",
        glb_paths=[
            repo_root / "assets_3d" / "exported_glb" / "base_mannequin_female.glb",
            repo_root / "mobile" / "assets" / "3d_bundled" / "base_mannequin_female.glb",
        ],
        mesh_object_name="GEO-body_female_realistic",
        target_height=1.66,
        keep_heatmap_preview=preview,
        use_draco=False,
        preset_bake_weights=None,
        export_morph_targets=True,
    )

    # 3. 6 Dedicated Static Physique Presets (3 Male + 3 Female, Draco compressed for small .aab)
    preset_specs = [
        ("base_mannequin_male_slim.glb", "GEO-body_male_realistic", 1.78, (0.85, 0.0, 0.0)),
        ("base_mannequin_male_muscular.glb", "GEO-body_male_realistic", 1.78, (0.0, 0.05, 0.92)),
        ("base_mannequin_male_heavy.glb", "GEO-body_male_realistic", 1.78, (0.0, 0.88, 0.22)),
        ("base_mannequin_female_slim.glb", "GEO-body_female_realistic", 1.66, (0.82, 0.0, 0.0)),
        ("base_mannequin_female_toned.glb", "GEO-body_female_realistic", 1.66, (0.15, 0.0, 0.90)),
        ("base_mannequin_female_curvy.glb", "GEO-body_female_realistic", 1.66, (0.0, 0.85, 0.15)),
    ]
    for filename, mesh_name, height_m, bake_w in preset_specs:
        build_mannequin(
            blend_path=None,
            glb_paths=[
                repo_root / "assets_3d" / "exported_glb" / filename,
                repo_root / "mobile" / "assets" / "3d_bundled" / filename,
            ],
            mesh_object_name=mesh_name,
            target_height=height_m,
            keep_heatmap_preview=preview,
            use_draco=True,
            preset_bake_weights=bake_w,
            export_morph_targets=False,
        )
