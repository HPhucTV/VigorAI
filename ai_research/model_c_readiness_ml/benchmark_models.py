# [OWNER: M4] Benchmark 3 thuat toan AI Model C: XGBoost vs LightGBM vs MLP (T-M4-05, T-M4-12)
"""So sanh XGBoost Regressor vs LightGBM Regressor vs PyTorch MLP tren du lieu Banister v1.1.

Xuat bao cao JSON + 3 bieu do khoa hoc (PNG 150 dpi) vao `ai_research/evaluation_reports/model_c_readiness_ml/`:
  - benchmark_report.json
  - model_comparison.png
  - feature_importance.png
  - pred_vs_actual.png

Chay:
    python benchmark_models.py
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
import time
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import torch
import torch.nn as nn
from sklearn.inspection import permutation_importance
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.preprocessing import StandardScaler
from torch.utils.data import DataLoader, TensorDataset
import xgboost as xgb
import lightgbm as lgb

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from generate_banister_data import FEATURE_NAMES, classify_readiness_level

KPI_MAE_MAX = 4.5
KPI_RMSE_MAX = 6.2
KPI_R2_MIN = 0.88


class ReadinessMLP(nn.Module):
    def __init__(self, in_features: int = 12) -> None:
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(in_features, 128),
            nn.ReLU(),
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.Linear(64, 32),
            nn.ReLU(),
            nn.Linear(32, 1),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.net(x)


def load_splits(
    csv_path: Path,
) -> tuple[dict[str, np.ndarray], dict[str, np.ndarray], dict[str, np.ndarray]]:
    x_buf: dict[str, list[list[float]]] = {"train": [], "val": [], "test": []}
    y_buf: dict[str, list[float]] = {"train": [], "val": [], "test": []}
    lv_buf: dict[str, list[str]] = {"train": [], "val": [], "test": []}

    with csv_path.open("r", encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh)
        for row in reader:
            sp = row["split"]
            if sp not in x_buf:
                continue
            x_buf[sp].append([float(row[name]) for name in FEATURE_NAMES])
            y_buf[sp].append(float(row["readiness_score"]))
            lv_buf[sp].append(str(row["readiness_level"]))

    xs = {k: np.asarray(v, dtype=np.float32) for k, v in x_buf.items()}
    ys = {k: np.asarray(v, dtype=np.float32) for k, v in y_buf.items()}
    lvs = {k: np.asarray(v, dtype=object) for k, v in lv_buf.items()}
    return xs, ys, lvs


def compute_metrics(
    y_true: np.ndarray, y_pred: np.ndarray, levels: np.ndarray | None = None
) -> dict[str, Any]:
    pred_clipped = np.clip(y_pred, 0.0, 100.0)
    mae = float(mean_absolute_error(y_true, pred_clipped))
    rmse = float(np.sqrt(mean_squared_error(y_true, pred_clipped)))
    r2 = float(r2_score(y_true, pred_clipped))
    out: dict[str, Any] = {
        "MAE": round(mae, 4),
        "RMSE": round(rmse, 4),
        "R2": round(r2, 5),
    }
    if levels is not None:
        per_level_mae: dict[str, float] = {}
        for lv in ("READY", "MODERATE", "REST_RECOMMENDED"):
            mask = levels == lv
            if np.any(mask):
                per_level_mae[lv] = round(
                    float(mean_absolute_error(y_true[mask], pred_clipped[mask])), 4
                )
        pred_lv = np.asarray([classify_readiness_level(float(v)) for v in pred_clipped])
        acc = float(np.mean(pred_lv == levels))
        out["per_level_MAE"] = per_level_mae
        out["level_accuracy"] = round(acc, 4)
    return out


def measure_latency_ms(predict_fn, x_samples: np.ndarray, n_runs: int = 200) -> dict[str, float]:
    n = min(n_runs, len(x_samples))
    # Warm-up
    for i in range(min(10, n)):
        predict_fn(x_samples[i : i + 1])
    timings: list[float] = []
    for i in range(n):
        t0 = time.perf_counter()
        predict_fn(x_samples[i : i + 1])
        timings.append((time.perf_counter() - t0) * 1000.0)
    arr = np.asarray(timings, dtype=np.float64)
    return {
        "median_ms": round(float(np.median(arr)), 4),
        "p95_ms": round(float(np.percentile(arr, 95)), 4),
        "mean_ms": round(float(arr.mean()), 4),
    }


def _normalize_importance(values: np.ndarray) -> dict[str, float]:
    clean = np.maximum(0.0, np.asarray(values, dtype=np.float64))
    total = float(clean.sum())
    if total > 0:
        clean = clean / total
    return {name: round(float(v), 5) for name, v in zip(FEATURE_NAMES, clean)}


def train_xgboost(
    xs: dict[str, np.ndarray],
    ys: dict[str, np.ndarray],
    lvs: dict[str, np.ndarray],
    seed: int = 42,
) -> tuple[xgb.XGBRegressor, dict[str, Any], np.ndarray]:
    model = xgb.XGBRegressor(
        n_estimators=600,
        max_depth=6,
        learning_rate=0.05,
        subsample=0.85,
        colsample_bytree=0.85,
        min_child_weight=5,
        reg_lambda=1.5,
        early_stopping_rounds=30,
        random_state=seed,
        n_jobs=-1,
        tree_method="hist",
    )
    t0 = time.perf_counter()
    model.fit(
        xs["train"],
        ys["train"],
        eval_set=[(xs["val"], ys["val"])],
        verbose=False,
    )
    train_s = time.perf_counter() - t0

    val_pred = model.predict(xs["val"])
    test_pred = model.predict(xs["test"])

    gain_scores = model.get_booster().get_score(importance_type="gain")
    gain_vec = np.array(
        [gain_scores.get(f"f{i}", 0.0) for i in range(len(FEATURE_NAMES))],
        dtype=np.float64,
    )
    perm = permutation_importance(
        model,
        xs["test"],
        ys["test"],
        scoring="neg_root_mean_squared_error",
        n_repeats=5,
        random_state=seed,
        n_jobs=1,
    )

    info = {
        "model_key": "xgboost",
        "display_name": "XGBoost Regressor",
        "best_iteration": int(getattr(model, "best_iteration", model.n_estimators)),
        "train_time_s": round(train_s, 2),
        "val": compute_metrics(ys["val"], val_pred, lvs["val"]),
        "test": compute_metrics(ys["test"], test_pred, lvs["test"]),
        "cpu_latency": measure_latency_ms(lambda a: model.predict(a), xs["test"]),
        "feature_importance_gain": _normalize_importance(gain_vec),
        "feature_importance_permutation": _normalize_importance(perm.importances_mean),
    }
    return model, info, test_pred


def train_lightgbm(
    xs: dict[str, np.ndarray],
    ys: dict[str, np.ndarray],
    lvs: dict[str, np.ndarray],
    seed: int = 42,
) -> tuple[lgb.LGBMRegressor, dict[str, Any], np.ndarray]:
    model = lgb.LGBMRegressor(
        n_estimators=700,
        num_leaves=31,
        learning_rate=0.05,
        subsample=0.85,
        subsample_freq=1,
        colsample_bytree=0.85,
        min_child_samples=20,
        reg_lambda=1.5,
        random_state=seed,
        n_jobs=-1,
        verbose=-1,
    )
    t0 = time.perf_counter()
    model.fit(
        xs["train"],
        ys["train"],
        eval_set=[(xs["val"], ys["val"])],
        callbacks=[lgb.early_stopping(30, verbose=False)],
    )
    train_s = time.perf_counter() - t0

    val_pred = model.predict(xs["val"])
    test_pred = model.predict(xs["test"])

    gain_vec = model.booster_.feature_importance(importance_type="gain")
    perm = permutation_importance(
        model,
        xs["test"],
        ys["test"],
        scoring="neg_root_mean_squared_error",
        n_repeats=5,
        random_state=seed,
        n_jobs=1,
    )

    info = {
        "model_key": "lightgbm",
        "display_name": "LightGBM Regressor",
        "best_iteration": int(getattr(model, "best_iteration_", model.n_estimators)),
        "train_time_s": round(train_s, 2),
        "val": compute_metrics(ys["val"], val_pred, lvs["val"]),
        "test": compute_metrics(ys["test"], test_pred, lvs["test"]),
        "cpu_latency": measure_latency_ms(lambda a: model.predict(a), xs["test"]),
        "feature_importance_gain": _normalize_importance(gain_vec),
        "feature_importance_permutation": _normalize_importance(perm.importances_mean),
    }
    return model, info, test_pred


def train_mlp(
    xs: dict[str, np.ndarray],
    ys: dict[str, np.ndarray],
    lvs: dict[str, np.ndarray],
    seed: int = 42,
    epochs: int = 160,
    batch_size: int = 256,
) -> tuple[tuple[ReadinessMLP, StandardScaler], dict[str, Any], np.ndarray]:
    torch.manual_seed(seed)
    np.random.seed(seed)
    torch.set_num_threads(max(1, min(4, torch.get_num_threads())))

    scaler = StandardScaler()
    x_tr_s = scaler.fit_transform(xs["train"]).astype(np.float32)
    x_va_s = scaler.transform(xs["val"]).astype(np.float32)
    x_te_s = scaler.transform(xs["test"]).astype(np.float32)

    ds_tr = TensorDataset(
        torch.from_numpy(x_tr_s),
        torch.from_numpy(ys["train"]).unsqueeze(1),
    )
    loader = DataLoader(ds_tr, batch_size=batch_size, shuffle=True)

    model = ReadinessMLP(in_features=xs["train"].shape[1])
    opt = torch.optim.AdamW(model.parameters(), lr=2e-3, weight_decay=1e-4)
    sched = torch.optim.lr_scheduler.ReduceLROnPlateau(
        opt, mode="min", factor=0.5, patience=8
    )
    loss_fn = nn.MSELoss()

    x_va_t = torch.from_numpy(x_va_s)
    y_va = ys["val"]
    best_rmse = float("inf")
    best_state = {k: v.detach().clone() for k, v in model.state_dict().items()}
    best_epoch = 0

    t0 = time.perf_counter()
    for ep in range(1, epochs + 1):
        model.train()
        for bx, by in loader:
            opt.zero_grad()
            pred = model(bx)
            loss = loss_fn(pred, by)
            loss.backward()
            opt.step()

        model.eval()
        with torch.no_grad():
            va_pred = model(x_va_t).squeeze(1).numpy()
        va_rmse = float(np.sqrt(mean_squared_error(y_va, np.clip(va_pred, 0.0, 100.0))))
        sched.step(va_rmse)
        if va_rmse < best_rmse:
            best_rmse = va_rmse
            best_epoch = ep
            best_state = {k: v.detach().clone() for k, v in model.state_dict().items()}
    train_s = time.perf_counter() - t0

    model.load_state_dict(best_state)
    model.eval()

    def predict_raw(arr: np.ndarray) -> np.ndarray:
        arr_s = scaler.transform(arr).astype(np.float32)
        with torch.no_grad():
            return model(torch.from_numpy(arr_s)).squeeze(1).numpy()

    val_pred = predict_raw(xs["val"])
    test_pred = predict_raw(xs["test"])

    # Manual permutation importance on test set (RMSE increase)
    rng = np.random.default_rng(seed)
    base_rmse = float(np.sqrt(mean_squared_error(ys["test"], np.clip(test_pred, 0.0, 100.0))))
    perm_imp = np.zeros(len(FEATURE_NAMES), dtype=np.float64)
    for idx in range(len(FEATURE_NAMES)):
        deltas = []
        for _ in range(5):
            xp = xs["test"].copy()
            rng.shuffle(xp[:, idx])
            pp = predict_raw(xp)
            rm = float(np.sqrt(mean_squared_error(ys["test"], np.clip(pp, 0.0, 100.0))))
            deltas.append(max(0.0, rm - base_rmse))
        perm_imp[idx] = float(np.mean(deltas))

    info = {
        "model_key": "mlp",
        "display_name": "PyTorch MLP (128-64-32)",
        "best_epoch": best_epoch,
        "train_time_s": round(train_s, 2),
        "val": compute_metrics(ys["val"], val_pred, lvs["val"]),
        "test": compute_metrics(ys["test"], test_pred, lvs["test"]),
        "cpu_latency": measure_latency_ms(predict_raw, xs["test"]),
        "feature_importance_permutation": _normalize_importance(perm_imp),
    }
    return (model, scaler), info, test_pred


def plot_model_comparison(results: list[dict[str, Any]], out_path: Path) -> None:
    names = [r["display_name"].replace(" (128-64-32)", "\n(128-64-32)") for r in results]
    maes = [r["test"]["MAE"] for r in results]
    rmses = [r["test"]["RMSE"] for r in results]
    r2s = [r["test"]["R2"] for r in results]
    colors = ["#2563EB", "#16A34A", "#F59E0B"]

    fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.4), dpi=150)
    fig.suptitle("AI Model C Benchmark (Banister v1.1 Test Set)", fontsize=13, fontweight="bold")

    specs = [
        (axes[0], maes, "Test MAE (thap hon = tot hon)", KPI_MAE_MAX, f"KPI <= {KPI_MAE_MAX}"),
        (axes[1], rmses, "Test RMSE (thap hon = tot hon)", KPI_RMSE_MAX, f"KPI <= {KPI_RMSE_MAX}"),
        (axes[2], r2s, "Test R² (cao hon = tot hon)", KPI_R2_MIN, f"KPI >= {KPI_R2_MIN}"),
    ]
    for ax, vals, title, thr, thr_label in specs:
        bars = ax.bar(names, vals, color=colors[: len(vals)], width=0.58, edgecolor="#1F2937")
        ax.axhline(thr, color="#DC2626", linestyle="--", linewidth=1.4, label=thr_label)
        ax.set_title(title, fontsize=10.5, fontweight="bold")
        ax.grid(axis="y", linestyle=":", alpha=0.6)
        ax.legend(fontsize=8.5, loc="best")
        ymax = max(max(vals), thr) * 1.25 if title.startswith("Test M") or title.startswith("Test R") and "RMSE" in title else 1.05
        if "R²" in title:
            ax.set_ylim(min(min(vals), thr) - 0.08, 1.03)
        else:
            ax.set_ylim(0, ymax)
        for bar, v in zip(bars, vals):
            fmt = f"{v:.4f}" if "R²" in title else f"{v:.3f}"
            ax.text(
                bar.get_x() + bar.get_width() / 2.0,
                bar.get_height(),
                fmt,
                ha="center",
                va="bottom",
                fontsize=9,
                fontweight="bold",
            )
        ax.tick_params(axis="x", labelsize=8.8)

    fig.tight_layout(rect=[0, 0, 1, 0.93])
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=150)
    plt.close(fig)


def plot_feature_importance(best_info: dict[str, Any], out_path: Path) -> None:
    perm_map = best_info["feature_importance_permutation"]
    gain_map = best_info.get("feature_importance_gain")
    order = sorted(FEATURE_NAMES, key=lambda k: perm_map.get(k, 0.0))

    y = np.arange(len(order))
    perm_vals = [perm_map[k] for k in order]

    fig, ax = plt.subplots(figsize=(10.0, 5.8), dpi=150)
    if gain_map:
        gain_vals = [gain_map[k] for k in order]
        ax.barh(y - 0.19, perm_vals, height=0.36, color="#2563EB", label="Permutation Importance (Test)")
        ax.barh(y + 0.19, gain_vals, height=0.36, color="#10B981", label="Tree Gain Importance (Train)")
    else:
        ax.barh(y, perm_vals, height=0.55, color="#2563EB", label="Permutation Importance (Test)")

    ax.set_yticks(y)
    ax.set_yticklabels(order, fontsize=9)
    ax.set_xlabel("Normalized Importance (sum = 1.0)", fontsize=10)
    ax.set_title(
        f"Feature Importance — {best_info['display_name']} (12 Readiness Features)",
        fontsize=12,
        fontweight="bold",
    )
    ax.grid(axis="x", linestyle=":", alpha=0.6)
    ax.legend(loc="lower right", fontsize=9)
    fig.tight_layout()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=150)
    plt.close(fig)


def plot_pred_vs_actual(
    y_true: np.ndarray,
    y_pred: np.ndarray,
    best_info: dict[str, Any],
    out_path: Path,
) -> None:
    pred = np.clip(y_pred, 0.0, 100.0)
    resid = pred - y_true

    fig, axes = plt.subplots(1, 2, figsize=(12.0, 4.9), dpi=150)
    fig.suptitle(
        f"Prediction Diagnostics — {best_info['display_name']} "
        f"(MAE={best_info['test']['MAE']:.3f}, RMSE={best_info['test']['RMSE']:.3f}, "
        f"R²={best_info['test']['R2']:.4f})",
        fontsize=12,
        fontweight="bold",
    )

    ax = axes[0]
    ax.scatter(y_true, pred, s=8, alpha=0.35, color="#2563EB", edgecolors="none")
    ax.plot([0, 100], [0, 100], color="#DC2626", linestyle="--", linewidth=1.4, label="Ideal y = x")
    for thr in (45.0, 75.0):
        ax.axvline(thr, color="#6B7280", linestyle=":", linewidth=0.9)
        ax.axhline(thr, color="#6B7280", linestyle=":", linewidth=0.9)
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.set_xlabel("Actual Readiness Score")
    ax.set_ylabel("Predicted Readiness Score")
    ax.set_title("Predicted vs Actual (Test Set)")
    ax.grid(True, linestyle=":", alpha=0.5)
    ax.legend(fontsize=9)

    ax2 = axes[1]
    ax2.hist(resid, bins=45, color="#10B981", edgecolor="#064E3B", alpha=0.85)
    ax2.axvline(0.0, color="#DC2626", linestyle="--", linewidth=1.3, label="Zero error")
    ax2.axvline(float(resid.mean()), color="#1D4ED8", linestyle="-", linewidth=1.2, label=f"Mean = {resid.mean():.3f}")
    ax2.set_xlabel("Residual (Predicted - Actual)")
    ax2.set_ylabel("Sample Count")
    ax2.set_title("Residual Distribution")
    ax2.grid(axis="y", linestyle=":", alpha=0.5)
    ax2.legend(fontsize=9)

    fig.tight_layout(rect=[0, 0, 1, 0.92])
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=150)
    plt.close(fig)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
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
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args(argv)

    if not args.data.is_file():
        print(f"Khong tim thay dataset: {args.data}", file=sys.stderr)
        return 1

    xs, ys, lvs = load_splits(args.data)
    print(
        f"Loaded {args.data.name}: "
        f"train={len(ys['train'])}, val={len(ys['val'])}, test={len(ys['test'])}"
    )

    _, xgb_info, xgb_pred = train_xgboost(xs, ys, lvs, seed=args.seed)
    print(f"[XGBoost]  val_RMSE={xgb_info['val']['RMSE']:.4f} test_MAE={xgb_info['test']['MAE']:.4f} test_RMSE={xgb_info['test']['RMSE']:.4f} test_R2={xgb_info['test']['R2']:.5f}")

    _, lgb_info, lgb_pred = train_lightgbm(xs, ys, lvs, seed=args.seed)
    print(f"[LightGBM] val_RMSE={lgb_info['val']['RMSE']:.4f} test_MAE={lgb_info['test']['MAE']:.4f} test_RMSE={lgb_info['test']['RMSE']:.4f} test_R2={lgb_info['test']['R2']:.5f}")

    _, mlp_info, mlp_pred = train_mlp(xs, ys, lvs, seed=args.seed)
    print(f"[MLP]      val_RMSE={mlp_info['val']['RMSE']:.4f} test_MAE={mlp_info['test']['MAE']:.4f} test_RMSE={mlp_info['test']['RMSE']:.4f} test_R2={mlp_info['test']['R2']:.5f}")

    all_infos = [xgb_info, lgb_info, mlp_info]
    preds_by_key = {
        "xgboost": xgb_pred,
        "lightgbm": lgb_pred,
        "mlp": mlp_pred,
    }
    best_info = min(all_infos, key=lambda r: (r["val"]["RMSE"], r["val"]["MAE"]))
    best_key = best_info["model_key"]

    kpi_pass = (
        best_info["test"]["MAE"] <= KPI_MAE_MAX
        and best_info["test"]["RMSE"] <= KPI_RMSE_MAX
        and best_info["test"]["R2"] >= KPI_R2_MIN
    )

    args.report_dir.mkdir(parents=True, exist_ok=True)
    plot_model_comparison(all_infos, args.report_dir / "model_comparison.png")
    plot_feature_importance(best_info, args.report_dir / "feature_importance.png")
    plot_pred_vs_actual(ys["test"], preds_by_key[best_key], best_info, args.report_dir / "pred_vs_actual.png")

    report = {
        "dataset": str(args.data.name),
        "seed": args.seed,
        "splits": {k: int(len(v)) for k, v in ys.items()},
        "feature_names": list(FEATURE_NAMES),
        "kpi_targets": {"MAE_max": KPI_MAE_MAX, "RMSE_max": KPI_RMSE_MAX, "R2_min": KPI_R2_MIN},
        "best_model": best_key,
        "best_model_display_name": best_info["display_name"],
        "kpi_passed": kpi_pass,
        "models": all_infos,
    }
    report_path = args.report_dir / "benchmark_report.json"
    report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Winner: {best_info['display_name']} | KPI PASS: {kpi_pass}")
    print(f"Saved report -> {report_path}")
    return 0 if kpi_pass else 1


if __name__ == "__main__":
    sys.exit(main())
