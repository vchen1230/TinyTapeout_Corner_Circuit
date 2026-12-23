# LESSON 2 - TURN READINGS INTO DOTS ON A MAP (TRIG)
#
# Takes in:  one clean spin: 500 distances (2 cm units).
# Gives out: 500 dots (x, y), one per reading, with the robot at (0, 0).
#            x = how far right, y = how far down (like a screen).
#
# Example: reading number 125 is 100 units away.
#          Its direction is 125 x 0.72 = 90 degrees (straight down).
#          -> dot (0, 100)
#
# Why: in raw distances a straight wall looks curved. As dots, every wall is a
#      straight line of dots, so a corner is just where the line bends.
#      (The chip does the same thing in trig_one_round.v, with whole numbers.)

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
