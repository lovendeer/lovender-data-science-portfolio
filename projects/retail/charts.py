"""Dependency-light SVG charts for the executable notebook (aggregate inputs only)."""
from html import escape
import math


COLORS = ["#147d72", "#264f88", "#ba7a20"]


def plot_svg(rows, x_key, y_keys, title, bars=False):
    width, height = 900, 400
    left, right, top, bottom = 95, 30, 65, 110
    plot_width, plot_height = width - left - right, height - top - bottom
    maximum = max(float(row[key]) for row in rows for key in y_keys) * 1.08 or 1
    minimum = min(0, min(float(row[key]) for row in rows for key in y_keys))
    y = lambda value: top + plot_height * (maximum - value) / (maximum - minimum)
    step = plot_width / max(len(rows), 1)
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" role="img" aria-label="{escape(title)}">',
             '<rect width="900" height="400" fill="#faf9f5"/>',
             f'<text x="{left}" y="25" fill="#172e35" font-size="18" font-family="sans-serif">{escape(title)}</text>']
    for tick in range(5):
        value = minimum + (maximum - minimum) * tick / 4
        yy = y(value)
        parts += [f'<path d="M{left},{yy} H{width-right}" stroke="#d7dedb"/>',
                  f'<text x="{left-8}" y="{yy+4}" text-anchor="end" fill="#425b63" font-size="11">{value:,.0f}</text>']
    for index, row in enumerate(rows):
        xx = left + step * (index + .5)
        parts.append(f'<text transform="translate({xx},{height-bottom+18}) rotate(35)" fill="#425b63" font-size="11">{escape(str(row[x_key]))}</text>')
    for series, key in enumerate(y_keys):
        color = COLORS[series % len(COLORS)]
        parts.append(f'<text x="{left+series*240}" y="48" fill="{color}" font-size="12">{escape(key)}</text>')
        points = []
        for index, row in enumerate(rows):
            value = float(row[key])
            if not math.isfinite(value):
                raise ValueError("Chart inputs must be finite")
            xx, yy = left + step * (index + .5), y(value)
            points.append(f"{xx},{yy}")
            if bars:
                parts.append(f'<rect x="{xx-step*.35}" y="{min(y(0),yy)}" width="{step*.7}" height="{abs(y(0)-yy)}" fill="{color}"/>')
            else:
                parts.append(f'<circle cx="{xx}" cy="{yy}" r="3" fill="{color}"/>')
        if not bars:
            parts.append(f'<polyline points="{" ".join(points)}" fill="none" stroke="{color}" stroke-width="2"/>')
    return "".join(parts) + "</svg>"


def cohort_svg(cohorts):
    cell, left, top = 45, 115, 60
    width = left + cell * len(cohorts[0]["retention"]) + 25
    height = top + cell * len(cohorts) + 30
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" role="img" aria-label="Monthly cohort repurchase retention">',
             f'<rect width="{width}" height="{height}" fill="#faf9f5"/>',
             '<text x="12" y="23" font-size="16" fill="#172e35">Monthly repurchase retention · column = month age</text>']
    for age in range(len(cohorts[0]["retention"])):
        parts.append(f'<text x="{left+age*cell+15}" y="48" fill="#172e35" font-size="12">{age}</text>')
    for index, cohort in enumerate(cohorts):
        parts.append(f'<text x="8" y="{top+index*cell+26}" fill="#172e35" font-size="12">{escape(cohort["cohort"])}</text>')
        for age, value in enumerate(cohort["retention"]):
            fill = "#e5e8e6" if value is None else f"rgb({int(235-210*value)},{int(247-122*value)},{int(242-128*value)})"
            label = "—" if value is None else f"{value:.0%}"
            text = "#ffffff" if value is not None and value > .6 else "#172e35"
            parts.append(f'<rect x="{left+age*cell}" y="{top+index*cell}" width="44" height="44" fill="{fill}"/>')
            parts.append(f'<text x="{left+age*cell+22}" y="{top+index*cell+27}" text-anchor="middle" fill="{text}" font-size="11">{label}</text>')
    return "".join(parts) + "</svg>"
