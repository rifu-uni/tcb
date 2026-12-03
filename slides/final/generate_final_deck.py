"""Generate the final MgFe2O4 / alpha-Fe2O3 presentation in slides/final/.

Replicates the editorial art direction of slides/avances/Avances_MgFe2O4.pptx
while focusing on the final findings (Methylene Blue photocatalysis, material
properties, heterojunction synergy) and the Raman block (Spectragryph + Fityk).
All derived figures and photo crops are generated at runtime into a temporary
directory so the script is self-contained and reproducible.
"""

from __future__ import annotations

import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Sequence

from PIL import Image, ImageOps
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.dml import MSO_LINE_DASH_STYLE
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt


# ---------------------------------------------------------------------------
# Paths & Design Tokens (Parse, Don't Validate)
# ---------------------------------------------------------------------------

REPO_ROOT = Path(__file__).resolve().parents[2]
AVANCES_ASSETS = REPO_ROOT / "slides" / "avances" / "assets"
SLIDE_ASSETS = REPO_ROOT / "slides" / "final" / "assets"
ARTICLE_ASSETS = REPO_ROOT / "article" / "assets"
ARTICLE_FIGS = REPO_ROOT / "article" / "figs"
OUTPUT_PPTX = Path(__file__).resolve().parent / "Final_MgFe2O4.pptx"

TOTAL_SLIDES = 13
FOOTER_LABEL = "MgFe\u2082O\u2084 / \u03b1-Fe\u2082O\u2083 \u2014 Presentaci\u00f3n final \u00b7 UNAL 2026"


@dataclass(frozen=True)
class Theme:
    """Exact design tokens matching Avances_MgFe2O4.pptx."""

    slide_w: float = 40.0 / 3.0  # 13.333333... in -> 12,192,000 EMU
    slide_h: float = 7.5
    bg_ivory: RGBColor = RGBColor(0xFB, 0xF8, 0xF3)
    card_white: RGBColor = RGBColor(0xFF, 0xFF, 0xFF)
    panel_sand: RGBColor = RGBColor(0xF8, 0xF4, 0xEC)
    border_tan: RGBColor = RGBColor(0xDC, 0xD2, 0xC2)
    text_dark: RGBColor = RGBColor(0x23, 0x26, 0x2B)
    text_muted: RGBColor = RGBColor(0x5F, 0x5A, 0x52)
    rust_red: RGBColor = RGBColor(0xA8, 0x43, 0x2B)
    steel_blue: RGBColor = RGBColor(0x2F, 0x63, 0x90)
    ochre_gold: RGBColor = RGBColor(0x8A, 0x5A, 0x12)
    font_display: str = "Georgia"
    font_body: str = "Calibri"


THEME = Theme()


@dataclass(frozen=True)
class Rect:
    """Immutable rectangle in slide inches, validated against canvas bounds."""

    left: float
    top: float
    width: float
    height: float

    def __post_init__(self) -> None:
        if self.width <= 0 or self.height <= 0:
            raise ValueError(f"Rect dimensions must be positive: {self}")
        if self.left < -1e-6 or self.top < -1e-6:
            raise ValueError(f"Rect origin cannot be negative: {self}")
        if (
            self.left + self.width > THEME.slide_w + 1e-4
            or self.top + self.height > THEME.slide_h + 1e-4
        ):
            raise ValueError(f"Rect exceeds slide canvas bounds: {self}")


@dataclass(frozen=True)
class RunSpec:
    """Formatted text run specification."""

    text: str
    bold: bool = False
    italic: bool = False
    color: RGBColor | None = None
    size_pt: float | None = None
    font_name: str | None = None
    subscript: bool = False
    superscript: bool = False


# ---------------------------------------------------------------------------
# Pure Geometry & Self-Contained Asset Preparation
# ---------------------------------------------------------------------------


def compute_inscribed_rect(img_w: int, img_h: int, box: Rect) -> Rect:
    """Compute centered aspect-ratio-preserving rectangle inside box."""
    if img_w <= 0 or img_h <= 0:
        raise ValueError(f"Invalid image dimensions: {img_w}x{img_h}")
    img_ar = img_w / img_h
    box_ar = box.width / box.height
    if img_ar >= box_ar:
        w = box.width
        h = w / img_ar
    else:
        h = box.height
        w = h * img_ar
    left = box.left + (box.width - w) / 2.0
    top = box.top + (box.height - h) / 2.0
    return Rect(left=left, top=top, width=w, height=h)


def validate_required_assets(paths: Iterable[Path]) -> None:
    """Fail fast if any required source figure or asset is missing."""
    missing = [str(p) for p in paths if not p.exists()]
    if missing:
        raise FileNotFoundError("Missing required assets:\n  " + "\n  ".join(missing))


def render_pdf_to_png(pdf_path: Path, out_dir: Path, stem: str, dpi: int = 300) -> Path:
    """Render a single-page PDF figure to PNG using pdftoppm."""
    if not pdf_path.exists():
        raise FileNotFoundError(f"Missing PDF figure: {pdf_path}")
    out_prefix = out_dir / stem
    subprocess.run(
        ["pdftoppm", "-png", "-r", str(dpi), "-singlefile", str(pdf_path), str(out_prefix)],
        check=True,
        capture_output=True,
        text=True,
    )
    out_png = out_dir / f"{stem}.png"
    if not out_png.exists():
        raise FileNotFoundError(f"Expected rendered PNG was not produced: {out_png}")
    return out_png


def prepare_cropped_photo(
    src_path: Path,
    out_dir: Path,
    dest_name: str,
    target_ar: float,
    vertical_bias: float = 0.5,
) -> Path:
    """Center-crop a lab photograph to target_ar with EXIF orientation support."""
    if not src_path.exists():
        raise FileNotFoundError(f"Missing photo asset: {src_path}")
    if target_ar <= 0:
        raise ValueError(f"target_ar must be positive, got {target_ar}")

    out_path = out_dir / dest_name
    with Image.open(src_path) as raw:
        im = ImageOps.exif_transpose(raw).convert("RGB")
        w, h = im.size
        src_ar = w / h
        if abs(src_ar - target_ar) < 0.01:
            im.save(out_path, quality=95)
            return out_path
        if src_ar > target_ar:
            new_w = int(h * target_ar)
            left = max(0, (w - new_w) // 2)
            crop_box = (left, 0, left + new_w, h)
        else:
            new_h = int(w / target_ar)
            max_top = max(0, h - new_h)
            top = int(max_top * max(0.0, min(1.0, vertical_bias)))
            crop_box = (0, top, w, top + new_h)
        im.crop(crop_box).save(out_path, quality=95)
    return out_path


def crop_transparent_margins(src_path: Path, out_dir: Path, dest_name: str, pad_px: int = 16) -> Path:
    """Trim transparent padding around PNG illustrations so they fill figure boxes."""
    if not src_path.exists():
        raise FileNotFoundError(f"Missing PNG asset: {src_path}")
    out_path = out_dir / dest_name
    with Image.open(src_path) as im:
        bbox = im.getbbox()
        if bbox is None:
            im.save(out_path)
            return out_path
        x0, y0, x1, y1 = bbox
        w, h = im.size
        crop_box = (max(0, x0 - pad_px), max(0, y0 - pad_px), min(w, x1 + pad_px), min(h, y1 + pad_px))
        im.crop(crop_box).save(out_path)
    return out_path


def crop_methylene_panel_a(src_path: Path, out_dir: Path) -> Path:
    """Extract Panel A (Day 1 vs Day 4 ROIs) from methylene_summary_plot.jpg."""
    if not src_path.exists():
        raise FileNotFoundError(f"Missing methylene summary image: {src_path}")
    out_path = out_dir / "methylene_panel_a.png"
    with Image.open(src_path) as im:
        w, h = im.size
        im.crop((0, 0, w, int(h * 0.47))).save(out_path)
    return out_path


# ---------------------------------------------------------------------------
# Rich-Text Parser (**bold**, *italic*, _{sub}, ^{sup})
# ---------------------------------------------------------------------------


def parse_rich_runs(
    text: str,
    base_color: RGBColor = THEME.text_dark,
    size_pt: float = 11.0,
    font_name: str | None = None,
    bold: bool = False,
    italic: bool = False,
    subscript: bool = False,
    superscript: bool = False,
) -> list[RunSpec]:
    """Recursively parse **bold**, *italic*, _{sub}, and ^{sup} markup."""
    if not text:
        return []

    runs: list[RunSpec] = []
    i = 0
    n = len(text)
    buf: list[str] = []

    def flush() -> None:
        if buf:
            runs.append(
                RunSpec(
                    "".join(buf),
                    bold=bold,
                    italic=italic,
                    color=base_color,
                    size_pt=size_pt,
                    font_name=font_name,
                    subscript=subscript,
                    superscript=superscript,
                )
            )
            buf.clear()

    while i < n:
        if text.startswith("**", i):
            end = text.find("**", i + 2)
            if end != -1:
                flush()
                runs.extend(
                    parse_rich_runs(
                        text[i + 2 : end],
                        base_color=base_color,
                        size_pt=size_pt,
                        font_name=font_name,
                        bold=True,
                        italic=italic,
                        subscript=subscript,
                        superscript=superscript,
                    )
                )
                i = end + 2
                continue
        if text[i] == "*" and not text.startswith("**", i):
            end = text.find("*", i + 1)
            if end != -1 and end > i + 1:
                flush()
                runs.extend(
                    parse_rich_runs(
                        text[i + 1 : end],
                        base_color=base_color,
                        size_pt=size_pt,
                        font_name=font_name,
                        bold=bold,
                        italic=True,
                        subscript=subscript,
                        superscript=superscript,
                    )
                )
                i = end + 1
                continue
        if text.startswith("_{", i):
            end = text.find("}", i + 2)
            if end != -1:
                flush()
                runs.extend(
                    parse_rich_runs(
                        text[i + 2 : end],
                        base_color=base_color,
                        size_pt=size_pt,
                        font_name=font_name,
                        bold=bold,
                        italic=italic,
                        subscript=True,
                        superscript=False,
                    )
                )
                i = end + 1
                continue
        if text.startswith("^{", i):
            end = text.find("}", i + 2)
            if end != -1:
                flush()
                runs.extend(
                    parse_rich_runs(
                        text[i + 2 : end],
                        base_color=base_color,
                        size_pt=size_pt,
                        font_name=font_name,
                        bold=bold,
                        italic=italic,
                        subscript=False,
                        superscript=True,
                    )
                )
                i = end + 1
                continue
        buf.append(text[i])
        i += 1

    flush()
    return runs


# ---------------------------------------------------------------------------
# Low-Level PPTX Primitives
# ---------------------------------------------------------------------------


def add_rect_shape(
    slide,
    rect: Rect,
    fill_color: RGBColor | None,
    line_color: RGBColor | None = None,
    line_pt: float = 0.75,
    rounded: bool = False,
    corner_adj: float = 0.03,
    dashed: bool = False,
):
    """Add a crisp flat rectangle or rounded rectangle matching Avances."""
    shape_type = MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE
    shape = slide.shapes.add_shape(
        shape_type,
        Inches(rect.left),
        Inches(rect.top),
        Inches(rect.width),
        Inches(rect.height),
    )
    if rounded and shape.adjustments:
        shape.adjustments[0] = corner_adj

    if fill_color is not None:
        shape.fill.solid()
        shape.fill.fore_color.rgb = fill_color
    else:
        shape.fill.background()

    if line_color is not None:
        shape.line.color.rgb = line_color
        shape.line.width = Pt(line_pt)
        if dashed:
            shape.line.dash_style = MSO_LINE_DASH_STYLE.DASH
    else:
        shape.line.fill.background()

    return shape


def add_divider_line(
    slide,
    left: float,
    top: float,
    width: float,
    color: RGBColor = THEME.border_tan,
    width_pt: float = 0.75,
) -> None:
    """Add a horizontal hairline divider."""
    if width <= 0:
        raise ValueError(f"Line width must be positive: {width}")
    connector = slide.shapes.add_connector(
        MSO_CONNECTOR.STRAIGHT,
        Inches(left),
        Inches(top),
        Inches(left + width),
        Inches(top),
    )
    connector.line.color.rgb = color
    connector.line.width = Pt(width_pt)


def _set_run_script(run, subscript: bool, superscript: bool) -> None:
    """Set XML baseline shift for chemical/math subscripts and superscripts."""
    if not subscript and not superscript:
        return
    r_pr = run._r.get_or_add_rPr()
    r_pr.set("baseline", "-25000" if subscript else "30000")


def add_textbox(
    slide,
    rect: Rect,
    paragraphs: Sequence[Sequence[RunSpec]],
    default_font: str = THEME.font_body,
    default_size: float = 11.5,
    default_color: RGBColor = THEME.text_dark,
    align: PP_ALIGN = PP_ALIGN.LEFT,
    valign: MSO_ANCHOR = MSO_ANCHOR.TOP,
    line_spacing: float = 1.15,
    space_after_pt: float = 4.0,
):
    """Create a textbox with formatted paragraphs and sub/superscript runs."""
    if not paragraphs:
        raise ValueError("paragraphs must not be empty")

    tb = slide.shapes.add_textbox(
        Inches(rect.left), Inches(rect.top), Inches(rect.width), Inches(rect.height)
    )
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = valign
    tf.margin_left = Inches(0.02)
    tf.margin_right = Inches(0.02)
    tf.margin_top = Inches(0.02)
    tf.margin_bottom = Inches(0.02)

    for idx, run_specs in enumerate(paragraphs):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = line_spacing
        p.space_after = Pt(space_after_pt if idx < len(paragraphs) - 1 else 0.0)
        for spec in run_specs:
            r = p.add_run()
            r.text = spec.text
            r.font.name = spec.font_name or default_font
            r.font.size = Pt(spec.size_pt or default_size)
            r.font.bold = spec.bold
            r.font.italic = spec.italic
            r.font.color.rgb = spec.color or default_color
            _set_run_script(r, spec.subscript, spec.superscript)
    return tb


def add_rich_text(
    slide,
    rect: Rect,
    text: str,
    font_name: str = THEME.font_body,
    size_pt: float = 11.5,
    color: RGBColor = THEME.text_dark,
    bold: bool = False,
    italic: bool = False,
    align: PP_ALIGN = PP_ALIGN.LEFT,
    valign: MSO_ANCHOR = MSO_ANCHOR.TOP,
    line_spacing: float = 1.15,
):
    """Single-paragraph rich textbox supporting **bold**, *italic*, _{sub}, ^{sup}."""
    runs = parse_rich_runs(
        text,
        base_color=color,
        size_pt=size_pt,
        font_name=font_name,
        bold=bold,
        italic=italic,
    )
    return add_textbox(
        slide,
        rect,
        [runs],
        default_font=font_name,
        default_size=size_pt,
        default_color=color,
        align=align,
        valign=valign,
        line_spacing=line_spacing,
        space_after_pt=0.0,
    )


def fit_picture_in_rect(slide, img_path: Path, box: Rect):
    """Place an image inscribed in box while strictly preserving aspect ratio."""
    if not img_path.exists():
        raise FileNotFoundError(f"Image not found: {img_path}")
    with Image.open(img_path) as im:
        w, h = im.size
    fitted = compute_inscribed_rect(w, h, box)
    return slide.shapes.add_picture(
        str(img_path),
        Inches(fitted.left),
        Inches(fitted.top),
        width=Inches(fitted.width),
        height=Inches(fitted.height),
    )


# ---------------------------------------------------------------------------
# Reusable Slide Layout Components
# ---------------------------------------------------------------------------


def create_base_slide(
    prs: Presentation,
    eyebrow: str,
    title: str,
    notes: str = "",
):
    """Create a standard content slide matching Avances_MgFe2O4 chrome."""
    slide_num = len(prs.slides) + 1
    if slide_num > TOTAL_SLIDES:
        raise ValueError(f"Slide count exceeds TOTAL_SLIDES ({TOTAL_SLIDES})")

    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_rect_shape(slide, Rect(0, 0, THEME.slide_w, THEME.slide_h), THEME.bg_ivory)

    # Dual-tone vertical pill bar (rust top, steel blue bottom)
    add_rect_shape(slide, Rect(0.55, 0.50, 0.07, 0.64), THEME.steel_blue)
    add_rect_shape(slide, Rect(0.55, 0.50, 0.07, 0.32), THEME.rust_red)

    add_rich_text(
        slide,
        Rect(0.75, 0.50, 10.40, 0.24),
        eyebrow,
        font_name=THEME.font_body,
        size_pt=10.0,
        color=THEME.rust_red,
        bold=True,
    )
    add_rich_text(
        slide,
        Rect(0.75, 0.74, 10.50, 0.46),
        title,
        font_name=THEME.font_display,
        size_pt=24.0,
        color=THEME.text_dark,
        bold=True,
    )
    add_rich_text(
        slide,
        Rect(11.18, 0.56, 1.60, 0.30),
        f"{slide_num:02d} / {TOTAL_SLIDES:02d}",
        font_name=THEME.font_display,
        size_pt=13.0,
        color=THEME.text_muted,
        align=PP_ALIGN.RIGHT,
    )

    add_divider_line(slide, 0.55, 1.25, 12.23)
    add_divider_line(slide, 0.55, 7.10, 12.23)
    add_rich_text(
        slide,
        Rect(0.55, 7.16, 9.00, 0.24),
        FOOTER_LABEL,
        font_name=THEME.font_body,
        size_pt=10.0,
        color=THEME.text_muted,
    )

    if notes:
        slide.notes_slide.notes_text_frame.text = notes
    return slide


def add_left_accent_card(
    slide,
    rect: Rect,
    accent: RGBColor,
    eyebrow: str,
    body_lines: Sequence[str],
    kpi_title: str | None = None,
    body_size: float = 11.0,
    fill: RGBColor = THEME.card_white,
) -> None:
    """Add a white card with left vertical accent bar and padded text."""
    if not body_lines:
        raise ValueError("body_lines must not be empty")

    add_rect_shape(
        slide,
        rect,
        fill_color=fill,
        line_color=THEME.border_tan,
        line_pt=0.75,
        rounded=True,
        corner_adj=0.025,
    )
    add_rect_shape(
        slide,
        Rect(rect.left, rect.top + 0.10, 0.07, rect.height - 0.20),
        fill_color=accent,
    )

    pad_x = rect.left + 0.24
    inner_w = rect.width - 0.44
    cur_y = rect.top + 0.16

    add_rich_text(
        slide,
        Rect(pad_x, cur_y, inner_w, 0.24),
        eyebrow,
        font_name=THEME.font_body,
        size_pt=9.5,
        color=accent,
        bold=True,
    )
    cur_y += 0.25

    if kpi_title:
        add_rich_text(
            slide,
            Rect(pad_x, cur_y, inner_w, 0.34),
            kpi_title,
            font_name=THEME.font_display,
            size_pt=15.0,
            color=THEME.text_dark,
            bold=True,
        )
        cur_y += 0.34

    remaining_h = (rect.top + rect.height - 0.14) - cur_y
    if remaining_h < 0.30:
        raise ValueError(f"Insufficient vertical space in card {rect} for body text")
    paragraphs = [parse_rich_runs(line, base_color=THEME.text_muted, size_pt=body_size) for line in body_lines]
    add_textbox(
        slide,
        Rect(pad_x, cur_y, inner_w, remaining_h),
        paragraphs,
        default_font=THEME.font_body,
        default_size=body_size,
        space_after_pt=4.0,
    )


def add_top_accent_card(
    slide,
    rect: Rect,
    accent: RGBColor,
    badge: str,
    heading: str,
    body_lines: Sequence[str],
    badge_is_box: bool = False,
    body_size: float = 11.0,
    icon_path: Path | None = None,
    heading_size: float = 11.0,
) -> None:
    """Add a card with a top accent bar (used in step grids and pillars)."""
    if not body_lines:
        raise ValueError("body_lines must not be empty")

    add_rect_shape(
        slide,
        rect,
        fill_color=THEME.card_white,
        line_color=THEME.border_tan,
        line_pt=0.75,
        rounded=True,
        corner_adj=0.025,
    )
    add_rect_shape(
        slide,
        Rect(rect.left + 0.18, rect.top + 0.10, rect.width - 0.36, 0.05),
        fill_color=accent,
    )

    pad_x = rect.left + 0.20
    inner_w = rect.width - 0.40
    header_y = rect.top + 0.20

    if icon_path is not None:
        fit_picture_in_rect(slide, icon_path, Rect(pad_x, header_y - 0.03, 0.42, 0.42))
        add_rich_text(
            slide,
            Rect(pad_x + 0.48, header_y + 0.02, inner_w - 0.48, 0.34),
            heading,
            font_name=THEME.font_body,
            size_pt=heading_size,
            color=THEME.text_dark,
            bold=True,
            valign=MSO_ANCHOR.MIDDLE,
        )
        line_y = header_y + 0.44
    elif badge_is_box:
        add_rect_shape(slide, Rect(pad_x, header_y, 0.34, 0.34), fill_color=accent)
        add_rich_text(
            slide,
            Rect(pad_x, header_y, 0.34, 0.34),
            badge,
            font_name=THEME.font_display,
            size_pt=13.0,
            color=THEME.card_white,
            bold=True,
            align=PP_ALIGN.CENTER,
            valign=MSO_ANCHOR.MIDDLE,
        )
        add_rich_text(
            slide,
            Rect(pad_x + 0.44, header_y + 0.04, inner_w - 0.44, 0.28),
            heading,
            font_name=THEME.font_body,
            size_pt=heading_size,
            color=THEME.text_dark,
            bold=True,
        )
        line_y = header_y + 0.44
    else:
        add_rich_text(
            slide,
            Rect(pad_x, header_y, 0.45, 0.30),
            badge,
            font_name=THEME.font_display,
            size_pt=16.0,
            color=accent,
            bold=True,
        )
        add_rich_text(
            slide,
            Rect(pad_x + 0.44, header_y + 0.04, inner_w - 0.44, 0.28),
            heading,
            font_name=THEME.font_body,
            size_pt=heading_size,
            color=THEME.text_dark,
            bold=True,
        )
        line_y = header_y + 0.38

    add_divider_line(slide, pad_x, line_y, inner_w)
    body_y = line_y + 0.10
    body_h = (rect.top + rect.height - 0.16) - body_y
    if body_h < 0.35:
        raise ValueError(f"Insufficient vertical space in top card {rect}")
    paragraphs = [parse_rich_runs(line, base_color=THEME.text_dark, size_pt=body_size) for line in body_lines]
    add_textbox(
        slide,
        Rect(pad_x, body_y, inner_w, body_h),
        paragraphs,
        default_font=THEME.font_body,
        default_size=body_size,
        space_after_pt=4.5,
    )


def add_styled_table(
    slide,
    rect: Rect,
    headers: Sequence[str],
    rows: Sequence[Sequence[str]],
    col_widths: Sequence[float],
    font_size: float = 10.0,
) -> None:
    """Create a dark-header editorial table matching Avances_MgFe2O4."""
    if len(headers) != len(col_widths):
        raise ValueError("headers and col_widths length mismatch")
    if abs(sum(col_widths) - rect.width) > 0.02:
        raise ValueError(f"col_widths sum ({sum(col_widths)}) != rect.width ({rect.width})")
    for r_idx, row in enumerate(rows):
        if len(row) != len(headers):
            raise ValueError(f"Row {r_idx} length ({len(row)}) != headers ({len(headers)})")

    table_shape = slide.shapes.add_table(
        len(rows) + 1,
        len(headers),
        Inches(rect.left),
        Inches(rect.top),
        Inches(rect.width),
        Inches(rect.height),
    )
    table = table_shape.table
    for c_idx, w in enumerate(col_widths):
        table.columns[c_idx].width = Inches(w)

    def format_cell(cell, text: str, bg: RGBColor, fg: RGBColor, bold: bool, align: PP_ALIGN) -> None:
        cell.fill.solid()
        cell.fill.fore_color.rgb = bg
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        cell.margin_left = Inches(0.10)
        cell.margin_right = Inches(0.08)
        cell.margin_top = Inches(0.03)
        cell.margin_bottom = Inches(0.03)
        tf = cell.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.alignment = align
        for spec in parse_rich_runs(text, base_color=fg, size_pt=font_size, bold=bold):
            r = p.add_run()
            r.text = spec.text
            r.font.name = THEME.font_body
            r.font.size = Pt(font_size)
            r.font.bold = spec.bold
            r.font.italic = spec.italic
            r.font.color.rgb = fg
            _set_run_script(r, spec.subscript, spec.superscript)

    for c_idx, h in enumerate(headers):
        align = PP_ALIGN.LEFT if c_idx == 0 else PP_ALIGN.CENTER
        format_cell(table.cell(0, c_idx), h, THEME.text_dark, THEME.card_white, True, align)

    for r_idx, row in enumerate(rows, start=1):
        bg = THEME.card_white if r_idx % 2 == 1 else THEME.panel_sand
        for c_idx, val in enumerate(row):
            align = PP_ALIGN.LEFT if c_idx == 0 else PP_ALIGN.CENTER
            format_cell(table.cell(r_idx, c_idx), val, bg, THEME.text_dark, False, align)


# ---------------------------------------------------------------------------
# Individual Slide Builders
# ---------------------------------------------------------------------------


def build_slide_01_cover(prs: Presentation) -> None:
    """01: Editorial cover slide matching Avances_MgFe2O4."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_rect_shape(slide, Rect(0, 0, THEME.slide_w, THEME.slide_h), THEME.bg_ivory)
    add_rect_shape(slide, Rect(0, 0, THEME.slide_w, 0.08), THEME.steel_blue)
    add_rect_shape(slide, Rect(0, THEME.slide_h - 0.08, THEME.slide_w, 0.08), THEME.rust_red)

    add_rich_text(
        slide,
        Rect(0.95, 1.45, 1.80, 0.30),
        f"01 / {TOTAL_SLIDES:02d}",
        font_name=THEME.font_display,
        size_pt=13.0,
        color=THEME.text_muted,
    )
    add_rich_text(
        slide,
        Rect(0.95, 1.85, 10.50, 0.30),
        "UNIVERSIDAD NACIONAL DE COLOMBIA",
        font_name=THEME.font_body,
        size_pt=12.0,
        color=THEME.ochre_gold,
        bold=True,
    )
    add_textbox(
        slide,
        Rect(0.95, 2.25, 11.20, 2.00),
        [
            parse_rich_runs(
                "MgFe_{2}O_{4} / \u03b1-Fe_{2}O_{3} por co-precipitaci\u00f3n:",
                base_color=THEME.text_dark,
                size_pt=38.0,
                font_name=THEME.font_display,
                bold=True,
            ),
            parse_rich_runs(
                "caracterizaci\u00f3n integral y fotocat\u00e1lisis",
                base_color=THEME.text_dark,
                size_pt=38.0,
                font_name=THEME.font_display,
                bold=True,
            ),
        ],
        default_font=THEME.font_display,
        default_size=38.0,
        line_spacing=1.10,
        space_after_pt=4.0,
    )
    add_rich_text(
        slide,
        Rect(0.95, 4.35, 11.20, 0.42),
        "S\u00edntesis y hallazgos previos \u00b7 espectroscop\u00eda Raman \u00b7 degradaci\u00f3n de azul de metileno \u00b7 propiedades del material",
        font_name=THEME.font_body,
        size_pt=14.0,
        color=THEME.text_muted,
    )
    add_rect_shape(slide, Rect(0.95, 4.95, 2.40, 0.05), THEME.rust_red)
    add_rich_text(
        slide,
        Rect(0.95, 5.25, 10.50, 0.36),
        "Martina Garc\u00eda Mej\u00eda \u00b7 Laura Alejandra Sosa Ballen",
        font_name=THEME.font_body,
        size_pt=15.0,
        color=THEME.text_dark,
        bold=True,
    )
    add_rich_text(
        slide,
        Rect(0.95, 5.70, 10.50, 0.30),
        "T\u00e9cnicas de Caracterizaci\u00f3n B \u2014 Presentaci\u00f3n final 2026",
        font_name=THEME.font_body,
        size_pt=13.0,
        color=THEME.text_muted,
    )


def build_slide_02_synthesis_recap(prs: Presentation, cropped_photos: dict[str, Path]) -> None:
    """02: Condensed synthesis recap (why co-precipitation + stoichiometry + 4 stages)."""
    slide = create_base_slide(
        prs,
        "RECORDATORIO \u00b7 S\u00cdNTESIS Y ESTEQUIOMETR\u00cdA",
        "Ruta de co-precipitaci\u00f3n: mezcla \u00edntima Mg^{2+}:Fe^{3+} (1:2)",
        notes="Recordatorio breve de las l\u00e1minas iniciales: por qu\u00e9 elegimos co-precipitaci\u00f3n (mezcla at\u00f3mica y menor temperatura frente a estado s\u00f3lido), las masas pesadas (4.06 g + 1.31 g) y el flujo de cuatro etapas.",
    )

    add_left_accent_card(
        slide,
        Rect(0.55, 1.40, 12.23, 1.12),
        THEME.ochre_gold,
        "\u00bfPOR QU\u00c9 CO-PRECIPITACI\u00d3N? \u00b7 BALANCE PARA 1 g (5 mmol Mg^{2+} + 10 mmol Fe^{3+})",
        [
            "Precipitar simult\u00e1neamente Fe(OH)_{3} y Mg(OH)_{2} mezcla los cationes a escala molecular y reduce la temperatura de calcinaci\u00f3n a **400\u2013600 \u00b0C** (vs. \u22651100 \u00b0C en estado s\u00f3lido).",
            "**Precursores pesados:** 4.06 g Fe(NO_{3})_{3}\u00b79H_{2}O (+0.5 %) + 1.31 g Mg(NO_{3})_{2}\u00b76H_{2}O (+2.3 %) \u2192 **balance global +0.9 %** (Mg:Fe = 1 : 1.97).",
        ],
        body_size=10.5,
    )

    stages = [
        (
            "01",
            "DISOLUCI\u00d3N & MEZCLA",
            THEME.ochre_gold,
            cropped_photos["disolucion"],
            [
                "Cada nitrato en 25 mL H_{2}O (400 rpm)",
                "Mg^{2+} incorporado poco a poco sobre Fe^{3+}",
                "Homogeneizaci\u00f3n a **600 rpm \u00b7 15 min**",
            ],
        ),
        (
            "02",
            "CO-PRECIPITACI\u00d3N",
            THEME.steel_blue,
            cropped_photos["coprecipitacion"],
            [
                "NH_{4}OH 30 % gota a gota hasta **pH 10\u201311**",
                "Fe(OH)_{3} + Mg(OH)_{2} caf\u00e9 rojizo",
                "Maduraci\u00f3n **95 \u00b0C \u00b7 2 h** + reposo",
            ],
        ),
        (
            "03",
            "LAVADO & SECADO",
            THEME.steel_blue,
            cropped_photos["centrifugado"],
            [
                "**3 lavados** con H_{2}O destilada",
                "Centr\u00edfuga **8800 rpm \u00b7 7 min**/ciclo",
                "Secado en estufa **90 \u00b0C \u00b7 12 h**",
            ],
        ),
        (
            "04",
            "MACERADO & MUFLA",
            THEME.rust_red,
            cropped_photos["macerado"],
            [
                "Deshidroxilaci\u00f3n **300 \u00b0C \u00b7 2 h** + \u00e1gata",
                "Calcinaci\u00f3n **400 \u00b0C \u00b7 2 h** (XRD1)",
                "Recalcinaci\u00f3n **600 \u00b0C \u00b7 2 h** (XRD2)",
            ],
        ),
    ]

    card_w = 2.86
    gap = 0.26
    start_x = 0.55
    card_y = 2.66
    card_h = 3.44

    for idx, (num, heading, accent, photo_path, lines) in enumerate(stages):
        cx = start_x + idx * (card_w + gap)
        card_rect = Rect(cx, card_y, card_w, card_h)
        add_rect_shape(
            slide,
            card_rect,
            fill_color=THEME.card_white,
            line_color=THEME.border_tan,
            line_pt=0.75,
            rounded=True,
            corner_adj=0.025,
        )
        add_rect_shape(slide, Rect(cx + 0.14, card_y + 0.08, card_w - 0.28, 0.045), accent)
        add_rich_text(
            slide,
            Rect(cx + 0.16, card_y + 0.14, 0.40, 0.28),
            num,
            font_name=THEME.font_display,
            size_pt=14.0,
            color=accent,
            bold=True,
        )
        add_rich_text(
            slide,
            Rect(cx + 0.52, card_y + 0.17, card_w - 0.66, 0.26),
            heading,
            font_name=THEME.font_body,
            size_pt=10.0,
            color=THEME.text_dark,
            bold=True,
        )
        fit_picture_in_rect(slide, photo_path, Rect(cx + 0.16, card_y + 0.46, card_w - 0.32, 1.88))
        add_divider_line(slide, cx + 0.16, card_y + 2.40, card_w - 0.32)
        paragraphs = [parse_rich_runs(ln, base_color=THEME.text_dark, size_pt=10.0) for ln in lines]
        add_textbox(
            slide,
            Rect(cx + 0.16, card_y + 2.46, card_w - 0.32, 0.88),
            paragraphs,
            default_font=THEME.font_body,
            default_size=10.0,
            space_after_pt=2.5,
        )
        if idx < len(stages) - 1:
            add_rich_text(
                slide,
                Rect(cx + card_w + 0.02, card_y + 1.45, gap - 0.04, 0.35),
                "\u203a",
                font_name=THEME.font_display,
                size_pt=20.0,
                color=THEME.ochre_gold,
                bold=True,
                align=PP_ALIGN.CENTER,
            )

    add_rect_shape(
        slide,
        Rect(0.55, 6.22, 12.23, 0.76),
        fill_color=THEME.panel_sand,
        line_color=THEME.border_tan,
        line_pt=0.75,
        rounded=True,
        corner_adj=0.02,
    )
    add_rect_shape(slide, Rect(0.55, 6.30, 0.06, 0.60), THEME.steel_blue)
    add_rich_text(
        slide,
        Rect(0.76, 6.28, 11.85, 0.64),
        "**Reacci\u00f3n global en mufla:** 2 Fe(OH)_{3} + Mg(OH)_{2} \u2192 **MgFe_{2}O_{4}** + 4 H_{2}O   |   La p\u00e9rdida parcial de Mg^{2+} en los lavados concuerda con el exceso final de hematita.",
        size_pt=10.5,
        valign=MSO_ANCHOR.MIDDLE,
    )


def build_slide_03_xrd_sem_recap(prs: Presentation, vesta_cropped: Path) -> None:
    """03: Condensed DRX Rietveld + SEM-EDS main findings."""
    slide = create_base_slide(
        prs,
        "RECORDATORIO \u00b7 ESTRUCTURA Y MORFOLOG\u00cdA",
        "DRX y SEM-EDS: mezcla bif\u00e1sica policristalina (~96 : 4)",
        notes="S\u00edntesis de los resultados previos de difracci\u00f3n de rayos X (Rietveld en HighScore Plus 3.0) y microscop\u00eda SEM-EDS: la recalcinaci\u00f3n a 600 \u00b0C mejora la cristalinidad sin cambiar la fase mayoritaria.",
    )

    add_rect_shape(
        slide,
        Rect(0.55, 1.40, 7.20, 2.46),
        fill_color=THEME.card_white,
        line_color=THEME.border_tan,
        line_pt=0.75,
        rounded=True,
        corner_adj=0.02,
    )
    add_rich_text(
        slide,
        Rect(0.75, 1.48, 6.80, 0.22),
        "MODELADO CRISTALOGR\u00c1FICO VESTA \u00b7 HEMATITA (R-3c) + ESPINELA (Fd-3m)",
        font_name=THEME.font_body,
        size_pt=9.5,
        color=THEME.ochre_gold,
        bold=True,
    )
    fit_picture_in_rect(slide, vesta_cropped, Rect(0.75, 1.72, 6.80, 2.06))

    add_styled_table(
        slide,
        Rect(0.55, 3.98, 7.20, 2.94),
        headers=["M\u00e9trica estructural (Cu K\u03b1, 1.5406 \u00c5)", "XRD1 \u00b7 400 \u00b0C", "XRD2 \u00b7 600 \u00b0C"],
        rows=[
            ["Hematita \u03b1-Fe_{2}O_{3} (% peso)", "96.3", "95.3"],
            ["Espinela MgFe_{2}O_{4} (% peso)", "3.7", "4.7"],
            ["R_{wp} / \u03c7^{2} (HighScore Plus 3.0)", "1.46 % / 0.52", "1.54 % / 0.52"],
            ["Par\u00e1metro de red *a* espinela (\u00c5)", "8.350(3)", "**8.381(5)**"],
            ["FWHM global (\u00b0) / D_{Scherrer} (nm)", "0.474 / 18.2 \u00b1 0.9", "0.275 / 28.7 \u00b1 1.6"],
            ["Microdeformaci\u00f3n \u03b5 (W\u2013H)", "0.0006 \u00b1 0.0010 (\u22480)", "0.0019 \u00b1 0.0004"],
        ],
        col_widths=[3.60, 1.80, 1.80],
        font_size=10.0,
    )

    add_left_accent_card(
        slide,
        Rect(7.96, 1.40, 4.82, 1.72),
        THEME.rust_red,
        "DRX \u00b7 EXPANSI\u00d3N DE RED (+0.37 %)",
        [
            "Recalcinar a 600 \u00b0C ordena Mg^{2+} en la espinela; los picos **(220)** en 30.12\u00b0 y **(511)** en 57.03\u00b0 confirman la fase minoritaria.",
        ],
        kpi_title="a_{espinela}: 8.350 \u2192 8.381 \u00c5",
        body_size=10.5,
    )
    add_left_accent_card(
        slide,
        Rect(7.96, 3.26, 4.82, 1.80),
        THEME.steel_blue,
        "MORFOLOG\u00cdA SEM (400 \u00b0C, N = 587\u2013635)",
        [
            "Mediana convergente entre *scikit-image* y *pyclesperanto* (\u0394d_{50} < 1.5 nm); cada grano aglutina **6\u20139 cristalitos DRX**.",
        ],
        kpi_title="d_{50} = 161 nm (media 163\u2013171 nm)",
        body_size=10.5,
    )
    add_left_accent_card(
        slide,
        Rect(7.96, 5.20, 4.82, 1.72),
        THEME.ochre_gold,
        "COMPOSICI\u00d3N EDS (XFLASH 410, 30 kV)",
        [
            "Mg = 0.90 \u00b1 0.10 % peso: l\u00ednea Mg K\u03b1 (1.253 keV) pr\u00f3xima al l\u00edmite de detecci\u00f3n sobre el fondo de Fe, m\u00e1s p\u00e9rdida parcial en lavados.",
        ],
        kpi_title="Fe : Mg \u2248 69.2 : 1 (vs. 4.60 : 1)",
        body_size=10.0,
    )


def build_slide_04_uvvis_recap(prs: Presentation, uvvis_tauc_png: Path) -> None:
    """04: Condensed UV-Vis-NIR Tauc recap using article's latest uvvis_tauc.pdf."""
    slide = create_base_slide(
        prs,
        "RECORDATORIO \u00b7 PROPIEDADES \u00d3PTICAS (UV-VIS-NIR)",
        "Dos bordes de Tauc en el visible confirman la mezcla bif\u00e1sica",
        notes="Resumen \u00f3ptico de reflectancia difusa UV-Vis-NIR (Kubelka-Munk y Tauc): se resuelven los dos bordes de absorci\u00f3n esperados para espinela y hematita, conectando con el ensayo fotocatal\u00edtico.",
    )

    add_rect_shape(
        slide,
        Rect(0.55, 1.40, 12.23, 3.86),
        fill_color=THEME.card_white,
        line_color=THEME.border_tan,
        line_pt=0.75,
        rounded=True,
        corner_adj=0.02,
    )
    fit_picture_in_rect(slide, uvvis_tauc_png, Rect(0.75, 1.48, 11.83, 3.38))
    add_rich_text(
        slide,
        Rect(0.75, 4.90, 11.83, 0.28),
        "Kubelka\u2013Munk F(R) y gr\u00e1ficas de Tauc directa (n = 2) e indirecta (n = 1/2); zona sombreada (695\u2013800 nm): cambio de detector PMT/InGaAs.",
        font_name=THEME.font_body,
        size_pt=10.0,
        color=THEME.text_muted,
        italic=True,
        align=PP_ALIGN.CENTER,
    )

    add_left_accent_card(
        slide,
        Rect(0.55, 5.40, 3.92, 1.56),
        THEME.steel_blue,
        "FASE 1 \u00b7 ESPINELA MgFe_{2}O_{4}",
        [
            "Directo **1.70 \u00b1 0.03 eV**; indirecto extrapolado **1.70 \u00b1 0.02 eV** (R^{2} = 0.989).",
        ],
        kpi_title="E_{g,1} \u2248 1.70 eV",
        body_size=10.5,
    )
    add_left_accent_card(
        slide,
        Rect(4.70, 5.40, 3.92, 1.56),
        THEME.rust_red,
        "FASE 2 \u00b7 HEMATITA \u03b1-Fe_{2}O_{3}",
        [
            "Directo **2.03\u20132.06 eV** (R^{2} = 0.993); indirecto por l\u00ednea base en **2.01 \u00b1 0.01 eV**.",
        ],
        kpi_title="E_{g,2} = 2.01\u20132.06 eV",
        body_size=10.5,
    )
    add_left_accent_card(
        slide,
        Rect(8.86, 5.40, 3.92, 1.56),
        THEME.ochre_gold,
        "R\u00c9GIMEN NIR & PUENTE FUNCIONAL",
        [
            "R\u00e9gimen A (1.10\u20131.45 eV): transiciones *d\u2013d* Fe^{3+} y estados sub-bandgap. Los bordes visibles motivan el ensayo de azul de metileno.",
        ],
        kpi_title="Absorci\u00f3n en rango visible",
        body_size=10.0,
    )


def add_figure_card(
    slide,
    card: Rect,
    figure_png: Path,
    caption: str,
    caption_h: float = 0.52,
) -> None:
    """White card holding an inscribed figure and an italic caption strip at the bottom."""
    add_rect_shape(
        slide,
        card,
        fill_color=THEME.card_white,
        line_color=THEME.border_tan,
        line_pt=0.75,
        rounded=True,
        corner_adj=0.02,
    )
    fit_picture_in_rect(
        slide,
        figure_png,
        Rect(card.left + 0.15, card.top + 0.10, card.width - 0.30, card.height - caption_h - 0.20),
    )
    add_rich_text(
        slide,
        Rect(card.left + 0.25, card.top + card.height - caption_h - 0.02, card.width - 0.50, caption_h),
        caption,
        font_name=THEME.font_body,
        size_pt=10.0,
        color=THEME.text_muted,
        italic=True,
        align=PP_ALIGN.CENTER,
        valign=MSO_ANCHOR.MIDDLE,
    )


def build_slide_05_raman_spectragryph(prs: Presentation, spectragryph_png: Path) -> None:
    """05: Spectragryph spectra against RRUFF references (stacked, with absent-maghemite zones)."""
    slide = create_base_slide(
        prs,
        "NUEVO \u00b7 ESPECTROSCOP\u00cdA RAMAN 1/3",
        "Raman (785 nm): comparaci\u00f3n Spectragryph y referencias RRUFF",
        notes="Espectro de la muestra con l\u00ednea base Adaptive Baseline (Spectragryph) frente a hematita RRUFF R060190 (91.5 % de coincidencia) y magnesioferrita R060869. Se excluye la maghemita R140712 porque se midi\u00f3 a 600 mW, potencia que la convierte t\u00e9rmicamente en hematita (de Faria et al., 1997); en su lugar se sombrean las regiones donde la maghemita tiene bandas y la muestra no. Las l\u00edneas ocres discontinuas marcan los modos esperados de la MgFe2O4 sint\u00e9tica (215, 330, 485, 550 y ~660 cm-1); el hombro en 657.4 cm-1 coincide con la zona A1g pero tambi\u00e9n con Eu(LO) de la hematita desordenada, as\u00ed que no prueba por s\u00ed solo la espinela.",
    )
    add_figure_card(
        slide,
        Rect(0.55, 1.40, 7.95, 5.56),
        spectragryph_png,
        "Bandas grises: maghemita ausente en la muestra. L\u00edneas ocres discontinuas: modos esperados de MgFe2O4 sint\u00e9tica "
        "(215, 330, 485, 550 y ~660 cm^{-1}); A1g sobre el hombro en 657.4 cm^{-1}, ausente en la hematita de referencia "
        "(se solapa con Eu(LO) de hematita desordenada).",
        caption_h=0.82,
    )
    add_left_accent_card(
        slide,
        Rect(8.70, 1.40, 4.08, 5.56),
        THEME.steel_blue,
        "ADQUISICI\u00d3N Y COINCIDENCIA",
        [
            "**Adquisici\u00f3n:** 785 nm, filtro ND 0.1 %, objetivo 50\u00d7, 120 s. L\u00ednea base *Adaptive Baseline* en Spectragryph.",
            "**RRUFF R060190:** 91.5 % de coincidencia con hematita. Magnesioferrita R060869: 11.3 % (fase \u00fanica).",
            "**Sin maghemita:** no hay bandas en ~340\u2013370, ~695\u2013730 ni ~1390\u20131440 cm^{-1} (de Faria *et al.*, 1997).",
            "**R140712 excluida:** se midi\u00f3 a 600 mW y esa potencia convierte la maghemita en hematita desplazada. Aqu\u00ed se evit\u00f3 con el filtro de 0.1 %.",
        ],
        kpi_title="91.5 % \u00b7 hematita R060190",
        body_size=12.0,
    )


def build_slide_06_raman_fityk(prs: Presentation, fityk_png: Path) -> None:
    """06: Fityk Voigt deconvolution (first order and 1312 cm^-1 overtone)."""
    slide = create_base_slide(
        prs,
        "NUEVO \u00b7 ESPECTROSCOP\u00cdA RAMAN 2/3",
        "Deconvoluci\u00f3n Voigt en Fityk (120\u2013750 y 1312 cm\u207b\u00b9)",
        notes="Deconvoluci\u00f3n con Fityk 1.3.1 (Levenberg-Marquardt): ocho componentes Voigt y un pedestal lorentziano ancho. R2 = 0.9976 en 120-750 cm-1 y 0.9970 en todo el intervalo. Los corrimientos de -1.7 a -3.2 cm-1 frente a R060190 son coherentes con cristalitos de ~29 nm.",
    )
    add_figure_card(
        slide,
        Rect(0.55, 1.40, 8.15, 5.56),
        fityk_png,
        "(a) Datos, ajuste total, componentes Voigt y residuales. (b) Banda de segundo orden; zona gris: regi\u00f3n de maghemita (1390\u20131440 cm^{-1}).",
        caption_h=0.72,
    )
    add_left_accent_card(
        slide,
        Rect(8.90, 1.40, 3.88, 5.56),
        THEME.rust_red,
        "AJUSTE FITYK 1.3.1",
        [
            "**Levenberg\u2013Marquardt:** 8 componentes Voigt + pedestal lorentziano; R^{2} = 0.9970 en todo el intervalo.",
            "**Corrimiento al rojo:** \u22121.7 a \u22123.2 cm^{-1} frente a R060190, coherente con cristalitos de ~29 nm.",
            "**Banda ancha 658.3 cm^{-1}** (FWHM 40.4): E_{u}(LO) por desorden, con posible espinela menor.",
            "**1312.4 cm^{-1}** (FWHM 71.9): sobretono 2E_{u}(LO) / dos magnones de la hematita.",
            "El pedestal gris (discontinuo) absorbe el ala de baja frecuencia y el hombro E_{g}(1) (~244 cm^{-1}).",
        ],
        kpi_title="R^{2} = 0.9976 (120\u2013750 cm^{-1})",
        body_size=11.5,
    )


RAMAN_BAND_ROWS: tuple[tuple[str, str, str, str], ...] = (
    ("158.43", "159.27", "\u2014", "Borde del filtro (785 nm)"),
    ("223.48", "222.72", "225.56", "Hematita A_{1g}(1)"),
    ("290.61", "290.42", "292.08", "Hematita E_{g}(2) + E_{g}(3)"),
    ("407.58", "407.47", "409.97", "Hematita E_{g}(4)"),
    ("491.78", "492.80", "496.02", "Hematita A_{1g}(2)"),
    ("608.75", "608.18", "610.01", "Hematita E_{g}(5)"),
    ("657.36", "658.28", "\u2014", "E_{u}(LO) por desorden + posible espinela A_{1g}"),
    ("1322.00", "1312.44", "\u2014", "Hematita 2E_{u}(LO) / dos magnones"),
)


def build_slide_07_raman_assignment(prs: Presentation) -> None:
    """07: Native band table and the honest MgFe2O4 vs maghemite diagnosis."""
    slide = create_base_slide(
        prs,
        "NUEVO \u00b7 ESPECTROSCOP\u00cdA RAMAN 3/3",
        "Asignaci\u00f3n de bandas y diagn\u00f3stico MgFe\u2082O\u2084 vs. maghemita",
        notes="Ocho bandas observadas (Spectragryph, Fityk y RRUFF R060190). El Raman confirma que domina la hematita y descarta maghemita y magnetita, pero no aisla la MgFe2O4 porque la hematita es ~95-96 % en peso y su banda Eu(LO) por desorden se solapa en ~658 cm-1. La espinela se confirma con DRX (persiste a 600 C), EDS (Mg presente) y la ausencia de gamma-Fe2O3 en Raman.",
    )
    add_styled_table(
        slide,
        Rect(0.55, 1.45, 7.90, 4.50),
        ["Spectragryph (cm^{-1})", "Fityk (cm^{-1})", "RRUFF R060190 (cm^{-1})", "Asignaci\u00f3n"],
        RAMAN_BAND_ROWS,
        col_widths=[1.50, 1.20, 1.60, 3.60],
        font_size=10.5,
    )
    add_rich_text(
        slide,
        Rect(0.55, 6.10, 7.90, 0.80),
        "Las cinco bandas de hematita quedan 1.7\u20133.2 cm^{-1} por debajo de R060190 en Fityk (1.3\u20134.2 cm^{-1} en Spectragryph). "
        "La banda en 1322.0 (Spectragryph) y 1312.4 cm^{-1} (Fityk) cae fuera del intervalo de la referencia (183\u20131268 cm^{-1}).",
        font_name=THEME.font_body,
        size_pt=10.0,
        color=THEME.text_muted,
        italic=True,
    )

    cards = (
        (
            THEME.steel_blue,
            "EL RAMAN DESCARTA",
            "Sin \u03b3-Fe_{2}O_{3} ni Fe_{3}O_{4}",
            "Sin bandas en ~350, ~710\u2013720 ni ~1400 cm^{-1} (maghemita) y sin pico agudo en 668\u2013670 cm^{-1} (magnetita).",
        ),
        (
            THEME.rust_red,
            "EL RAMAN CONFIRMA",
            "Domina \u03b1-Fe_{2}O_{3} (91.5 %)",
            "Cinco bandas de hematita. La banda ancha de 658 cm^{-1} se solapa con E_{u}(LO), por lo que el Raman solo no a\u00edsla la MgFe_{2}O_{4}.",
        ),
        (
            THEME.ochre_gold,
            "IDENTIDAD DE LA ESPINELA",
            "Evidencia conjunta \u21d2 MgFe_{2}O_{4}",
            "DRX: la espinela persiste a 600 \u00b0C, sobre la conversi\u00f3n \u03b3\u2192\u03b1. EDS: hay Mg. Raman: no hay \u03b3-Fe_{2}O_{3}.",
        ),
    )
    card_h = 1.80
    gap = (5.56 - 3 * card_h) / 2.0
    for idx, (accent, eyebrow, kpi, body) in enumerate(cards):
        add_left_accent_card(
            slide,
            Rect(8.65, 1.40 + idx * (card_h + gap), 4.13, card_h),
            accent,
            eyebrow,
            [body],
            kpi_title=kpi,
            body_size=11.5,
        )


def build_slide_08_methylene_setup(prs: Presentation, panel_a_path: Path) -> None:
    """08: Methylene Blue experimental setup and colorimetric pipeline."""
    slide = create_base_slide(
        prs,
        "NUEVO \u00b7 FOTOCAT\u00c1LISIS DE AZUL DE METILENO",
        "Dise\u00f1o del ensayo (96 h) y pipeline colorim\u00e9trico",
        notes="Descripci\u00f3n del ensayo de decoloraci\u00f3n de azul de metileno durante 96 horas (23 al 27 de noviembre) comparando duplicados H1/H2 frente a controles C1/C2, calibrados con papel blanco local y balance de evaporaci\u00f3n.",
    )

    add_rect_shape(
        slide,
        Rect(0.55, 1.40, 12.23, 3.46),
        fill_color=THEME.card_white,
        line_color=THEME.border_tan,
        line_pt=0.75,
        rounded=True,
        corner_adj=0.02,
    )
    fit_picture_in_rect(slide, panel_a_path, Rect(0.75, 1.48, 11.83, 3.04))
    add_rich_text(
        slide,
        Rect(0.75, 4.54, 11.83, 0.26),
        "Seguimiento fotogr\u00e1fico bajo luz difusa (D\u00eda 1 vs. D\u00eda 4): vasos con catalizador (H1, H2) frente a controles sin catalizador (C1, C2) y ROIs de referencia blanca.",
        font_name=THEME.font_body,
        size_pt=10.0,
        color=THEME.text_muted,
        italic=True,
        align=PP_ALIGN.CENTER,
    )

    add_top_accent_card(
        slide,
        Rect(0.55, 5.02, 3.92, 1.94),
        THEME.steel_blue,
        "01",
        "MONTAJE EXPERIMENTAL",
        [
            "\u2022 **96 h** (23\u201327 nov.) bajo luz ambiente y solar.",
            "\u2022 Duplicados con catalizador (**H1, H2**) vs. controles (**C1, C2**).",
            "\u2022 Sin adici\u00f3n de oxidantes externos fuertes.",
        ],
        body_size=10.5,
    )
    add_top_accent_card(
        slide,
        Rect(4.70, 5.02, 3.92, 1.94),
        THEME.rust_red,
        "02",
        "COLORIMETR\u00cdA sRGB \u2192 A_{R}",
        [
            "\u2022 **11 tomas** calibradas con papel blanco adyacente.",
            "\u2022 Linealizaci\u00f3n sRGB y absorbancia Beer\u2013Lambert en canal rojo (**A_{R}**).",
            "\u2022 Diferencia perceptual **\u0394E_{2000}** (CIELAB).",
        ],
        body_size=10.5,
    )
    add_top_accent_card(
        slide,
        Rect(8.86, 5.02, 3.92, 1.94),
        THEME.ochre_gold,
        "03",
        "BALANCE POR EVAPORACI\u00d3N",
        [
            "\u2022 El volumen descendi\u00f3 de **100 mL a 80\u201382 mL** en 4 d\u00edas.",
            "\u2022 Correcci\u00f3n de balance de masa para separar concentraci\u00f3n f\u00edsica de degradaci\u00f3n.",
        ],
        body_size=10.5,
    )


def build_slide_09_methylene_kinetics(prs: Presentation, timeseries_path: Path) -> None:
    """09: Methylene Blue 96 h kinetics and control stability."""
    slide = create_base_slide(
        prs,
        "NUEVO \u00b7 RESULTADOS FOTOCATAL\u00cdTICOS",
        "Decoloraci\u00f3n (~53 % en rojo) frente a controles estables",
        notes="Resultados cuantitativos a 24 h (n=6) y 96 h (n=2 en luz difusa): los controles permanecen estables mientras que los vasos H1/H2 alcanzan 53.3 % (53.8 % corregida por volumen) en canal rojo y 79.8 % en verde.",
    )

    add_rect_shape(
        slide,
        Rect(0.55, 1.40, 12.23, 3.88),
        fill_color=THEME.card_white,
        line_color=THEME.border_tan,
        line_pt=0.75,
        rounded=True,
        corner_adj=0.02,
    )
    fit_picture_in_rect(slide, timeseries_path, Rect(0.72, 1.48, 11.89, 3.48))
    add_rich_text(
        slide,
        Rect(0.72, 4.98, 11.89, 0.24),
        "Trayectoria temporal (96 h): (A) absorbancia roja A_{R}(t); (B) degradaci\u00f3n aparente y \u0394E_{2000}; (C) estabilidad de controles pese a la evaporaci\u00f3n (100 \u2192 82 mL).",
        font_name=THEME.font_body,
        size_pt=10.0,
        color=THEME.text_muted,
        italic=True,
        align=PP_ALIGN.CENTER,
    )

    kpi_specs = [
        (
            THEME.steel_blue,
            "CONTROLES C1 / C2 (SIN CATALIZADOR)",
            "A_{R}: 3.22 \u2192 3.08",
            ["Estables durante 4 d\u00edas (3.22 \u00b1 0.18 D\u00eda 1 \u2192 3.08 \u00b1 0.02 D\u00eda 4): descarta fot\u00f3lisis espont\u00e1nea."],
        ),
        (
            THEME.ochre_gold,
            "D\u00cdA 1 (~24 h, n = 6 TOMAS)",
            "7.8 % rojo (\u0394E = 11.9)",
            ["A_{R} = 2.97 \u00b1 0.26; 3.0 \u00b1 5.5 % corregida por evaporaci\u00f3n (7.5\u201312.1 % en luz difusa)."],
        ),
        (
            THEME.rust_red,
            "D\u00cdA 4 (~96 h, n = 2 LUZ DIFUSA)",
            "53.3 % rojo (53.8 % corr.)",
            ["A_{R} cae a 1.44 \u00b1 0.12 (53.3 \u00b1 3.6 % aparente; 53.8 \u00b1 3.6 % corregida por volumen)."],
        ),
        (
            THEME.rust_red,
            "D\u00cdA 4 (n = 2) \u00b7 VERDE Y CIELAB",
            "79.8 % verde \u00b7 \u0394E = 31.8",
            ["Canal verde 79.8 \u00b1 0.5 % (80.0 \u00b1 0.5 % corr.) y contraste \u0394E_{2000} = 31.8 \u00b1 5.0."],
        ),
    ]

    card_w = 2.90
    gap = 0.21
    for idx, (accent, eyebrow, kpi, lines) in enumerate(kpi_specs):
        cx = 0.55 + idx * (card_w + gap)
        add_left_accent_card(
            slide,
            Rect(cx, 5.42, card_w, 1.56),
            accent,
            eyebrow,
            lines,
            kpi_title=kpi,
            body_size=10.0,
        )


def build_slide_10_methylene_mechanism(prs: Presentation) -> None:
    """10: Mechanistic interpretation and kinetic bottlenecks using native diagram."""
    slide = create_base_slide(
        prs,
        "NUEVO \u00b7 LECTURA MECAN\u00cdSTICA",
        "Actividad visible de \u03b1-Fe_{2}O_{3} / MgFe_{2}O_{4} y l\u00edmites cin\u00e9ticos",
        notes="Interpretaci\u00f3n del ensayo: la mezcla bif\u00e1sica muestra actividad bajo luz ambiente sin oxidantes externos fuertes. Se presenta un esquema propuesto acorde con la literatura y las razones de la cin\u00e9tica en escala de d\u00edas.",
    )

    diag_rect = Rect(0.55, 1.40, 6.75, 5.56)
    add_rect_shape(
        slide,
        diag_rect,
        fill_color=THEME.card_white,
        line_color=THEME.border_tan,
        line_pt=0.75,
        rounded=True,
        corner_adj=0.02,
    )
    add_rich_text(
        slide,
        Rect(0.80, 1.56, 6.25, 0.26),
        "ESQUEMA PROPUESTO \u00b7 ACTIVACI\u00d3N EN RANGO VISIBLE",
        font_name=THEME.font_body,
        size_pt=10.0,
        color=THEME.ochre_gold,
        bold=True,
    )

    add_rect_shape(slide, Rect(0.85, 2.02, 6.15, 0.86), THEME.panel_sand, THEME.ochre_gold, 1.0, rounded=True, corner_adj=0.05)
    add_textbox(
        slide,
        Rect(1.05, 2.08, 5.75, 0.74),
        [
            parse_rich_runs("**1. ABSORCI\u00d3N VISIBLE (E_{g} \u2248 1.70\u20132.06 eV)**", base_color=THEME.ochre_gold, size_pt=10.5),
            parse_rich_runs("Luz ambiente/solar excita el sistema bif\u00e1sico MgFe_{2}O_{4} (~1.70 eV) / \u03b1-Fe_{2}O_{3} (2.01\u20132.06 eV).", size_pt=10.5),
        ],
        space_after_pt=2.0,
    )
    add_rich_text(slide, Rect(3.65, 2.90, 0.55, 0.30), "\u2193", font_name=THEME.font_display, size_pt=18.0, color=THEME.ochre_gold, bold=True, align=PP_ALIGN.CENTER)

    add_rect_shape(slide, Rect(0.85, 3.24, 2.92, 1.24), THEME.card_white, THEME.steel_blue, 1.2, rounded=True, corner_adj=0.05)
    add_textbox(
        slide,
        Rect(1.02, 3.34, 2.58, 1.04),
        [
            parse_rich_runs("**MgFe_{2}O_{4} (3.7\u20134.7 %)**", base_color=THEME.steel_blue, size_pt=10.5),
            parse_rich_runs("Semiconductor tipo *n*; favorece separaci\u00f3n interfacial de carga y estabilidad fotoqu\u00edmica.", size_pt=10.0),
        ],
        space_after_pt=3.0,
    )
    add_rect_shape(slide, Rect(4.08, 3.24, 2.92, 1.24), THEME.card_white, THEME.rust_red, 1.2, rounded=True, corner_adj=0.05)
    add_textbox(
        slide,
        Rect(4.25, 3.34, 2.58, 1.04),
        [
            parse_rich_runs("**\u03b1-Fe_{2}O_{3} (95.3\u201396.3 %)**", base_color=THEME.rust_red, size_pt=10.5),
            parse_rich_runs("Fase mayoritaria activa en el visible; domina el borde superior de absorci\u00f3n.", size_pt=10.0),
        ],
        space_after_pt=3.0,
    )
    add_rich_text(slide, Rect(3.75, 3.68, 0.35, 0.32), "+", font_name=THEME.font_display, size_pt=16.0, color=THEME.text_muted, bold=True, align=PP_ALIGN.CENTER)
    add_rich_text(slide, Rect(3.65, 4.50, 0.55, 0.30), "\u2193", font_name=THEME.font_display, size_pt=18.0, color=THEME.steel_blue, bold=True, align=PP_ALIGN.CENTER)

    add_rect_shape(slide, Rect(0.85, 4.84, 6.15, 0.86), THEME.panel_sand, THEME.steel_blue, 1.0, rounded=True, corner_adj=0.05)
    add_textbox(
        slide,
        Rect(1.05, 4.90, 5.75, 0.74),
        [
            parse_rich_runs("**2. V\u00cdA PROPUESTA EN INTERFASE (HIP\u00d3TESIS)**", base_color=THEME.steel_blue, size_pt=10.5),
            parse_rich_runs("Separaci\u00f3n de pares e^{-}/h^{+} y formaci\u00f3n superficial de especies reactivas (p. ej., **\u00b7OH / \u00b7O_{2}^{-}**) sobre el colorante.", size_pt=10.0),
        ],
        space_after_pt=2.0,
    )
    add_rich_text(slide, Rect(3.65, 5.72, 0.55, 0.30), "\u2193", font_name=THEME.font_display, size_pt=18.0, color=THEME.rust_red, bold=True, align=PP_ALIGN.CENTER)

    add_rect_shape(slide, Rect(0.85, 6.06, 6.15, 0.70), THEME.panel_sand, THEME.rust_red, 1.0, rounded=True, corner_adj=0.05)
    add_rich_text(
        slide,
        Rect(1.05, 6.12, 5.75, 0.58),
        "**3. RESULTADO OBSERVADO (n = 2, 96 h):** 53.3 % aparente (53.8 % corr.) en A_{R} y 79.8 % en A_{G} sin oxidantes fuertes.",
        size_pt=10.5,
        valign=MSO_ANCHOR.MIDDLE,
    )

    add_left_accent_card(
        slide,
        Rect(7.52, 1.40, 5.26, 2.38),
        THEME.steel_blue,
        "HALLAZGO PRINCIPAL DEL ENSAYO",
        [
            "La mezcla \u03b1-Fe_{2}O_{3} / MgFe_{2}O_{4} muestra actividad decolorante sobre azul de metileno bajo luz ambiental.",
            "Los controles C1 y C2 permanecen estables (A_{R} = 3.22 \u2192 3.08), descartando fot\u00f3lisis espont\u00e1nea; quedan pendientes pruebas con atrapadores de radicales o en oscuridad para aislar adsorci\u00f3n pura.",
        ],
        kpi_title="Actividad bajo luz ambiental",
        body_size=10.5,
    )
    add_left_accent_card(
        slide,
        Rect(7.52, 3.96, 5.26, 3.00),
        THEME.rust_red,
        "\u00bfPOR QU\u00c9 LA CIN\u00c9TICA ES EN ESCALA DE D\u00cdAS (96 h)?",
        [
            "**1. Fracci\u00f3n minoritaria de espinela:** solo 3.7\u20134.7 % en peso limita la proporci\u00f3n de fase espinela activa.",
            "**2. Baja relaci\u00f3n \u00e1rea / volumen:** los aglomerados SEM de ~161 nm reducen el \u00e1rea expuesta frente a nanopart\u00edculas aisladas.",
            "**3. Condiciones ambientales:** iluminaci\u00f3n ambiente/solar sin adici\u00f3n de oxidantes externos fuertes.",
        ],
        kpi_title="Factores cin\u00e9ticos limitantes",
        body_size=10.5,
    )


def build_slide_11_material_properties(prs: Presentation, magnetic_diagram_png: Path) -> None:
    """11: Intrinsic properties of MgFe2O4 vs alpha-Fe2O3 + magnetic regimes diagram."""
    slide = create_base_slide(
        prs,
        "NUEVO \u00b7 PROPIEDADES DEL MATERIAL",
        "Propiedades electr\u00f3nicas, diel\u00e9ctricas y magn\u00e9ticas de ambas fases",
        notes="S\u00edntesis de la secci\u00f3n de propiedades del material en el art\u00edculo, distinguiendo valores bibliogr\u00e1ficos de fases puras frente a nuestra muestra e integrando el diagrama comparativo de reg\u00edmenes magn\u00e9ticos.",
    )

    # Top-left compact card: MgFe2O4
    add_rect_shape(slide, Rect(0.55, 1.40, 5.95, 2.52), THEME.card_white, THEME.border_tan, 0.75, rounded=True, corner_adj=0.025)
    add_rect_shape(slide, Rect(0.55, 1.50, 0.08, 2.32), THEME.steel_blue)
    add_rich_text(slide, Rect(0.80, 1.52, 5.48, 0.22), "FASE ESPINELA \u00b7 Fd-3m \u00b7 MARCO BIBLIOGR\u00c1FICO", font_name=THEME.font_body, size_pt=9.0, color=THEME.steel_blue, bold=True)
    add_rich_text(
        slide,
        Rect(0.80, 1.74, 5.48, 0.34),
        "Magnesioferrita (MgFe_{2}O_{4})",
        font_name=THEME.font_display,
        size_pt=16.5,
        color=THEME.text_dark,
        bold=True,
    )
    mg_bullets = [
        "\u2022 Espinela parcialmente inversa (\u03b4 \u2248 0.78\u20130.95); semiconductor tipo *n* (*E_{g}* \u2248 2.0 eV en literatura; **1.70 eV aqu\u00ed**).",
        "\u2022 Alta resistividad y bajas p\u00e9rdidas diel\u00e9ctricas (**\u03b5_{r} \u2248 9**, **tan \u03b4 \u2248 0.1** a ~7 MHz por *hopping* *e^{-}/h^{+}*).",
        "\u2022 Ferrimagn\u00e9tica blanda: **M_{s} = 43.35 emu/g** en MgFe_{2}O_{4} pura; transici\u00f3n **T_{C} \u2248 710 K**.",
    ]
    add_textbox(
        slide,
        Rect(0.80, 2.14, 5.48, 1.66),
        [parse_rich_runs(b, base_color=THEME.text_dark, size_pt=10.3) for b in mg_bullets],
        default_size=10.3,
        line_spacing=1.12,
        space_after_pt=3.5,
    )

    # Top-right compact card: Hematite
    add_rect_shape(slide, Rect(6.83, 1.40, 5.95, 2.52), THEME.card_white, THEME.border_tan, 0.75, rounded=True, corner_adj=0.025)
    add_rect_shape(slide, Rect(6.83, 1.50, 0.08, 2.32), THEME.rust_red)
    add_rich_text(slide, Rect(7.08, 1.52, 5.48, 0.22), "FASE MAYORITARIA \u00b7 R-3c (N.\u00ba 167)", font_name=THEME.font_body, size_pt=9.0, color=THEME.rust_red, bold=True)
    add_rich_text(
        slide,
        Rect(7.08, 1.74, 5.48, 0.34),
        "Hematita (\u03b1-Fe_{2}O_{3})",
        font_name=THEME.font_display,
        size_pt=16.5,
        color=THEME.text_dark,
        bold=True,
    )
    hem_bullets = [
        "\u2022 Polimorfo estable del Fe_{2}O_{3} (corind\u00f3n); cristalitos de ~21\u201333 nm en literatura vs. **18\u201329 nm aqu\u00ed**.",
        "\u2022 Antiferromagn\u00e9tica bajo Morin (**T_{M} = 265 K**, espines \u2225 *c*); paramagn\u00e9tica sobre N\u00e9el (**T_{N} = 961 K**).",
        "\u2022 Entre 265 y 961 K: ferromagnetismo d\u00e9bil por *canting* basal; transici\u00f3n a 45\u201350 GPa.",
    ]
    add_textbox(
        slide,
        Rect(7.08, 2.14, 5.48, 1.66),
        [parse_rich_runs(b, base_color=THEME.text_dark, size_pt=10.3) for b in hem_bullets],
        default_size=10.3,
        line_spacing=1.12,
        space_after_pt=3.5,
    )

    # Bottom wide visual card (Option 1 diagram)
    add_rect_shape(slide, Rect(0.55, 4.10, 12.23, 2.86), THEME.card_white, THEME.border_tan, 0.75, rounded=True, corner_adj=0.02)
    fit_picture_in_rect(slide, magnetic_diagram_png, Rect(0.68, 4.18, 11.97, 2.70))


def build_slide_12_heterojunction_apps(
    prs: Presentation,
    band_diagram_png: Path,
    app_icons: dict[str, Path],
) -> None:
    """12: Literature-grounded heterojunction band alignment (Option 2) and icon cards (Option 3)."""
    slide = create_base_slide(
        prs,
        "NUEVO \u00b7 SINERGIA Y APLICACIONES",
        "Acoplamiento \u03b1-Fe_{2}O_{3} / MgFe_{2}O_{4}: potencial y aplicaciones",
        notes="Basado en la discusi\u00f3n bibliogr\u00e1fica del art\u00edculo (Hou 2013, Wu 2014, Su 2014, Kassem 2020): el esquema cualitativo de bandas en interfase y las aplicaciones reportadas para MgFe2O4 y su combinaci\u00f3n con Fe2O3.",
    )

    add_left_accent_card(
        slide,
        Rect(0.55, 1.40, 12.23, 1.24),
        THEME.ochre_gold,
        "POTENCIAL DE HETEROUNI\u00d3N (LITERATURA VS. SISTEMA SINTETIZADO)",
        [
            "En literatura (Hou 2013), acoplar **Fe_{2}O_{3}** con **MgFe_{2}O_{4}** (*E_{g} \u2248 2.0 eV*) alinea los bordes de banda, mejora la separaci\u00f3n *e^{-}/h^{+}* y aporta estabilidad frente a fotocorrosi\u00f3n.",
            "Nuestro polvo coexiste con ambas fases (95 % hematita / 5 % espinela, *E_{g} = 1.70* y *2.01\u20132.06 eV*) y muestra decoloraci\u00f3n visible; confirmar la heterouni\u00f3n y la respuesta magn\u00e9tica requiere enriquecer la espinela.",
        ],
        body_size=9.8,
    )

    apps = [
        (
            "A",
            "FOTOCAT\u00c1LISIS",
            THEME.rust_red,
            app_icons["a"],
            [
                "\u2022 Degradaci\u00f3n org\u00e1nica visible (azul de metileno en 96 h).",
                "\u2022 Acoplamiento con ZnO / TiO_{2} y divisi\u00f3n del agua.",
            ],
        ),
        (
            "B",
            "SEPARACI\u00d3N MAGN\u00c9TICA",
            THEME.steel_blue,
            app_icons["b"],
            [
                "\u2022 Cat\u00e1lisis heterog\u00e9nea y adsorci\u00f3n superficial.",
                "\u2022 Recuperaci\u00f3n con im\u00e1n (M_{s} = 43.35 emu/g en fase pura).",
            ],
        ),
        (
            "C",
            "ALTA FRECUENCIA",
            THEME.ochre_gold,
            app_icons["c"],
            [
                "\u2022 Transformadores y n\u00facleos (\u03b5_{r} \u2248 9, tan \u03b4 \u2248 0.1 a ~7 MHz).",
                "\u2022 Alta T_{C} \u2248 710 K, de inter\u00e9s en espintr\u00f3nica.",
            ],
        ),
        (
            "D",
            "BATER\u00cdAS Y SENSORES",
            THEME.steel_blue,
            app_icons["d"],
            [
                "\u2022 Sensores qu\u00edmicos estables con respuesta r\u00e1pida.",
                "\u2022 Material candidato para bater\u00edas de ion litio.",
            ],
        ),
    ]

    col_w = 3.50
    row_h = 1.97
    gap_x = 0.22
    gap_y = 0.20
    start_y = 2.82

    for idx, (letter, heading, accent, icon_path, lines) in enumerate(apps):
        col = idx % 2
        row = idx // 2
        rx = 0.55 + col * (col_w + gap_x)
        ry = start_y + row * (row_h + gap_y)
        add_top_accent_card(
            slide,
            Rect(rx, ry, col_w, row_h),
            accent,
            letter,
            heading,
            lines,
            icon_path=icon_path,
            heading_size=9.8,
            body_size=9.5,
        )

    # Right band alignment diagram card (Option 2)
    add_rect_shape(slide, Rect(8.05, 2.82, 4.73, 4.14), THEME.card_white, THEME.border_tan, 0.75, rounded=True, corner_adj=0.025)
    fit_picture_in_rect(slide, band_diagram_png, Rect(8.17, 2.92, 4.49, 3.94))


def build_slide_13_conclusions(prs: Presentation) -> None:
    """13: Integrated conclusions and next steps."""
    slide = create_base_slide(
        prs,
        "CIERRE",
        "Conclusiones integrales y hoja de ruta",
        notes="Cierre integral del estudio: recapitulaci\u00f3n de estructura, \u00f3ptica, Raman, azul de metileno y pr\u00f3ximos pasos experimentales.",
    )

    left_rect = Rect(0.55, 1.40, 6.95, 5.56)
    add_rect_shape(slide, left_rect, THEME.card_white, THEME.border_tan, 0.75, rounded=True, corner_adj=0.02)
    add_rect_shape(slide, Rect(0.55, 1.50, 0.07, 5.36), THEME.rust_red)
    add_rich_text(slide, Rect(0.82, 1.56, 6.45, 0.24), "CONCLUSIONES INTEGRALES", font_name=THEME.font_body, size_pt=10.0, color=THEME.rust_red, bold=True)

    conclusions = [
        ("01", "**Mezcla bif\u00e1sica policristalina.** Co-precipitaci\u00f3n produce ~95\u201396 % \u03b1-Fe_{2}O_{3} + ~4\u20135 % MgFe_{2}O_{4} (R_{wp} = 1.46\u20131.54 %); granos SEM de ~161 nm agrupan 6\u20139 cristalitos DRX (18.2 \u2192 28.7 nm)."),
        ("02", "**Evidencia \u00f3ptica y vibracional.** Tauc resuelve 1.70 eV (espinela) y 2.01\u20132.06 eV (hematita); el Raman *(l\u00e1minas 05\u201307)* confirma que domina la hematita (91.5 % de coincidencia) y descarta maghemita y magnetita; junto con DRX y EDS respalda la presencia de MgFe_{2}O_{4}."),
        ("03", "**Decoloraci\u00f3n visible en 96 h.** Bajo luz ambiente, el polvo alcanza ~53 % de degradaci\u00f3n aparente en rojo (53.8 % corr. por volumen; 79.8 % en verde; n = 2) frente a controles estables."),
        ("04", "**Proyecci\u00f3n multifuncional.** El contraste de propiedades entre \u03b1-Fe_{2}O_{3} y MgFe_{2}O_{4} explica el potencial de heterouniones para fotocat\u00e1lisis, adsorci\u00f3n y dispositivos de alta frecuencia."),
    ]
    cy = 1.94
    for idx, (num, text_c) in enumerate(conclusions):
        add_rich_text(slide, Rect(0.82, cy, 0.48, 0.34), num, font_name=THEME.font_display, size_pt=15.0, color=THEME.rust_red, bold=True)
        add_textbox(
            slide,
            Rect(1.36, cy, 5.90, 1.08),
            [parse_rich_runs(text_c, base_color=THEME.text_dark, size_pt=11.0)],
            default_size=11.0,
        )
        if idx < len(conclusions) - 1:
            add_divider_line(slide, 0.82, cy + 1.14, 6.42)
        cy += 1.24

    right_rect = Rect(7.72, 1.40, 5.06, 5.56)
    add_rect_shape(slide, right_rect, THEME.card_white, THEME.border_tan, 0.75, rounded=True, corner_adj=0.02)
    add_rect_shape(slide, Rect(7.72, 1.50, 0.07, 5.36), THEME.steel_blue)
    add_rich_text(slide, Rect(7.98, 1.56, 4.55, 0.24), "PR\u00d3XIMOS PASOS", font_name=THEME.font_body, size_pt=10.0, color=THEME.steel_blue, bold=True)

    next_steps = [
        ("01", "**Maximizar fracci\u00f3n de espinela.** Repetir la s\u00edntesis controlando con mayor precisi\u00f3n el pH y la temperatura de calcinaci\u00f3n para obtener MgFe_{2}O_{4} mayoritaria."),
        ("02", "**Controles fotocatal\u00edticos y UV-Vis.** Seguir el pico de azul de metileno (664 nm) con control en oscuridad, atrapadores de radicales (\u00b7OH / *h^{+}*) y ciclos de re\u00faso."),
        ("03", "**Magnetometr\u00eda VSM y separaci\u00f3n.** Medir curvas *M(H)* (*M_{s}*, *H_{c}*) y evaluar la recuperaci\u00f3n con im\u00e1n en agua frente a muestras enriquecidas en espinela."),
    ]
    cy = 1.98
    for idx, (num, text_n) in enumerate(next_steps):
        add_rich_text(slide, Rect(7.98, cy, 0.48, 0.34), num, font_name=THEME.font_display, size_pt=15.0, color=THEME.steel_blue, bold=True)
        add_textbox(
            slide,
            Rect(8.52, cy, 4.02, 1.38),
            [parse_rich_runs(text_n, base_color=THEME.text_dark, size_pt=11.0)],
            default_size=11.0,
        )
        if idx < len(next_steps) - 1:
            add_divider_line(slide, 7.98, cy + 1.48, 4.55)
        cy += 1.62


# ---------------------------------------------------------------------------
# Entrypoint
# ---------------------------------------------------------------------------


def build_deck() -> Path:
    """Validate sources, derive runtime crops/renders in a temp dir, and save PPTX."""
    app_icons = {
        "a": SLIDE_ASSETS / "icon_a_photocatalysis.png",
        "b": SLIDE_ASSETS / "icon_b_magnetic.png",
        "c": SLIDE_ASSETS / "icon_c_highfreq.png",
        "d": SLIDE_ASSETS / "icon_d_battery.png",
    }
    validate_required_assets(
        [
            AVANCES_ASSETS / "crystalStructure_nobg.png",
            ARTICLE_ASSETS / "Disolucion.jpg",
            ARTICLE_ASSETS / "Coprecipitacion.jpg",
            ARTICLE_ASSETS / "Centrifugado_card.jpg",
            ARTICLE_ASSETS / "Macerado_card.jpg",
            ARTICLE_FIGS / "uvvis_tauc.pdf",
            ARTICLE_FIGS / "raman_spectragryph.pdf",
            ARTICLE_FIGS / "raman_fityk.pdf",
            ARTICLE_FIGS / "methylene_summary_plot.jpg",
            ARTICLE_FIGS / "methylene_time_series.pdf",
            ARTICLE_FIGS / "material_magnetic_regimes.pdf",
            ARTICLE_FIGS / "heterojunction_band_alignment.pdf",
            *app_icons.values(),
        ]
    )

    with tempfile.TemporaryDirectory(prefix="mgfe2o4_deck_") as tmp:
        tmp_dir = Path(tmp)
        uvvis_tauc_png = render_pdf_to_png(ARTICLE_FIGS / "uvvis_tauc.pdf", tmp_dir, "uvvis_tauc")
        raman_spectragryph_png = render_pdf_to_png(ARTICLE_FIGS / "raman_spectragryph.pdf", tmp_dir, "raman_spectragryph")
        raman_fityk_png = render_pdf_to_png(ARTICLE_FIGS / "raman_fityk.pdf", tmp_dir, "raman_fityk")
        timeseries_png = render_pdf_to_png(ARTICLE_FIGS / "methylene_time_series.pdf", tmp_dir, "methylene_time_series")
        magnetic_diagram_png = render_pdf_to_png(ARTICLE_FIGS / "material_magnetic_regimes.pdf", tmp_dir, "material_magnetic_regimes")
        band_diagram_png = render_pdf_to_png(ARTICLE_FIGS / "heterojunction_band_alignment.pdf", tmp_dir, "heterojunction_band_alignment")
        panel_a_png = crop_methylene_panel_a(ARTICLE_FIGS / "methylene_summary_plot.jpg", tmp_dir)
        vesta_cropped = crop_transparent_margins(AVANCES_ASSETS / "crystalStructure_nobg.png", tmp_dir, "vesta_cropped.png")

        cropped_photos = {
            "disolucion": prepare_cropped_photo(ARTICLE_ASSETS / "Disolucion.jpg", tmp_dir, "disolucion.jpg", 1.35, vertical_bias=0.55),
            "coprecipitacion": prepare_cropped_photo(ARTICLE_ASSETS / "Coprecipitacion.jpg", tmp_dir, "coprecipitacion.jpg", 1.35, vertical_bias=0.55),
            "centrifugado": prepare_cropped_photo(ARTICLE_ASSETS / "Centrifugado_card.jpg", tmp_dir, "centrifugado.jpg", 1.35, vertical_bias=0.50),
            "macerado": prepare_cropped_photo(ARTICLE_ASSETS / "Macerado_card.jpg", tmp_dir, "macerado.jpg", 1.35, vertical_bias=0.50),
        }

        prs = Presentation()
        prs.slide_width = Inches(THEME.slide_w)
        prs.slide_height = Inches(THEME.slide_h)

        build_slide_01_cover(prs)
        build_slide_02_synthesis_recap(prs, cropped_photos)
        build_slide_03_xrd_sem_recap(prs, vesta_cropped)
        build_slide_04_uvvis_recap(prs, uvvis_tauc_png)

        # Raman (Slides 05-07)
        build_slide_05_raman_spectragryph(prs, raman_spectragryph_png)
        build_slide_06_raman_fityk(prs, raman_fityk_png)
        build_slide_07_raman_assignment(prs)

        # Methylene Blue (Slides 08-10)
        build_slide_08_methylene_setup(prs, panel_a_png)
        build_slide_09_methylene_kinetics(prs, timeseries_png)
        build_slide_10_methylene_mechanism(prs)

        # Material Properties & Synthesis of Findings (Slides 11-13)
        build_slide_11_material_properties(prs, magnetic_diagram_png)
        build_slide_12_heterojunction_apps(prs, band_diagram_png, app_icons)
        build_slide_13_conclusions(prs)

        OUTPUT_PPTX.parent.mkdir(parents=True, exist_ok=True)
        prs.save(str(OUTPUT_PPTX))
    return OUTPUT_PPTX


if __name__ == "__main__":
    saved = build_deck()
    print(f"Generated: {saved} ({TOTAL_SLIDES} slides)")
