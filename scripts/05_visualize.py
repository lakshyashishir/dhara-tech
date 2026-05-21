"""
Dhara Geo - Karnataka REE Demo
Script 05: Visualization & Maps

Creates all maps and charts:
- Prospectivity heat map (publication quality)
- Evidence layer gallery (4x3 grid)
- Feature importance chart
- ROC-AUC curve
- Target zone maps
- Interactive Folium web map
"""
import sys
import json
from pathlib import Path
from typing import Dict, List, Optional

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
import matplotlib.patches as mpatches
from matplotlib.gridspec import GridSpec
import matplotlib.ticker as ticker

sys.path.insert(0, str(Path(__file__).parent))
from config import (
    AOI_BBOX, FEATURES_DIR, RASTERS_DIR, OCCURRENCES_DIR,
    OUTPUTS_DIR, MAPS_DIR, WEB_DIR, AOI, THRESHOLDS,
    REPORT,
)

# ──────────────────────────────────────────────────────────────
# Style
# ──────────────────────────────────────────────────────────────
plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 10,
    "axes.titlesize": 11,
    "axes.titleweight": "bold",
    "axes.labelsize": 9,
    "figure.dpi": 150,
    "savefig.dpi": 300,
    "savefig.bbox": "tight",
    "savefig.facecolor": "white",
})

# Dhara Geo color palette
DHARA_RED = "#C0392B"
DHARA_DARK = "#1A1A2E"
DHARA_BLUE = "#2980B9"
DHARA_GRAY = "#7F8C8D"

# Prospectivity colormap (white→yellow→orange→red)
PROSP_COLORS = [
    (1.0, 1.0, 1.0),  # 0.0 - white (very low)
    (0.7, 0.9, 0.7),  # 0.2 - light green
    (1.0, 1.0, 0.5),  # 0.4 - yellow
    (1.0, 0.7, 0.2),  # 0.6 - orange
    (0.9, 0.3, 0.1),  # 0.8 - red-orange
    (0.5, 0.0, 0.0),  # 1.0 - dark red
]
PROSP_CMAP = mcolors.LinearSegmentedColormap.from_list("dhara_prosp", PROSP_COLORS)


def add_map_decoration(ax, title: str, subtitle: str = "",
                       show_colorbar: bool = True, cax=None):
    """Add standard map decoration (title, borders, etc.)."""
    ax.set_title(title, pad=8, fontsize=11, fontweight="bold")
    if subtitle:
        ax.set_title(f"{title}\n{subtitle}", pad=8, fontsize=10)

    ax.set_xlabel("Longitude (°E)", fontsize=8)
    ax.set_ylabel("Latitude (°N)", fontsize=8)
    ax.tick_params(labelsize=7)

    # Add coordinate grid lines (subtle)
    ax.grid(color="gray", linestyle="--", linewidth=0.3, alpha=0.4)


def extent_from_bbox(bbox: tuple) -> List[float]:
    """Convert (west, south, east, north) to matplotlib extent [left, right, bottom, top]."""
    west, south, east, north = bbox
    return [west, east, south, north]


# ──────────────────────────────────────────────────────────────
# 1. Main Prospectivity Map
# ──────────────────────────────────────────────────────────────
def plot_prospectivity_map(
    prospectivity: np.ndarray,
    occurrences_df: pd.DataFrame,
    targets: List[Dict],
    hillshade: np.ndarray = None,
    output_path: Path = None,
) -> plt.Figure:
    """Create the main prospectivity map (publication quality)."""

    fig, ax = plt.subplots(1, 1, figsize=(14, 10))
    extent = extent_from_bbox(AOI_BBOX)

    # Hillshade background
    if hillshade is not None:
        ax.imshow(hillshade, cmap="gray", extent=extent, origin="upper",
                  alpha=0.4, aspect="auto")

    # Prospectivity layer
    im = ax.imshow(prospectivity, cmap=PROSP_CMAP, extent=extent,
                   origin="upper", alpha=0.85, vmin=0, vmax=1, aspect="auto")

    # Colorbar
    cbar = plt.colorbar(im, ax=ax, fraction=0.03, pad=0.01)
    cbar.set_label("REE Prospectivity Score (0-1)", fontsize=9)
    cbar.ax.tick_params(labelsize=8)

    # Threshold lines on colorbar
    for thresh_name, thresh_val in THRESHOLDS.items():
        if thresh_val > 0:
            cbar.ax.axhline(thresh_val, color="black", linewidth=0.8, linestyle="--")

    # Known occurrences
    if len(occurrences_df) > 0:
        occ_in_aoi = occurrences_df[
            (occurrences_df["lon"] >= AOI_BBOX[0]) &
            (occurrences_df["lon"] <= AOI_BBOX[2]) &
            (occurrences_df["lat"] >= AOI_BBOX[1]) &
            (occurrences_df["lat"] <= AOI_BBOX[3])
        ]
        ax.scatter(
            occ_in_aoi["lon"], occ_in_aoi["lat"],
            c="gold", s=80, marker="*", edgecolors="black", linewidths=0.8,
            zorder=10, label=f"Known REE Occurrences (n={len(occ_in_aoi)})",
        )

    # Target zones
    for i, target in enumerate(targets):
        ax.plot(target["centroid_lon"], target["centroid_lat"],
                "^", color="white", markersize=12,
                markeredgecolor="black", markeredgewidth=1.5,
                zorder=11)
        ax.annotate(
            target["zone_id"],
            (target["centroid_lon"], target["centroid_lat"]),
            xytext=(5, 5), textcoords="offset points",
            fontsize=9, fontweight="bold", color="white",
            bbox=dict(boxstyle="round,pad=0.2", facecolor="black", alpha=0.6),
            zorder=12,
        )

    # Legend
    legend_patches = [
        mpatches.Patch(color=PROSP_CMAP(0.85), label="Very High (≥0.80)"),
        mpatches.Patch(color=PROSP_CMAP(0.70), label="High (0.60-0.80)"),
        mpatches.Patch(color=PROSP_CMAP(0.50), label="Moderate (0.40-0.60)"),
        mpatches.Patch(color=PROSP_CMAP(0.20), label="Low (<0.40)"),
    ]
    ax.legend(handles=legend_patches, loc="lower left", fontsize=8,
              framealpha=0.9, edgecolor=DHARA_GRAY)

    add_map_decoration(ax, "Karnataka REE Belt - Carbonatite Prospectivity Map",
                       f"Dhara Geo | {AOI['name']} | EPSG:{AOI['epsg']}")

    # North arrow
    ax.annotate("N", xy=(0.97, 0.15), xycoords="axes fraction",
                fontsize=14, fontweight="bold", ha="center",
                bbox=dict(boxstyle="round", facecolor="white", alpha=0.8))
    ax.annotate("↑", xy=(0.97, 0.10), xycoords="axes fraction",
                fontsize=16, ha="center")

    # Branding
    fig.text(0.01, 0.01, f"© {REPORT['branding']} | CONFIDENTIAL",
             fontsize=7, color=DHARA_GRAY)

    plt.tight_layout()

    if output_path:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(output_path, dpi=300, bbox_inches="tight")
        print(f"  Saved: {output_path.name}")

    return fig


# ──────────────────────────────────────────────────────────────
# 2. Evidence Layer Gallery
# ──────────────────────────────────────────────────────────────
def plot_evidence_gallery(
    evidence_layers: Dict[str, np.ndarray],
    output_path: Path = None,
    cols: int = 3,
) -> plt.Figure:
    """Create gallery of all evidence layers."""

    n = len(evidence_layers)
    rows = int(np.ceil(n / cols))

    fig, axes = plt.subplots(rows, cols, figsize=(cols * 5, rows * 4))
    axes = axes.flatten() if n > 1 else [axes]

    layer_labels = {
        "aster_carbonate": "ASTER Carbonate Ratio\n(B7/B8) — Carbonatite proxy",
        "lineament_density": "Lineament Density\n(DEM-derived) — Structural",
        "aster_fe_oxide": "Fe-Oxide Ratio\n(ASTER B2/B1) — Alteration",
        "aster_clay": "Clay/Kaolinite\n(ASTER B5/B8) — Hydrothermal",
        "topographic_roughness": "Topographic Roughness\n(DEM-derived) — Terrain",
        "slope": "Slope (°)\n(DEM-derived) — Terrain",
        "proximity_deposits": "Proximity to Known\nREE Deposits",
        "hillshade": "Hillshade\n(DEM visualization)",
        "aster_silica": "Silica Index\n(ASTER B11/B10)",
    }

    cmaps = {
        "aster_carbonate": "hot",
        "lineament_density": "Blues",
        "aster_fe_oxide": "RdYlGn",
        "aster_clay": "Purples",
        "topographic_roughness": "terrain",
        "slope": "YlOrBr",
        "proximity_deposits": "RdYlGn",
        "hillshade": "gray",
        "aster_silica": "plasma",
    }

    extent = extent_from_bbox(AOI_BBOX)

    for i, (name, arr) in enumerate(evidence_layers.items()):
        if i >= len(axes):
            break
        ax = axes[i]
        cmap = cmaps.get(name, "viridis")
        im = ax.imshow(arr, cmap=cmap, extent=extent, origin="upper",
                       aspect="auto", vmin=0, vmax=1)
        plt.colorbar(im, ax=ax, fraction=0.04, pad=0.01)
        title = layer_labels.get(name, name.replace("_", " ").title())
        ax.set_title(title, fontsize=9, pad=4)
        ax.tick_params(labelsize=6)

    # Hide unused axes
    for j in range(len(evidence_layers), len(axes)):
        axes[j].set_visible(False)

    fig.suptitle("Evidence Layer Gallery — Karnataka REE Belt",
                 fontsize=13, fontweight="bold", y=1.01)
    plt.tight_layout()

    if output_path:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(output_path, dpi=200, bbox_inches="tight")
        print(f"  Saved: {output_path.name}")

    return fig


# ──────────────────────────────────────────────────────────────
# 3. Feature Importance Chart
# ──────────────────────────────────────────────────────────────
def plot_feature_importance(fi_df: pd.DataFrame,
                             output_path: Path = None) -> plt.Figure:
    """Horizontal bar chart of feature importance."""
    if fi_df.empty:
        return None

    fig, ax = plt.subplots(figsize=(9, max(4, len(fi_df) * 0.5)))

    colors = [DHARA_RED if imp > 0.15 else DHARA_BLUE if imp > 0.08 else DHARA_GRAY
              for imp in fi_df["importance"]]

    bars = ax.barh(fi_df["feature"][::-1], fi_df["importance"][::-1],
                   color=colors[::-1], edgecolor="white", linewidth=0.5)

    # Value labels
    for bar, imp in zip(bars, fi_df["importance"][::-1]):
        ax.text(bar.get_width() + 0.002, bar.get_y() + bar.get_height() / 2,
                f"{imp:.3f}", va="center", fontsize=8)

    ax.set_xlabel("Feature Importance (Gini impurity)", fontsize=9)
    ax.set_title("Random Forest Feature Importance\n"
                 "What drives the REE prospectivity model?",
                 fontsize=11, fontweight="bold")
    ax.set_xlim(0, fi_df["importance"].max() * 1.15)

    # Color legend
    legend_patches = [
        mpatches.Patch(color=DHARA_RED, label="High importance (>0.15)"),
        mpatches.Patch(color=DHARA_BLUE, label="Medium importance (0.08-0.15)"),
        mpatches.Patch(color=DHARA_GRAY, label="Low importance (<0.08)"),
    ]
    ax.legend(handles=legend_patches, loc="lower right", fontsize=8)

    plt.tight_layout()
    if output_path:
        fig.savefig(output_path, dpi=300)
        print(f"  Saved: {output_path.name}")
    return fig


# ──────────────────────────────────────────────────────────────
# 4. MCE vs RF Comparison
# ──────────────────────────────────────────────────────────────
def plot_model_comparison(
    mce_map: np.ndarray,
    rf_map: np.ndarray,
    ensemble_map: np.ndarray,
    output_path: Path = None,
) -> plt.Figure:
    """Side-by-side comparison of MCE, RF, and ensemble maps."""

    fig, axes = plt.subplots(1, 3, figsize=(18, 6))
    extent = extent_from_bbox(AOI_BBOX)
    maps = [
        (mce_map, "MCE (Knowledge-Driven)", "Analytical Hierarchy Process"),
        (rf_map, "Random Forest (Data-Driven)", "Machine Learning"),
        (ensemble_map, "Ensemble (MCE + RF)", "Final Prospectivity Map"),
    ]

    for ax, (arr, title, subtitle) in zip(axes, maps):
        if arr is None:
            ax.set_visible(False)
            continue
        im = ax.imshow(arr, cmap=PROSP_CMAP, extent=extent, origin="upper",
                       aspect="auto", vmin=0, vmax=1)
        cbar = plt.colorbar(im, ax=ax, fraction=0.04, pad=0.01)
        cbar.ax.tick_params(labelsize=7)
        ax.set_title(f"{title}\n({subtitle})", fontsize=10, fontweight="bold")
        ax.tick_params(labelsize=7)

    fig.suptitle("Prospectivity Model Comparison — Karnataka REE Belt",
                 fontsize=13, fontweight="bold")
    plt.tight_layout()

    if output_path:
        fig.savefig(output_path, dpi=250)
        print(f"  Saved: {output_path.name}")
    return fig


# ──────────────────────────────────────────────────────────────
# 5. Interactive Folium Web Map
# ──────────────────────────────────────────────────────────────
def create_interactive_map(
    prospectivity: np.ndarray,
    occurrences_df: pd.DataFrame,
    targets: List[Dict],
    evidence_layers: Dict[str, np.ndarray] = None,
    output_path: Path = None,
) -> object:
    """
    Create interactive Folium web map with:
    - Prospectivity heat map overlay
    - Toggle layers
    - Clickable target zones
    - Known occurrence popups
    """
    try:
        import folium
        from folium.plugins import MiniMap, MousePosition
    except ImportError:
        print("  folium not available. Skipping interactive map.")
        return None

    import base64
    from io import BytesIO
    from PIL import Image as PILImage

    west, south, east, north = AOI_BBOX
    center_lat = (south + north) / 2
    center_lon = (west + east) / 2

    # Create base map
    m = folium.Map(
        location=[center_lat, center_lon],
        zoom_start=9,
        tiles="CartoDB positron",
        control_scale=True,
    )

    # Add alternative tile layers
    folium.TileLayer("OpenStreetMap", name="OpenStreetMap").add_to(m)
    folium.TileLayer("CartoDB dark_matter", name="Dark Map").add_to(m)

    # ---- Prospectivity overlay as image ----
    # Convert to RGBA image
    prosp_normalized = (prospectivity * 255).astype(np.uint8)
    colored = plt.cm.get_cmap(PROSP_CMAP)(prospectivity)
    colored_uint8 = (colored * 255).astype(np.uint8)
    # Make low-value areas transparent
    colored_uint8[:, :, 3] = np.where(prospectivity < 0.3, 30,
                                       np.where(prospectivity < 0.5, 128, 200))

    img = PILImage.fromarray(colored_uint8, mode="RGBA")
    buf = BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    img_b64 = base64.b64encode(buf.read()).decode()

    folium.raster_layers.ImageOverlay(
        image=f"data:image/png;base64,{img_b64}",
        bounds=[[south, west], [north, east]],
        opacity=0.7,
        name="REE Prospectivity",
        interactive=True,
    ).add_to(m)

    # ---- Known occurrences ----
    occ_group = folium.FeatureGroup(name="Known REE Occurrences")
    for _, row in occurrences_df.iterrows():
        if pd.isna(row.get("lat")) or pd.isna(row.get("lon")):
            continue
        confidence = row.get("confidence", "UNKNOWN")
        color = "gold" if "HIGH" in str(confidence) else "orange" if "MEDIUM" in str(confidence) else "gray"

        popup_html = f"""
        <b>{row.get('name', 'Unknown')}</b><br>
        Type: {row.get('deposit_type', 'N/A')}<br>
        Commodity: {row.get('commodity', 'N/A')}<br>
        State: {row.get('state', 'N/A')}<br>
        Confidence: {confidence}<br>
        Source: {row.get('source', 'N/A')}
        """
        folium.Marker(
            location=[row["lat"], row["lon"]],
            popup=folium.Popup(popup_html, max_width=300),
            icon=folium.Icon(color=color, icon="star", prefix="fa"),
        ).add_to(occ_group)
    occ_group.add_to(m)

    # ---- Target zones ----
    target_group = folium.FeatureGroup(name="Dhara Target Zones")
    for target in targets:
        score = target["prospectivity_score"]
        color = "red" if score >= 0.80 else "orange" if score >= 0.60 else "yellow"

        popup_html = f"""
        <b>🎯 {target['zone_id']}: REE Target Zone</b><br><br>
        <b>Prospectivity Score:</b> {score:.3f} (Max: {target['max_score']:.3f})<br>
        <b>Area:</b> {target['area_sqkm']:.1f} km²<br>
        <b>Confidence:</b> {target['confidence']:.3f}<br>
        <b>Coordinates:</b> {target['centroid_lat']:.4f}°N, {target['centroid_lon']:.4f}°E<br><br>
        <b>Top Evidence:</b><br>
        """
        for ev in target.get("top_evidence", [])[:3]:
            popup_html += f"  • {ev['layer']}: {ev['value']:.3f}<br>"
        popup_html += f"<br><b>⚡ Recommendation:</b><br>{target['recommendation']}"

        folium.Marker(
            location=[target["centroid_lat"], target["centroid_lon"]],
            popup=folium.Popup(popup_html, max_width=400),
            tooltip=f"{target['zone_id']}: Score={score:.3f}",
            icon=folium.Icon(color=color, icon="triangle-exclamation", prefix="fa"),
        ).add_to(target_group)

        # Add circle overlay
        folium.Circle(
            location=[target["centroid_lat"], target["centroid_lon"]],
            radius=target["area_sqkm"] ** 0.5 * 500,
            color=color,
            fill=True,
            fill_opacity=0.15,
            weight=2,
        ).add_to(target_group)

    target_group.add_to(m)

    # ---- AOI boundary ----
    aoi_poly = folium.Polygon(
        locations=[[south, west], [south, east], [north, east],
                   [north, west], [south, west]],
        color="black",
        weight=2,
        fill=False,
        tooltip="Karnataka REE Belt AOI",
        name="Study Area (AOI)",
    )
    aoi_poly.add_to(m)

    # Controls
    folium.LayerControl(collapsed=False).add_to(m)
    MiniMap(toggle_display=True).add_to(m)
    MousePosition().add_to(m)

    # Branding title
    title_html = f"""
    <div style="position: fixed; top: 10px; left: 50%;
                transform: translateX(-50%); z-index: 1000;
                background-color: rgba(26, 26, 46, 0.9); color: white;
                padding: 8px 20px; border-radius: 6px;
                font-family: Arial; font-size: 14px; font-weight: bold;">
        🌍 Dhara Geo | Karnataka REE Prospectivity | <span style="color: #F39C12;">CONFIDENTIAL</span>
    </div>
    """
    m.get_root().html.add_child(folium.Element(title_html))

    if output_path:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        m.save(str(output_path))
        print(f"  Saved interactive map: {output_path.name}")

    return m


# ──────────────────────────────────────────────────────────────
# Main
# ──────────────────────────────────────────────────────────────
def run_visualization() -> None:
    """Run all visualization tasks."""
    print("=" * 60)
    print("Dhara Geo - Script 05: Visualization")
    print("=" * 60)

    MAPS_DIR.mkdir(parents=True, exist_ok=True)
    WEB_DIR.mkdir(parents=True, exist_ok=True)

    # Load data
    print("\nLoading processed data...")

    # Evidence layers
    evidence_layers = {}
    for path in sorted(RASTERS_DIR.glob("*.npy")):
        evidence_layers[path.stem] = np.load(path)
    print(f"  Evidence layers: {list(evidence_layers.keys())}")

    # Prospectivity maps
    prosp_map = None
    for candidate in ["ensemble_prospectivity", "mce_prospectivity", "rf_prospectivity"]:
        p = FEATURES_DIR / f"{candidate}.npy"
        if p.exists():
            prosp_map = np.load(p)
            print(f"  Using prospectivity: {candidate}")
            break

    mce_map = np.load(FEATURES_DIR / "mce_prospectivity.npy") \
        if (FEATURES_DIR / "mce_prospectivity.npy").exists() else None
    rf_map = np.load(FEATURES_DIR / "rf_prospectivity.npy") \
        if (FEATURES_DIR / "rf_prospectivity.npy").exists() else None
    ensemble_map = np.load(FEATURES_DIR / "ensemble_prospectivity.npy") \
        if (FEATURES_DIR / "ensemble_prospectivity.npy").exists() else None

    if prosp_map is None:
        print("  No prospectivity map found. Run scripts 03 and 04 first.")
        return

    # Occurrences
    occurrences_df = pd.DataFrame(columns=["lat", "lon", "name"])
    for p in [OCCURRENCES_DIR / "ree_occurrences_literature.csv",
              OCCURRENCES_DIR / "usgs_mrds_ree_india.csv"]:
        if p.exists():
            occurrences_df = pd.read_csv(p)
            break

    # Targets
    targets = []
    results_path = FEATURES_DIR / "mce_results.json"
    if results_path.exists():
        with open(results_path) as f:
            results = json.load(f)
            targets = results.get("targets", [])

    hillshade = evidence_layers.get("hillshade")

    # 1. Main prospectivity map
    print("\n[1] Main prospectivity map...")
    plot_prospectivity_map(
        prosp_map, occurrences_df, targets, hillshade,
        MAPS_DIR / "karnataka_ree_prospectivity.png",
    )

    # 2. Evidence gallery
    print("\n[2] Evidence layer gallery...")
    gallery_layers = {k: v for k, v in evidence_layers.items()
                      if k not in ["hillshade"]}
    plot_evidence_gallery(gallery_layers, MAPS_DIR / "evidence_layers_gallery.png")

    # 3. Feature importance
    print("\n[3] Feature importance chart...")
    fi_path = FEATURES_DIR / "feature_importance.csv"
    if fi_path.exists():
        fi_df = pd.read_csv(fi_path)
        plot_feature_importance(fi_df, MAPS_DIR / "feature_importance.png")
    else:
        print("  No feature importance data. Skipping (run ML model first).")

    # 4. Model comparison
    print("\n[4] Model comparison...")
    if any(m is not None for m in [mce_map, rf_map, ensemble_map]):
        _mce = mce_map if mce_map is not None else prosp_map
        _rf = rf_map
        _ens = ensemble_map if ensemble_map is not None else prosp_map
        plot_model_comparison(_mce, _rf, _ens, MAPS_DIR / "model_comparison.png")

    # 5. Interactive web map
    print("\n[5] Interactive web map...")
    m = create_interactive_map(
        prosp_map, occurrences_df, targets, evidence_layers,
        WEB_DIR / "karnataka_ree_map.html",
    )

    print("\n✓ Visualization complete")
    print(f"  Maps saved to: {MAPS_DIR}")
    print(f"  Web map: {WEB_DIR / 'karnataka_ree_map.html'}")


if __name__ == "__main__":
    run_visualization()
