"""Generate clean schematic and material-property figures for article & final slides.

Outputs:
- article/figs/spinel_cation_distribution.pdf
- article/figs/material_magnetic_regimes.pdf
- article/figs/heterojunction_band_alignment.pdf
- slides/final/assets/icon_{a_photocatalysis,b_magnetic,c_highfreq,d_battery}.png
"""

from pathlib import Path
import numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.patches import Arc, Circle, FancyBboxPatch, Polygon


REPO_ROOT = Path(__file__).resolve().parent.parent
ARTICLE_FIGS = REPO_ROOT / "article" / "figs"
SLIDE_ASSETS = REPO_ROOT / "slides" / "final" / "assets"

# Shared editorial palette matching Avances/Final slides and project figures
CARD_WHITE = "#FFFFFF"
PANEL_SAND = "#F8F4EC"
BORDER_TAN = "#DCD2C2"
TEXT_DARK = "#23262B"
TEXT_MUTED = "#5F5A52"
RUST_RED = "#A8432B"
RUST_SOFT = "#F3E1DC"
STEEL_BLUE = "#2F6390"
BLUE_SOFT = "#E1EAF2"
OCHRE_GOLD = "#8A5A12"
OCHRE_SOFT = "#F5ECDC"
PARAMAG_GREY = "#EDE9E1"

plt.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "axes.edgecolor": BORDER_TAN,
        "axes.linewidth": 0.9,
        "pdf.fonttype": 42,
        "ps.fonttype": 42,
    }
)


def build_spinel_cation_distribution(out_path: Path) -> None:
    """Create intuitive visual of tetrahedral (A) vs octahedral (B) sites & inversion delta."""
    fig = plt.figure(figsize=(9.2, 3.65), facecolor=CARD_WHITE)
    gs = fig.add_gridspec(1, 2, width_ratios=[1.05, 1.32], wspace=0.10)

    # --- Left: Polyhedral coordination (Site A vs Site B) ---
    ax = fig.add_subplot(gs[0, 0])
    ax.set_facecolor(CARD_WHITE)
    ax.set_xlim(0, 10.2)
    ax.set_ylim(0, 6.9)
    ax.set_aspect("equal", adjustable="box")
    ax.axis("off")
    ax.set_title(
        "Sitios intersticiales en la red de O$^{2-}$ (FCC)",
        fontsize=9.6,
        fontweight="bold",
        color=TEXT_DARK,
        loc="left",
        pad=6,
    )

    # Box A: Tetrahedral site (coord 4)
    ax.add_patch(
        FancyBboxPatch(
            (0.2, 3.60),
            9.8,
            3.00,
            boxstyle="round,pad=0.06,rounding_size=0.22",
            facecolor=PANEL_SAND,
            edgecolor=STEEL_BLUE,
            lw=1.1,
        )
    )
    ax.text(0.55, 6.20, "Sitio tetraédrico A (coordinación 4)", fontsize=8.8, fontweight="bold", color=STEEL_BLUE)
    # Draw 3D tetrahedron
    ox_top, ox_l, ox_r, ox_back = (2.05, 5.72), (0.95, 4.10), (3.15, 4.10), (2.42, 4.62)
    ax.add_patch(Polygon([ox_top, ox_l, ox_r], closed=True, facecolor=BLUE_SOFT, edgecolor=STEEL_BLUE, lw=1.35, alpha=0.85))
    for pt in (ox_top, ox_l, ox_r):
        ax.plot([pt[0], ox_back[0]], [pt[1], ox_back[1]], color=STEEL_BLUE, lw=1.0, ls="--")
    for ox, oy in (ox_top, ox_l, ox_r, ox_back):
        ax.add_patch(Circle((ox, oy), 0.17, facecolor=RUST_RED, edgecolor=CARD_WHITE, lw=0.7, zorder=5))
    ax.add_patch(Circle((2.05, 4.68), 0.25, facecolor=STEEL_BLUE, edgecolor=CARD_WHITE, lw=0.9, zorder=6))
    ax.text(
        4.05,
        4.82,
        "1 sitio A ocupado por fórmula\n• Rodeado por 4 aniones O$^{2-}$\n• Cavidad más compacta",
        fontsize=7.9,
        color=TEXT_DARK,
        va="center",
    )

    # Box B: Octahedral site (coord 6)
    ax.add_patch(
        FancyBboxPatch(
            (0.2, 0.20),
            9.8,
            3.00,
            boxstyle="round,pad=0.06,rounding_size=0.22",
            facecolor=PANEL_SAND,
            edgecolor=OCHRE_GOLD,
            lw=1.1,
        )
    )
    ax.text(0.55, 2.80, "Sitio octaédrico B (coordinación 6)", fontsize=8.8, fontweight="bold", color=OCHRE_GOLD)
    # Draw true 3D octahedron wireframe + filled faces
    p_n = (2.05, 2.52)
    p_s = (2.05, 0.44)
    p_w = (0.92, 1.48)
    p_e = (3.18, 1.48)
    p_f = (1.60, 1.22)  # front
    p_b = (2.50, 1.74)  # back
    ax.add_patch(Polygon([p_n, p_w, p_s, p_e], closed=True, facecolor=OCHRE_SOFT, edgecolor=OCHRE_GOLD, lw=1.35, alpha=0.85))
    for pt in (p_n, p_s, p_w, p_e):
        ax.plot([pt[0], p_f[0]], [pt[1], p_f[1]], color=OCHRE_GOLD, lw=1.15)
        ax.plot([pt[0], p_b[0]], [pt[1], p_b[1]], color=OCHRE_GOLD, lw=0.95, ls="--")
    for ox, oy in (p_n, p_s, p_w, p_e, p_f, p_b):
        ax.add_patch(Circle((ox, oy), 0.16, facecolor=RUST_RED, edgecolor=CARD_WHITE, lw=0.7, zorder=5))
    ax.add_patch(Circle((2.05, 1.48), 0.25, facecolor=OCHRE_GOLD, edgecolor=CARD_WHITE, lw=0.9, zorder=6))
    ax.text(
        4.05,
        1.45,
        "2 sitios B ocupados por fórmula\n• Rodeado por 6 aniones O$^{2-}$\n• Mayor cavidad (acomoda Mg$^{2+}$)",
        fontsize=7.9,
        color=TEXT_DARK,
        va="center",
    )

    # --- Right: Cation occupation by inversion degree delta ---
    ax2 = fig.add_subplot(gs[0, 1])
    ax2.set_facecolor(CARD_WHITE)
    ax2.set_xlim(0, 11.4)
    ax2.set_ylim(0, 7.2)
    ax2.set_aspect("equal", adjustable="box")
    ax2.axis("off")
    ax2.set_title(
        "Distribución catiónica según el grado de inversión $\\delta$",
        fontsize=9.6,
        fontweight="bold",
        color=TEXT_DARK,
        loc="left",
        pad=6,
    )

    # Legend strip for cations + oxygen
    ax2.add_patch(Circle((0.55, 6.72), 0.18, facecolor=OCHRE_GOLD, edgecolor=CARD_WHITE, lw=0.7))
    ax2.text(0.90, 6.72, "$M^{2+}$ (Mg$^{2+}$, Zn$^{2+}$...)", fontsize=7.6, va="center", color=TEXT_DARK)
    ax2.add_patch(Circle((5.10, 6.72), 0.18, facecolor=STEEL_BLUE, edgecolor=CARD_WHITE, lw=0.7))
    ax2.text(5.45, 6.72, "Fe$^{3+}$", fontsize=7.6, va="center", color=TEXT_DARK)
    ax2.add_patch(Circle((7.50, 6.72), 0.16, facecolor=RUST_RED, edgecolor=CARD_WHITE, lw=0.7))
    ax2.text(7.82, 6.72, "O$^{2-}$ (red fija)", fontsize=7.6, va="center", color=TEXT_DARK)

    ax2.text(5.88, 6.04, "Sitio A (1)", fontsize=8.2, fontweight="bold", color=STEEL_BLUE, ha="center")
    ax2.text(9.05, 6.04, "Sitios B (2)", fontsize=8.2, fontweight="bold", color=OCHRE_GOLD, ha="center")

    cases = [
        (4.15, "Espinela normal", "δ = 0 (ej. ZnFe$_2$O$_4$)", "M", ["Fe", "Fe"], PARAMAG_GREY, BORDER_TAN, False),
        (2.15, "Parcialmente inversa", "δ ≈ 0.78–0.95 (MgFe$_2$O$_4$)", "Fe/M", ["M/Fe", "Fe"], BLUE_SOFT, STEEL_BLUE, True),
        (0.15, "Espinela inversa", "δ = 1 (ej. NiFe$_2$O$_4$)", "Fe", ["M", "Fe"], PARAMAG_GREY, BORDER_TAN, False),
    ]
    col_map = {"M": OCHRE_GOLD, "Fe": STEEL_BLUE}

    for y0, label, sub, a_sym, b_syms, bg_col, edge_col, is_mixed in cases:
        ax2.add_patch(
            FancyBboxPatch(
                (0.15, y0),
                11.1,
                1.62,
                boxstyle="round,pad=0.04,rounding_size=0.18",
                facecolor=bg_col,
                edgecolor=edge_col,
                lw=1.1,
            )
        )
        ax2.text(0.45, y0 + 1.04, label, fontsize=8.8, fontweight="bold", color=TEXT_DARK, va="center")
        ax2.text(0.45, y0 + 0.50, sub, fontsize=7.7, color=TEXT_MUTED, va="center")

        # Site A container
        ax2.add_patch(
            FancyBboxPatch(
                (4.95, y0 + 0.22),
                1.90,
                1.18,
                boxstyle="round,pad=0.02,rounding_size=0.15",
                facecolor=CARD_WHITE,
                edgecolor=BORDER_TAN,
                lw=0.9,
            )
        )
        ax_x, ax_y = 5.90, y0 + 0.86 if is_mixed else y0 + 0.81
        if is_mixed:
            # ~85% Fe3+, ~15% Mg2+
            ax2.add_patch(Circle((ax_x, ax_y), 0.34, facecolor=STEEL_BLUE, edgecolor=CARD_WHITE, lw=0.8))
            ax2.add_patch(patches.Wedge((ax_x, ax_y), 0.34, -28, 28, facecolor=OCHRE_GOLD, edgecolor=CARD_WHITE, lw=0.7))
            ax2.text(ax_x, y0 + 0.34, "δ Fe / (1−δ) Mg", fontsize=6.0, fontweight="bold", color=STEEL_BLUE, ha="center", va="center")
        else:
            ax2.add_patch(Circle((ax_x, ax_y), 0.34, facecolor=col_map[a_sym], edgecolor=CARD_WHITE, lw=0.8))
            ax2.text(ax_x, ax_y, a_sym, fontsize=8.2, fontweight="bold", color=CARD_WHITE, ha="center", va="center")

        # Site B container
        ax2.add_patch(
            FancyBboxPatch(
                (7.25, y0 + 0.22),
                3.60,
                1.18,
                boxstyle="round,pad=0.02,rounding_size=0.15",
                facecolor=CARD_WHITE,
                edgecolor=BORDER_TAN,
                lw=0.9,
            )
        )
        for bi, sym in enumerate(b_syms):
            bx = 8.20 + bi * 1.65
            by = y0 + 0.86 if is_mixed else y0 + 0.81
            if is_mixed and bi == 0:
                ax2.add_patch(Circle((bx, by), 0.34, facecolor=OCHRE_GOLD, edgecolor=CARD_WHITE, lw=0.8))
                ax2.add_patch(patches.Wedge((bx, by), 0.34, -28, 28, facecolor=STEEL_BLUE, edgecolor=CARD_WHITE, lw=0.7))
                ax2.text(bx, y0 + 0.34, "δ Mg / (1−δ) Fe", fontsize=6.0, fontweight="bold", color=OCHRE_GOLD, ha="center", va="center")
            else:
                ax2.add_patch(Circle((bx, by), 0.34, facecolor=col_map[sym], edgecolor=CARD_WHITE, lw=0.8))
                ax2.text(bx, by, sym, fontsize=8.2, fontweight="bold", color=CARD_WHITE, ha="center", va="center")

    fig.subplots_adjust(left=0.015, right=0.985, top=0.88, bottom=0.03)
    fig.savefig(out_path, dpi=300, facecolor=CARD_WHITE)
    plt.close(fig)


def build_option1_magnetic_diagram(out_path: Path) -> None:
    """Option 1: Magnetic regimes vs T + spin ordering schematic (exported as vector PDF)."""
    fig = plt.figure(figsize=(11.2, 2.45), facecolor=CARD_WHITE)
    gs = fig.add_gridspec(1, 2, width_ratios=[1.92, 1.15], wspace=0.10)

    # --- Left: Temperature regime timeline ---
    ax = fig.add_subplot(gs[0, 0])
    ax.set_facecolor(CARD_WHITE)

    y_hem = 1.05
    h_bar = 0.52
    ax.add_patch(FancyBboxPatch((0, y_hem), 265, h_bar, boxstyle="round,pad=0,rounding_size=0.02",
                                facecolor=BLUE_SOFT, edgecolor=BORDER_TAN, lw=1.0))
    ax.add_patch(FancyBboxPatch((265, y_hem), 961 - 265, h_bar, boxstyle="round,pad=0,rounding_size=0.02",
                                facecolor=RUST_SOFT, edgecolor=RUST_RED, lw=1.2))
    ax.add_patch(FancyBboxPatch((961, y_hem), 1100 - 961, h_bar, boxstyle="round,pad=0,rounding_size=0.02",
                                facecolor=PARAMAG_GREY, edgecolor=BORDER_TAN, lw=1.0))

    ax.text(132.5, y_hem + h_bar / 2, "AFM\n(↑↓ ∥ c)", ha="center", va="center", fontsize=8.4, fontweight="bold", color=TEXT_DARK)
    ax.text(613, y_hem + h_bar / 2, "Ferromagnetismo débil (canting en plano basal)", ha="center", va="center", fontsize=8.6, fontweight="bold", color=RUST_RED)
    ax.text(1030.5, y_hem + h_bar / 2, "Para-\nmag.", ha="center", va="center", fontsize=8.0, color=TEXT_MUTED)

    y_mg = 0.22
    ax.add_patch(FancyBboxPatch((0, y_mg), 710, h_bar, boxstyle="round,pad=0,rounding_size=0.02",
                                facecolor=BLUE_SOFT, edgecolor=STEEL_BLUE, lw=1.2))
    ax.add_patch(FancyBboxPatch((710, y_mg), 1100 - 710, h_bar, boxstyle="round,pad=0,rounding_size=0.02",
                                facecolor=PARAMAG_GREY, edgecolor=BORDER_TAN, lw=1.0))

    ax.text(505, y_mg + h_bar / 2, "Ferrimagnética blanda\nM$_s$ = 43.35 emu/g (MgFe$_2$O$_4$ pura)",
            ha="center", va="center", fontsize=8.3, fontweight="bold", color=STEEL_BLUE)
    ax.text(905, y_mg + h_bar / 2, "Paramagnética", ha="center", va="center", fontsize=8.6, color=TEXT_MUTED)

    ax.axvline(298, color=OCHRE_GOLD, ls="--", lw=1.3, zorder=5)
    ax.text(308, 1.76, "T$_{amb}$ ≈ 298 K", fontsize=8.3, fontweight="bold", color=OCHRE_GOLD, va="bottom")

    ax.text(262, y_hem - 0.08, "T$_M$ = 265 K", ha="right", va="top", fontsize=8.0, fontweight="bold", color=RUST_RED)
    ax.text(961, y_hem - 0.08, "T$_N$ = 961 K", ha="center", va="top", fontsize=8.0, fontweight="bold", color=RUST_RED)
    ax.text(710, y_mg + h_bar + 0.06, "T$_C$ ≈ 710 K (Lee 1999)", ha="center", va="bottom", fontsize=8.0, fontweight="bold", color=STEEL_BLUE)

    ax.set_yticks([y_mg + h_bar / 2, y_hem + h_bar / 2])
    ax.set_yticklabels(["MgFe$_2$O$_4$\n(espinela)", "α-Fe$_2$O$_3$\n(hematita)"], fontsize=9.2, fontweight="bold", color=TEXT_DARK)
    ax.set_xlim(0, 1100)
    ax.set_ylim(-0.02, 1.98)
    ax.set_xticks([0, 265, 500, 710, 961, 1100])
    ax.set_xlabel("Temperatura (K) — valores de referencia en fases puras", fontsize=8.8, color=TEXT_MUTED)
    ax.set_title("Regímenes magnéticos vs. temperatura", fontsize=10.5, fontweight="bold", color=TEXT_DARK, loc="left", pad=6)
    for spine in ("top", "right", "left"):
        ax.spines[spine].set_visible(False)
    ax.spines["bottom"].set_color(BORDER_TAN)
    ax.tick_params(axis="y", length=0)
    ax.tick_params(axis="x", labelsize=8.3, colors=TEXT_MUTED)

    # --- Right: Spin ordering schematics ---
    ax2 = fig.add_subplot(gs[0, 1])
    ax2.set_facecolor(CARD_WHITE)
    ax2.set_xlim(0, 10.6)
    ax2.set_ylim(0, 6.2)
    ax2.set_aspect("equal", adjustable="box")
    ax2.axis("off")
    ax2.set_title("Origen microscópico del momento neto", fontsize=9.5, fontweight="bold", color=TEXT_DARK, loc="left", pad=6)

    ax2.add_patch(FancyBboxPatch((0.2, 3.25), 10.1, 2.65, boxstyle="round,pad=0.08,rounding_size=0.25",
                                 facecolor=PANEL_SAND, edgecolor=RUST_RED, lw=1.0))
    ax2.text(0.55, 5.45, "α-Fe$_2$O$_3$ (265–961 K): inclinación (canting)", fontsize=7.6, fontweight="bold", color=RUST_RED)
    ax2.annotate("", xy=(3.0, 4.78), xytext=(1.1, 4.45), arrowprops=dict(arrowstyle="->", lw=2.0, color=RUST_RED))
    ax2.annotate("", xy=(1.1, 3.75), xytext=(3.0, 4.02), arrowprops=dict(arrowstyle="->", lw=2.0, color=RUST_RED))
    ax2.text(3.45, 4.25, "→", fontsize=12, fontweight="bold", color=TEXT_MUTED, va="center")
    ax2.annotate("", xy=(5.05, 4.25), xytext=(4.25, 4.25), arrowprops=dict(arrowstyle="->", lw=2.2, color=TEXT_DARK))
    ax2.text(5.3, 4.25, "M$_{neto}$ muy débil\n(espines casi opuestos)", fontsize=7.6, color=TEXT_DARK, va="center")

    ax2.add_patch(FancyBboxPatch((0.2, 0.25), 10.1, 2.65, boxstyle="round,pad=0.08,rounding_size=0.25",
                                 facecolor=PANEL_SAND, edgecolor=STEEL_BLUE, lw=1.0))
    ax2.text(0.55, 2.45, "MgFe$_2$O$_4$ (δ≈0.8–0.95): ferrimagnetismo", fontsize=7.6, fontweight="bold", color=STEEL_BLUE)
    ax2.text(0.55, 1.32, "A:", fontsize=8.3, fontweight="bold", color=TEXT_DARK, va="center")
    ax2.annotate("", xy=(1.35, 1.95), xytext=(1.35, 0.72), arrowprops=dict(arrowstyle="->", lw=2.0, color=STEEL_BLUE))
    ax2.text(1.70, 1.32, "Fe$^{3+}$", fontsize=7.6, color=TEXT_MUTED, va="center")
    ax2.text(2.90, 1.32, "B:", fontsize=8.3, fontweight="bold", color=TEXT_DARK, va="center")
    ax2.annotate("", xy=(3.65, 0.72), xytext=(3.65, 1.95), arrowprops=dict(arrowstyle="->", lw=2.0, color=OCHRE_GOLD))
    ax2.add_patch(Circle((4.45, 1.32), 0.42, facecolor=CARD_WHITE, edgecolor=TEXT_MUTED, lw=1.1, ls="--"))
    ax2.text(4.45, 1.32, "Mg", fontsize=6.8, ha="center", va="center", color=TEXT_MUTED, fontweight="bold")
    ax2.text(5.15, 1.32, "→", fontsize=11, fontweight="bold", color=TEXT_MUTED, va="center")
    ax2.annotate("", xy=(6.25, 1.98), xytext=(6.25, 0.70), arrowprops=dict(arrowstyle="->", lw=2.4, color=STEEL_BLUE))
    ax2.text(6.60, 1.32, "M$_{neto}$ ≠ 0\n(Mg$^{2+}$: 0 μ$_B$)", fontsize=7.6, color=TEXT_DARK, va="center")

    fig.subplots_adjust(left=0.095, right=0.985, top=0.88, bottom=0.17)
    fig.savefig(out_path, dpi=300, facecolor=CARD_WHITE)
    plt.close(fig)


def build_option2_band_alignment(out_path: Path) -> None:
    """Option 2: Qualitative heterojunction band alignment schematic (Hou et al., 2013)."""
    fig, ax = plt.subplots(figsize=(5.3, 4.15), facecolor=CARD_WHITE)
    ax.set_facecolor(CARD_WHITE)
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 8.8)
    ax.axis("off")

    ax.text(5.0, 8.45, "Acoplamiento propuesto en interfase (esquema cualitativo)",
            ha="center", va="top", fontsize=9.8, fontweight="bold", color=TEXT_DARK)
    ax.text(5.0, 8.00, "Referencia bibliográfica: Hou et al. (2013) — sin potenciales medidos en muestra",
            ha="center", va="top", fontsize=7.6, style="italic", color=TEXT_MUTED)

    ax.add_patch(FancyBboxPatch((0.8, 4.95), 3.3, 1.55, boxstyle="round,pad=0.05,rounding_size=0.18",
                                facecolor=BLUE_SOFT, edgecolor=STEEL_BLUE, lw=1.4))
    ax.add_patch(FancyBboxPatch((0.8, 1.85), 3.3, 1.35, boxstyle="round,pad=0.05,rounding_size=0.18",
                                facecolor=BLUE_SOFT, edgecolor=STEEL_BLUE, lw=1.4))
    ax.text(2.45, 5.72, "Banda de conducción (BC)", ha="center", va="center", fontsize=7.3, fontweight="bold", color=STEEL_BLUE)
    ax.text(2.45, 2.52, "Banda de valencia (BV)", ha="center", va="center", fontsize=7.3, fontweight="bold", color=STEEL_BLUE)
    ax.text(2.45, 0.95, "MgFe$_2$O$_4$ (tipo n)\nE$_g$ ≈ 1.70 eV (aquí) · ~2.0 eV (lit.)",
            ha="center", va="center", fontsize=8.2, fontweight="bold", color=STEEL_BLUE)

    ax.add_patch(FancyBboxPatch((5.9, 4.15), 3.3, 1.50, boxstyle="round,pad=0.05,rounding_size=0.18",
                                facecolor=RUST_SOFT, edgecolor=RUST_RED, lw=1.4))
    ax.add_patch(FancyBboxPatch((5.9, 1.05), 3.3, 1.35, boxstyle="round,pad=0.05,rounding_size=0.18",
                                facecolor=RUST_SOFT, edgecolor=RUST_RED, lw=1.4))
    ax.text(7.55, 4.90, "Banda de conducción (BC)", ha="center", va="center", fontsize=7.3, fontweight="bold", color=RUST_RED)
    ax.text(7.55, 1.72, "Banda de valencia (BV)", ha="center", va="center", fontsize=7.3, fontweight="bold", color=RUST_RED)
    ax.text(7.55, 0.35, "α-Fe$_2$O$_3$ (95–96 %)\nE$_g$ = 2.01–2.06 eV",
            ha="center", va="center", fontsize=8.2, fontweight="bold", color=RUST_RED)

    ax.plot([5.0, 5.0], [1.1, 6.7], color=BORDER_TAN, ls=":", lw=1.4)
    ax.text(5.0, 6.95, "Interfase", ha="center", va="bottom", fontsize=7.8, color=TEXT_MUTED, fontweight="bold")

    ax.annotate("", xy=(1.35, 4.95), xytext=(1.35, 3.20),
                arrowprops=dict(arrowstyle="->", lw=1.8, color=OCHRE_GOLD))
    ax.text(1.90, 4.08, "hν\n(vis.)", ha="center", va="center", fontsize=8.0, fontweight="bold", color=OCHRE_GOLD)

    ax.annotate("", xy=(8.65, 4.15), xytext=(8.65, 2.40),
                arrowprops=dict(arrowstyle="->", lw=1.8, color=OCHRE_GOLD))
    ax.text(9.22, 3.28, "hν\n(vis.)", ha="center", va="center", fontsize=8.0, fontweight="bold", color=OCHRE_GOLD)

    ax.add_patch(Circle((3.65, 5.15), 0.23, facecolor=STEEL_BLUE, edgecolor=CARD_WHITE, lw=0.8, zorder=6))
    ax.text(3.65, 5.15, "e⁻", ha="center", va="center", fontsize=7.5, color=CARD_WHITE, fontweight="bold", zorder=7)
    ax.add_patch(Circle((6.35, 2.20), 0.23, facecolor=RUST_RED, edgecolor=CARD_WHITE, lw=0.8, zorder=6))
    ax.text(6.35, 2.20, "h⁺", ha="center", va="center", fontsize=7.5, color=CARD_WHITE, fontweight="bold", zorder=7)

    ax.annotate("", xy=(6.05, 4.65), xytext=(3.92, 5.12),
                arrowprops=dict(arrowstyle="->", lw=1.8, color=STEEL_BLUE, connectionstyle="arc3,rad=-0.12"))
    ax.text(5.0, 5.32, "e⁻", ha="center", va="bottom", fontsize=8.2, fontweight="bold", color=STEEL_BLUE)

    ax.annotate("", xy=(3.95, 2.75), xytext=(6.08, 2.22),
                arrowprops=dict(arrowstyle="->", lw=1.8, color=RUST_RED, connectionstyle="arc3,rad=-0.12"))
    ax.text(5.0, 2.72, "h⁺", ha="center", va="bottom", fontsize=8.2, fontweight="bold", color=RUST_RED)

    ax.annotate("O$_2$ → ·O$_2^-$", xy=(7.55, 5.65), xytext=(7.55, 6.75), ha="center", fontsize=8.0, fontweight="bold",
                color=STEEL_BLUE, arrowprops=dict(arrowstyle="<-", lw=1.2, color=STEEL_BLUE),
                bbox=dict(boxstyle="round,pad=0.25", facecolor=PANEL_SAND, edgecolor=STEEL_BLUE, lw=0.9))
    ax.plot([0.75, 0.35, 0.35], [2.52, 2.52, 7.25], color=RUST_RED, lw=1.2)
    ax.annotate("H$_2$O / OH$^-$ → ·OH", xy=(0.35, 7.25), xytext=(2.45, 7.25), ha="center", va="center",
                fontsize=8.0, fontweight="bold", color=RUST_RED,
                arrowprops=dict(arrowstyle="<-", lw=1.2, color=RUST_RED),
                bbox=dict(boxstyle="round,pad=0.25", facecolor=PANEL_SAND, edgecolor=RUST_RED, lw=0.9))

    fig.tight_layout(pad=0.25)
    fig.savefig(out_path, dpi=300, facecolor=CARD_WHITE)
    plt.close(fig)


def build_option3_icons(out_dir: Path) -> None:
    """Option 3: Four minimalist editorial vector-style icons on transparent backgrounds."""
    out_dir.mkdir(parents=True, exist_ok=True)

    # A: Photocatalysis (sun/photons + beaker)
    fig, ax = plt.subplots(figsize=(1.4, 1.4), facecolor="none")
    ax.set_xlim(0, 10); ax.set_ylim(0, 10); ax.axis("off")
    ax.plot([2.5, 2.5, 7.5, 7.5], [6.0, 1.5, 1.5, 6.0], color=RUST_RED, lw=2.8, solid_capstyle="round")
    ax.plot([2.0, 8.0], [6.0, 6.0], color=RUST_RED, lw=2.8, solid_capstyle="round")
    ax.add_patch(patches.Rectangle((2.65, 1.65), 4.7, 2.3, facecolor=RUST_SOFT, edgecolor="none"))
    ax.add_patch(Circle((7.3, 8.1), 1.0, facecolor=OCHRE_SOFT, edgecolor=OCHRE_GOLD, lw=2.0))
    for x0, y0, x1, y1 in [(6.1, 7.3, 4.6, 5.2), (6.9, 6.8, 5.8, 4.9)]:
        ax.annotate("", xy=(x1, y1), xytext=(x0, y0), arrowprops=dict(arrowstyle="->", lw=2.0, color=OCHRE_GOLD))
    ax.text(5.0, 2.75, "·OH", ha="center", va="center", fontsize=11, fontweight="bold", color=RUST_RED)
    fig.savefig(out_dir / "icon_a_photocatalysis.png", dpi=300, transparent=True); plt.close(fig)

    # B: Magnetic separation (U-magnet + nanoparticles)
    fig, ax = plt.subplots(figsize=(1.4, 1.4), facecolor="none")
    ax.set_xlim(0, 10); ax.set_ylim(0, 10); ax.axis("off")
    ax.add_patch(Arc((5.0, 5.7), 4.8, 4.8, angle=0, theta1=0, theta2=180, color=STEEL_BLUE, lw=4.5))
    ax.plot([2.6, 2.6], [3.6, 5.7], color=STEEL_BLUE, lw=4.5, solid_capstyle="butt")
    ax.plot([7.4, 7.4], [3.6, 5.7], color=STEEL_BLUE, lw=4.5, solid_capstyle="butt")
    ax.plot([2.6, 2.6], [3.2, 3.8], color=RUST_RED, lw=4.5, solid_capstyle="butt")
    ax.plot([7.4, 7.4], [3.2, 3.8], color=RUST_RED, lw=4.5, solid_capstyle="butt")
    for px, py in [(2.6, 1.8), (3.4, 2.2), (7.2, 1.9), (6.5, 2.3), (5.0, 1.5)]:
        ax.add_patch(Circle((px, py), 0.35, facecolor=OCHRE_GOLD, edgecolor=TEXT_DARK, lw=0.8))
    fig.savefig(out_dir / "icon_b_magnetic.png", dpi=300, transparent=True); plt.close(fig)

    # C: High frequency / low loss (clean sine wave + coil)
    fig, ax = plt.subplots(figsize=(1.4, 1.4), facecolor="none")
    ax.set_xlim(0, 10); ax.set_ylim(0, 10); ax.axis("off")
    xs = np.linspace(1.2, 8.8, 120)
    ys = 5.0 + 2.3 * np.sin(2.2 * (xs - 1.2))
    ax.plot([1.0, 9.0], [5.0, 5.0], color=BORDER_TAN, lw=1.5, ls="--")
    ax.plot(xs, ys, color=OCHRE_GOLD, lw=3.0, solid_capstyle="round")
    ax.text(5.0, 1.7, "~7 MHz", ha="center", va="center", fontsize=10, fontweight="bold", color=TEXT_DARK)
    fig.savefig(out_dir / "icon_c_highfreq.png", dpi=300, transparent=True); plt.close(fig)

    # D: Li-ion / sensor (minimalist crystal cell + Li+ ion)
    fig, ax = plt.subplots(figsize=(1.4, 1.4), facecolor="none")
    ax.set_xlim(0, 10); ax.set_ylim(0, 10); ax.axis("off")
    ax.add_patch(FancyBboxPatch((2.0, 2.0), 5.6, 5.4, boxstyle="round,pad=0.1,rounding_size=0.4",
                                facecolor=BLUE_SOFT, edgecolor=STEEL_BLUE, lw=2.6))
    ax.add_patch(patches.Rectangle((7.6, 3.8), 0.8, 1.8, facecolor=STEEL_BLUE, edgecolor=STEEL_BLUE))
    ax.add_patch(Circle((4.2, 4.7), 1.05, facecolor=CARD_WHITE, edgecolor=STEEL_BLUE, lw=1.8))
    ax.text(4.2, 4.7, "Li⁺", ha="center", va="center", fontsize=10, fontweight="bold", color=STEEL_BLUE)
    ax.annotate("", xy=(6.8, 4.7), xytext=(5.4, 4.7), arrowprops=dict(arrowstyle="->", lw=2.2, color=OCHRE_GOLD))
    fig.savefig(out_dir / "icon_d_battery.png", dpi=300, transparent=True); plt.close(fig)


def main() -> None:
    ARTICLE_FIGS.mkdir(parents=True, exist_ok=True)
    SLIDE_ASSETS.mkdir(parents=True, exist_ok=True)

    build_spinel_cation_distribution(ARTICLE_FIGS / "spinel_cation_distribution.pdf")
    build_option1_magnetic_diagram(ARTICLE_FIGS / "material_magnetic_regimes.pdf")
    build_option2_band_alignment(ARTICLE_FIGS / "heterojunction_band_alignment.pdf")
    build_option3_icons(SLIDE_ASSETS)
    print("Generated article PDFs and slide icons successfully.")


if __name__ == "__main__":
    main()
