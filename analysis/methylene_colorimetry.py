"""Methylene Blue smartphone colorimetry analysis pipeline.

Parses and strictly validates ROI configuration at the boundary, computes
Beer-Lambert effective absorbances and white-balanced CIELAB coordinates,
exports per-beaker and summary CSV tables, generates ROI verification
overlays, and produces a publication-grade 4-panel summary figure.
"""

from __future__ import annotations

import argparse
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping, Sequence

import matplotlib.pyplot as plt
from matplotlib.gridspec import GridSpec
from matplotlib.patches import Rectangle
import numpy as np
import pandas as pd
from PIL import Image
from scipy.stats import trim_mean
from skimage.color import deltaE_ciede2000, rgb2lab

# Publication-grade typography and style (aligned with generate_xrd_overlay.py)
plt.rcParams["font.family"] = "DejaVu Sans"
plt.rcParams["font.size"] = 10
plt.rcParams["axes.linewidth"] = 1.2
plt.rcParams["xtick.direction"] = "in"
plt.rcParams["ytick.direction"] = "in"
plt.rcParams["xtick.major.size"] = 5
plt.rcParams["ytick.major.size"] = 5
plt.rcParams["xtick.minor.size"] = 3
plt.rcParams["ytick.minor.size"] = 3

VALID_LIGHTING = frozenset({"diffuse", "direct_sun"})
VALID_SHOT_TYPES = frozenset({"comparison_4", "comparison_2", "control_baseline"})
EXPECTED_GROUP_BY_LABEL: Mapping[str, str] = {
    "H1": "hematite",
    "H2": "hematite",
    "C1": "control",
    "C2": "control",
}
EXPECTED_DAY_NUM_BY_LABEL: Mapping[str, int] = {
    "Day 0": 0,
    "Day 1": 1,
    "Day 4": 4,
}
EXPECTED_BEAKERS_BY_SHOT_TYPE: Mapping[str, tuple[str, ...]] = {
    "comparison_4": ("H1", "H2", "C1", "C2"),
    "comparison_2": ("H2", "C1"),
    "control_baseline": ("C1", "C2"),
}

ABSORBANCE_FLOOR = 1e-4
WHITE_CLIP_THRESHOLD = 254
WHITE_BALANCE_TARGET_LINEAR = 0.90
TRIM_PROPORTION = 0.10


@dataclass(frozen=True)
class RoiBox:
    """Validated integer pixel bounding box [x0, y0, x1, y1]."""

    x0: int
    y0: int
    x1: int
    y1: int

    @property
    def width(self) -> int:
        return self.x1 - self.x0

    @property
    def height(self) -> int:
        return self.y1 - self.y0

    def extract(self, image_rgb: np.ndarray) -> np.ndarray:
        """Return cropped RGB subarray (H, W, 3) without mutating source."""
        return image_rgb[self.y0 : self.y1, self.x0 : self.x1]


@dataclass(frozen=True)
class BeakerConfig:
    """Validated per-beaker ROI and physical metadata."""

    label: str
    group: str
    liquid_roi: RoiBox
    local_white_roi: RoiBox
    volume_ml: float


@dataclass(frozen=True)
class PhotoConfig:
    """Validated per-photo configuration bound to an existing image file."""

    filename: str
    image_path: Path
    width: int
    height: int
    day: str
    day_num: int
    timestamp: str
    lighting: str
    shot_type: str
    global_white_roi: RoiBox
    beakers: tuple[BeakerConfig, ...]


@dataclass(frozen=True)
class RoiChannelStats:
    """Robust RGB summary statistics and clipping diagnostic for an ROI."""

    median_rgb: tuple[float, float, float]
    iqr_rgb: tuple[float, float, float]
    trimmed_mean_rgb: tuple[float, float, float]
    clip_fraction: float
    pixel_count: int


@dataclass(frozen=True)
class BeakerMeasurement:
    """Complete colorimetric measurement record for one beaker in one photo."""

    filename: str
    day: str
    day_num: int
    timestamp: str
    lighting: str
    shot_type: str
    label: str
    group: str
    volume_ml: float
    liquid_med_r: float
    liquid_med_g: float
    liquid_med_b: float
    liquid_iqr_r: float
    liquid_iqr_g: float
    liquid_iqr_b: float
    liquid_trim_r: float
    liquid_trim_g: float
    liquid_trim_b: float
    local_white_med_r: float
    local_white_med_g: float
    local_white_med_b: float
    local_white_clip_frac: float
    global_white_med_r: float
    global_white_med_g: float
    global_white_med_b: float
    global_white_clip_frac: float
    a_r_local: float
    a_g_local: float
    a_b_local: float
    a_r_global: float
    a_g_global: float
    a_b_global: float
    l_wb: float
    a_wb: float
    b_wb: float


@dataclass(frozen=True)
class FrameComparison:
    """Within-frame Hematite vs Control summary for a comparison photo."""

    filename: str
    day: str
    day_num: int
    timestamp: str
    lighting: str
    shot_type: str
    a_r_hematite_mean: float
    a_r_control_mean: float
    a_g_hematite_mean: float
    a_g_control_mean: float
    vol_hematite_mean_ml: float
    vol_control_mean_ml: float
    deg_conc_ar_pct: float
    deg_volcorr_ar_pct: float
    deg_conc_ag_pct: float
    deg_volcorr_ag_pct: float
    delta_e_2000: float


def _require_non_empty_str(raw: Mapping[str, Any], key: str, context: str) -> str:
    value = raw.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{context}: '{key}' must be a non-empty string.")
    return value


def _parse_roi_box(
    raw_box: Any,
    img_width: int,
    img_height: int,
    context: str,
) -> RoiBox:
    if not isinstance(raw_box, list) or len(raw_box) != 4:
        raise ValueError(f"{context}: ROI must be a 4-element list [x0, y0, x1, y1].")
    if any(isinstance(v, bool) or not isinstance(v, int) for v in raw_box):
        raise ValueError(f"{context}: ROI coordinates must be integers, got {raw_box}.")

    x0, y0, x1, y1 = raw_box
    if x0 < 0 or y0 < 0:
        raise ValueError(f"{context}: ROI coordinates cannot be negative, got {raw_box}.")
    if x0 >= x1 or y0 >= y1:
        raise ValueError(f"{context}: ROI must have positive width and height, got {raw_box}.")
    if x1 > img_width or y1 > img_height:
        raise ValueError(
            f"{context}: ROI {raw_box} exceeds image bounds ({img_width}x{img_height})."
        )
    return RoiBox(x0=x0, y0=y0, x1=x1, y1=y1)


def _parse_beaker_config(
    raw_beaker: Any,
    img_width: int,
    img_height: int,
    context: str,
) -> BeakerConfig:
    if not isinstance(raw_beaker, Mapping):
        raise ValueError(f"{context}: beaker entry must be a JSON object.")

    label = _require_non_empty_str(raw_beaker, "label", context)
    if label not in EXPECTED_GROUP_BY_LABEL:
        raise ValueError(
            f"{context}: invalid beaker label '{label}'. "
            f"Expected one of {sorted(EXPECTED_GROUP_BY_LABEL)}."
        )

    group = _require_non_empty_str(raw_beaker, "group", context)
    expected_group = EXPECTED_GROUP_BY_LABEL[label]
    if group != expected_group:
        raise ValueError(
            f"{context}: beaker '{label}' must have group '{expected_group}', got '{group}'."
        )

    volume_raw = raw_beaker.get("volume_ml")
    if isinstance(volume_raw, bool) or not isinstance(volume_raw, (int, float)):
        raise ValueError(f"{context} ({label}): 'volume_ml' must be a positive number.")
    volume_ml = float(volume_raw)
    if volume_ml <= 0.0:
        raise ValueError(f"{context} ({label}): 'volume_ml' must be > 0, got {volume_ml}.")

    liquid_roi = _parse_roi_box(
        raw_beaker.get("liquid_roi"), img_width, img_height, f"{context} ({label}.liquid_roi)"
    )
    local_white_roi = _parse_roi_box(
        raw_beaker.get("local_white_roi"),
        img_width,
        img_height,
        f"{context} ({label}.local_white_roi)",
    )

    return BeakerConfig(
        label=label,
        group=group,
        liquid_roi=liquid_roi,
        local_white_roi=local_white_roi,
        volume_ml=volume_ml,
    )


def _parse_photo_config(raw_photo: Any, data_dir: Path, idx: int) -> PhotoConfig:
    if not isinstance(raw_photo, Mapping):
        raise ValueError(f"photos[{idx}]: photo entry must be a JSON object.")

    filename = _require_non_empty_str(raw_photo, "filename", f"photos[{idx}]")
    context = f"photos[{idx}] ({filename})"
    image_path = data_dir / filename
    if not image_path.is_file():
        raise FileNotFoundError(f"{context}: image file not found at '{image_path}'.")

    with Image.open(image_path) as img:
        img_width, img_height = img.size

    day = _require_non_empty_str(raw_photo, "day", context)
    if day not in EXPECTED_DAY_NUM_BY_LABEL:
        raise ValueError(f"{context}: invalid day '{day}'. Expected {sorted(EXPECTED_DAY_NUM_BY_LABEL)}.")

    day_num = raw_photo.get("day_num")
    if isinstance(day_num, bool) or not isinstance(day_num, int):
        raise ValueError(f"{context}: 'day_num' must be an integer.")
    if day_num != EXPECTED_DAY_NUM_BY_LABEL[day]:
        raise ValueError(
            f"{context}: day '{day}' requires day_num={EXPECTED_DAY_NUM_BY_LABEL[day]}, got {day_num}."
        )

    timestamp = _require_non_empty_str(raw_photo, "timestamp", context)
    lighting = _require_non_empty_str(raw_photo, "lighting", context)
    if lighting not in VALID_LIGHTING:
        raise ValueError(f"{context}: invalid lighting '{lighting}'. Expected {sorted(VALID_LIGHTING)}.")

    shot_type = _require_non_empty_str(raw_photo, "shot_type", context)
    if shot_type not in VALID_SHOT_TYPES:
        raise ValueError(f"{context}: invalid shot_type '{shot_type}'. Expected {sorted(VALID_SHOT_TYPES)}.")

    global_white_roi = _parse_roi_box(
        raw_photo.get("global_white_roi"), img_width, img_height, f"{context}.global_white_roi"
    )

    raw_beakers = raw_photo.get("beakers")
    if not isinstance(raw_beakers, list) or not raw_beakers:
        raise ValueError(f"{context}: 'beakers' must be a non-empty list.")

    beakers = tuple(
        _parse_beaker_config(b, img_width, img_height, context) for b in raw_beakers
    )
    labels = tuple(b.label for b in beakers)
    if len(set(labels)) != len(labels):
        raise ValueError(f"{context}: duplicate beaker labels detected: {labels}.")

    expected_labels = EXPECTED_BEAKERS_BY_SHOT_TYPE[shot_type]
    if labels != expected_labels:
        raise ValueError(
            f"{context}: shot_type '{shot_type}' expects beakers left-to-right "
            f"{expected_labels}, got {labels}."
        )

    return PhotoConfig(
        filename=filename,
        image_path=image_path,
        width=img_width,
        height=img_height,
        day=day,
        day_num=day_num,
        timestamp=timestamp,
        lighting=lighting,
        shot_type=shot_type,
        global_white_roi=global_white_roi,
        beakers=beakers,
    )


def load_and_validate_config(config_path: Path, data_dir: Path) -> tuple[PhotoConfig, ...]:
    """Parse and strictly validate ROI JSON config at the system boundary."""
    if not config_path.is_file():
        raise FileNotFoundError(f"ROI config file not found: '{config_path}'.")
    if not data_dir.is_dir():
        raise FileNotFoundError(f"Image data directory not found: '{data_dir}'.")

    raw = json.loads(config_path.read_text(encoding="utf-8"))
    if not isinstance(raw, Mapping) or not isinstance(raw.get("photos"), list):
        raise ValueError(f"'{config_path}' must contain a JSON object with a 'photos' list.")

    photos_raw = raw["photos"]
    if not photos_raw:
        raise ValueError(f"'{config_path}' has an empty 'photos' list.")

    photos = tuple(_parse_photo_config(p, data_dir, idx) for idx, p in enumerate(photos_raw))
    filenames = [p.filename for p in photos]
    if len(set(filenames)) != len(filenames):
        raise ValueError("Duplicate photo filenames found in ROI config.")
    return photos


def load_rgb_image(image_path: Path) -> np.ndarray:
    """Load an image file as an immutable-intent uint8 RGB numpy array."""
    with Image.open(image_path) as img:
        return np.asarray(img.convert("RGB"), dtype=np.uint8)


def extract_roi_stats(image_rgb: np.ndarray, roi: RoiBox) -> RoiChannelStats:
    """Compute median, IQR, 10% trimmed mean RGB, and clipping fraction for an ROI."""
    crop = roi.extract(image_rgb)
    pixels = crop.reshape(-1, 3).astype(np.float64)
    med = np.median(pixels, axis=0)
    q75 = np.percentile(pixels, 75.0, axis=0)
    q25 = np.percentile(pixels, 25.0, axis=0)
    iqr = q75 - q25
    tmean = trim_mean(pixels, proportiontocut=TRIM_PROPORTION, axis=0)
    clip_fraction = float(np.mean(np.any(crop >= WHITE_CLIP_THRESHOLD, axis=-1)))

    return RoiChannelStats(
        median_rgb=(float(med[0]), float(med[1]), float(med[2])),
        iqr_rgb=(float(iqr[0]), float(iqr[1]), float(iqr[2])),
        trimmed_mean_rgb=(float(tmean[0]), float(tmean[1]), float(tmean[2])),
        clip_fraction=clip_fraction,
        pixel_count=int(pixels.shape[0]),
    )


def srgb_to_linear(srgb_unit: np.ndarray) -> np.ndarray:
    """Convert [0, 1] sRGB values to linear RGB using IEC 61966-2-1."""
    clipped = np.clip(srgb_unit, 0.0, 1.0)
    return np.where(
        clipped <= 0.04045,
        clipped / 12.92,
        np.power((clipped + 0.055) / 1.055, 2.4),
    )


def linear_to_srgb(linear_unit: np.ndarray) -> np.ndarray:
    """Convert [0, 1] linear RGB values to sRGB using IEC 61966-2-1."""
    clipped = np.clip(linear_unit, 0.0, 1.0)
    return np.where(
        clipped <= 0.0031308,
        12.92 * clipped,
        1.055 * np.power(clipped, 1.0 / 2.4) - 0.055,
    )


def compute_beer_lambert_absorbance(
    sample_lin_rgb: np.ndarray,
    white_lin_rgb: np.ndarray,
    context: str,
) -> tuple[float, float, float]:
    """Compute effective Beer-Lambert absorbance A = -log10(max(I_sample, 1e-4) / I_white)."""
    if np.any(white_lin_rgb <= 0.0):
        raise ValueError(f"{context}: non-positive white-paper linear intensity {white_lin_rgb}.")
    safe_sample = np.maximum(sample_lin_rgb, ABSORBANCE_FLOOR)
    absorbance = -np.log10(safe_sample / white_lin_rgb)
    return (float(absorbance[0]), float(absorbance[1]), float(absorbance[2]))


def compute_white_balanced_cielab(
    sample_lin_rgb: np.ndarray,
    white_lin_rgb: np.ndarray,
    context: str,
) -> tuple[float, float, float]:
    """White-balance linear RGB to neutral 0.90, clamp [0, 1], re-encode sRGB, and convert to D65 Lab."""
    if np.any(white_lin_rgb <= 0.0):
        raise ValueError(f"{context}: non-positive white-paper linear intensity {white_lin_rgb}.")
    wb_linear = np.clip(sample_lin_rgb * (WHITE_BALANCE_TARGET_LINEAR / white_lin_rgb), 0.0, 1.0)
    wb_srgb = linear_to_srgb(wb_linear)
    lab = rgb2lab(wb_srgb.reshape(1, 1, 3), illuminant="D65", observer="2").reshape(3)
    return (float(lab[0]), float(lab[1]), float(lab[2]))


def measure_photo(photo: PhotoConfig) -> tuple[BeakerMeasurement, ...]:
    """Compute all colorimetric metrics for every beaker in a validated photo."""
    image_rgb = load_rgb_image(photo.image_path)
    global_white_stats = extract_roi_stats(image_rgb, photo.global_white_roi)
    global_white_lin = srgb_to_linear(np.array(global_white_stats.median_rgb) / 255.0)

    records: list[BeakerMeasurement] = []
    for beaker in photo.beakers:
        ctx = f"{photo.filename} [{beaker.label}]"
        liquid_stats = extract_roi_stats(image_rgb, beaker.liquid_roi)
        local_white_stats = extract_roi_stats(image_rgb, beaker.local_white_roi)

        liquid_lin = srgb_to_linear(np.array(liquid_stats.median_rgb) / 255.0)
        local_white_lin = srgb_to_linear(np.array(local_white_stats.median_rgb) / 255.0)

        a_local = compute_beer_lambert_absorbance(liquid_lin, local_white_lin, f"{ctx} local")
        a_global = compute_beer_lambert_absorbance(liquid_lin, global_white_lin, f"{ctx} global")
        lab_wb = compute_white_balanced_cielab(liquid_lin, local_white_lin, ctx)

        records.append(
            BeakerMeasurement(
                filename=photo.filename,
                day=photo.day,
                day_num=photo.day_num,
                timestamp=photo.timestamp,
                lighting=photo.lighting,
                shot_type=photo.shot_type,
                label=beaker.label,
                group=beaker.group,
                volume_ml=beaker.volume_ml,
                liquid_med_r=liquid_stats.median_rgb[0],
                liquid_med_g=liquid_stats.median_rgb[1],
                liquid_med_b=liquid_stats.median_rgb[2],
                liquid_iqr_r=liquid_stats.iqr_rgb[0],
                liquid_iqr_g=liquid_stats.iqr_rgb[1],
                liquid_iqr_b=liquid_stats.iqr_rgb[2],
                liquid_trim_r=liquid_stats.trimmed_mean_rgb[0],
                liquid_trim_g=liquid_stats.trimmed_mean_rgb[1],
                liquid_trim_b=liquid_stats.trimmed_mean_rgb[2],
                local_white_med_r=local_white_stats.median_rgb[0],
                local_white_med_g=local_white_stats.median_rgb[1],
                local_white_med_b=local_white_stats.median_rgb[2],
                local_white_clip_frac=local_white_stats.clip_fraction,
                global_white_med_r=global_white_stats.median_rgb[0],
                global_white_med_g=global_white_stats.median_rgb[1],
                global_white_med_b=global_white_stats.median_rgb[2],
                global_white_clip_frac=global_white_stats.clip_fraction,
                a_r_local=a_local[0],
                a_g_local=a_local[1],
                a_b_local=a_local[2],
                a_r_global=a_global[0],
                a_g_global=a_global[1],
                a_b_global=a_global[2],
                l_wb=lab_wb[0],
                a_wb=lab_wb[1],
                b_wb=lab_wb[2],
            )
        )
    return tuple(records)


def compute_within_frame_comparison(
    frame_measurements: Sequence[BeakerMeasurement],
) -> FrameComparison | None:
    """Compute within-frame Hematite vs Control degradation and CIELAB DeltaE2000."""
    if not frame_measurements:
        return None

    first = frame_measurements[0]
    if first.shot_type == "control_baseline":
        return None

    hem = [m for m in frame_measurements if m.group == "hematite"]
    ctrl = [m for m in frame_measurements if m.group == "control"]
    if not hem or not ctrl:
        raise ValueError(f"{first.filename}: comparison photo requires both hematite and control beakers.")

    ar_h = float(np.mean([m.a_r_local for m in hem]))
    ar_c = float(np.mean([m.a_r_local for m in ctrl]))
    ag_h = float(np.mean([m.a_g_local for m in hem]))
    ag_c = float(np.mean([m.a_g_local for m in ctrl]))
    if ar_c <= 0.0 or ag_c <= 0.0:
        raise ValueError(f"{first.filename}: control absorbance must be > 0 (A_R={ar_c}, A_G={ag_c}).")

    vh = float(np.mean([m.volume_ml for m in hem]))
    vc = float(np.mean([m.volume_ml for m in ctrl]))

    # Volume-corrected mass proxy uses mean(A * V) per group
    ar_v_h = float(np.mean([m.a_r_local * m.volume_ml for m in hem]))
    ar_v_c = float(np.mean([m.a_r_local * m.volume_ml for m in ctrl]))
    ag_v_h = float(np.mean([m.a_g_local * m.volume_ml for m in hem]))
    ag_v_c = float(np.mean([m.a_g_local * m.volume_ml for m in ctrl]))

    deg_conc_ar = (1.0 - ar_h / ar_c) * 100.0
    deg_vol_ar = (1.0 - ar_v_h / ar_v_c) * 100.0
    deg_conc_ag = (1.0 - ag_h / ag_c) * 100.0
    deg_vol_ag = (1.0 - ag_v_h / ag_v_c) * 100.0

    lab_h = np.mean([[m.l_wb, m.a_wb, m.b_wb] for m in hem], axis=0)
    lab_c = np.mean([[m.l_wb, m.a_wb, m.b_wb] for m in ctrl], axis=0)
    de2000 = float(deltaE_ciede2000(lab_h, lab_c))

    return FrameComparison(
        filename=first.filename,
        day=first.day,
        day_num=first.day_num,
        timestamp=first.timestamp,
        lighting=first.lighting,
        shot_type=first.shot_type,
        a_r_hematite_mean=ar_h,
        a_r_control_mean=ar_c,
        a_g_hematite_mean=ag_h,
        a_g_control_mean=ag_c,
        vol_hematite_mean_ml=vh,
        vol_control_mean_ml=vc,
        deg_conc_ar_pct=deg_conc_ar,
        deg_volcorr_ar_pct=deg_vol_ar,
        deg_conc_ag_pct=deg_conc_ag,
        deg_volcorr_ag_pct=deg_vol_ag,
        delta_e_2000=de2000,
    )


def build_summary_dataframe(comparisons: Sequence[FrameComparison]) -> pd.DataFrame:
    """Build combined per-photo and per-day aggregate summary DataFrame."""
    per_photo_rows = [
        {
            "row_type": "per_photo",
            "subset": c.lighting,
            "filename": c.filename,
            "day": c.day,
            "day_num": c.day_num,
            "timestamp": c.timestamp,
            "lighting": c.lighting,
            "shot_type": c.shot_type,
            "n_photos": 1,
            "a_r_hematite_mean": c.a_r_hematite_mean,
            "a_r_hematite_sd": np.nan,
            "a_r_control_mean": c.a_r_control_mean,
            "a_r_control_sd": np.nan,
            "a_g_hematite_mean": c.a_g_hematite_mean,
            "a_g_control_mean": c.a_g_control_mean,
            "deg_conc_ar_mean_pct": c.deg_conc_ar_pct,
            "deg_conc_ar_sd_pct": np.nan,
            "deg_volcorr_ar_mean_pct": c.deg_volcorr_ar_pct,
            "deg_volcorr_ar_sd_pct": np.nan,
            "deg_conc_ag_mean_pct": c.deg_conc_ag_pct,
            "deg_conc_ag_sd_pct": np.nan,
            "deg_volcorr_ag_mean_pct": c.deg_volcorr_ag_pct,
            "deg_volcorr_ag_sd_pct": np.nan,
            "delta_e_2000_mean": c.delta_e_2000,
            "delta_e_2000_sd": np.nan,
        }
        for c in comparisons
    ]

    df_photos = pd.DataFrame(per_photo_rows)
    agg_rows: list[dict[str, Any]] = []

    for day_num in sorted(df_photos["day_num"].unique()):
        day_label = f"Day {day_num}"
        for subset_name, mask in (
            ("all", df_photos["day_num"] == day_num),
            ("diffuse", (df_photos["day_num"] == day_num) & (df_photos["lighting"] == "diffuse")),
        ):
            sub = df_photos.loc[mask]
            if sub.empty:
                continue
            ddof = 1 if len(sub) > 1 else 0
            agg_rows.append(
                {
                    "row_type": "aggregate",
                    "subset": subset_name,
                    "filename": f"AGGREGATE_{day_label.replace(' ', '_')}_{subset_name}",
                    "day": day_label,
                    "day_num": day_num,
                    "timestamp": "",
                    "lighting": subset_name,
                    "shot_type": "aggregate",
                    "n_photos": int(len(sub)),
                    "a_r_hematite_mean": float(sub["a_r_hematite_mean"].mean()),
                    "a_r_hematite_sd": float(sub["a_r_hematite_mean"].std(ddof=ddof)),
                    "a_r_control_mean": float(sub["a_r_control_mean"].mean()),
                    "a_r_control_sd": float(sub["a_r_control_mean"].std(ddof=ddof)),
                    "a_g_hematite_mean": float(sub["a_g_hematite_mean"].mean()),
                    "a_g_control_mean": float(sub["a_g_control_mean"].mean()),
                    "deg_conc_ar_mean_pct": float(sub["deg_conc_ar_mean_pct"].mean()),
                    "deg_conc_ar_sd_pct": float(sub["deg_conc_ar_mean_pct"].std(ddof=ddof)),
                    "deg_volcorr_ar_mean_pct": float(sub["deg_volcorr_ar_mean_pct"].mean()),
                    "deg_volcorr_ar_sd_pct": float(sub["deg_volcorr_ar_mean_pct"].std(ddof=ddof)),
                    "deg_conc_ag_mean_pct": float(sub["deg_conc_ag_mean_pct"].mean()),
                    "deg_conc_ag_sd_pct": float(sub["deg_conc_ag_mean_pct"].std(ddof=ddof)),
                    "deg_volcorr_ag_mean_pct": float(sub["deg_volcorr_ag_mean_pct"].mean()),
                    "deg_volcorr_ag_sd_pct": float(sub["deg_volcorr_ag_mean_pct"].std(ddof=ddof)),
                    "delta_e_2000_mean": float(sub["delta_e_2000_mean"].mean()),
                    "delta_e_2000_sd": float(sub["delta_e_2000_mean"].std(ddof=ddof)),
                }
            )

    return pd.concat([df_photos, pd.DataFrame(agg_rows)], ignore_index=True)


def _beaker_color(label: str) -> str:
    colors = {
        "H1": "#FF5722",  # deep orange
        "H2": "#E53935",  # red
        "C1": "#00BCD4",  # cyan
        "C2": "#1E88E5",  # blue
    }
    return colors[label]


def _draw_roi_boxes_on_axis(
    ax: plt.Axes,
    photo: PhotoConfig,
    measurements: Sequence[BeakerMeasurement],
    show_detailed_text: bool,
) -> None:
    """Draw liquid, local white, and global white ROI rectangles on a Matplotlib axis."""
    meas_by_label = {m.label: m for m in measurements}

    gw = photo.global_white_roi
    ax.add_patch(
        Rectangle(
            (gw.x0, gw.y0),
            gw.width,
            gw.height,
            linewidth=2.0,
            edgecolor="#FFEB3B",
            facecolor="none",
            linestyle="--",
        )
    )
    gw_text_y = gw.y0 - 8 if gw.y0 > 30 else gw.y1 + 14
    ax.text(
        gw.x0 + gw.width / 2.0,
        gw_text_y,
        "Global White",
        color="#FFEB3B",
        ha="center",
        va="bottom" if gw.y0 > 30 else "top",
        fontsize=7.5 if show_detailed_text else 6.8,
        fontweight="bold",
        bbox=dict(boxstyle="round,pad=0.18", facecolor="#111111", alpha=0.78, edgecolor="none"),
    )

    # Stagger vertical offsets so adjacent beaker badges never collide
    stagger_above = {"H1": 12, "H2": 72, "C1": 12, "C2": 72}
    stagger_compact = {"H1": 12, "H2": 62, "C1": 12, "C2": 62}

    for beaker in photo.beakers:
        col = _beaker_color(beaker.label)
        liq = beaker.liquid_roi
        lw = beaker.local_white_roi
        m = meas_by_label[beaker.label]

        ax.add_patch(
            Rectangle(
                (liq.x0, liq.y0),
                liq.width,
                liq.height,
                linewidth=2.2,
                edgecolor=col,
                facecolor="none",
            )
        )
        ax.add_patch(
            Rectangle(
                (lw.x0, lw.y0),
                lw.width,
                lw.height,
                linewidth=1.8,
                edgecolor="#76FF03",
                facecolor="none",
            )
        )

        cx = liq.x0 + liq.width / 2.0
        if show_detailed_text:
            y_off = stagger_above[beaker.label]
            liq_txt = (
                f"{beaker.label} ({beaker.volume_ml:.0f}mL)\n"
                f"RGB: {m.liquid_med_r:.0f},{m.liquid_med_g:.0f},{m.liquid_med_b:.0f}\n"
                f"A_R={m.a_r_local:.3f}"
            )
            txt_y = max(30, liq.y0 - y_off)
            fontsize = 7.2
        else:
            y_off = stagger_compact[beaker.label]
            liq_txt = f"{beaker.label} (A_R={m.a_r_local:.2f})"
            txt_y = max(30, liq.y0 - y_off)
            fontsize = 6.8

        if y_off > 20 and txt_y < liq.y0:
            ax.plot([cx, cx], [liq.y0, txt_y + 2], color=col, linewidth=1.2, alpha=0.9)

        ax.text(
            cx,
            txt_y,
            liq_txt,
            color="white",
            ha="center",
            va="bottom",
            fontsize=fontsize,
            fontweight="bold",
            bbox=dict(boxstyle="round,pad=0.2", facecolor=col, alpha=0.88, edgecolor="none"),
        )

        if show_detailed_text:
            lw_txt = (
                f"{beaker.label} W\n"
                f"{m.local_white_med_r:.0f},{m.local_white_med_g:.0f},{m.local_white_med_b:.0f}"
            )
            place_below = lw.y1 + 42 < photo.height
            lw_txt_y = lw.y1 + 6 if place_below else lw.y0 - 6
            lw_va = "top" if place_below else "bottom"
            ax.text(
                lw.x0 + lw.width / 2.0,
                lw_txt_y,
                lw_txt,
                color="#111111",
                ha="center",
                va=lw_va,
                fontsize=6.8,
                fontweight="bold",
                bbox=dict(boxstyle="round,pad=0.18", facecolor="#76FF03", alpha=0.88, edgecolor="none"),
            )


def render_roi_verification_overlay(
    photo: PhotoConfig,
    measurements: Sequence[BeakerMeasurement],
    out_dir: Path,
) -> Path:
    """Save an annotated verification PNG showing all ROI boxes and metrics."""
    out_dir.mkdir(parents=True, exist_ok=True)
    image_rgb = load_rgb_image(photo.image_path)

    fig_w = photo.width / 120.0
    fig_h = photo.height / 120.0 + 0.6
    fig, ax = plt.subplots(figsize=(fig_w, fig_h), dpi=150)
    ax.imshow(image_rgb)
    _draw_roi_boxes_on_axis(ax, photo, measurements, show_detailed_text=True)

    ax.set_title(
        f"{photo.filename} | {photo.day} ({photo.timestamp}) | {photo.shot_type} | {photo.lighting}",
        fontsize=9.5,
        fontweight="bold",
        pad=8,
    )
    ax.set_axis_off()
    fig.tight_layout()

    out_path = out_dir / f"{Path(photo.filename).stem}_rois.png"
    fig.savefig(out_path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return out_path


def _plot_panel_a_comparison_photos(
    ax_container: plt.Axes,
    photos_by_name: Mapping[str, PhotoConfig],
    meas_by_file: Mapping[str, list[BeakerMeasurement]],
) -> None:
    """Render side-by-side Day 1 vs Day 4 comparison photos with ROI boxes."""
    ax_container.set_axis_off()
    ax_container.set_title(
        "A. Visual Decolorization & ROI Placement (Day 1 vs. Day 4, Diffuse Light)",
        fontsize=11,
        fontweight="bold",
        loc="left",
        pad=10,
    )

    targets = (
        ("WhatsApp Image 2026-11-24 at 11.16.37.jpeg", "Day 1 (11:16:37)"),
        ("WhatsApp Image 2026-11-27 at 15.15.40.jpeg", "Day 4 (15:15:40)"),
    )
    positions = ([0.00, 0.02, 0.488, 0.90], [0.512, 0.02, 0.488, 0.90])

    for (fname, subtitle), pos in zip(targets, positions):
        photo = photos_by_name[fname]
        img = load_rgb_image(photo.image_path)
        sub_ax = ax_container.inset_axes(pos)
        sub_ax.imshow(img)
        _draw_roi_boxes_on_axis(sub_ax, photo, meas_by_file[fname], show_detailed_text=False)
        # Zoom slightly to beaker + white reference region for visual clarity
        sub_ax.set_xlim(210, 1430)
        sub_ax.set_ylim(865, 210)
        sub_ax.set_title(subtitle, fontsize=10.0, fontweight="bold", pad=5)
        sub_ax.set_xticks([])
        sub_ax.set_yticks([])


def _plot_panel_b_absorbance(
    ax: plt.Axes,
    df_meas: pd.DataFrame,
    df_comp: pd.DataFrame,
) -> None:
    """Plot Effective Red Absorbance (A_R) across Days 0, 1, and 4."""
    # Day 0 control baseline per-photo mean
    d0_ctrl = (
        df_meas.loc[(df_meas["day_num"] == 0) & (df_meas["group"] == "control")]
        .groupby(["filename", "lighting"], as_index=False)["a_r_local"]
        .mean()
    )
    # Day 1 & Day 4 per-photo group means from comparison frames (plus control_baseline for control)
    comp_ctrl = df_comp[["filename", "day_num", "lighting", "a_r_control_mean"]].rename(
        columns={"a_r_control_mean": "a_r"}
    )
    comp_hem = df_comp[["filename", "day_num", "lighting", "a_r_hematite_mean"]].rename(
        columns={"a_r_hematite_mean": "a_r"}
    )
    # Include control_baseline Day 1 & Day 4 control points as well so all control observations appear
    extra_ctrl = (
        df_meas.loc[df_meas["shot_type"] == "control_baseline"]
        .groupby(["filename", "day_num", "lighting"], as_index=False)["a_r_local"]
        .mean()
        .rename(columns={"a_r_local": "a_r"})
    )
    all_ctrl = pd.concat([comp_ctrl, extra_ctrl], ignore_index=True).drop_duplicates(subset=["filename"])

    x_map = {0: 0.0, 1: 1.0, 4: 2.0}
    c_ctrl = "#1565C0"
    c_hem = "#D32F2F"

    # Scatter individual photo points distinguishing diffuse vs direct_sun
    for lighting, marker, alpha, suffix in (
        ("diffuse", "o", 0.78, "diffuse"),
        ("direct_sun", "D", 0.78, "direct sun"),
    ):
        sub_c = all_ctrl.loc[all_ctrl["lighting"] == lighting]
        if not sub_c.empty:
            xs = [x_map[d] - 0.14 for d in sub_c["day_num"]]
            ax.scatter(
                xs,
                sub_c["a_r"],
                marker=marker,
                s=46,
                color=c_ctrl,
                alpha=alpha,
                edgecolors="white",
                linewidth=0.7,
                label=f"Control ({suffix})",
                zorder=3,
            )
        sub_h = comp_hem.loc[comp_hem["lighting"] == lighting]
        if not sub_h.empty:
            xs = [x_map[d] + 0.14 for d in sub_h["day_num"]]
            ax.scatter(
                xs,
                sub_h["a_r"],
                marker=marker,
                s=46,
                color=c_hem,
                alpha=alpha,
                edgecolors="white",
                linewidth=0.7,
                label=f"Hematite ({suffix})",
                zorder=3,
            )

    # Mean +/- SD error bars across all photos per day
    for grp_df, x_off, col, name in (
        (all_ctrl, -0.14, c_ctrl, "Control mean ± SD"),
        (comp_hem, 0.14, c_hem, "Hematite mean ± SD"),
    ):
        stats = grp_df.groupby("day_num")["a_r"].agg(["mean", "std"]).reset_index()
        stats["std"] = stats["std"].fillna(0.0)
        xs = [x_map[d] + x_off for d in stats["day_num"]]
        ax.errorbar(
            xs,
            stats["mean"],
            yerr=stats["std"],
            fmt="_",
            color=col,
            ecolor=col,
            elinewidth=1.8,
            capsize=5,
            markersize=12,
            markeredgewidth=2.0,
            zorder=4,
        )

    ax.set_xticks([0.0, 1.0, 2.0])
    ax.set_xticklabels(["Day 0\n(Baseline)", "Day 1\n(24 h)", "Day 4\n(96 h)"], fontweight="bold")
    ax.set_xlim(-0.5, 2.5)
    ax.set_ylim(0.0, max(all_ctrl["a_r"].max(), 1.65) + 0.35)
    ax.set_ylabel(r"Effective Red Absorbance $A_R$ (a.u.)", fontweight="bold")
    ax.set_title("B. Red-Channel Beer–Lambert Absorbance", fontsize=11, fontweight="bold", loc="left", pad=8)
    ax.grid(axis="y", linestyle=":", alpha=0.45)
    ax.legend(loc="upper right", fontsize=8.0, framealpha=0.92, ncol=2)


def _plot_panel_c_degradation_and_delta_e(ax: plt.Axes, df_comp: pd.DataFrame) -> None:
    """Plot Apparent Degradation % (Conc & Vol-corrected) and CIELAB DeltaE2000 on Day 1 vs Day 4."""
    days = [1, 4]
    x = np.arange(len(days), dtype=float)
    width = 0.24

    conc_means, conc_sds = [], []
    vol_means, vol_sds = [], []
    de_means, de_sds = [], []

    for d in days:
        sub = df_comp.loc[df_comp["day_num"] == d]
        ddof = 1 if len(sub) > 1 else 0
        conc_means.append(float(sub["deg_conc_ar_pct"].mean()))
        conc_sds.append(float(sub["deg_conc_ar_pct"].std(ddof=ddof)))
        vol_means.append(float(sub["deg_volcorr_ar_pct"].mean()))
        vol_sds.append(float(sub["deg_volcorr_ar_pct"].std(ddof=ddof)))
        de_means.append(float(sub["delta_e_2000"].mean()))
        de_sds.append(float(sub["delta_e_2000"].std(ddof=ddof)))

    b1 = ax.bar(
        x - width,
        conc_means,
        width,
        yerr=conc_sds,
        capsize=4,
        color="#26A69A",
        edgecolor="#00695C",
        linewidth=1.0,
        label="Conc.-based Deg. (%)",
        zorder=3,
    )
    b2 = ax.bar(
        x,
        vol_means,
        width,
        yerr=vol_sds,
        capsize=4,
        color="#0288D1",
        edgecolor="#01579B",
        linewidth=1.0,
        label="Vol.-corrected Deg. (%)",
        zorder=3,
    )

    ax_de = ax.twinx()
    ax_de.tick_params(direction="in", length=5)
    b3 = ax_de.bar(
        x + width,
        de_means,
        width,
        yerr=de_sds,
        capsize=4,
        color="#FB8C00",
        edgecolor="#E65100",
        linewidth=1.0,
        label=r"CIELAB $\Delta E_{2000}$",
        zorder=3,
    )

    for idx in range(len(days)):
        ax.text(x[idx] - width, conc_means[idx] + conc_sds[idx] + 2.0, f"{conc_means[idx]:.1f}%", ha="center", va="bottom", fontsize=7.6, fontweight="bold")
        ax.text(x[idx], vol_means[idx] + vol_sds[idx] + 2.0, f"{vol_means[idx]:.1f}%", ha="center", va="bottom", fontsize=7.6, fontweight="bold")
        ax_de.text(x[idx] + width, de_means[idx] + de_sds[idx] + 0.6, f"{de_means[idx]:.1f}", ha="center", va="bottom", fontsize=7.6, fontweight="bold", color="#BF360C")

    ax.set_xticks(x)
    ax.set_xticklabels(["Day 1 (n=6)", "Day 4 (n=2)"], fontweight="bold")
    ax.set_xlim(-0.55, 1.55)
    ax.set_ylim(0, max(max(conc_means) + max(conc_sds), max(vol_means) + max(vol_sds)) + 28)
    ax_de.set_ylim(0, max(de_means) + max(de_sds) + 8)
    ax.set_ylabel("Apparent Degradation (%)", fontweight="bold")
    ax_de.set_ylabel(r"CIELAB $\Delta E_{2000}$ (H vs. C)", fontweight="bold", color="#E65100")
    ax_de.tick_params(axis="y", colors="#E65100")
    ax.set_title(r"C. Apparent Degradation & CIELAB $\Delta E_{2000}$", fontsize=11, fontweight="bold", loc="left", pad=8)
    ax.grid(axis="y", linestyle=":", alpha=0.45)

    handles1, labels1 = ax.get_legend_handles_labels()
    handles2, labels2 = ax_de.get_legend_handles_labels()
    ax.legend(handles1 + handles2, labels1 + labels2, loc="upper left", fontsize=7.8, framealpha=0.92)


def _plot_panel_d_control_stability(ax: plt.Axes, df_meas: pd.DataFrame) -> None:
    """Plot Control-only baseline A_R stability across Days 0, 1, and 4."""
    base = df_meas.loc[df_meas["shot_type"] == "control_baseline"].sort_values(["day_num", "label"])
    x_map = {0: 0.0, 1: 1.0, 4: 2.0}
    colors = {"C1": "#00838F", "C2": "#1E88E5"}
    markers = {"C1": "o", "C2": "s"}

    for label in ("C1", "C2"):
        sub = base.loc[base["label"] == label]
        xs = [x_map[d] for d in sub["day_num"]]
        ax.plot(
            xs,
            sub["a_r_local"],
            marker=markers[label],
            linewidth=2.0,
            markersize=7,
            color=colors[label],
            label=f"Control {label}",
            zorder=3,
        )

    # Place higher value label above and lower value label below at each day to avoid collisions
    for day_num, x_val in x_map.items():
        day_rows = base.loc[base["day_num"] == day_num].sort_values("a_r_local")
        if len(day_rows) == 2:
            low_row, high_row = day_rows.iloc[0], day_rows.iloc[1]
            ax.text(
                x_val,
                float(high_row["a_r_local"]) + 0.055,
                f"{high_row['label']}: {high_row['a_r_local']:.2f} ({high_row['volume_ml']:.0f} mL)",
                ha="center",
                va="bottom",
                fontsize=7.3,
                color=colors[str(high_row["label"])],
                fontweight="bold",
                bbox=dict(boxstyle="round,pad=0.12", facecolor="white", alpha=0.85, edgecolor="none"),
                zorder=5,
            )
            ax.text(
                x_val,
                float(low_row["a_r_local"]) - 0.065,
                f"{low_row['label']}: {low_row['a_r_local']:.2f} ({low_row['volume_ml']:.0f} mL)",
                ha="center",
                va="top",
                fontsize=7.3,
                color=colors[str(low_row["label"])],
                fontweight="bold",
                bbox=dict(boxstyle="round,pad=0.12", facecolor="white", alpha=0.85, edgecolor="none"),
                zorder=5,
            )

    ax.set_xticks([0.0, 1.0, 2.0])
    ax.set_xticklabels(["Day 0\n(11:11:44)", "Day 1\n(11:15:55)", "Day 4\n(15:14:29)"], fontweight="bold")
    ax.set_xlim(-0.45, 2.45)
    y_min = max(0.0, float(base["a_r_local"].min()) - 0.35)
    y_max = float(base["a_r_local"].max()) + 0.35
    ax.set_ylim(y_min, y_max)
    ax.set_ylabel(r"Control $A_R$ (a.u.)", fontweight="bold")
    ax.set_title("D. Control-Only Stability Check", fontsize=11, fontweight="bold", loc="left", pad=8)
    ax.grid(axis="y", linestyle=":", alpha=0.45)
    ax.legend(loc="lower right", fontsize=8.2, framealpha=0.92)


def render_summary_figure(
    photos: Sequence[PhotoConfig],
    df_meas: pd.DataFrame,
    df_comp: pd.DataFrame,
    measurements_by_file: Mapping[str, list[BeakerMeasurement]],
    out_path: Path,
) -> Path:
    """Create publication-grade 4-panel summary figure at 300 DPI."""
    fig = plt.figure(figsize=(16.5, 10.4), dpi=300)
    gs = GridSpec(2, 3, figure=fig, height_ratios=[1.08, 1.0], hspace=0.28, wspace=0.35)

    ax_a = fig.add_subplot(gs[0, :])
    ax_b = fig.add_subplot(gs[1, 0])
    ax_c = fig.add_subplot(gs[1, 1])
    ax_d = fig.add_subplot(gs[1, 2])

    photos_by_name = {p.filename: p for p in photos}
    _plot_panel_a_comparison_photos(ax_a, photos_by_name, measurements_by_file)
    _plot_panel_b_absorbance(ax_b, df_meas, df_comp)
    _plot_panel_c_degradation_and_delta_e(ax_c, df_comp)
    _plot_panel_d_control_stability(ax_d, df_meas)

    fig.subplots_adjust(left=0.055, right=0.955, top=0.955, bottom=0.07)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=300)
    plt.close(fig)
    return out_path


def print_summary_table(df_summary: pd.DataFrame) -> None:
    """Print a concise formatted summary table to stdout."""
    per_photo = df_summary.loc[df_summary["row_type"] == "per_photo"]
    agg = df_summary.loc[df_summary["row_type"] == "aggregate"]

    print("\n=== Methylene Blue Colorimetry: Per-Frame Comparisons ===")
    cols = [
        "day",
        "lighting",
        "shot_type",
        "a_r_hematite_mean",
        "a_r_control_mean",
        "deg_conc_ar_mean_pct",
        "deg_volcorr_ar_mean_pct",
        "deg_conc_ag_mean_pct",
        "delta_e_2000_mean",
    ]
    print(per_photo[["filename"] + cols].to_string(index=False, float_format=lambda v: f"{v:.3f}"))

    print("\n=== Per-Day Aggregate Summary (Mean ± SD) ===")
    agg_cols = [
        "day",
        "subset",
        "n_photos",
        "a_r_hematite_mean",
        "a_r_hematite_sd",
        "a_r_control_mean",
        "a_r_control_sd",
        "deg_conc_ar_mean_pct",
        "deg_conc_ar_sd_pct",
        "deg_volcorr_ar_mean_pct",
        "deg_volcorr_ar_sd_pct",
        "delta_e_2000_mean",
        "delta_e_2000_sd",
    ]
    print(agg[agg_cols].to_string(index=False, float_format=lambda v: f"{v:.3f}"))


def run_pipeline(config_path: Path, data_dir: Path, out_dir: Path) -> None:
    """Orchestrate config loading, colorimetry calculations, CSV exports, and figure rendering."""
    photos = load_and_validate_config(config_path, data_dir)

    all_measurements: list[BeakerMeasurement] = []
    measurements_by_file: dict[str, list[BeakerMeasurement]] = {}
    comparisons: list[FrameComparison] = []

    for photo in photos:
        frame_meas = measure_photo(photo)
        all_measurements.extend(frame_meas)
        measurements_by_file[photo.filename] = list(frame_meas)

        comp = compute_within_frame_comparison(frame_meas)
        if comp is not None:
            comparisons.append(comp)

        render_roi_verification_overlay(photo, frame_meas, out_dir / "roi_overlays")

    df_meas = pd.DataFrame([m.__dict__ for m in all_measurements])
    df_comp = pd.DataFrame([c.__dict__ for c in comparisons])
    df_summary = build_summary_dataframe(comparisons)

    out_dir.mkdir(parents=True, exist_ok=True)
    meas_csv = out_dir / "methylene_measurements.csv"
    summary_csv = out_dir / "methylene_summary.csv"
    df_meas.to_csv(meas_csv, index=False, float_format="%.6f")
    df_summary.to_csv(summary_csv, index=False, float_format="%.6f")

    summary_plot = render_summary_figure(
        photos=photos,
        df_meas=df_meas,
        df_comp=df_comp,
        measurements_by_file=measurements_by_file,
        out_path=out_dir / "methylene_summary_plot.png",
    )

    print_summary_table(df_summary)
    print(f"\nSaved measurements: {meas_csv}")
    print(f"Saved summary:      {summary_csv}")
    print(f"Saved summary plot: {summary_plot}")
    print(f"Saved ROI overlays: {out_dir / 'roi_overlays'} ({len(photos)} files)")


def parse_args() -> argparse.Namespace:
    root = Path(__file__).resolve().parent.parent
    parser = argparse.ArgumentParser(description="Methylene Blue smartphone colorimetry pipeline.")
    parser.add_argument(
        "--config",
        type=Path,
        default=root / "analysis/methylene_results/roi_config.json",
        help="Path to ROI JSON config.",
    )
    parser.add_argument(
        "--data-dir",
        type=Path,
        default=root / "data/Methylene",
        help="Directory containing source Methylene Blue JPEG photos.",
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=root / "analysis/methylene_results",
        help="Output directory for CSVs, ROI overlays, and summary figure.",
    )
    return parser.parse_args()


if __name__ == "__main__":
    import matplotlib

    matplotlib.use("Agg")
    args = parse_args()
    run_pipeline(args.config, args.data_dir, args.out_dir)
