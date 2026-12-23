# LESSONS 9-10 - THE CHIP'S TRIG, COPIED INTO PYTHON EXACTLY
#
# The chip can't use sin, cos or decimals. It does trig with a trick called CORDIC:
# 12 small turns using only adding and halving (bit shifts).
# This file does the exact same steps with the exact same whole numbers, so its
# answers match the chip's to the last bit. The tests use it to check the chip.
#
#   cordic_rotate(distance, angle) -> the dot (x, y)        (Lesson 9: reading -> dot)
#   cordic_heading(dx, dy)         -> the arrow's direction (Lesson 10: heading)
#
# Number formats:
#   Dots: whole numbers in 1/32 units, and about 1.647 times too big
#         (a side effect of CORDIC; it doesn't change any direction, so we leave it).
#           Example: reading 100 at 0 degrees -> dot (5271, 0)    (100 x 32 x 1.647)
#   Angles: 65536 = 360 degrees, so about 182 = 1 degree.
#           Example: 90 degrees = 16384, 180 degrees = 32768

FRAC = 5                  # extra bits after the point for dots
ITERS = 12                # CORDIC rounds
ATAN = [8192, 4836, 2555, 1297, 651, 326, 163, 81, 41, 20, 10, 5]   # atan(1/2^i) in binary angles: 45, 26.6, 14.0 ... degrees


def _s16(v):
    # Purpose: keep only 16 bits and read them as a signed number, like a 16-bit wire.
    #   Example: _s16(65535) -> -1,  _s16(70000) -> 4464
    v &= 0xFFFF
    return v - 0x10000 if v & 0x8000 else v


# ===========================================================================
# Lesson 9: CORDIC rotation mode (reading -> dot)
# ===========================================================================

def cordic_rotate(d, angle):
    # Purpose: turn a reading into a dot using only shifts and adds.
    # Start with the arrow (d, 0) pointing right, then rotate it by `angle`.
    # d: 0..255, angle: binary angle.
    #   Example: cordic_rotate(100, 0)     -> (5271, 0)     right
    #            cordic_rotate(100, 16384) -> (0, 5273)     90 degrees: down
    q = (angle >> 14) & 3                       # which quarter of the circle (0-3)
    if q == 1 or q == 2:
        # 90 to 270 degrees: CORDIC can only turn about 99 degrees,
        # so start pointing left and turn 180 degrees less
        x, y, z = -(d << FRAC), 0, _s16(angle ^ 0x8000)
    else:
        x, y, z = d << FRAC, 0, _s16(angle)
    # 12 rounds: each turns the arrow by a smaller angle, toward z = 0 (no angle left to turn)
    for i in range(ITERS):
        if z >= 0:
            x, y, z = x - (y >> i), y + (x >> i), _s16(z - ATAN[i])
        else:
            x, y, z = x + (y >> i), y - (x >> i), _s16(z + ATAN[i])
    return x, y


# ===========================================================================
# Lesson 10: CORDIC vectoring mode (arrow -> heading)
# ===========================================================================

def cordic_heading(dx, dy):
    # Purpose: which way the arrow (dx, dy) points, as a binary angle (like math.atan2(dy, dx)).
    #   Example: cordic_heading(100, 100) -> 8193  (about 45 degrees)
    if dx < 0:
        # pointing left: flip it to point right, and remember we flipped (180 degrees)
        x, y, z = -dx, -dy, 0x8000
    else:
        x, y, z = dx, dy, 0
    # 12 rounds: turn the arrow until it lies flat (y = 0); z adds up how far we turned
    for i in range(ITERS):
        if y >= 0:
            x, y, z = x + (y >> i), y - (x >> i), (z + ATAN[i]) & 0xFFFF
        else:
            x, y, z = x - (y >> i), y + (x >> i), (z - ATAN[i]) & 0xFFFF
    return z
