# DRAW THE ROOM: EXACT CORNER POSITIONS
#
# Takes in:  the clean spin (500 distances) and the rough direction of each corner
#            (from the chip's CORNER pin).
# Gives out: the exact (x, y) of each corner, with the robot at (0, 0).
#
# How: between two corners is one wall. Fit a straight line through that wall's
# dots, then each corner = where the wall before it crosses the wall after it.
#
# Example (practice room): corners at directions [33.5, 98.0, 174.0, ...]
#          -> [(139.9, 60.1), (49.7, 130.1), (-70.0, 99.9), ...]

import math

from readings_to_dots import to_dots


def _fit_line(points):
    # Purpose: the best straight line through a set of dots.
    # Returns (a point on the line, the line's direction).
    #   Example: dots near the line y = 50 -> ((x average, 50.0), (1.0, 0.0))
    cx = sum(p[0] for p in points) / len(points)
    cy = sum(p[1] for p in points) / len(points)
    sxx = sum((p[0] - cx) ** 2 for p in points)
    syy = sum((p[1] - cy) ** 2 for p in points)
    sxy = sum((p[0] - cx) * (p[1] - cy) for p in points)
    angle = 0.5 * math.atan2(2 * sxy, sxx - syy)
    return (cx, cy), (math.cos(angle), math.sin(angle))


def _intersect(line1, line2):
    # Purpose: where two lines cross (that's a corner). None if they are parallel.
    #   Example: the line y = 50 and the line x = 120 -> (120.0, 50.0)
    (p, d), (q, e) = line1, line2
    den = d[0] * e[1] - d[1] * e[0]
    if abs(den) < 1e-9:
        return None
    t = ((q[0] - p[0]) * e[1] - (q[1] - p[1]) * e[0]) / den
    return (p[0] + t * d[0], p[1] + t * d[1])


def draw_room(readings, corner_dirs, skip=6):
    # Purpose: the room's exact corners, with the robot at (0, 0).
    # readings: one clean spin (500 numbers). corner_dirs: where the chip found corners.
    # skip: stay this many dots away from each corner, where the dots are messy.
    #   Example: corner_dirs = [33.5, 98.0, 174.0, 309.5, 400.0, 469.5]
    #            -> [(139.9, 60.1), (49.7, 130.1), (-70.0, 99.9), ...]
    n = len(readings)
    dots = to_dots(readings)
    cs = sorted(corner_dirs)
    if len(cs) < 3:
        return []          # fewer than 3 corners can't make a room

    # loop 1: for each wall (between corner j and corner j+1), fit a line through its dots
    lines = []
    for j in range(len(cs)):
        a = cs[j]
        b = cs[(j + 1) % len(cs)]
        if b <= a:
            b += n         # the last wall wraps past direction 499 back to 0
        idx = [int(math.ceil(a + skip)) + m for m in range(max(0, int(b - skip) - int(math.ceil(a + skip)) + 1))]
        pts = [dots[i % n] for i in idx]
        if len(pts) < 3:
            return []      # a wall too short to fit
        lines.append(_fit_line(pts))

    # loop 2: each corner is where the wall before it crosses the wall after it
    outline = []
    for j in range(len(lines)):
        p = _intersect(lines[j - 1], lines[j])
        if p is None:
            return []
        outline.append(p)
    return outline


def room_svg(outline, readings=None, size=400):
    # Purpose: a picture of the room (SVG): the dots, the outline, and the robot.
    pts = list(outline)
    dots = to_dots(readings) if readings else []
    # scale everything so the farthest point fits in the picture
    span = max([abs(v) for p in pts + dots for v in p] + [1])
    s = (size / 2 - 10) / span

    def X(v):
        # room units -> picture pixels, with the robot in the middle
        return size / 2 + v * s

    parts = ['<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d">' % (size, size, size, size),
             '<rect width="100%" height="100%" fill="#1a0f1f"/>']
    # the dots (small)
    for (x, y) in dots:
        parts.append('<circle cx="%.1f" cy="%.1f" r="1.2" fill="#8f7aa8"/>' % (X(x), X(y)))
    # the outline and its corners
    if pts:
        poly = " ".join("%.1f,%.1f" % (X(x), X(y)) for (x, y) in pts)
        parts.append('<polygon points="%s" fill="none" stroke="#ff8fa3" stroke-width="2"/>' % poly)
        for (x, y) in pts:
            parts.append('<circle cx="%.1f" cy="%.1f" r="4" fill="#ff8fa3"/>' % (X(x), X(y)))
    # the robot
    parts.append('<circle cx="%.1f" cy="%.1f" r="5" fill="#f6f1f8"/>' % (X(0), X(0)))
    parts.append('</svg>')
    return "\n".join(parts)
