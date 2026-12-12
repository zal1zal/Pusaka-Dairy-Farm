"""Time-series sales & order forecasting pipeline for Pusaka Dairy Farm.

Supports flexible `status_pesanan` ('dibayar', 'dibuat', 'siap_dikirim') and
both forecast targets ('penjualan_idr', 'pesanan') with a 7-day horizon using
lightweight scikit-learn / SciPy models safe for low-memory environments.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, List, Optional, Tuple
import json

import joblib
import numpy as np
import pandas as pd
from scipy.optimize import minimize
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import HuberRegressor, Ridge
from sklearn.metrics import mean_absolute_error, root_mean_squared_error
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler


VALID_STATUSES: Tuple[str, ...] = ("dibayar", "dibuat", "siap_dikirim")
VALID_TARGETS: Tuple[str, ...] = ("penjualan_idr", "pesanan")
REQUIRED_COLUMNS: Tuple[str, ...] = ("tanggal", "status_pesanan", "penjualan_idr", "pesanan")


class SalesDataValidationError(ValueError):
    """Raised when uploaded/input sales data fails schema or quality checks."""


def compute_smape(y_true: Iterable[float], y_pred: Iterable[float]) -> float:
    """Compute symmetric MAPE (%) safely when zeros appear in y_true."""
    yt = np.asarray(list(y_true), dtype=float)
    yp = np.asarray(list(y_pred), dtype=float)
    denom = np.abs(yt) + np.abs(yp)
    mask = denom > 0
    out = np.zeros_like(yt, dtype=float)
    out[mask] = 200.0 * np.abs(yp[mask] - yt[mask]) / denom[mask]
    return float(np.mean(out)) if len(out) > 0 else 0.0


def compute_wmape(y_true: Iterable[float], y_pred: Iterable[float]) -> float:
    """Compute weighted MAPE (%) = sum(|y - yhat|) / sum(|y|) * 100."""
    yt = np.asarray(list(y_true), dtype=float)
    yp = np.asarray(list(y_pred), dtype=float)
    total = float(np.sum(np.abs(yt)))
    if total <= 0:
        return 0.0
    return float(100.0 * np.sum(np.abs(yt - yp)) / total)


def validate_and_prepare_dataframe(
    df: pd.DataFrame,
    status_pesanan: str = "dibayar",
    exclude_incomplete: bool = True,
) -> pd.DataFrame:
    """Validate raw sales dataframe and return sorted daily series for one status."""
    if df is None or df.empty:
        raise SalesDataValidationError("Dataset penjualan kosong (0 baris).")

    missing = [col for col in REQUIRED_COLUMNS if col not in df.columns]
    if missing:
        raise SalesDataValidationError(
            f"Kolom wajib tidak ditemukan: {', '.join(missing)}."
        )

    if status_pesanan not in VALID_STATUSES:
        raise SalesDataValidationError(
            f"status_pesanan '{status_pesanan}' tidak valid. Pilih salah satu: {', '.join(VALID_STATUSES)}."
        )

    work = df.copy()
    parsed_dates = pd.to_datetime(work["tanggal"], errors="coerce", format="mixed")
    if parsed_dates.isna().any():
        bad_vals = work.loc[parsed_dates.isna(), "tanggal"].astype(str).unique()[:3]
        raise SalesDataValidationError(
            f"Format tanggal tidak valid pada nilai: {', '.join(bad_vals)}. Gunakan YYYY-MM-DD."
        )
    work["tanggal"] = parsed_dates

    for col in VALID_TARGETS:
        work[col] = pd.to_numeric(work[col], errors="coerce")
        if work[col].isna().any():
            raise SalesDataValidationError(f"Kolom '{col}' mengandung nilai non-numerik/kosong.")
        if (work[col] < 0).any():
            raise SalesDataValidationError(f"Kolom '{col}' tidak boleh bernilai negatif.")

    sub = work[work["status_pesanan"].astype(str).str.strip() == status_pesanan].copy()
    if sub.empty:
        raise SalesDataValidationError(
            f"Tidak ada baris untuk status_pesanan='{status_pesanan}'."
        )

    if exclude_incomplete and "hari_tidak_lengkap" in sub.columns:
        incomplete_mask = sub["hari_tidak_lengkap"].astype(str).str.lower().isin(["true", "1", "yes"])
        sub = sub[~incomplete_mask].copy()

    sub = (
        sub.sort_values("tanggal")
        .drop_duplicates(subset=["tanggal"], keep="last")
        .reset_index(drop=True)
    )
    if len(sub) < 7:
        raise SalesDataValidationError(
            f"Minimal diperlukan 7 hari data lengkap untuk forecasting (tersedia: {len(sub)} hari)."
        )
    return sub


def _calendar_features(dates: pd.Series) -> np.ndarray:
    """Build leakage-free cyclical calendar features from timestamps."""
    dow = dates.dt.dayofweek.values.astype(float)
    is_wknd = (dow >= 5).astype(float)
    return np.column_stack(
        [
            is_wknd,
            np.sin(2.0 * np.pi * dow / 7.0),
            np.cos(2.0 * np.pi * dow / 7.0),
            np.sin(4.0 * np.pi * dow / 7.0),
            np.cos(4.0 * np.pi * dow / 7.0),
        ]
    )


def _lag_calendar_row(history: List[float], dt: pd.Timestamp) -> np.ndarray:
    """Build single-step feature vector using calendar + recursive lags."""
    dow = float(dt.dayofweek)
    is_wknd = 1.0 if dow >= 5 else 0.0
    lag_1 = float(history[-1])
    lag_7 = float(history[-7]) if len(history) >= 7 else float(np.mean(history))
    rolling_mean_7 = float(np.mean(history[-7:]))
    return np.array(
        [
            is_wknd,
            np.sin(2.0 * np.pi * dow / 7.0),
            np.cos(2.0 * np.pi * dow / 7.0),
            lag_1,
            lag_7,
            rolling_mean_7,
        ],
        dtype=float,
    )


def _predict_ma7(train_df: pd.DataFrame, target_col: str, horizon: int) -> np.ndarray:
    val = max(0.0, float(train_df[target_col].iloc[-7:].mean()))
    return np.full(horizon, val, dtype=float)


def _predict_snaive7(train_df: pd.DataFrame, target_col: str, horizon: int) -> np.ndarray:
    last7 = train_df[target_col].iloc[-7:].values.astype(float)
    return np.array([max(0.0, float(last7[i % len(last7)])) for i in range(horizon)], dtype=float)


def _predict_ses(train_df: pd.DataFrame, target_col: str, horizon: int) -> np.ndarray:
    y = train_df[target_col].values.astype(float)

    def _loss(params: np.ndarray) -> float:
        alpha = float(params[0])
        level = y[0]
        sse = 0.0
        for t in range(1, len(y)):
            sse += (y[t] - level) ** 2
            level = alpha * y[t] + (1.0 - alpha) * level
        return sse

    res = minimize(_loss, [0.3], bounds=[(0.05, 0.95)], method="L-BFGS-B")
    alpha = float(res.x[0])
    level = y[0]
    for t in range(1, len(y)):
        level = alpha * y[t] + (1.0 - alpha) * level
    return np.full(horizon, max(0.0, float(level)), dtype=float)


def _predict_damped_holt(train_df: pd.DataFrame, target_col: str, horizon: int) -> np.ndarray:
    y = train_df[target_col].values.astype(float)
    init_trend = float(y[1] - y[0]) if len(y) > 1 else 0.0

    def _loss(params: np.ndarray) -> float:
        alpha, beta, phi = float(params[0]), float(params[1]), float(params[2])
        level = y[0]
        trend = init_trend
        sse = 0.0
        for t in range(1, len(y)):
            yhat = level + phi * trend
            sse += (y[t] - yhat) ** 2
            prev_level = level
            level = alpha * y[t] + (1.0 - alpha) * (level + phi * trend)
            trend = beta * (level - prev_level) + (1.0 - beta) * phi * trend
        return sse

    res = minimize(
        _loss,
        [0.3, 0.1, 0.85],
        bounds=[(0.05, 0.9), (0.01, 0.5), (0.6, 0.98)],
        method="L-BFGS-B",
    )
    alpha, beta, phi = float(res.x[0]), float(res.x[1]), float(res.x[2])
    level = y[0]
    trend = init_trend
    for t in range(1, len(y)):
        prev_level = level
        level = alpha * y[t] + (1.0 - alpha) * (level + phi * trend)
        trend = beta * (level - prev_level) + (1.0 - beta) * phi * trend

    preds = []
    phi_sum = 0.0
    for h in range(1, horizon + 1):
        phi_sum += phi**h
        preds.append(max(0.0, float(level + phi_sum * trend)))
    return np.array(preds, dtype=float)


def _fit_calendar_model(train_df: pd.DataFrame, target_col: str, kind: str) -> Any:
    x_tr = _calendar_features(train_df["tanggal"])
    y_tr = train_df[target_col].values.astype(float)
    if kind == "ridge":
        est = Ridge(alpha=5.0)
    elif kind == "huber":
        est = HuberRegressor(alpha=1.0, max_iter=500)
    else:
        raise ValueError(f"Unknown calendar model kind: {kind}")
    pipe = make_pipeline(StandardScaler(), est)
    pipe.fit(x_tr, y_tr)
    return pipe


def _predict_calendar_model(model: Any, last_date: pd.Timestamp, horizon: int) -> np.ndarray:
    fut_dates = pd.Series(pd.date_range(last_date + pd.Timedelta(days=1), periods=horizon, freq="D"))
    x_fut = _calendar_features(fut_dates)
    return np.maximum(0.0, model.predict(x_fut).astype(float))


def _fit_recursive_lag_model(train_df: pd.DataFrame, target_col: str, kind: str) -> Any:
    y_vals = train_df[target_col].values.astype(float).tolist()
    dates = train_df["tanggal"].tolist()
    start_idx = min(7, max(1, len(y_vals) - 3))
    x_rows, y_rows = [], []
    for i in range(start_idx, len(y_vals)):
        x_rows.append(_lag_calendar_row(y_vals[:i], dates[i]))
        y_rows.append(y_vals[i])

    x_tr = np.asarray(x_rows, dtype=float)
    y_tr = np.asarray(y_rows, dtype=float)

    if kind == "ridge":
        model = make_pipeline(StandardScaler(), Ridge(alpha=10.0))
    elif kind == "rf":
        model = RandomForestRegressor(
            n_estimators=100, max_depth=3, min_samples_leaf=2, random_state=42
        )
    elif kind == "gbr":
        model = GradientBoostingRegressor(
            n_estimators=50, max_depth=2, learning_rate=0.05, min_samples_leaf=3, random_state=42
        )
    else:
        raise ValueError(f"Unknown recursive model kind: {kind}")

    model.fit(x_tr, y_tr)
    return model


def _predict_recursive_lag_model(
    model: Any, history_values: List[float], last_date: pd.Timestamp, horizon: int
) -> np.ndarray:
    hist = list(history_values)
    preds = []
    for h in range(1, horizon + 1):
        fut_dt = last_date + pd.Timedelta(days=h)
        x_f = _lag_calendar_row(hist, fut_dt).reshape(1, -1)
        yhat = max(0.0, float(model.predict(x_f)[0]))
        preds.append(yhat)
        hist.append(yhat)
    return np.array(preds, dtype=float)


CANDIDATE_FIT_PREDICT: Dict[str, Callable[[pd.DataFrame, str, int], np.ndarray]] = {
    "MA7_Baseline": _predict_ma7,
    "SeasonalNaive7": _predict_snaive7,
    "SES": _predict_ses,
    "DampedHolt": _predict_damped_holt,
    "Cal_Ridge": lambda tr, col, h: _predict_calendar_model(
        _fit_calendar_model(tr, col, "ridge"), tr["tanggal"].iloc[-1], h
    ),
    "Cal_Huber": lambda tr, col, h: _predict_calendar_model(
        _fit_calendar_model(tr, col, "huber"), tr["tanggal"].iloc[-1], h
    ),
    "LagCal_Ridge": lambda tr, col, h: _predict_recursive_lag_model(
        _fit_recursive_lag_model(tr, col, "ridge"),
        tr[col].values.astype(float).tolist(),
        tr["tanggal"].iloc[-1],
        h,
    ),
    "LagCal_RF": lambda tr, col, h: _predict_recursive_lag_model(
        _fit_recursive_lag_model(tr, col, "rf"),
        tr[col].values.astype(float).tolist(),
        tr["tanggal"].iloc[-1],
        h,
    ),
    "LagCal_GBR": lambda tr, col, h: _predict_recursive_lag_model(
        _fit_recursive_lag_model(tr, col, "gbr"),
        tr[col].values.astype(float).tolist(),
        tr["tanggal"].iloc[-1],
        h,
    ),
}


@dataclass
class FittedSeriesModel:
    """Stores a fitted model artifact and evaluation summary for one (status, target)."""

    status_pesanan: str
    target: str
    model_name: str
    horizon: int
    train_start: str
    train_end: str
    n_train: int
    residual_std: float
    cv_metrics: Dict[str, float]
    holdout_metrics: Dict[str, float]
    benchmark_table: List[Dict[str, Any]]
    estimator: Any = None
    history_tail: List[float] = field(default_factory=list)
    last_date: str = ""

    def predict(self, horizon: Optional[int] = None, df_history: Optional[pd.DataFrame] = None) -> pd.DataFrame:
        """Forecast next `horizon` days starting after the latest valid historical date."""
        h = horizon or self.horizon
        if df_history is not None:
            sub = validate_and_prepare_dataframe(df_history, self.status_pesanan)
            hist_vals = sub[self.target].values.astype(float).tolist()
            last_dt = sub["tanggal"].iloc[-1]
        else:
            sub = None
            hist_vals = list(self.history_tail)
            last_dt = pd.Timestamp(self.last_date)

        if self.model_name in ("LagCal_Ridge", "LagCal_RF", "LagCal_GBR"):
            preds = _predict_recursive_lag_model(self.estimator, hist_vals, last_dt, h)
        elif self.model_name in ("Cal_Ridge", "Cal_Huber"):
            preds = _predict_calendar_model(self.estimator, last_dt, h)
        elif self.model_name == "MA7_Baseline":
            preds = np.full(h, max(0.0, float(np.mean(hist_vals[-7:]))), dtype=float)
        elif self.model_name == "SeasonalNaive7":
            tail7 = hist_vals[-7:]
            preds = np.array([max(0.0, float(tail7[i % len(tail7)])) for i in range(h)], dtype=float)
        elif self.model_name in ("SES", "DampedHolt"):
            if sub is None:
                # Reconstruct minimal dataframe from history_tail for smoothing
                dates = pd.date_range(end=last_dt, periods=len(hist_vals), freq="D")
                sub = pd.DataFrame({"tanggal": dates, self.target: hist_vals})
            preds = CANDIDATE_FIT_PREDICT[self.model_name](sub, self.target, h)
        else:
            raise ValueError(f"Unsupported fitted model: {self.model_name}")

        # 80% normal-approx interval (z = 1.2816) scaled gently with horizon sqrt(h)
        z = 1.2816
        fut_dates = pd.date_range(last_dt + pd.Timedelta(days=1), periods=h, freq="D")
        day_names_id = {
            0: "Senin",
            1: "Selasa",
            2: "Rabu",
            3: "Kamis",
            4: "Jumat",
            5: "Sabtu",
            6: "Minggu",
        }
        rows = []
        for step, (dt, yhat) in enumerate(zip(fut_dates, preds), start=1):
            half_width = z * self.residual_std * np.sqrt(1.0 + 0.05 * (step - 1))
            val = float(round(yhat)) if self.target == "penjualan_idr" else float(round(yhat, 2))
            lower = float(max(0.0, round(yhat - half_width))) if self.target == "penjualan_idr" else float(max(0.0, round(yhat - half_width, 2)))
            upper = float(round(yhat + half_width)) if self.target == "penjualan_idr" else float(round(yhat + half_width, 2))
            rows.append(
                {
                    "tanggal": dt.strftime("%Y-%m-%d"),
                    "hari": day_names_id[int(dt.dayofweek)],
                    "is_weekend": bool(dt.dayofweek >= 5),
                    "status_pesanan": self.status_pesanan,
                    "target": self.target,
                    "predicted_value": val,
                    "lower_80": lower,
                    "upper_80": upper,
                    "model_name": self.model_name,
                }
            )
        return pd.DataFrame(rows)


def evaluate_candidates_chronological(
    sub: pd.DataFrame,
    target_col: str,
    horizon: int = 7,
    candidates: Optional[Iterable[str]] = None,
) -> Tuple[pd.DataFrame, Dict[str, float]]:
    """Run rolling-origin expanding-window CV and last-horizon holdout split."""
    n = len(sub)
    if n < 14:
        # Insufficient length for multi-fold CV; fallback to simple last-split or MA7
        cutoffs = [max(7, n - min(horizon, max(1, n // 3)))]
    else:
        max_cutoff = n - horizon
        min_cutoff = max(12, max_cutoff - 7)
        step = max(1, (max_cutoff - min_cutoff) // 2) if max_cutoff > min_cutoff else 1
        cutoffs = sorted(set(range(min_cutoff, max_cutoff + 1, step)))
        if max_cutoff not in cutoffs:
            cutoffs.append(max_cutoff)

    hold_cutoff = cutoffs[-1]
    model_names = list(candidates) if candidates is not None else list(CANDIDATE_FIT_PREDICT.keys())

    records: List[Dict[str, Any]] = []
    residuals_by_model: Dict[str, float] = {}

    for name in model_names:
        fn = CANDIDATE_FIT_PREDICT[name]
        cv_true: List[float] = []
        cv_pred: List[float] = []
        hold_true: List[float] = []
        hold_pred: List[float] = []

        for c in cutoffs:
            tr = sub.iloc[:c].copy()
            te = sub.iloc[c : c + horizon].copy()
            if te.empty:
                continue
            preds = fn(tr, target_col, len(te))
            yt = te[target_col].values.astype(float)
            cv_true.extend(yt.tolist())
            cv_pred.extend(preds.tolist())
            if c == hold_cutoff:
                hold_true = yt.tolist()
                hold_pred = preds.tolist()

        errs = np.asarray(cv_true, dtype=float) - np.asarray(cv_pred, dtype=float)
        res_std = float(np.std(errs, ddof=1)) if len(errs) > 1 else float(np.abs(errs).mean())
        residuals_by_model[name] = res_std

        records.append(
            {
                "model": name,
                "cv_mae": float(mean_absolute_error(cv_true, cv_pred)),
                "cv_rmse": float(root_mean_squared_error(cv_true, cv_pred)),
                "cv_wmape_pct": compute_wmape(cv_true, cv_pred),
                "cv_smape_pct": compute_smape(cv_true, cv_pred),
                "holdout_mae": float(mean_absolute_error(hold_true, hold_pred)) if hold_true else 0.0,
                "holdout_rmse": float(root_mean_squared_error(hold_true, hold_pred)) if hold_true else 0.0,
                "holdout_wmape_pct": compute_wmape(hold_true, hold_pred) if hold_true else 0.0,
            }
        )

    bench_df = pd.DataFrame(records).sort_values(["cv_mae", "cv_rmse"]).reset_index(drop=True)
    return bench_df, residuals_by_model


class SalesForecastBundle:
    """Multi-status, multi-target 7-day sales forecasting bundle."""

    def __init__(
        self,
        horizon: int = 7,
        statuses: Tuple[str, ...] = VALID_STATUSES,
        targets: Tuple[str, ...] = VALID_TARGETS,
        candidate_pool: Optional[Tuple[str, ...]] = None,
    ) -> None:
        self.horizon = horizon
        self.statuses = statuses
        self.targets = targets
        # Candidate pool keeps all benchmarked models; tree models can also participate
        self.candidate_pool = candidate_pool or tuple(CANDIDATE_FIT_PREDICT.keys())
        self.models: Dict[Tuple[str, str], FittedSeriesModel] = {}

    def fit(
        self,
        df: pd.DataFrame,
        fixed_model: Optional[str] = None,
        exclude_incomplete: bool = True,
    ) -> "SalesForecastBundle":
        """Benchmark candidates and fit final model on full valid series per (status, target)."""
        self.models.clear()
        for status in self.statuses:
            sub = validate_and_prepare_dataframe(
                df, status_pesanan=status, exclude_incomplete=exclude_incomplete
            )
            for target in self.targets:
                bench_df, res_stds = evaluate_candidates_chronological(
                    sub, target_col=target, horizon=self.horizon, candidates=self.candidate_pool
                )
                chosen = fixed_model or str(bench_df.iloc[0]["model"])
                chosen_row = bench_df[bench_df["model"] == chosen].iloc[0]

                estimator = None
                if chosen in ("LagCal_Ridge", "LagCal_RF", "LagCal_GBR"):
                    kind = {"LagCal_Ridge": "ridge", "LagCal_RF": "rf", "LagCal_GBR": "gbr"}[chosen]
                    estimator = _fit_recursive_lag_model(sub, target, kind)
                elif chosen in ("Cal_Ridge", "Cal_Huber"):
                    kind = {"Cal_Ridge": "ridge", "Cal_Huber": "huber"}[chosen]
                    estimator = _fit_calendar_model(sub, target, kind)

                self.models[(status, target)] = FittedSeriesModel(
                    status_pesanan=status,
                    target=target,
                    model_name=chosen,
                    horizon=self.horizon,
                    train_start=sub["tanggal"].min().strftime("%Y-%m-%d"),
                    train_end=sub["tanggal"].max().strftime("%Y-%m-%d"),
                    n_train=len(sub),
                    residual_std=res_stds[chosen],
                    cv_metrics={
                        "mae": round(float(chosen_row["cv_mae"]), 4),
                        "rmse": round(float(chosen_row["cv_rmse"]), 4),
                        "wmape_pct": round(float(chosen_row["cv_wmape_pct"]), 4),
                        "smape_pct": round(float(chosen_row["cv_smape_pct"]), 4),
                    },
                    holdout_metrics={
                        "mae": round(float(chosen_row["holdout_mae"]), 4),
                        "rmse": round(float(chosen_row["holdout_rmse"]), 4),
                        "wmape_pct": round(float(chosen_row["holdout_wmape_pct"]), 4),
                    },
                    benchmark_table=bench_df.round(4).to_dict(orient="records"),
                    estimator=estimator,
                    history_tail=sub[target].values.astype(float).tolist(),
                    last_date=sub["tanggal"].max().strftime("%Y-%m-%d"),
                )
        return self

    def predict(
        self,
        status_pesanan: str = "dibayar",
        target: str = "penjualan_idr",
        horizon: Optional[int] = None,
        df_history: Optional[pd.DataFrame] = None,
    ) -> pd.DataFrame:
        key = (status_pesanan, target)
        if key not in self.models:
            raise KeyError(f"Model untuk {key} belum dilatih.")
        return self.models[key].predict(horizon=horizon, df_history=df_history)

    def predict_all(
        self,
        horizon: Optional[int] = None,
        df_history: Optional[pd.DataFrame] = None,
    ) -> pd.DataFrame:
        frames = [
            model.predict(horizon=horizon, df_history=df_history)
            for model in self.models.values()
        ]
        return pd.concat(frames, ignore_index=True)

    def metadata_dict(self) -> Dict[str, Any]:
        return {
            "horizon_days": self.horizon,
            "statuses": list(self.statuses),
            "targets": list(self.targets),
            "models": {
                f"{st}__{tgt}": {
                    "model_name": m.model_name,
                    "train_start": m.train_start,
                    "train_end": m.train_end,
                    "n_train": m.n_train,
                    "residual_std": round(m.residual_std, 4),
                    "cv_metrics": m.cv_metrics,
                    "holdout_metrics": m.holdout_metrics,
                    "benchmark_table": m.benchmark_table,
                }
                for (st, tgt), m in self.models.items()
            },
        }

    def save(self, model_path: Path | str, metadata_path: Optional[Path | str] = None) -> None:
        m_path = Path(model_path)
        m_path.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump(self, m_path)
        if metadata_path is not None:
            meta_path = Path(metadata_path)
            meta_path.parent.mkdir(parents=True, exist_ok=True)
            meta_path.write_text(json.dumps(self.metadata_dict(), indent=2), encoding="utf-8")

    @classmethod
    def load(cls, model_path: Path | str) -> "SalesForecastBundle":
        return joblib.load(Path(model_path))
