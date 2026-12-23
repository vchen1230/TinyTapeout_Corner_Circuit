# LESSON 3 - HOW SHARPLY THE WALL TURNS AT EACH DOT
#
# Takes in:  the 500 dots from readings_to_dots.py.
# Gives out: 500 numbers: how many degrees the wall turns at each dot.
#            About 0 along a straight wall. Big at a corner.
#
# Two measurements:
#   heading(a, b) = the direction the wall is going: the direction of the arrow from
#                   dot a to dot b, in degrees. 0 = right, 90 = down, 180 = left, -90 = up.
#   turn(a, b, c) = how much that direction changes at dot b:
#                   heading(b -> c)  minus  heading(a -> b).
#                   Positive = the wall bends clockwise, negative = counterclockwise.
#
# turns(dots, 10) does this at every dot, using the dots 10 before and 10 after:
#   turn at dot 30 = heading(dot 30 -> dot 40) - heading(dot 20 -> dot 30)
#
# Example: walking along a wall going right, heading = 0. Round a square corner,
#          the next wall goes down, heading = 90. Turn = 90 - 0 = 90 degrees.
#          Along the straight wall, both headings are 0, so the turn is 0.
#   turns -> [0.4, -1.2, 0.8, ..., 61.3, 88.0, 63.0, ..., 0.5, ...]
#                                  ^ a corner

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
