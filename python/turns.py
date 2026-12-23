# Lesson 3: wall direction (heading) and how much it turns.
# Plain-Python version of what the chip does in controller.v and corner_tracker.v.
#
#   heading .. which way the arrow from one dot to another points
#   turn ..... how much the wall turns at a dot
#   turns .... the turn at every dot, comparing dots k apart

import math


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
