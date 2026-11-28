"""Charts drawn from table values. One axis per chart; no values are typed in by the model."""
from __future__ import annotations
import io
from dataclasses import dataclass
from .tables import Table

KINDS = ("bar", "barh", "spectrum")
COLORS = ("#257de0", "#f47230", "#00b894")    # colour-blind-checked order
MAX_ROWS = 40


@dataclass
class Chart:
    table: Table
    x: str
    y: list
    kind: str

    @property
    def title(self) -> str:
        return self.table.title

    def rows(self) -> list:
        """Rows with at least one number to draw (capped for bar charts)."""
        rows = [r for r in self.table.records() if any(r[c] is not None for c in self.y)]
        return rows if self.kind == "spectrum" else rows[:MAX_ROWS]


def make_chart(table: Table, x: str | None = None, y: list | None = None,
               kind: str | None = None) -> Chart:
    suggested = table.chart or {}
    x, y, kind = x or suggested.get("x"), y or suggested.get("y"), kind or suggested.get("kind")
    if not (x and y and kind):
        raise ValueError(f"table {table.name} needs x, y and kind to be charted")
    if kind not in KINDS:
        raise ValueError(f"kind must be one of {', '.join(KINDS)}")
    missing = [c for c in [x, *y] if c not in table.columns]
    if missing:
        raise ValueError(f"no column {missing[0]!r}; columns are {', '.join(table.columns)}")
    if len(y) > len(COLORS):
        raise ValueError(f"chart at most {len(COLORS)} columns at once")
    for c in y:
        values = [r[c] for r in table.records() if r[c] is not None]
        if not values or not all(isinstance(v, (int, float)) for v in values):
            raise ValueError(f"column {c!r} has no numbers to chart")
    if len(y) > 1 and len({"%" in c for c in y}) > 1:
        raise ValueError("do not mix percentages and counts on one axis")
    if len(y) > 1 and len({"wrongly" in c for c in y}) > 1:
        raise ValueError("detections and false flags have different totals; chart them apart")
    if kind == "spectrum":
        if len(y) != 1 or not all(isinstance(r[x], (int, float)) for r in table.records()):
            raise ValueError("a spectrum chart needs one numeric x and one y column")
    return Chart(table, x, list(y), kind)


def to_png(chart: Chart, dpi: int = 160) -> bytes:
    from matplotlib.figure import Figure     # object API: no global state, no display needed
    rows = chart.rows()
    horizontal = chart.kind == "barh"
    height = max(3.6, 0.34 * len(rows) * len(chart.y) + 1.4) if horizontal else 4.2
    fig = Figure(figsize=(8, height), dpi=dpi, layout="constrained")
    ax = fig.subplots()
    if chart.kind == "spectrum":
        xs, ys = [r[chart.x] for r in rows], [r[chart.y[0]] for r in rows]
        ax.vlines(xs, 0, ys, color=COLORS[0], linewidth=1.6)
        for r in sorted(rows, key=lambda r: -r[chart.y[0]])[:6]:
            ax.annotate(f"{r[chart.x]:.1f}", (r[chart.x], r[chart.y[0]]), ha="center",
                        va="bottom", fontsize=8, color="#444444")
        ax.set_ylim(0, max(ys) * 1.12)
        ax.set_xlabel(chart.x)
        ax.set_ylabel(chart.y[0])
    else:
        n = len(chart.y)
        width = 0.7 / n
        for k, col in enumerate(chart.y):
            pos = [i + (k - (n - 1) / 2) * width for i in range(len(rows))]
            vals = [r[col] or 0 for r in rows]
            draw = ax.barh if horizontal else ax.bar
            bars = draw(pos, vals, width * 0.92, color=COLORS[k], label=col)
            if len(rows) * n <= 16:
                ax.bar_label(bars, fmt="%g", padding=3, fontsize=8)
        labels = [str(r[chart.x]) for r in rows]
        if horizontal:
            ax.set_yticks(range(len(rows)), labels, fontsize=9)
            ax.invert_yaxis()
            ax.set_xlabel(chart.y[0] if n == 1 else "")
            ax.margins(x=0.1)
        else:
            ax.set_xticks(range(len(rows)), labels, fontsize=9)
            ax.set_ylabel(chart.y[0] if n == 1 else "")
            ax.margins(y=0.12)
        if n > 1:
            ax.legend(frameon=False, fontsize=9)
    ax.set_title(chart.title, loc="left", fontsize=11)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.grid(axis="x" if horizontal else "y", color="#dddddd", linewidth=0.7)
    ax.set_axisbelow(True)
    out = io.BytesIO()
    fig.savefig(out, format="png")
    return out.getvalue()
