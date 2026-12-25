"""Two still charts for the README."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

INK, SOFT, BLUE, GREY = "#17212e", "#56616f", "#1f5fbf", "#a9b1bb"


def _axes(w, h):
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11, "text.color": INK, "axes.labelcolor": SOFT, "xtick.color": SOFT, "ytick.color": INK})
    fig, ax = plt.subplots(figsize=(w, h), dpi=150)
    for side in ax.spines.values():
        side.set_visible(False)
    ax.tick_params(length=0)
    return fig, ax


def lists(main: dict, path: Path) -> None:
    fig, ax = _axes(9, 3.4)
    rows = [("Reminders that were needed", "right"), ("Stuck deliveries found", "stuck_found"), ("Stuck money found", "money_found")]
    for i, (_, key) in enumerate(rows):
        for j, (who, colour) in enumerate([("age", GREY), ("clock", BLUE)]):
            v = main[key][who] * 100
            y = -i + (0.19 if j == 0 else -0.19)
            ax.barh(y, v, 0.34, color=colour, label=["Older than 30 days", "Vendor's own clock"][j] if i == 0 else None)
            ax.text(v + 1, y, f"{v:.0f}%", va="center", color=INK, fontweight="bold")
    ax.set_yticks([0, -1, -2], [r[0] for r in rows])
    ax.set_xlim(0, 80)
    ax.set_xticks([])
    ax.legend(frameon=False, loc="lower right", bbox_to_anchor=(1.0, 0.98), ncol=2)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def weeks(main: dict, path: Path) -> None:
    fig, ax = _axes(9, 3.4)
    w = main["by_week"]
    n = range(len(w))
    for key, colour, name in [("false_age", GREY, "Older than 30 days"), ("false_clock", BLUE, "Vendor's own clock")]:
        y = [r[key] for r in w]
        ax.plot(n, y, color=colour, lw=2.2)
        ax.text(len(w) - 0.7, y[-1], name, color=INK, va="center", fontweight="bold")
    ax.set_ylim(0)
    ax.set_xlim(-0.3, len(w) + 5.6)
    ax.grid(axis="y", color="#e6e9ee", lw=1)
    ax.set_axisbelow(True)
    at = list(range(0, len(w), 4))
    ax.set_xticks(at, [f"{int(w[i]['monday'][8:])} {['Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'][int(w[i]['monday'][5:7]) - 7]}" for i in at])
    ax.set_ylabel("Needless reminders")
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)
