# Microcontroller code: the math the demo board does before and after the chip.
# Runs in normal Python and in MicroPython.
#
# Lab lessons in this file:
#   Lesson 1  Averaging spins ......... average, average_spins, to_units
#   Lesson 2  Readings to dots ........ to_dot, to_dots
#   Lesson 3  Wall direction, turning . heading, turn, turns
#   Lesson 4  Finding corners ......... find_corners
#   Drawing the room .................. _fit_line, _intersect, draw_room, room_svg
#
# Lessons 2-4 are what the chip does in hardware. These are the plain-Python
# versions, used to check ideas and to compare against.

import math

STEP_DEG = 0.72    # degrees between readings (500 readings per spin)
UNIT_MM = 20       # 1 unit = 2 cm


# ===========================================================================
# Lesson 1: average each direction across several spins
# ===========================================================================

def average(numbers):
    # Purpose: the average of a list, rounded to a whole number.
    #   Example: average([134, 136, 135, 133]) -> 134
    total = 0
    # add up every number in the list
    for n in range(len(numbers)):
        total += numbers[n]
    return round(total / len(numbers))


def average_spins(spins):
    # Purpose: turn several noisy spins into one clean spin, by averaging the
    # SAME direction across spins (so corners don't blur).
    #   Example: spins = [[134, 120, 98, ...],     <- spin 1 (500 numbers)
    #                     [136, 118, 99, ...],     <- spin 2
    #                     [135, 121, 97, ...]]     <- spin 3
    #            result = [135, 120, 98, ...]      <- 500 numbers
    result = []
    # outer loop: go through each direction (0 to 499)
    for i in range(len(spins[0])):
        column = []
        # inner loop: collect this direction's reading from every spin
        for s in range(len(spins)):
            column.append(spins[s][i])
        result.append(average(column))
    return result


def to_units(readings_mm):
    # Purpose: millimeters -> 2 cm units, kept between 0 and 255 so each reading
    # fits on the chip's 8 input pins.
    #   Example: [2700.0, 2412.6, 6000.0] -> [135, 121, 255]
    out = []
    # convert each reading, clamping it to the 0..255 range
    for mm in readings_mm:
        u = round(mm / UNIT_MM)
        if u < 0:
            u = 0
        if u > 255:
            u = 255
        out.append(u)
    return out


# ===========================================================================
# Lesson 2: readings to dots (trig)
# ===========================================================================

def to_dot(distance, direction):
    # Purpose: one reading -> one (x, y) dot, with the robot at (0, 0).
    # direction is the reading's number (0 to 499); each step is 0.72 degrees.
    #   Example: to_dot(100, 125) -> 125 x 0.72 = 90 degrees -> [0.0, 100.0]
    degrees = direction * STEP_DEG
    angle = math.radians(degrees)
    x = distance * math.cos(angle)
    y = distance * math.sin(angle)
    return [x, y]


def to_dots(readings):
    # Purpose: a whole spin of readings -> a list of dots. After this, every
    # wall is a straight row of dots.
    #   Example: [100, 100, ...] -> [[100.0, 0.0], [99.99, 1.26], ...]
    result = []
    # reading number i is also its direction number
    for i in range(len(readings)):
        result.append(to_dot(readings[i], i))
    return result


# ===========================================================================
# Lesson 3: wall direction (heading) and how much it turns
# ===========================================================================

def heading(a, b):
    # Purpose: which way the arrow from dot a to dot b points, in degrees.
    # 0 = right, 90 = down (y grows downward on screen), -90 = up, 180 = left.
    #   Example: heading([0, 0], [10, 10]) -> 45.0
    down = b[1] - a[1]
    right = b[0] - a[0]
    return math.degrees(math.atan2(down, right))


def turn(a, b, c):
    # Purpose: how much the wall turns at dot b: direction of b->c minus direction of a->b.
    # Kept between -180 and 180 so a small turn across the 180/-180 line stays small.
    #   Example: a=[0,0], b=[10,0], c=[10,10] -> heading 90 minus heading 0 -> 90
    t = heading(b, c) - heading(a, b)
    if t > 180:
        t = t - 360
    if t < -180:
        t = t + 360
    return t


def turns(dots, k):
    # Purpose: the turn at every dot, comparing dots k apart (not neighbors,
    # which are too close together and too noisy).
    #   Example (k = 10): turn at dot 30 uses dots 20, 30 and 40.
    # The % wraps around the 0/499 seam: dot 3 uses dots 493, 3 and 13.
    #   Result: [0.4, -1.2, 0.8, ..., 61.3, 63.0, ...]  (big numbers = near a corner)
    result = []
    n = len(dots)
    # one turn per dot
    for i in range(n):
        result.append(turn(dots[(i - k) % n], dots[i], dots[(i + k) % n]))
    return result


# ===========================================================================
# Lesson 4: find and count corners
# ===========================================================================

def find_corners(turn_list, threshold):
    # Purpose: group the big turns into corners. One run of big turns = one corner.
    # A corner starts when the turn goes above threshold and ends only when it
    # drops below HALF the threshold (hysteresis), so a noisy dip in the middle
    # of one corner doesn't make it count twice.
    # Returns the direction number at the middle of each corner.
    #   Example (threshold 30):
    #     turns:  2  5  35  60  22  58  12  3
    #     corner?    .  start ...(22 > 15, still in)... end
    #     -> one corner, in the middle of the run
    n = len(turn_list)
    low = threshold / 2

    # loop 1: find the quietest dot, which is surely not in a corner, and start there
    # (so a corner that crosses direction 0 isn't cut in two)
    start = 0
    for i in range(n):
        if turn_list[i] < turn_list[start]:
            start = i

    # loop 2: go once around the circle from there, marking where each corner starts and ends
    corners = []
    run_start = None
    for step in range(1, n + 1):
        t = turn_list[(start + step) % n]
        if run_start is None and t > threshold:
            run_start = start + step                  # a corner starts
        elif run_start is not None and t < low:
            run_end = start + step - 1                # the corner ended on the dot before
            corners.append(((run_start + run_end) / 2) % n)
            run_start = None
    return corners


# ===========================================================================
# Drawing the room: exact corner positions from the walls
# The chip only says roughly WHERE each corner is. To draw it accurately, fit a
# straight line through each wall's dots and see where neighboring walls cross.
# ===========================================================================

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
    #   Example: corner_dirs = [32.5, 96.0, 174.0, 309.5, 400.0, 469.5]
    #            -> [(-100.0, -89.9), (30.2, -105.2), (119.9, -50.0), ...]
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
