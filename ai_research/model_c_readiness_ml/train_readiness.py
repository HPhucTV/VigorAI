# [OWNER: M4] Huan luyen & xuat ONNX cho AI Model C (T-M4-07)
"""Chon mo hinh tot nhat tu benchmark_report.json (hoac --model), huan luyen lai va xuat sang .onnx
tuong thich `onnxruntime==1.20.1` (ir_version <= 9, pure ONNX / khong can onnxmltools).

Dau ra:
  - backend/ai_models/weights/readiness_model_c.onnx
  - backend/ai_models/model_c_manifest.json
  - ai_research/evaluation_reports/model_c_readiness_ml/onnx_export_report.json

Chay:
    python train_readiness.py --model auto
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from pathlib import Path
from typing import Any

import numpy as np
import onnx
from onnx import TensorProto, helper
import onnxruntime as ort
import torch
import torch.nn as nn

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parents[1]
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from benchmark_models import (
    KPI_MAE_MAX,
    KPI_R2_MIN,
    KPI_RMSE_MAX,
    ReadinessMLP,
    compute_metrics,
    load_splits,
    train_lightgbm,
    train_mlp,
    train_xgboost,
)
from generate_banister_data import FEATURE_NAMES

TARGET_ONNX_IR_VERSION = 9
S3_DEFAULT_DOWNLOAD_URL = "s3://gym3d-assets-5d0aytya2fro/ai_models/readiness_model_c.onnx"


def compute_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


# --------------------------------------------------------------------------- #
# Pure onnx.helper converters (zero dependency on onnxmltools / skl2onnx)
# --------------------------------------------------------------------------- #
def _parse_xgb_base_score(raw: Any) -> float:
    s = str(raw).strip()
    if s.startswith("[") and s.endswith("]"):
        s = s[1:-1].strip()
    if "," in s:
        s = s.split(",", 1)[0].strip()
    return float(s)


def export_xgboost_to_onnx(model, n_features: int, out_path: Path) -> onnx.ModelProto:
    booster = model.get_booster()
    cfg = json.loads(booster.save_config())
    base_score = _parse_xgb_base_score(cfg["learner"]["learner_model_param"]["base_score"])
    tree_dumps = [json.loads(t) for t in booster.get_dump(dump_format="json")]

    nodes_featureids: list[int] = []
    nodes_values: list[float] = []
    nodes_hitrates: list[float] = []
    nodes_missing_value_tracks_true: list[int] = []
    nodes_modes: list[str] = []
    nodes_nodeids: list[int] = []
    nodes_treeids: list[int] = []
    nodes_truenodeids: list[int] = []
    nodes_falsenodeids: list[int] = []
    target_ids: list[int] = []
    target_nodeids: list[int] = []
    target_treeids: list[int] = []
    target_weights: list[float] = []

    for tree_id, root in enumerate(tree_dumps):
        # Assign contiguous node IDs per tree via iterative DFS
        stack: list[dict[str, Any]] = [root]
        id_map: dict[int, int] = {}
        ordered: list[dict[str, Any]] = []
        while stack:
            node = stack.pop()
            nid = len(ordered)
            id_map[id(node)] = nid
            ordered.append(node)
            if "leaf" not in node:
                children = {c["nodeid"]: c for c in node["children"]}
                no_child = children[node["no"]]
                yes_child = children[node["yes"]]
                stack.append(no_child)
                stack.append(yes_child)

        for node in ordered:
            nid = id_map[id(node)]
            nodes_treeids.append(tree_id)
            nodes_nodeids.append(nid)
            nodes_hitrates.append(1.0)
            if "leaf" in node:
                nodes_featureids.append(0)
                nodes_values.append(0.0)
                nodes_missing_value_tracks_true.append(0)
                nodes_modes.append("LEAF")
                nodes_truenodeids.append(0)
                nodes_falsenodeids.append(0)
                target_treeids.append(tree_id)
                target_nodeids.append(nid)
                target_ids.append(0)
                target_weights.append(float(node["leaf"]))
            else:
                split_name = str(node["split"])
                feat_idx = int(split_name[1:]) if split_name.startswith("f") else FEATURE_NAMES.index(split_name)
                children = {c["nodeid"]: c for c in node["children"]}
                yes_id = id_map[id(children[node["yes"]])]
                no_id = id_map[id(children[node["no"]])]
                nodes_featureids.append(feat_idx)
                nodes_values.append(float(node["split_condition"]))
                nodes_missing_value_tracks_true.append(1 if node.get("missing") == node["yes"] else 0)
                nodes_modes.append("BRANCH_LT")
                nodes_truenodeids.append(yes_id)
                nodes_falsenodeids.append(no_id)

    node = helper.make_node(
        "TreeEnsembleRegressor",
        inputs=["features"],
        outputs=["readiness_score"],
        domain="ai.onnx.ml",
        n_targets=1,
        aggregate_function="SUM",
        post_transform="NONE",
        base_values=[float(base_score)],
        nodes_featureids=nodes_featureids,
        nodes_values=nodes_values,
        nodes_hitrates=nodes_hitrates,
        nodes_missing_value_tracks_true=nodes_missing_value_tracks_true,
        nodes_modes=nodes_modes,
        nodes_nodeids=nodes_nodeids,
        nodes_treeids=nodes_treeids,
        nodes_truenodeids=nodes_truenodeids,
        nodes_falsenodeids=nodes_falsenodeids,
        target_ids=target_ids,
        target_nodeids=target_nodeids,
        target_treeids=target_treeids,
        target_weights=target_weights,
    )
    graph = helper.make_graph(
        [node],
        "VigorAI_Readiness_XGBoost",
        [helper.make_tensor_value_info("features", TensorProto.FLOAT, [None, n_features])],
        [helper.make_tensor_value_info("readiness_score", TensorProto.FLOAT, [None, 1])],
    )
    onnx_model = helper.make_model(
        graph,
        producer_name="vigorai-model-c",
        opset_imports=[
            helper.make_opsetid("", 17),
            helper.make_opsetid("ai.onnx.ml", 1),
        ],
    )
    onnx_model.ir_version = TARGET_ONNX_IR_VERSION
    onnx.checker.check_model(onnx_model)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    onnx.save(onnx_model, str(out_path))
    return onnx_model


def export_lightgbm_to_onnx(model, n_features: int, out_path: Path) -> onnx.ModelProto:
    dump = model.booster_.dump_model()
    tree_infos = dump["tree_info"]

    nodes_featureids: list[int] = []
    nodes_values: list[float] = []
    nodes_hitrates: list[float] = []
    nodes_missing_value_tracks_true: list[int] = []
    nodes_modes: list[str] = []
    nodes_nodeids: list[int] = []
    nodes_treeids: list[int] = []
    nodes_truenodeids: list[int] = []
    nodes_falsenodeids: list[int] = []
    target_ids: list[int] = []
    target_nodeids: list[int] = []
    target_treeids: list[int] = []
    target_weights: list[float] = []

    for tree_id, tinfo in enumerate(tree_infos):
        root = tinfo["tree_structure"]
        stack: list[dict[str, Any]] = [root]
        id_map: dict[int, int] = {}
        ordered: list[dict[str, Any]] = []
        while stack:
            cur = stack.pop()
            nid = len(ordered)
            id_map[id(cur)] = nid
            ordered.append(cur)
            if "leaf_value" not in cur:
                stack.append(cur["right_child"])
                stack.append(cur["left_child"])

        for cur in ordered:
            nid = id_map[id(cur)]
            nodes_treeids.append(tree_id)
            nodes_nodeids.append(nid)
            nodes_hitrates.append(1.0)
            if "leaf_value" in cur:
                nodes_featureids.append(0)
                nodes_values.append(0.0)
                nodes_missing_value_tracks_true.append(0)
                nodes_modes.append("LEAF")
                nodes_truenodeids.append(0)
                nodes_falsenodeids.append(0)
                target_treeids.append(tree_id)
                target_nodeids.append(nid)
                target_ids.append(0)
                target_weights.append(float(cur["leaf_value"]))
            else:
                left_id = id_map[id(cur["left_child"])]
                right_id = id_map[id(cur["right_child"])]
                nodes_featureids.append(int(cur["split_feature"]))
                nodes_values.append(float(cur["threshold"]))
                nodes_missing_value_tracks_true.append(1 if bool(cur.get("default_left", True)) else 0)
                nodes_modes.append("BRANCH_LEQ")
                nodes_truenodeids.append(left_id)
                nodes_falsenodeids.append(right_id)

    node = helper.make_node(
        "TreeEnsembleRegressor",
        inputs=["features"],
        outputs=["readiness_score"],
        domain="ai.onnx.ml",
        n_targets=1,
        aggregate_function="SUM",
        post_transform="NONE",
        base_values=[0.0],
        nodes_featureids=nodes_featureids,
        nodes_values=nodes_values,
        nodes_hitrates=nodes_hitrates,
        nodes_missing_value_tracks_true=nodes_missing_value_tracks_true,
        nodes_modes=nodes_modes,
        nodes_nodeids=nodes_nodeids,
        nodes_treeids=nodes_treeids,
        nodes_truenodeids=nodes_truenodeids,
        nodes_falsenodeids=nodes_falsenodeids,
        target_ids=target_ids,
        target_nodeids=target_nodeids,
        target_treeids=target_treeids,
        target_weights=target_weights,
    )
    graph = helper.make_graph(
        [node],
        "VigorAI_Readiness_LightGBM",
        [helper.make_tensor_value_info("features", TensorProto.FLOAT, [None, n_features])],
        [helper.make_tensor_value_info("readiness_score", TensorProto.FLOAT, [None, 1])],
    )
    onnx_model = helper.make_model(
        graph,
        producer_name="vigorai-model-c",
        opset_imports=[
            helper.make_opsetid("", 17),
            helper.make_opsetid("ai.onnx.ml", 1),
        ],
    )
    onnx_model.ir_version = TARGET_ONNX_IR_VERSION
    onnx.checker.check_model(onnx_model)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    onnx.save(onnx_model, str(out_path))
    return onnx_model


class ScaledReadinessMLP(nn.Module):
    def __init__(self, mlp: ReadinessMLP, mean: np.ndarray, scale: np.ndarray) -> None:
        super().__init__()
        self.register_buffer("mean", torch.tensor(mean, dtype=torch.float32))
        self.register_buffer("scale", torch.tensor(scale, dtype=torch.float32))
        self.mlp = mlp

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.mlp((x - self.mean) / self.scale)


def export_mlp_to_onnx(
    mlp: ReadinessMLP, scaler, n_features: int, out_path: Path
) -> onnx.ModelProto:
    wrapped = ScaledReadinessMLP(mlp, scaler.mean_, scaler.scale_)
    wrapped.eval()
    dummy = torch.zeros((1, n_features), dtype=torch.float32)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    torch.onnx.export(
        wrapped,
        dummy,
        str(out_path),
        export_params=True,
        opset_version=17,
        dynamo=False,
        input_names=["features"],
        output_names=["readiness_score"],
        dynamic_axes={
            "features": {0: "batch"},
            "readiness_score": {0: "batch"},
        },
    )
    onnx_model = onnx.load(str(out_path))
    onnx_model.ir_version = TARGET_ONNX_IR_VERSION
    onnx.checker.check_model(onnx_model)
    onnx.save(onnx_model, str(out_path))
    return onnx_model


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--model",
        choices=["auto", "xgboost", "lightgbm", "mlp"],
        default="auto",
    )
    parser.add_argument(
        "--data",
        type=Path,
        default=HERE.parent / "datasets" / "model_c" / "banister_readiness_v1.csv",
    )
    parser.add_argument(
        "--report-dir",
        type=Path,
        default=HERE.parent / "evaluation_reports" / "model_c_readiness_ml",
    )
    parser.add_argument(
        "--out-onnx",
        type=Path,
        default=REPO_ROOT / "backend" / "ai_models" / "weights" / "readiness_model_c.onnx",
    )
    parser.add_argument(
        "--out-manifest",
        type=Path,
        default=REPO_ROOT / "backend" / "ai_models" / "model_c_manifest.json",
    )
    parser.add_argument("--download-url", type=str, default=S3_DEFAULT_DOWNLOAD_URL)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args(argv)

    chosen = args.model
    if chosen == "auto":
        bench_path = args.report_dir / "benchmark_report.json"
        if bench_path.is_file():
            bench = json.loads(bench_path.read_text(encoding="utf-8"))
            chosen = str(bench.get("best_model") or "xgboost").lower()
        else:
            chosen = "xgboost"
    print(f"Selected model for ONNX export: {chosen}")

    xs, ys, lvs = load_splits(args.data)
    scaler_info: dict[str, Any] | None = None

    if chosen == "xgboost":
        model, info, native_pred = train_xgboost(xs, ys, lvs, seed=args.seed)
        onnx_model = export_xgboost_to_onnx(model, len(FEATURE_NAMES), args.out_onnx)
        model_version = "xgb-readiness-v1.0-onnx"
        arch = "XGBoostRegressor"
    elif chosen == "lightgbm":
        model, info, native_pred = train_lightgbm(xs, ys, lvs, seed=args.seed)
        onnx_model = export_lightgbm_to_onnx(model, len(FEATURE_NAMES), args.out_onnx)
        model_version = "lgbm-readiness-v1.0-onnx"
        arch = "LightGBMRegressor"
    else:
        (mlp_model, scaler), info, native_pred = train_mlp(xs, ys, lvs, seed=args.seed)
        onnx_model = export_mlp_to_onnx(mlp_model, scaler, len(FEATURE_NAMES), args.out_onnx)
        model_version = "mlp-readiness-v1.0-onnx"
        arch = "MLPRegressor"
        scaler_info = {
            "type": "embedded_standard_scaler",
            "mean": [round(float(v), 6) for v in scaler.mean_],
            "std": [round(float(v), 6) for v in scaler.scale_],
        }

    # Verify ONNX Runtime parity & latency
    sess_opts = ort.SessionOptions()
    sess_opts.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
    sess_opts.intra_op_num_threads = 1
    sess_opts.inter_op_num_threads = 1
    session = ort.InferenceSession(
        str(args.out_onnx),
        sess_options=sess_opts,
        providers=["CPUExecutionProvider"],
    )
    onnx_pred_raw = session.run(None, {"features": xs["test"]})[0].reshape(-1)
    max_abs_diff = float(np.max(np.abs(onnx_pred_raw - native_pred.reshape(-1))))
    onnx_metrics = compute_metrics(ys["test"], onnx_pred_raw, lvs["test"])

    # Single-sample latency
    for i in range(10):
        session.run(None, {"features": xs["test"][i : i + 1]})
    timings = []
    for i in range(min(300, len(xs["test"]))):
        t0 = time.perf_counter()
        session.run(None, {"features": xs["test"][i : i + 1]})
        timings.append((time.perf_counter() - t0) * 1000.0)
    t_arr = np.asarray(timings, dtype=np.float64)
    latency = {
        "median_ms": round(float(np.median(t_arr)), 4),
        "p95_ms": round(float(np.percentile(t_arr, 95)), 4),
        "mean_ms": round(float(t_arr.mean()), 4),
    }

    sha256_hex = compute_sha256(args.out_onnx)
    size_bytes = int(args.out_onnx.stat().st_size)

    parity_ok = max_abs_diff < 1e-3
    ir_ok = int(onnx_model.ir_version) <= TARGET_ONNX_IR_VERSION
    kpi_ok = (
        onnx_metrics["MAE"] <= KPI_MAE_MAX
        and onnx_metrics["RMSE"] <= KPI_RMSE_MAX
        and onnx_metrics["R2"] >= KPI_R2_MIN
    )
    latency_ok = latency["mean_ms"] < 5.0

    manifest = {
        "schema_version": 1,
        "model_version": model_version,
        "architecture": arch,
        "active_file": args.out_onnx.name,
        "sha256": sha256_hex,
        "size_bytes": size_bytes,
        "onnx_ir_version": int(onnx_model.ir_version),
        "download_url": args.download_url,
        "input_name": "features",
        "output_name": "readiness_score",
        "feature_names": list(FEATURE_NAMES),
        "scaler": scaler_info,
        "thresholds": {
            "ready": 75.0,
            "moderate": 45.0,
            "deload_readiness": 50.0,
            "deload_fatigue": 0.65,
            "deload_acwr": 1.5,
            "increase_readiness": 80.0,
            "increase_fatigue": 0.25,
            "increase_max_rpe": 8.0,
        },
        "metrics": {
            "test_MAE": onnx_metrics["MAE"],
            "test_RMSE": onnx_metrics["RMSE"],
            "test_R2": onnx_metrics["R2"],
            "level_accuracy": onnx_metrics["level_accuracy"],
            "per_level_MAE": onnx_metrics["per_level_MAE"],
            "onnx_max_abs_diff": round(max_abs_diff, 7),
            "onnx_cpu_latency_ms": latency,
        },
    }
    args.out_manifest.parent.mkdir(parents=True, exist_ok=True)
    args.out_manifest.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")

    export_report = {
        **manifest,
        "native_test_metrics": info["test"],
        "checks": {
            "onnx_ir_le_9": ir_ok,
            "parity_max_diff_lt_1e_3": parity_ok,
            "kpi_passed": kpi_ok,
            "latency_lt_5ms": latency_ok,
        },
        "passed": ir_ok and parity_ok and kpi_ok and latency_ok,
    }
    args.report_dir.mkdir(parents=True, exist_ok=True)
    export_report_path = args.report_dir / "onnx_export_report.json"
    export_report_path.write_text(
        json.dumps(export_report, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    print(json.dumps(export_report, indent=2, ensure_ascii=False))
    print(f"Saved ONNX -> {args.out_onnx} ({size_bytes} bytes, sha256={sha256_hex[:12]}...)")
    print(f"Saved manifest -> {args.out_manifest}")
    return 0 if export_report["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
