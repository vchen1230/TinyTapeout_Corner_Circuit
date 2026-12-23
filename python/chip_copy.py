# THE WHOLE CHIP, COPIED INTO PYTHON EXACTLY
#
# Does every step the chip does, with the same whole numbers, so for any scan it gives
# exactly the same corner count and the same CORNER pin values as the real chip.
# The tests (test/test.py) feed the same scans to the chip and to this, and fail
# if they ever differ.
#
#   Chip().reading(distance) -> CORNER pin after that reading (True = inside a corner)
#   scan(500 readings)       -> (corner count, CORNER pin after each of the 560 readings sent)
#   corner_directions(flags) -> direction number (0-499) of each corner
#
# Example: scan(practice room) -> (6, [False, False, ..., True, True, ..., False, ...])
#
# The trig part is in chip_copy_trig.py.

from chip_copy_trig import _s16, cordic_heading, cordic_rotate

# ---- Settings (must match the Verilog) ----
K = 10                    # compare dots 10 readings apart
PER_SPIN = 500            # readings in one spin
PHASE_STEP = 8589935      # 0.72 degrees as a 32-bit angle (2^32 / 500)
DEG_TO_BAM = 182          # degrees -> binary angles (65536 / 360, rounded)
DEFAULT_THRESHOLD = 30    # degrees: a corner starts above this, ends below half of it
LEAD = 40                 # warm-up readings before counting starts
TURNS_START = 2 * K                   # 20: first reading with a real turn
WINDOW_START = 2 * K + LEAD           # 60: a corner counts if it ENDS at reading 60...
WINDOW_END = WINDOW_START + PER_SPIN - 1        # ...through 559 (one spin)
READINGS_PER_SCAN = WINDOW_END + 1    # 560 readings sent per scan


# ===========================================================================
# The chip, one reading at a time
# ===========================================================================

class Chip:
    # Purpose: everything the chip remembers, and what it does with each reading.
    # Fed one reading at a time, like the real pins.

    def __init__(self):
        # Purpose: power-on / reset pin: threshold back to 30, then start a scan
        self.threshold = DEFAULT_THRESHOLD
        self.start()

    def start(self):
        # Purpose: what the START pin does: clear everything for a new scan.
        self.n = 0                        # readings so far this scan: 0, 1, 2 ... 559
        self.phase = 0                    # direction of the next reading (32-bit; top 16 bits = binary angle)
        self.count = 0                    # corners counted
        self.in_corner = False
        self.dots = [(0, 0)] * K          # last 10 dots:     dots[0] = newest, dots[K-1] = 10 readings ago
        self.headings = [0] * K           # last 10 headings: same order
        self.last_turn = None

    def set_threshold(self, degrees):
        # Purpose: what a strobe with CFG = 1 does.  Example: set_threshold(25)
        self.threshold = degrees & 0xFF

    def reading(self, d):
        # Purpose: one reading (0..255) in -> the CORNER flag out (True while inside a corner).
        #   Example: feeding the practice room's 560 readings gives flags like
        #            False False ... True True True ... False ...   with 6 runs of True

        # this reading's direction, then move on 0.72 degrees for the next one
        angle = (self.phase >> 16) & 0xFFFF
        self.phase = (self.phase + PHASE_STEP) & 0xFFFFFFFF

        # Lesson 9: reading -> dot
        x, y = cordic_rotate(d & 0xFF, angle)
        self.last_turn = None

        if self.n >= K:
            # Lesson 10: heading of the arrow from the dot 10 readings ago to this dot
            old = self.dots[K - 1]
            h = cordic_heading(x - old[0], y - old[1])

            if self.n >= TURNS_START:
                # Lesson 11: turn = this heading minus the heading 10 readings ago
                t = _s16(h - self.headings[K - 1])
                self.last_turn = t
                high = self.threshold * DEG_TO_BAM     # e.g. 30 degrees -> 5460
                low = high >> 1                        # half: 2730 (15 degrees)
                if not self.in_corner and t > high:
                    self.in_corner = True              # a corner starts
                elif self.in_corner and t < low:
                    self.in_corner = False             # the corner ends
                    # count it only if it ends inside the one-spin window
                    if WINDOW_START <= self.n <= WINDOW_END:
                        self.count = (self.count + 1) & 0xFF

            # Lesson 8: push the new heading in at the front; the oldest falls off the end
            self.headings = [h] + self.headings[:-1]

        # Lesson 8: same for the new dot
        self.dots = [(x, y)] + self.dots[:-1]

        # count this reading (stop at 1023, like the chip's 10-bit counter)
        if self.n < 1023:
            self.n += 1
        return self.in_corner


# ===========================================================================
# Lesson 16: what the microcontroller does with the chip
# ===========================================================================

def scan(readings, threshold=DEFAULT_THRESHOLD):
    # Purpose: run one full scan: the 500 readings, then the first 60 again.
    # Returns (corner count, list of 560 corner flags, one after each reading).
    #   Example: scan(practice_room_readings) -> (6, [False, False, ..., True, ...])
    chip = Chip()
    chip.set_threshold(threshold)
    chip.start()
    flags = []
    # j % 500 makes readings 500..559 repeat readings 0..59
    for j in range(READINGS_PER_SCAN):
        flags.append(chip.reading(readings[j % PER_SPIN]))
    return chip.count, flags


def corner_directions(flags):
    # Purpose: where each corner is (its direction number, 0 to 499), from the flags.
    # A run of True flags is one corner; its middle is the corner.
    # The flag after reading j is about the dot 10 readings earlier, so subtract K.
    # Like the chip, a corner counts only if its run ENDS inside the window.
    #   Example: flags True from reading 102 to 115 -> middle 108.5 -> corner at 98.5
    out = []
    run_start = None
    # go through the flags, marking where each run of True starts and ends
    for j in range(TURNS_START, WINDOW_END + 1):
        if flags[j] and run_start is None:
            run_start = j                              # a run starts
        if not flags[j] and run_start is not None:
            # the run ended on reading j - 1
            if WINDOW_START <= j <= WINDOW_END:
                mid = (run_start + j - 1) / 2 - K
                out.append(mid % PER_SPIN)
            run_start = None
    return out
