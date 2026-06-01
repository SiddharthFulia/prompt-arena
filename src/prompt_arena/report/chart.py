from __future__ import annotations


def ascii_bar_chart(
    items: list[tuple[str, float]],
    width: int = 30,
    char: str = "#",
    min_label_width: int = 4,
) -> str:
    """Render a horizontal ASCII bar chart of labelled values.

    >>> chart = ascii_bar_chart([("a", 10.0), ("b", 5.0), ("c", 7.5)], width=10)
    >>> "a |##########|" in chart
    True
    """
    if not items:
        return "(no data)"
    label_w = max(min_label_width, max(len(label) for label, _ in items))
    values = [v for _, v in items]
    lo, hi = min(values), max(values)
    span = hi - lo if hi - lo > 1e-9 else 1.0
    lines: list[str] = []
    for label, val in items:
        norm = (val - lo) / span
        filled = max(1, int(round(norm * width))) if hi > lo else width
        bar = char * filled + " " * (width - filled)
        lines.append(f"{label:<{label_w}} |{bar}| {val:>8.2f}")
    return "\n".join(lines)
