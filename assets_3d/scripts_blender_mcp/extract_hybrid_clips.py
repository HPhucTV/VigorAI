# [OWNER: M2] Pure-Python glTF 2.0 Binary Stripper cho kien truc Hybrid glTF-Native (Giai doan 2)
"""
Chuyen 39 file .glb bai tap full-mesh thanh 39 file .glb sieu nhe chi gom:
  - Khung xuong Armature_GymHuman (21 xuong nguoi + Bone_* dung cu + Socket_* + Floor_Origin)
  - Toan bo Animation Clips (`Anim_GoodForm`, `Anim_BadForm`)
  - Toan bo luoi dung cu / may tap / day cap dong (`Equip_*`)
  - Loai bo 100% mesh than nguoi (`Mesh_Muscle_*`, `Body_Head_Neck`, `Body_Joints_Hands_Feet`, `GEO-body_*`)

Dong thoi:
  1. Xuat 39 file ra `assets_3d/exported_glb/clips/` va `mobile/assets/3d_bundled/clips/`.
  2. Don dep 9 file .glb cu du thua khoi `mobile/assets/3d_bundled/` (chi giu 2 master mannequin + `clips/`).
  3. Cap nhat `assets_3d/exported_glb/assets_manifest.json` (schema 2.0.0) & `mobile/assets/mock_json/mock_m2_exercises.json`.
  4. Tu kiem chung cau truc glTF va bao cao dung luong raw + nen Deflate/ZIP.
"""

from __future__ import annotations

import copy
import hashlib
import json
import shutil
import struct
import zlib
from pathlib import Path

GLB_MAGIC = 0x46546C67
GLB_VERSION = 2
CHUNK_JSON = 0x4E4F534A
CHUNK_BIN = 0x004E4942

HUMAN_MESH_PREFIXES = (
    "Mesh_Muscle_",
    "Body_Head_Neck",
    "Body_Joints_Hands_Feet",
    "GEO-body_",
)

REQUIRED_HUMAN_BONES = (
    "Root",
    "Pelvis",
    "Spine_01",
    "Spine_02",
    "Spine_03",
    "Clavicle_L",
    "UpperArm_L",
    "Forearm_L",
    "Hand_L",
    "Clavicle_R",
    "UpperArm_R",
    "Forearm_R",
    "Hand_R",
    "Neck",
    "Head",
    "Thigh_L",
    "Calf_L",
    "Foot_L",
    "Thigh_R",
    "Calf_R",
    "Foot_R",
)

OBSOLETE_BUNDLED_FILES = (
    "barbell_bench_press.glb",
    "barbell_squat.glb",
    "push_up.glb",
    "base_mannequin_male_slim.glb",
    "base_mannequin_male_muscular.glb",
    "base_mannequin_male_heavy.glb",
    "base_mannequin_female_slim.glb",
    "base_mannequin_female_toned.glb",
    "base_mannequin_female_curvy.glb",
)


def parse_glb(data: bytes) -> tuple[dict, bytes]:
    if len(data) < 20:
        raise ValueError("GLB file too short")
    magic, version, total_len = struct.unpack_from("<III", data, 0)
    if magic != GLB_MAGIC or version != GLB_VERSION:
        raise ValueError(f"Invalid GLB header: magic={hex(magic)} version={version}")
    if total_len > len(data):
        raise ValueError(f"Truncated GLB: header={total_len}, actual={len(data)}")

    offset = 12
    gltf_json: dict | None = None
    bin_data = b""

    while offset + 8 <= total_len:
        chunk_len, chunk_type = struct.unpack_from("<II", data, offset)
        offset += 8
        chunk_bytes = data[offset : offset + chunk_len]
        offset += chunk_len
        if chunk_type == CHUNK_JSON:
            gltf_json = json.loads(chunk_bytes.decode("utf-8"))
        elif chunk_type == CHUNK_BIN:
            bin_data = chunk_bytes

    if gltf_json is None:
        raise ValueError("Missing JSON chunk in GLB")
    return gltf_json, bin_data


def pack_glb(gltf_json: dict, bin_data: bytes) -> bytes:
    json_bytes = json.dumps(gltf_json, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    json_pad = (4 - (len(json_bytes) % 4)) % 4
    json_chunk = json_bytes + (b" " * json_pad)

    chunks = [struct.pack("<II", len(json_chunk), CHUNK_JSON), json_chunk]
    if bin_data:
        bin_pad = (4 - (len(bin_data) % 4)) % 4
        bin_chunk = bin_data + (b"\x00" * bin_pad)
        chunks.extend([struct.pack("<II", len(bin_chunk), CHUNK_BIN), bin_chunk])

    total_len = 12 + sum(len(c) for c in chunks)
    header = struct.pack("<III", GLB_MAGIC, GLB_VERSION, total_len)
    return b"".join([header, *chunks])


def is_human_mesh_name(name: str) -> bool:
    return any(name.startswith(prefix) for prefix in HUMAN_MESH_PREFIXES)


def strip_human_meshes_from_glb(src_path: Path) -> bytes:
    raw = src_path.read_bytes()
    orig_gltf, orig_bin = parse_glb(raw)
    g = copy.deepcopy(orig_gltf)

    orig_meshes = g.get("meshes", [])
    human_mesh_ids = {
        idx for idx, m in enumerate(orig_meshes) if is_human_mesh_name(m.get("name", ""))
    }

    kept_mesh_ids = [idx for idx in range(len(orig_meshes)) if idx not in human_mesh_ids]
    mesh_remap = {old_id: new_id for new_id, old_id in enumerate(kept_mesh_ids)}
    kept_meshes = [orig_meshes[old_id] for old_id in kept_mesh_ids]

    # Update nodes
    nodes = g.get("nodes", [])
    for node in nodes:
        if "mesh" in node:
            old_m = node["mesh"]
            if old_m in human_mesh_ids:
                node.pop("mesh", None)
                node.pop("skin", None)
            else:
                node["mesh"] = mesh_remap[old_m]

    # Prune unused skins
    used_skin_ids = sorted({n["skin"] for n in nodes if "skin" in n})
    if used_skin_ids:
        orig_skins = g.get("skins", [])
        skin_remap = {old_s: new_s for new_s, old_s in enumerate(used_skin_ids)}
        kept_skins = [orig_skins[old_s] for old_s in used_skin_ids]
        for node in nodes:
            if "skin" in node:
                node["skin"] = skin_remap[node["skin"]]
        g["skins"] = kept_skins
    else:
        g.pop("skins", None)

    if kept_meshes:
        g["meshes"] = kept_meshes
    else:
        g.pop("meshes", None)

    # Prune unused materials
    used_mat_ids: list[int] = []
    seen_mats: set[int] = set()
    for mesh in kept_meshes:
        for prim in mesh.get("primitives", []):
            if "material" in prim:
                m_id = prim["material"]
                if m_id not in seen_mats:
                    seen_mats.add(m_id)
                    used_mat_ids.append(m_id)

    if used_mat_ids:
        orig_mats = g.get("materials", [])
        mat_remap = {old_m: new_m for new_m, old_m in enumerate(used_mat_ids)}
        g["materials"] = [orig_mats[old_m] for old_m in used_mat_ids]
        for mesh in kept_meshes:
            for prim in mesh.get("primitives", []):
                if "material" in prim:
                    prim["material"] = mat_remap[prim["material"]]
    else:
        g.pop("materials", None)

    # Collect reachable accessors
    used_acc_ids: list[int] = []
    seen_accs: set[int] = set()

    def mark_acc(acc_id: int | None) -> None:
        if acc_id is not None and acc_id not in seen_accs:
            seen_accs.add(acc_id)
            used_acc_ids.append(acc_id)

    for mesh in kept_meshes:
        for prim in mesh.get("primitives", []):
            for acc_id in prim.get("attributes", {}).values():
                mark_acc(acc_id)
            mark_acc(prim.get("indices"))
            for tgt in prim.get("targets", []):
                for acc_id in tgt.values():
                    mark_acc(acc_id)

    for anim in g.get("animations", []):
        for sampler in anim.get("samplers", []):
            mark_acc(sampler.get("input"))
            mark_acc(sampler.get("output"))

    for skin in g.get("skins", []):
        mark_acc(skin.get("inverseBindMatrices"))

    orig_accs = g.get("accessors", [])
    acc_remap = {old_a: new_a for new_a, old_a in enumerate(used_acc_ids)}
    kept_accs = [copy.deepcopy(orig_accs[old_a]) for old_a in used_acc_ids]

    for mesh in kept_meshes:
        for prim in mesh.get("primitives", []):
            attrs = prim.get("attributes", {})
            for key in list(attrs.keys()):
                attrs[key] = acc_remap[attrs[key]]
            if "indices" in prim:
                prim["indices"] = acc_remap[prim["indices"]]
            for tgt in prim.get("targets", []):
                for key in list(tgt.keys()):
                    tgt[key] = acc_remap[tgt[key]]

    for anim in g.get("animations", []):
        for sampler in anim.get("samplers", []):
            sampler["input"] = acc_remap[sampler["input"]]
            sampler["output"] = acc_remap[sampler["output"]]

    for skin in g.get("skins", []):
        if "inverseBindMatrices" in skin:
            skin["inverseBindMatrices"] = acc_remap[skin["inverseBindMatrices"]]

    # Collect reachable bufferViews & repack BIN chunk
    used_bv_ids: list[int] = []
    seen_bvs: set[int] = set()

    def mark_bv(bv_id: int | None) -> None:
        if bv_id is not None and bv_id not in seen_bvs:
            seen_bvs.add(bv_id)
            used_bv_ids.append(bv_id)

    for acc in kept_accs:
        mark_bv(acc.get("bufferView"))
        sparse = acc.get("sparse")
        if sparse:
            mark_bv(sparse.get("indices", {}).get("bufferView"))
            mark_bv(sparse.get("values", {}).get("bufferView"))

    orig_bvs = g.get("bufferViews", [])
    bv_remap = {old_bv: new_bv for new_bv, old_bv in enumerate(used_bv_ids)}
    kept_bvs: list[dict] = []
    new_bin_parts: list[bytes] = []
    cur_offset = 0

    for old_bv in used_bv_ids:
        bv = copy.deepcopy(orig_bvs[old_bv])
        old_off = bv.get("byteOffset", 0)
        length = bv["byteLength"]
        slice_bytes = orig_bin[old_off : old_off + length]
        if len(slice_bytes) != length:
            raise ValueError(f"{src_path.name}: bufferView {old_bv} out of bounds")

        pad = (4 - (cur_offset % 4)) % 4
        if pad:
            new_bin_parts.append(b"\x00" * pad)
            cur_offset += pad

        bv["buffer"] = 0
        bv["byteOffset"] = cur_offset
        kept_bvs.append(bv)
        new_bin_parts.append(slice_bytes)
        cur_offset += length

    for acc in kept_accs:
        if "bufferView" in acc:
            acc["bufferView"] = bv_remap[acc["bufferView"]]
        sparse = acc.get("sparse")
        if sparse:
            if "bufferView" in sparse.get("indices", {}):
                sparse["indices"]["bufferView"] = bv_remap[sparse["indices"]["bufferView"]]
            if "bufferView" in sparse.get("values", {}):
                sparse["values"]["bufferView"] = bv_remap[sparse["values"]["bufferView"]]

    new_bin = b"".join(new_bin_parts)
    g["accessors"] = kept_accs
    g["bufferViews"] = kept_bvs
    if new_bin:
        g["buffers"] = [{"byteLength": len(new_bin)}]
    else:
        g.pop("buffers", None)

    for empty_key in ("images", "textures", "samplers", "extensionsUsed", "extensionsRequired"):
        if empty_key in g and not g[empty_key]:
            g.pop(empty_key, None)

    g.setdefault("asset", {})
    g["asset"]["extras"] = {
        "vigorai_hybrid_clip": True,
        "source_file": src_path.name,
    }

    return pack_glb(g, new_bin)


def validate_hybrid_clip_glb(glb_bytes: bytes, file_name: str) -> dict:
    g, bin_chunk = parse_glb(glb_bytes)

    meshes = g.get("meshes", [])
    materials = g.get("materials", [])
    accessors = g.get("accessors", [])
    buffer_views = g.get("bufferViews", [])
    buffers = g.get("buffers", [])
    nodes = g.get("nodes", [])
    anims = g.get("animations", [])

    for mesh in meshes:
        mname = mesh.get("name", "")
        if is_human_mesh_name(mname):
            raise AssertionError(f"{file_name}: van con human mesh '{mname}'")
        for prim in mesh.get("primitives", []):
            if "material" in prim and not (0 <= prim["material"] < len(materials)):
                raise AssertionError(f"{file_name}: material index out of range")
            for acc_id in prim.get("attributes", {}).values():
                if not (0 <= acc_id < len(accessors)):
                    raise AssertionError(f"{file_name}: attribute accessor out of range")
            if "indices" in prim and not (0 <= prim["indices"] < len(accessors)):
                raise AssertionError(f"{file_name}: indices accessor out of range")

    clip_names = [a.get("name", "") for a in anims]
    for req in ("Anim_GoodForm", "Anim_BadForm"):
        if req not in clip_names:
            raise AssertionError(f"{file_name}: thieu clip {req} ({clip_names})")

    node_names = {n.get("name") for n in nodes if "name" in n}
    missing_bones = [b for b in REQUIRED_HUMAN_BONES if b not in node_names]
    if missing_bones:
        raise AssertionError(f"{file_name}: thieu xuong chuan {missing_bones}")

    if g.get("extensionsUsed"):
        raise AssertionError(f"{file_name}: khong duoc chua extensionsUsed={g.get('extensionsUsed')}")

    buf_len = buffers[0]["byteLength"] if buffers else 0
    if len(bin_chunk) < buf_len:
        raise AssertionError(f"{file_name}: BIN chunk nho hon buffers[0].byteLength")

    for bv in buffer_views:
        off = bv.get("byteOffset", 0)
        length = bv["byteLength"]
        if off + length > buf_len:
            raise AssertionError(f"{file_name}: bufferView vuot bien buffer")

    for acc in accessors:
        if "bufferView" in acc and not (0 <= acc["bufferView"] < len(buffer_views)):
            raise AssertionError(f"{file_name}: accessor bufferView out of range")

    for anim in anims:
        for sampler in anim.get("samplers", []):
            if not (0 <= sampler["input"] < len(accessors)) or not (0 <= sampler["output"] < len(accessors)):
                raise AssertionError(f"{file_name}: animation sampler accessor out of range")

    sha = hashlib.sha256(glb_bytes).hexdigest()
    comp_len = len(zlib.compress(glb_bytes, level=9))
    equip_names = [m.get("name", "") for m in meshes]
    return {
        "file_name": file_name,
        "size_bytes": len(glb_bytes),
        "zip_est_bytes": comp_len,
        "sha256": sha,
        "clips": clip_names,
        "equip_meshes": equip_names,
        "bones_count": len([b for b in REQUIRED_HUMAN_BONES if b in node_names]),
    }


def main() -> None:
    repo_root = Path(__file__).resolve().parents[2]
    exported_dir = repo_root / "assets_3d" / "exported_glb"
    exported_clips_dir = exported_dir / "clips"
    bundled_dir = repo_root / "mobile" / "assets" / "3d_bundled"
    bundled_clips_dir = bundled_dir / "clips"

    exported_clips_dir.mkdir(parents=True, exist_ok=True)
    bundled_clips_dir.mkdir(parents=True, exist_ok=True)

    # 1. Dong bo 2 master mannequin sang mobile/assets/3d_bundled/ va xoa 9 file cu du thua
    for removed in OBSOLETE_BUNDLED_FILES:
        old_path = bundled_dir / removed
        if old_path.exists():
            old_path.unlink()
            print(f"[CLEANUP] Removed obsolete bundled file: {removed}")

    mannequin_entries: dict[str, dict] = {}
    for code, fname in (
        ("BASE_MANNEQUIN", "base_mannequin.glb"),
        ("BASE_MANNEQUIN_FEMALE", "base_mannequin_female.glb"),
    ):
        src_m = exported_dir / fname
        dst_m = bundled_dir / fname
        shutil.copy2(src_m, dst_m)
        m_bytes = dst_m.read_bytes()
        mannequin_entries[code] = {
            "code": code,
            "file_name": fname,
            "asset_path": f"assets/3d_bundled/{fname}",
            "bundled": True,
            "size_bytes": len(m_bytes),
            "zip_est_bytes": len(zlib.compress(m_bytes, level=9)),
            "sha256": hashlib.sha256(m_bytes).hexdigest(),
        }

    # 2. Extract 39 exercise clip+equip GLBs
    exercise_glbs = sorted(
        p for p in exported_dir.glob("*.glb") if not p.name.startswith("base_mannequin")
    )
    if len(exercise_glbs) != 39:
        raise AssertionError(f"Expected 39 exercise GLBs, found {len(exercise_glbs)}")

    clip_meta_by_stem: dict[str, dict] = {}
    total_raw = sum(m["size_bytes"] for m in mannequin_entries.values())
    total_zip = sum(m["zip_est_bytes"] for m in mannequin_entries.values())

    for src_path in exercise_glbs:
        stripped = strip_human_meshes_from_glb(src_path)
        meta = validate_hybrid_clip_glb(stripped, src_path.name)
        (exported_clips_dir / src_path.name).write_bytes(stripped)
        (bundled_clips_dir / src_path.name).write_bytes(stripped)
        clip_meta_by_stem[src_path.stem] = meta
        total_raw += meta["size_bytes"]
        total_zip += meta["zip_est_bytes"]
        print(
            f"[CLIP OK] {src_path.name:34s} orig={src_path.stat().st_size/1024:6.1f}KB -> "
            f"clip={meta['size_bytes']/1024:5.1f}KB (zip~{meta['zip_est_bytes']/1024:4.1f}KB) "
            f"equip={len(meta['equip_meshes'])}"
        )

    # 3. Update mobile/assets/mock_json/mock_m2_exercises.json (39/39 bundled=true)
    mock_path = repo_root / "mobile" / "assets" / "mock_json" / "mock_m2_exercises.json"
    mock_data = json.loads(mock_path.read_text(encoding="utf-8"))
    assets_entries = list(mannequin_entries.values())

    for ex in mock_data.get("exercises", []):
        code = ex["code"].upper()
        stem = code.lower()
        meta = clip_meta_by_stem.get(stem)
        if meta is None:
            raise AssertionError(f"Khong tim thay clip cho ma bai tap {code}")
        asset_path = f"assets/3d_bundled/clips/{stem}.glb"
        ex["model_3d_glb_url"] = asset_path
        ex["asset_checksum"] = meta["sha256"]
        ex["bundled"] = True
        ex["clips"] = meta["clips"]

        assets_entries.append(
            {
                "code": code,
                "file_name": meta["file_name"],
                "asset_path": asset_path,
                "bundled": True,
                "size_bytes": meta["size_bytes"],
                "zip_est_bytes": meta["zip_est_bytes"],
                "sha256": meta["sha256"],
                "clips": meta["clips"],
                "equip_meshes": meta["equip_meshes"],
                "phase_keyframes": ex.get("phase_keyframes"),
            }
        )

    mock_path.write_text(json.dumps(mock_data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    # 4. Write schema 2.0.0 assets_manifest.json
    manifest = {
        "schema_version": "2.0.0",
        "owner": "M2",
        "hybrid_mode": "gltf_native",
        "compression": "Uncompressed_SmoothShaded_ZipNative",
        "total_exercises": len(clip_meta_by_stem),
        "total_bundled_bytes": total_raw,
        "total_estimated_zip_bytes": total_zip,
        "assets": assets_entries,
    }
    manifest_path = exported_dir / "assets_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    print("=" * 72)
    print(f"DONE: 2 master mannequins + {len(clip_meta_by_stem)} hybrid clip+equip GLBs")
    print(f"Total 3D raw size: {total_raw / (1024 * 1024):.2f} MB")
    print(f"Total 3D ZIP-est : {total_zip / (1024 * 1024):.2f} MB")
    print(f"Updated: {manifest_path}")
    print(f"Updated: {mock_path}")


if __name__ == "__main__":
    main()
