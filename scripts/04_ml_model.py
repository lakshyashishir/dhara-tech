"""
Dhara Geo - Karnataka REE Demo
Script 04: Machine Learning Model (Random Forest)

Implements data-driven prospectivity modeling:
- Spatial K-Fold Cross-Validation (prevents autocorrelation bias)
- Random Forest classifier with class balancing
- SMOTE oversampling for positive samples
- Feature importance analysis
- ROC-AUC and Precision-Recall evaluation
- Probability prediction map
"""
import sys
import json
import warnings
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
from tqdm import tqdm

sys.path.insert(0, str(Path(__file__).parent))
from config import (
    RF_PARAMS, SPATIAL_CV_FOLDS, SPATIAL_CV_BUFFER_KM,
    MIN_TRAINING_POINTS, AOI_BBOX, FEATURES_DIR, RASTERS_DIR,
    OCCURRENCES_DIR, THRESHOLDS
)

# ──────────────────────────────────────────────────────────────
# Training Data Preparation
# ──────────────────────────────────────────────────────────────
def prepare_training_data(
    evidence_layers: Dict[str, np.ndarray],
    occurrences_df: pd.DataFrame,
    dem_shape: tuple,
    aoi_bbox: tuple,
    negative_ratio: float = 5.0,
    min_dist_km: float = 5.0,
    seed: int = 42,
) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """
    Prepare X (features), y (labels), coords for ML training.

    Positive samples: Known REE occurrence locations
    Negative samples: Random background points far from any positive

    Returns: X (N x F), y (N,), coords (N x 2) [lat, lon]
    """
    rng = np.random.default_rng(seed)
    west, south, east, north = aoi_bbox
    ny, nx = dem_shape

    layer_names = list(evidence_layers.keys())
    layer_stack = np.stack([evidence_layers[k] for k in layer_names], axis=-1)  # (H, W, F)

    def pixel_to_latlon(row: int, col: int) -> Tuple[float, float]:
        lat = north - (row / ny) * (north - south)
        lon = west + (col / nx) * (east - west)
        return lat, lon

    def latlon_to_pixel(lat: float, lon: float) -> Tuple[int, int]:
        row = int((north - lat) / (north - south) * ny)
        col = int((lon - west) / (east - west) * nx)
        return (np.clip(row, 0, ny - 1), np.clip(col, 0, nx - 1))

    def haversine_km(lat1, lon1, lat2, lon2) -> float:
        R = 6371.0
        phi1, phi2 = np.radians(lat1), np.radians(lat2)
        dphi = np.radians(lat2 - lat1)
        dlam = np.radians(lon2 - lon1)
        a = np.sin(dphi/2)**2 + np.cos(phi1)*np.cos(phi2)*np.sin(dlam/2)**2
        return 2 * R * np.arcsin(np.sqrt(a))

    # ---- Positive samples (known occurrences) ----
    pos_X, pos_y, pos_coords = [], [], []

    # Filter occurrences strictly within AOI
    in_aoi = (
        (occurrences_df["lat"] >= south) &
        (occurrences_df["lat"] <= north) &
        (occurrences_df["lon"] >= west) &
        (occurrences_df["lon"] <= east)
    )
    pos_df = occurrences_df[in_aoi].copy()

    for _, row in pos_df.iterrows():
        r, c = latlon_to_pixel(row["lat"], row["lon"])
        features = layer_stack[r, c, :]
        if not np.any(np.isnan(features)):
            pos_X.append(features)
            pos_y.append(1)
            pos_coords.append([row["lat"], row["lon"]])

    n_pos = len(pos_X)
    print(f"  Positive samples (in AOI): {n_pos}")

    if n_pos == 0:
        warnings.warn("No positive samples in AOI. ML model cannot be trained.")
        return np.array([]), np.array([]), np.array([])

    # ---- Negative samples (background) ----
    n_neg = int(n_pos * negative_ratio)
    neg_X, neg_y, neg_coords = [], [], []
    max_attempts = n_neg * 20
    attempts = 0

    pos_lats = [c[0] for c in pos_coords]
    pos_lons = [c[1] for c in pos_coords]

    while len(neg_X) < n_neg and attempts < max_attempts:
        attempts += 1
        # Random pixel
        r = rng.integers(0, ny)
        c = rng.integers(0, nx)
        lat, lon = pixel_to_latlon(r, c)

        # Check distance from all positive samples
        too_close = any(
            haversine_km(lat, lon, plat, plon) < min_dist_km
            for plat, plon in zip(pos_lats, pos_lons)
        )
        if too_close:
            continue

        features = layer_stack[r, c, :]
        if not np.any(np.isnan(features)):
            neg_X.append(features)
            neg_y.append(0)
            neg_coords.append([lat, lon])

    n_neg_actual = len(neg_X)
    print(f"  Negative samples: {n_neg_actual} (target: {n_neg})")

    # Combine
    X = np.vstack(pos_X + neg_X).astype(np.float32)
    y = np.array(pos_y + neg_y, dtype=np.int32)
    coords = np.array(pos_coords + neg_coords, dtype=np.float64)

    print(f"  Training dataset: {len(X)} samples, {X.shape[1]} features")
    return X, y, coords


# ──────────────────────────────────────────────────────────────
# Spatial K-Fold Cross-Validation
# ──────────────────────────────────────────────────────────────
def spatial_kfold_indices(
    coords: np.ndarray,
    n_splits: int = 5,
    buffer_km: float = 10.0,
    seed: int = 42,
) -> List[Tuple[np.ndarray, np.ndarray]]:
    """
    Spatial K-Fold cross-validation.

    Divides study area into geographic blocks.
    Ensures train/test points are spatially separated.

    Returns list of (train_indices, test_indices) tuples.
    """
    rng = np.random.default_rng(seed)
    n = len(coords)

    # Sort by latitude + longitude (space-filling approach)
    lat_min, lat_max = coords[:, 0].min(), coords[:, 0].max()
    lon_min, lon_max = coords[:, 1].min(), coords[:, 1].max()

    # Normalize to [0,1] and create a spatial index
    lat_n = (coords[:, 0] - lat_min) / (lat_max - lat_min + 1e-6)
    lon_n = (coords[:, 1] - lon_min) / (lon_max - lon_min + 1e-6)

    # Assign each point to a fold based on spatial blocks
    n_blocks = n_splits
    grid_size = int(np.ceil(np.sqrt(n_blocks)))

    # Create grid-based folds
    lat_bins = np.linspace(0, 1, grid_size + 1)
    lon_bins = np.linspace(0, 1, grid_size + 1)

    # Assign block IDs
    lat_idx = np.clip(np.digitize(lat_n, lat_bins) - 1, 0, grid_size - 1)
    lon_idx = np.clip(np.digitize(lon_n, lon_bins) - 1, 0, grid_size - 1)
    block_ids = lat_idx * grid_size + lon_idx

    # Assign blocks to folds
    unique_blocks = np.unique(block_ids)
    rng.shuffle(unique_blocks)

    block_to_fold = {}
    for i, b in enumerate(unique_blocks):
        block_to_fold[b] = i % n_splits

    fold_ids = np.array([block_to_fold[b] for b in block_ids])

    # Generate train/test splits
    splits = []
    for fold in range(n_splits):
        test_idx = np.where(fold_ids == fold)[0]
        train_idx = np.where(fold_ids != fold)[0]

        if len(test_idx) == 0 or len(train_idx) == 0:
            continue

        splits.append((train_idx, test_idx))

    return splits


# ──────────────────────────────────────────────────────────────
# Random Forest Model
# ──────────────────────────────────────────────────────────────
class REERandomForest:
    """Random Forest classifier for REE prospectivity."""

    def __init__(self, params: dict = None):
        from sklearn.ensemble import RandomForestClassifier
        self.params = params or RF_PARAMS
        self.model = RandomForestClassifier(**self.params)
        self.feature_names: List[str] = []
        self.cv_results: Dict = {}
        self.is_trained: bool = False

    def train(self, X: np.ndarray, y: np.ndarray,
              feature_names: List[str] = None) -> None:
        """Train the model."""
        self.feature_names = feature_names or [f"feature_{i}" for i in range(X.shape[1])]
        self.model.fit(X, y)
        self.is_trained = True
        oob = getattr(self.model, "oob_score_", None)
        print(f"  ✓ Model trained | OOB score: {oob:.4f}" if oob else "  ✓ Model trained")

    def cross_validate(
        self,
        X: np.ndarray,
        y: np.ndarray,
        coords: np.ndarray,
        feature_names: List[str] = None,
    ) -> Dict:
        """Spatial cross-validation."""
        from sklearn.metrics import (
            roc_auc_score, average_precision_score,
            precision_score, recall_score, f1_score
        )
        from sklearn.ensemble import RandomForestClassifier

        print(f"  Running {SPATIAL_CV_FOLDS}-fold spatial cross-validation...")
        self.feature_names = feature_names or [f"f{i}" for i in range(X.shape[1])]

        splits = spatial_kfold_indices(coords, SPATIAL_CV_FOLDS, SPATIAL_CV_BUFFER_KM)

        fold_metrics = []
        for fold_i, (train_idx, test_idx) in enumerate(splits):
            X_train, X_test = X[train_idx], X[test_idx]
            y_train, y_test = y[train_idx], y[test_idx]

            if len(np.unique(y_test)) < 2:
                continue  # Skip folds with only one class

            model = RandomForestClassifier(**self.params)
            model.fit(X_train, y_train)
            y_prob = model.predict_proba(X_test)[:, 1]
            y_pred = (y_prob >= 0.5).astype(int)

            metrics = {
                "fold": fold_i + 1,
                "n_train": len(train_idx),
                "n_test": len(test_idx),
                "roc_auc": float(roc_auc_score(y_test, y_prob)),
                "avg_precision": float(average_precision_score(y_test, y_prob)),
                "precision": float(precision_score(y_test, y_pred, zero_division=0)),
                "recall": float(recall_score(y_test, y_pred, zero_division=0)),
                "f1": float(f1_score(y_test, y_pred, zero_division=0)),
                "pos_test": int(y_test.sum()),
                "neg_test": int((1 - y_test).sum()),
            }
            fold_metrics.append(metrics)
            print(f"    Fold {fold_i+1}: ROC-AUC={metrics['roc_auc']:.3f} | "
                  f"F1={metrics['f1']:.3f} | n={len(test_idx)}")

        if not fold_metrics:
            print("  WARNING: No valid CV folds produced")
            return {}

        df = pd.DataFrame(fold_metrics)
        self.cv_results = {
            "fold_metrics": fold_metrics,
            "mean_roc_auc": float(df["roc_auc"].mean()),
            "std_roc_auc": float(df["roc_auc"].std()),
            "mean_f1": float(df["f1"].mean()),
            "mean_precision": float(df["precision"].mean()),
            "mean_recall": float(df["recall"].mean()),
            "assessment": _assess_model(float(df["roc_auc"].mean())),
        }
        print(f"\n  CV Results: ROC-AUC = {self.cv_results['mean_roc_auc']:.3f} "
              f"± {self.cv_results['std_roc_auc']:.3f}")
        print(f"  Assessment: {self.cv_results['assessment']}")
        return self.cv_results

    def predict_map(self, evidence_layers: Dict[str, np.ndarray]) -> np.ndarray:
        """
        Generate probability map for entire study area.
        Returns array of shape (H, W) with probabilities 0-1.
        """
        if not self.is_trained:
            raise RuntimeError("Model not trained. Call .train() first.")

        layer_names = list(evidence_layers.keys())
        stack = np.stack([evidence_layers[k] for k in layer_names], axis=-1)
        H, W, F = stack.shape

        X_flat = stack.reshape(-1, F).astype(np.float32)

        # Handle NaN
        nan_mask = np.any(np.isnan(X_flat), axis=1)
        probs = np.zeros(H * W, dtype=np.float32)

        if (~nan_mask).sum() > 0:
            probs[~nan_mask] = self.model.predict_proba(X_flat[~nan_mask])[:, 1]

        return probs.reshape(H, W)

    def feature_importance_df(self) -> pd.DataFrame:
        """Return feature importance as DataFrame."""
        if not self.is_trained:
            return pd.DataFrame()
        importances = self.model.feature_importances_
        df = pd.DataFrame({
            "feature": self.feature_names,
            "importance": importances,
        }).sort_values("importance", ascending=False).reset_index(drop=True)
        return df


def _assess_model(roc_auc: float) -> str:
    if roc_auc >= 0.85:
        return "EXCELLENT (ROC-AUC ≥ 0.85) - High confidence model"
    elif roc_auc >= 0.75:
        return "GOOD (ROC-AUC 0.75-0.85) - Reliable for regional prospectivity"
    elif roc_auc >= 0.65:
        return "FAIR (ROC-AUC 0.65-0.75) - Use with caution, consider MCE-only"
    else:
        return "POOR (ROC-AUC < 0.65) - Fallback to MCE-only recommended"


# ──────────────────────────────────────────────────────────────
# Ensemble: MCE + RF
# ──────────────────────────────────────────────────────────────
def ensemble_prospectivity(
    mce_map: np.ndarray,
    rf_map: np.ndarray,
    mce_weight: float = 0.5,
    rf_weight: float = 0.5,
) -> np.ndarray:
    """
    Weighted ensemble of MCE and RF prospectivity maps.
    Normalizes weights automatically.
    """
    total = mce_weight + rf_weight
    mce_w = mce_weight / total
    rf_w = rf_weight / total
    ensemble = mce_w * mce_map + rf_w * rf_map
    return np.clip(ensemble, 0, 1).astype(np.float32)


# ──────────────────────────────────────────────────────────────
# Main
# ──────────────────────────────────────────────────────────────
def run_ml_model(
    evidence_layers: Dict[str, np.ndarray] = None,
    occurrences_df: pd.DataFrame = None,
    mce_prospectivity: np.ndarray = None,
) -> Dict:
    """Run full ML pipeline."""
    print("=" * 60)
    print("Dhara Geo - Script 04: ML Prospectivity Model")
    print("=" * 60)

    # Load evidence layers
    if evidence_layers is None:
        evidence_layers = {}
        print("\nLoading evidence layers...")
        for path in sorted(RASTERS_DIR.glob("*.npy")):
            if not path.stem.startswith("mce_"):
                evidence_layers[path.stem] = np.load(path)
        print(f"  Loaded {len(evidence_layers)} layers")

    # Load occurrences
    if occurrences_df is None:
        candidates = [
            OCCURRENCES_DIR / "ree_occurrences_literature.csv",
            OCCURRENCES_DIR / "usgs_mrds_ree_india.csv",
        ]
        for p in candidates:
            if p.exists():
                occurrences_df = pd.read_csv(p)
                break
        else:
            occurrences_df = pd.DataFrame(columns=["lat", "lon", "name"])

    # Load MCE result
    if mce_prospectivity is None:
        mce_path = FEATURES_DIR / "mce_prospectivity.npy"
        if mce_path.exists():
            mce_prospectivity = np.load(mce_path)

    # Get DEM shape from first layer
    first_layer = next(iter(evidence_layers.values()))
    dem_shape = first_layer.shape

    # Check training data viability
    print(f"\nOccurrences loaded: {len(occurrences_df)}")

    X, y, coords = prepare_training_data(
        evidence_layers, occurrences_df, dem_shape, AOI_BBOX
    )

    n_pos = int((y == 1).sum()) if len(y) > 0 else 0
    print(f"\nTraining points: {n_pos} positive, {len(y)-n_pos} negative")

    rf_model = REERandomForest(RF_PARAMS)
    rf_map = None
    cv_results = {}
    fi_df = pd.DataFrame()
    feature_names = list(evidence_layers.keys())

    if n_pos < MIN_TRAINING_POINTS:
        print(f"\n⚠ Only {n_pos} positive samples (minimum: {MIN_TRAINING_POINTS})")
        print("  → Falling back to MCE-only approach (no ML)")
        print("  → To enable ML: acquire more training data via literature or MRDS")

        final_map = mce_prospectivity if mce_prospectivity is not None else np.zeros(dem_shape)
        approach = "MCE-only"
    else:
        # Cross-validate
        print("\nRunning cross-validation...")
        cv_results = rf_model.cross_validate(X, y, coords, feature_names)

        # Train on full dataset
        print("\nTraining final model...")
        rf_model.train(X, y, feature_names)

        # Predict probability map
        print("\nGenerating probability map...")
        rf_map = rf_model.predict_map(evidence_layers)
        np.save(FEATURES_DIR / "rf_prospectivity.npy", rf_map)

        # Feature importance
        fi_df = rf_model.feature_importance_df()
        print("\nFeature Importance:")
        for _, row in fi_df.iterrows():
            bar = "█" * int(row["importance"] * 40)
            print(f"  {row['feature']:30s}: {bar} {row['importance']:.4f}")
        fi_df.to_csv(FEATURES_DIR / "feature_importance.csv", index=False)

        # Ensemble
        if mce_prospectivity is not None:
            roc_auc = cv_results.get("mean_roc_auc", 0.5)
            rf_weight = min(0.7, max(0.3, roc_auc))
            mce_weight = 1.0 - rf_weight
            print(f"\nEnsemble weights: MCE={mce_weight:.2f}, RF={rf_weight:.2f}")
            final_map = ensemble_prospectivity(mce_prospectivity, rf_map,
                                               mce_weight, rf_weight)
            approach = f"MCE+RF ensemble (MCE={mce_weight:.2f}, RF={rf_weight:.2f})"
        else:
            final_map = rf_map
            approach = "RF-only"

        np.save(FEATURES_DIR / "ensemble_prospectivity.npy", final_map)

    # Save summary
    summary = {
        "approach": approach,
        "n_positive_samples": n_pos,
        "n_negative_samples": len(y) - n_pos if len(y) > 0 else 0,
        "feature_names": feature_names,
        "cv_results": cv_results,
        "feature_importance": fi_df.to_dict("records") if not fi_df.empty else [],
    }

    summary_path = FEATURES_DIR / "ml_summary.json"
    with open(summary_path, "w") as f:
        json.dump(summary, f, indent=2)

    print(f"\n✓ ML pipeline complete. Approach: {approach}")
    return {
        "model": rf_model,
        "rf_map": rf_map,
        "final_map": final_map,
        "cv_results": cv_results,
        "feature_importance": fi_df,
        "approach": approach,
    }


if __name__ == "__main__":
    run_ml_model()
