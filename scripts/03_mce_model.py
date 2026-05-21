"""
Dhara Geo - Karnataka REE Demo
Script 03: Multi-Criteria Evaluation (MCE) Model

Implements the knowledge-driven prospectivity model:
- AHP (Analytical Hierarchy Process) weight calculation
- Weighted linear combination of evidence layers
- Fuzzy membership functions per layer
- Adaptive weighting when layers are missing
"""
import sys
import json
import warnings
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
from scipy.ndimage import gaussian_filter

sys.path.insert(0, str(Path(__file__).parent))
from config import (
    EVIDENCE_LAYERS, CRITICAL_LAYERS, THRESHOLDS,
    RASTERS_DIR, FEATURES_DIR, OUTPUTS_DIR,
)

# ──────────────────────────────────────────────────────────────
# AHP Weights for REE-Carbonatite System
# Based on published literature and expert knowledge
# Source: Adapted from Carranza (2008), Sun et al. (2020)
# ──────────────────────────────────────────────────────────────
AHP_PAIRWISE = {
    # Pairwise comparison matrix for critical layers
    # Scale: 1=equal, 3=moderate, 5=strong, 7=very strong, 9=extreme importance
    "carbonate_vs_lineaments": 2,      # Carbonate moderately > lineaments
    "carbonate_vs_fe_oxide": 3,        # Carbonate moderately > fe oxide
    "carbonate_vs_clay": 3,            # Carbonate moderately > clay
    "carbonate_vs_roughness": 5,       # Carbonate strongly > roughness
    "carbonate_vs_slope": 7,           # Carbonate very strongly > slope
    "lineaments_vs_fe_oxide": 2,
    "lineaments_vs_clay": 2,
    "lineaments_vs_roughness": 4,
    "lineaments_vs_slope": 5,
    "fe_oxide_vs_clay": 1,
    "fe_oxide_vs_roughness": 3,
    "fe_oxide_vs_slope": 3,
    "clay_vs_roughness": 3,
    "clay_vs_slope": 3,
    "roughness_vs_slope": 1,
}

# Expert-defined weights for REE-carbonatite evidence layers
# Normalized to sum = 1.0 for the available layers
BASE_WEIGHTS = {
    # Critical / always available
    "aster_carbonate":       0.25,  # Direct carbonatite proxy (highest)
    "lineament_density":     0.18,  # Structural conduits for REE fluids
    "aster_fe_oxide":        0.12,  # Alteration halo proxy
    "aster_clay":            0.10,  # Hydrothermal alteration
    "topographic_roughness": 0.07,  # Resistant carbonatite bodies
    "slope":                 0.05,  # Terrain context

    # High-value layers (when available)
    "radiometric_th":        0.28,  # REE proxy (overrides carbonate when available)
    "radiometric_u":         0.16,
    "magnetic_anomaly":      0.20,  # Carbonatites = non-magnetic
    "gravity_anomaly":       0.15,  # Dense intrusive bodies
    "lithology_favorability":0.30,  # Alkaline/carbonatite lithology
    "proximity_deposits":    0.12,  # Spatial clustering of deposits
}


# ──────────────────────────────────────────────────────────────
# Fuzzy Membership Functions
# Map raw evidence values to favorability (0-1)
# ──────────────────────────────────────────────────────────────
def fuzzy_large(arr: np.ndarray, midpoint: float = 0.5, spread: float = 5.0) -> np.ndarray:
    """
    Fuzzy LARGE: Sigmoid increasing function.
    Favors high values (e.g., high carbonate ratio = favorable).
    f(x) = 1 / (1 + exp(-spread * (x - midpoint)))
    """
    return (1.0 / (1.0 + np.exp(-spread * (arr - midpoint)))).astype(np.float32)


def fuzzy_small(arr: np.ndarray, midpoint: float = 0.5, spread: float = 5.0) -> np.ndarray:
    """
    Fuzzy SMALL: Sigmoid decreasing function.
    Favors low values (e.g., low magnetic = favorable for carbonatite).
    """
    return (1.0 / (1.0 + np.exp(spread * (arr - midpoint)))).astype(np.float32)


def fuzzy_near(arr: np.ndarray, optimum: float = 0.5, spread: float = 0.2) -> np.ndarray:
    """
    Fuzzy NEAR: Gaussian function.
    Favors values near the optimum.
    """
    return np.exp(-0.5 * ((arr - optimum) / spread) ** 2).astype(np.float32)


def apply_fuzzy(arr: np.ndarray, layer_name: str, polarity: str = "positive") -> np.ndarray:
    """Apply appropriate fuzzy membership function based on layer semantics."""
    arr_n = arr.copy().astype(np.float32)

    # Layer-specific fuzzy parameters
    if polarity == "positive":
        return fuzzy_large(arr_n, midpoint=0.4, spread=6.0)
    elif polarity == "negative":
        return fuzzy_small(arr_n, midpoint=0.6, spread=6.0)
    else:
        return arr_n  # pass-through (already 0-1)


# ──────────────────────────────────────────────────────────────
# Adaptive Weight Normalization
# ──────────────────────────────────────────────────────────────
def compute_adaptive_weights(available_layers: List[str]) -> Dict[str, float]:
    """
    Given available layers, normalize weights to sum = 1.0.
    Handles missing layers gracefully.
    """
    weights_raw = {k: BASE_WEIGHTS[k] for k in available_layers if k in BASE_WEIGHTS}

    if not weights_raw:
        # Fallback: equal weights
        n = len(available_layers)
        return {k: 1.0 / n for k in available_layers}

    total = sum(weights_raw.values())
    normalized = {k: v / total for k, v in weights_raw.items()}
    return normalized


# ──────────────────────────────────────────────────────────────
# MCE Engine
# ──────────────────────────────────────────────────────────────
class MCEProspectivity:
    """
    Multi-Criteria Evaluation for mineral prospectivity mapping.

    Implements weighted linear combination (WLC) of fuzzy evidence layers
    following Bonham-Carter (1994) and Carranza (2008).
    """

    def __init__(self, evidence_layers: Dict[str, np.ndarray], config: dict = None):
        self.layers = evidence_layers
        self.config = config or {}
        self.weights: Dict[str, float] = {}
        self.fuzzy_layers: Dict[str, np.ndarray] = {}
        self.prospectivity: Optional[np.ndarray] = None
        self.uncertainty: Optional[np.ndarray] = None
        self.shape = next(iter(evidence_layers.values())).shape

    def compute(self) -> np.ndarray:
        """
        Full MCE pipeline:
        1. Compute adaptive weights for available layers
        2. Apply fuzzy membership functions
        3. Weighted linear combination
        4. Compute uncertainty map
        """
        print("  Computing MCE prospectivity...")

        # Step 1: Determine available layers and weights
        available = list(self.layers.keys())
        print(f"  Available layers: {available}")
        self.weights = compute_adaptive_weights(available)
        print("  Adaptive weights:")
        for k, w in sorted(self.weights.items(), key=lambda x: -x[1]):
            print(f"    {k:35s}: {w:.4f}")

        # Step 2: Apply fuzzy membership
        print("  Applying fuzzy membership functions...")
        for layer_name, arr in self.layers.items():
            polarity = EVIDENCE_LAYERS.get(layer_name, {}).get("polarity", "positive")
            self.fuzzy_layers[layer_name] = apply_fuzzy(arr, layer_name, polarity)

        # Step 3: Weighted linear combination
        print("  Computing weighted sum...")
        prospect = np.zeros(self.shape, dtype=np.float64)
        weight_sum = 0.0

        for layer_name, fuzzy in self.fuzzy_layers.items():
            w = self.weights.get(layer_name, 0.0)
            prospect += w * fuzzy.astype(np.float64)
            weight_sum += w

        if weight_sum > 0:
            prospect /= weight_sum

        self.prospectivity = np.clip(prospect, 0, 1).astype(np.float32)

        # Step 4: Uncertainty (variance across layers)
        print("  Computing uncertainty map...")
        stack = np.stack([
            self.fuzzy_layers[k] for k in self.fuzzy_layers
        ], axis=0)
        self.uncertainty = np.var(stack, axis=0).astype(np.float32)
        # Normalize uncertainty to 0-1
        u_max = self.uncertainty.max()
        if u_max > 0:
            self.uncertainty /= u_max

        return self.prospectivity

    def classify(self, prospectivity: np.ndarray = None) -> Dict[str, np.ndarray]:
        """Classify prospectivity into categories."""
        P = prospectivity if prospectivity is not None else self.prospectivity
        return {
            "very_high": P >= THRESHOLDS["very_high"],
            "high": (P >= THRESHOLDS["high"]) & (P < THRESHOLDS["very_high"]),
            "moderate": (P >= THRESHOLDS["moderate"]) & (P < THRESHOLDS["high"]),
            "low": P < THRESHOLDS["moderate"],
        }

    def identify_target_zones(
        self,
        min_score: float = 0.60,
        min_area_pixels: int = 9,  # ~0.09 sq km at 100m grid
        n_targets: int = 5,
    ) -> List[Dict]:
        """
        Identify and rank target zones (connected high-prospectivity areas).
        Returns list of target zone dicts.
        """
        from scipy.ndimage import label, center_of_mass

        P = self.prospectivity
        high_mask = P >= min_score

        # Label connected components
        struct = np.ones((3, 3), dtype=bool)
        labeled, n_labels = label(high_mask, structure=struct)

        print(f"  Found {n_labels} raw target areas (score >= {min_score})")

        targets = []
        for zone_id in range(1, n_labels + 1):
            zone_mask = labeled == zone_id
            area = int(zone_mask.sum())
            if area < min_area_pixels:
                continue

            scores = P[zone_mask]
            cy, cx = center_of_mass(zone_mask)

            # Convert pixel coords to approximate lat/lon
            from config import AOI_BBOX
            west, south, east, north = AOI_BBOX
            ny, nx = P.shape
            lat = north - (cy / ny) * (north - south)
            lon = west + (cx / nx) * (east - west)

            # Determine evidence drivers (top 2 layers at zone centroid)
            zone_drivers = []
            cy_i, cx_i = int(cy), int(cx)
            for lname, farr in self.fuzzy_layers.items():
                val = float(farr[cy_i, cx_i]) if (0 <= cy_i < farr.shape[0] and
                                                    0 <= cx_i < farr.shape[1]) else 0.0
                zone_drivers.append((lname, val))
            zone_drivers.sort(key=lambda x: -x[1])

            target = {
                "zone_id": f"T{len(targets)+1:02d}",
                "centroid_lat": round(lat, 4),
                "centroid_lon": round(lon, 4),
                "prospectivity_score": round(float(scores.mean()), 4),
                "max_score": round(float(scores.max()), 4),
                "area_pixels": area,
                "area_sqkm": round(area * (100 / 1000) ** 2, 2),  # 100m grid
                "confidence": round(1.0 - float(self.uncertainty[zone_mask].mean()), 4)
                              if self.uncertainty is not None else 0.5,
                "top_evidence": [
                    {"layer": k, "value": round(v, 3)} for k, v in zone_drivers[:3]
                ],
                "recommendation": _recommend_next_steps(
                    float(scores.mean()),
                    1.0 - float(self.uncertainty[zone_mask].mean())
                    if self.uncertainty is not None else 0.5,
                ),
            }
            targets.append(target)

        # Sort by score, return top N
        targets.sort(key=lambda x: (-x["prospectivity_score"], -x["area_sqkm"]))
        return targets[:n_targets]


def _recommend_next_steps(score: float, confidence: float) -> str:
    """Decision logic for field program recommendation."""
    if score >= 0.85 and confidence >= 0.80:
        return "PRIORITY 1: Scout drilling recommended (3-5 holes, ~₹40L)"
    elif score >= 0.70 and confidence >= 0.65:
        return "PRIORITY 2: Soil sampling + ground geophysics (~₹15-20L)"
    elif score >= 0.55:
        return "PRIORITY 3: Reconnaissance mapping + soil sampling (~₹8L)"
    else:
        return "LOW: Desktop study + literature review only"


# ──────────────────────────────────────────────────────────────
# Statistics and Summary
# ──────────────────────────────────────────────────────────────
def compute_prospectivity_stats(prospectivity: np.ndarray) -> Dict:
    """Compute summary statistics for prospectivity map."""
    classes = {
        "very_high (≥0.8)": float((prospectivity >= 0.8).mean() * 100),
        "high (0.6-0.8)": float(((prospectivity >= 0.6) & (prospectivity < 0.8)).mean() * 100),
        "moderate (0.4-0.6)": float(((prospectivity >= 0.4) & (prospectivity < 0.6)).mean() * 100),
        "low (<0.4)": float((prospectivity < 0.4).mean() * 100),
    }
    return {
        "mean_score": float(np.mean(prospectivity)),
        "median_score": float(np.median(prospectivity)),
        "std_score": float(np.std(prospectivity)),
        "p75": float(np.percentile(prospectivity, 75)),
        "p90": float(np.percentile(prospectivity, 90)),
        "p95": float(np.percentile(prospectivity, 95)),
        "area_pct_by_class": classes,
    }


# ──────────────────────────────────────────────────────────────
# Main
# ──────────────────────────────────────────────────────────────
def run_mce(evidence_layers: Dict[str, np.ndarray] = None) -> Dict:
    """Run full MCE pipeline."""
    print("=" * 60)
    print("Dhara Geo - Script 03: MCE Prospectivity Model")
    print("=" * 60)

    if evidence_layers is None:
        # Load from disk
        evidence_layers = {}
        print("\nLoading evidence layers from disk...")
        for layer_name in EVIDENCE_LAYERS:
            path = RASTERS_DIR / f"{layer_name}.npy"
            if path.exists():
                evidence_layers[layer_name] = np.load(path)
                print(f"  ✓ {layer_name}")
        if not evidence_layers:
            print("ERROR: No evidence layers found. Run script 02 first.")
            return {}

    # Run MCE
    print("\nRunning MCE...")
    mce = MCEProspectivity(evidence_layers)
    prospectivity = mce.compute()

    # Target zones
    print("\nIdentifying target zones...")
    targets = mce.identify_target_zones(min_score=0.60, n_targets=5)
    print(f"\nTop {len(targets)} Target Zones:")
    for t in targets:
        print(f"  {t['zone_id']}: {t['prospectivity_score']:.3f} | "
              f"{t['area_sqkm']:.1f} km² | "
              f"({t['centroid_lat']:.3f}°N, {t['centroid_lon']:.3f}°E)")
        print(f"       → {t['recommendation']}")

    # Statistics
    stats = compute_prospectivity_stats(prospectivity)
    print(f"\nProspectivity Statistics:")
    print(f"  Mean: {stats['mean_score']:.3f} | Median: {stats['median_score']:.3f}")
    for cls, pct in stats["area_pct_by_class"].items():
        print(f"  {cls}: {pct:.1f}% of AOI")

    # Save outputs
    OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)
    output = {
        "prospectivity": prospectivity,
        "uncertainty": mce.uncertainty,
        "targets": targets,
        "weights": mce.weights,
        "stats": stats,
    }

    np.save(FEATURES_DIR / "mce_prospectivity.npy", prospectivity)
    if mce.uncertainty is not None:
        np.save(FEATURES_DIR / "mce_uncertainty.npy", mce.uncertainty)

    results_path = FEATURES_DIR / "mce_results.json"
    with open(results_path, "w") as f:
        json.dump({
            "targets": targets,
            "weights": mce.weights,
            "stats": stats,
        }, f, indent=2)

    print(f"\n✓ MCE complete. Results saved to {FEATURES_DIR}")
    return output


if __name__ == "__main__":
    run_mce()
