# [OWNER: M2] Build & Export toàn bộ 100 bài tập Hybrid glTF-Native (Blender 5.3)
"""
Chạy bằng Blender 5.3 headless:
  blender --background --python assets_3d/scripts_blender_mcp/build_all_100_hybrid.py
Hoặc xuất lẻ từng mã bài tập để debug nhanh:
  blender --background --python assets_3d/scripts_blender_mcp/build_all_100_hybrid.py -- --only PUSH_UP PLANK

Kết quả:
  - 100 file `clips/<code_lower>.glb` vào cả `assets_3d/exported_glb/clips/` và `mobile/assets/3d_bundled/clips/`
  - Cập nhật `assets_3d/exported_glb/assets_manifest.json` (schema_version 2.1.0, total_exercises 100)
  - Cập nhật `mobile/assets/mock_json/mock_m2_exercises.json` (100 bài tập bundled=true + SHA-256 thực)
  - Cập nhật `mobile/lib/features/gym3d/data/exercise_coaching_guide.dart` (100/100 bộ hướng dẫn 4 phần)
"""

from __future__ import annotations

import hashlib
import json
import shutil
import struct
import sys
import time
import zlib
from pathlib import Path

_SCRIPT_DIR = Path(__file__).resolve().parent
_ROOT_DIR = _SCRIPT_DIR.parent.parent
if str(_SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPT_DIR))

import build_fixed_39_exercises as f39
import build_new_calisthenics_18 as c18
import build_new_core_band_cardio_18 as b18
import build_new_gym_25 as g25
import exercise_catalog_100 as cat100
import hybrid_rig_core as hrc


def _parse_only_arg() -> set[str] | None:
    if "--" not in sys.argv:
        return None
    extra = sys.argv[sys.argv.index("--") + 1 :]
    if "--only" not in extra:
        return None
    idx = extra.index("--only")
    codes: set[str] = set()
    for tok in extra[idx + 1 :]:
        if tok.startswith("--"):
            break
        codes.add(tok.strip().upper())
    return codes or None


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _zip_est_bytes(path: Path) -> int:
    data = path.read_bytes()
    return len(zlib.compress(data, level=6))


def _read_glb_equip_meshes(path: Path) -> list[str]:
    raw = path.read_bytes()
    if len(raw) < 20 or raw[:4] != b"glTF":
        return []
    chunk_len, chunk_type = struct.unpack_from("<II", raw, 12)
    if chunk_type != 0x4E4F534A:
        return []
    gltf = json.loads(raw[20 : 20 + chunk_len].decode("utf-8"))
    nodes = [n.get("name", "") for n in gltf.get("nodes", [])]
    return sorted({n for n in nodes if n.startswith("Equip_")})


def main() -> None:
    t0 = time.time()
    exercises, guides = cat100.build_100_catalog()

    all_builders = {}
    for mod_map in (
        f39.FIXED_39_BUILDERS,
        g25.NEW_GYM_25_BUILDERS,
        c18.NEW_CALISTHENICS_18_BUILDERS,
        b18.NEW_CORE_BAND_CARDIO_18_BUILDERS,
    ):
        for code, fn in mod_map.items():
            assert code not in all_builders, f"Duplicate builder {code}"
            all_builders[code] = fn

    catalog_codes = [ex["code"] for ex in exercises]
    assert len(all_builders) == 100, f"Expected 100 builders, got {len(all_builders)}"
    assert set(all_builders.keys()) == set(catalog_codes), (
        f"Mismatch builders vs catalog: "
        f"extra={set(all_builders)-set(catalog_codes)}, missing={set(catalog_codes)-set(all_builders)}"
    )

    only_codes = _parse_only_arg()
    target_codes = [c for c in catalog_codes if (only_codes is None or c in only_codes)]

    exported_dir = _ROOT_DIR / "assets_3d/exported_glb/clips"
    bundled_dir = _ROOT_DIR / "mobile/assets/3d_bundled/clips"
    exported_dir.mkdir(parents=True, exist_ok=True)
    bundled_dir.mkdir(parents=True, exist_ok=True)

    print(f"[build_all_100] Building {len(target_codes)}/{len(catalog_codes)} Hybrid GLB clips...")
    for idx, code in enumerate(target_codes, 1):
        t_item = time.time()
        builder_fn = all_builders[code]
        clip_name = f"{code.lower()}.glb"
        exp_path = exported_dir / clip_name
        bun_path = bundled_dir / clip_name
        builder_fn([exp_path, bun_path])
        print(
            f"  [{idx:03d}/{len(target_codes):03d}] {code} -> {exp_path.stat().st_size/1024:.1f} KB "
            f"({time.time()-t_item:.2f}s)"
        )

    # Refresh manifest, mock JSON, and Dart coaching guide across all 100 files on disk
    assets_list = []
    total_raw = 0
    total_zip = 0
    checksum_by_code: dict[str, str] = {}

    for m_code, fname in (
        ("BASE_MANNEQUIN", "base_mannequin.glb"),
        ("BASE_MANNEQUIN_FEMALE", "base_mannequin_female.glb"),
    ):
        m_path = _ROOT_DIR / "mobile/assets/3d_bundled" / fname
        assert m_path.exists(), f"Missing master mannequin: {m_path}"
        sb = m_path.stat().st_size
        zb = _zip_est_bytes(m_path)
        total_raw += sb
        total_zip += zb
        assets_list.append({
            "code": m_code,
            "file_name": fname,
            "asset_path": f"assets/3d_bundled/{fname}",
            "bundled": True,
            "size_bytes": sb,
            "zip_est_bytes": zb,
            "sha256": _sha256(m_path),
        })

    for ex in exercises:
        code = ex["code"]
        fname = f"{code.lower()}.glb"
        bun_path = bundled_dir / fname
        assert bun_path.exists(), f"Missing bundled clip {bun_path} (run without --only first)"
        sb = bun_path.stat().st_size
        zb = _zip_est_bytes(bun_path)
        sha = _sha256(bun_path)
        checksum_by_code[code] = sha
        total_raw += sb
        total_zip += zb
        assets_list.append({
            "code": code,
            "file_name": fname,
            "asset_path": f"assets/3d_bundled/clips/{fname}",
            "bundled": True,
            "size_bytes": sb,
            "zip_est_bytes": zb,
            "sha256": sha,
            "clips": ["Anim_GoodForm", "Anim_BadForm"],
            "equip_meshes": _read_glb_equip_meshes(bun_path),
            "phase_keyframes": ex["phase_keyframes"],
        })

    manifest = {
        "schema_version": "2.1.0",
        "owner": "M2",
        "hybrid_mode": "gltf_native",
        "compression": "Uncompressed_SmoothShaded_ZipNative",
        "total_exercises": len(exercises),
        "total_bundled_bytes": total_raw,
        "total_estimated_zip_bytes": total_zip,
        "assets": assets_list,
    }
    manifest_path = _ROOT_DIR / "assets_3d/exported_glb/assets_manifest.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    mock_json_path = _ROOT_DIR / "mobile/assets/mock_json/mock_m2_exercises.json"
    cat100.write_mock_m2_exercises_json(exercises, checksum_by_code, mock_json_path)

    dart_guide_path = _ROOT_DIR / "mobile/lib/features/gym3d/data/exercise_coaching_guide.dart"
    cat100.write_exercise_coaching_guide_dart(exercises, guides, dart_guide_path)

    print(
        f"[build_all_100] DONE in {time.time()-t0:.1f}s! "
        f"Total raw={total_raw/1024/1024:.2f} MB, ZIP est={total_zip/1024/1024:.2f} MB"
    )


if __name__ == "__main__":
    main()
