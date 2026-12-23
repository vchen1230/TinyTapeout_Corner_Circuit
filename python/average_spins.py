# LESSON 1 - AVERAGE THE SPINS INTO ONE CLEAN SPIN
#
# Takes in:  several spins from the lidar. Each spin = 500 distances in mm,
#            one per direction (direction 0 = 0 deg, 1 = 0.72 deg, ... 499 = 359.28 deg).
# Gives out: ONE spin of 500 distances, where each direction is the average of
#            that same direction across all the spins, in 2 cm units (0-255).
#
# Example (3 spins, first 3 directions shown):
#   spin 1: [2690, 2402, 1960, ...] mm
#   spin 2: [2720, 2361, 1981, ...] mm
#   spin 3: [2700, 2418, 1940, ...] mm
#   average_spins  -> [2703, 2394, 1960, ...] mm
#   to_units       -> [135,  120,  98, ...]   (2 cm units: 2703 / 20 = 135)
#
# Why: one spin is noisy (each reading is off by ~1.5 cm). Averaging 6 spins cuts that.

UNIT_MM = 20       # 1 unit = 2 cm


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
