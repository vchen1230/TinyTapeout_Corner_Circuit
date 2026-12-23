# Lesson 2: readings to dots (trig).
# Plain-Python version of what the chip does with CORDIC (cordic_model.py, cordic_round.v).
#
#   to_dot ... one reading -> one (x, y) dot
#   to_dots .. a whole spin -> a list of dots

import math

STEP_DEG = 0.72    # degrees between readings (500 readings per spin)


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
