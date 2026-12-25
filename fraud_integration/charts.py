"""The two charts used in the reports."""
from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from .common import ROOT  # noqa: E402

COLOURS = {"New model": "#257de0", "Old model": "#f47230", "Rules only": "#00b894"}
INK, QUIET, GRID, SURFACE = "#191919", "#666666", "#e6e6e6", "#ffffff"


def _axes(title: str, width: float = 9.0):
    fig, ax = plt.subplots(figsize=(width, 4.6), dpi=160, facecolor=SURFACE)
    ax.set_facecolor(SURFACE)
    ax.set_title(title, loc="left", fontsize=13, fontweight="bold", color=INK, pad=16)
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.spines["bottom"].set_color(QUIET)
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(colors=QUIET, length=0)
    ax.set_ylim(0, 104)
    ax.yaxis.set_major_formatter(lambda v, _: f"{v:.0f}%")
    ax.set_ylabel("Share of fraud caught", color=QUIET)
    return fig, ax


def _finish(fig, ax, name: str) -> None:
    ax.legend(frameon=False, labelcolor=INK, loc="upper center", bbox_to_anchor=(0.5, -0.16), ncols=3)
    fig.savefig(ROOT / "results" / name, bbox_inches="tight", facecolor=SURFACE)
    plt.close(fig)


def tradeoff(curve: list[dict], title: str) -> None:
    fig, ax = _axes(title)
    for name in curve[0]["recall"]:
        ax.plot([100 * c["alert_rate"][name] for c in curve], [100 * c["recall"][name] for c in curve],
                color=COLOURS[name], linewidth=2, marker="o", markersize=8, markeredgecolor=SURFACE,
                markeredgewidth=2, label=name)
    ax.set_xlim(left=0)
    ax.xaxis.set_major_formatter(lambda v, _: f"{v:.2f}%")
    ax.set_xlabel("Share of payments alerted in the test period", color=QUIET)
    _finish(fig, ax, "tradeoff.png")


def monitoring(old: list[dict], new: list[dict], title: str) -> None:
    fig, ax = _axes(title, 10)
    months = [m["month"] for m in old if m["frauds"]]
    for name, rows in (("New model", new), ("Old model", old)):
        points = [(months.index(m["month"]), 100 * m["recall"]) for m in rows if m["frauds"]]
        ax.plot(*zip(*points), color=COLOURS[name], linewidth=2, marker="o", markersize=7,
                markeredgecolor=SURFACE, markeredgewidth=1.5, label=name)
    ax.set_xticks(range(0, len(months), 3), months[::3])
    _finish(fig, ax, "monitoring.png")
