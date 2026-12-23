# Demo-board program: lidar -> chip -> room drawing.
# Runs in MicroPython on the demo board. On a computer, run  python3 demo_board.py --sim
# to use a fake room and the Python model of the chip instead.
# NOT TESTED ON HARDWARE YET: lines marked CHECK need checking against the
# board's SDK docs and the RPLIDAR C1 manual.
#
# Lab lessons in this file:
#   Lesson 16  Hook it up to the demo board .... BoardChip, run_scan, scan_room, main_board
#   Lesson 5   Lining up spins and real noise .. Lidar, line_up
#   (SimChip and main_sim are the computer stand-ins)

import math
import sys

import microcontroller as mc

SPINS = 6                    # spins averaged per scan (1-6 tested)
THRESHOLD = 30               # degrees; must match the chip's default unless set over CFG
PER_SPIN = 500
STEP_DEG = 0.72
K = 10                       # must match the chip
TURNS_START = 2 * K
WINDOW_START = 2 * K + 40
WINDOW_END = WINDOW_START + PER_SPIN - 1
READINGS_PER_SCAN = WINDOW_END + 1

STROBE, START, CFG = 0x01, 0x02, 0x04    # which uio pin is which: uio[0], uio[1], uio[2]


# =====================================================================
# CHECK: demo board pins. Written for the Tiny Tapeout "ttboard" MicroPython SDK.
# =====================================================================
class BoardChip:
    # Purpose: talk to the real chip through the demo board's pins.
    # Has the same 4 functions as SimChip (start, set_threshold, reading, count),
    # so the rest of the code doesn't care which one it is using.

    def __init__(self, project_name="tt_um_corner_finder", clock_hz=10_000_000):
        # Purpose: select our project on the board, start its clock, reset it.
        from ttboard.demoboard import DemoBoard          # CHECK: SDK import
        self.tt = DemoBoard.get()
        getattr(self.tt.shuttle, project_name).enable()  # CHECK: select our project
        self.tt.clock_project_PWM(clock_hz)              # CHECK: start the chip's clock
        self.tt.uio_oe_pico.value = 0b0000_0111          # CHECK: the RP2040 drives uio[2:0], the chip drives uio[7:6]
        self.tt.uio_in.value = 0
        self.tt.reset_project(True)                      # CHECK: hold rst_n low...
        self.tt.reset_project(False)                     # ...then let go

    # ---- the only 3 functions that touch the pins directly ----
    def _set_uio(self, bits):
        # Purpose: set the STROBE / START / CFG pins.  Example: _set_uio(STROBE | CFG)
        self.tt.uio_in.value = bits

    def _set_data(self, byte):
        # Purpose: put a byte on the 8 data pins.  Example: _set_data(135)
        self.tt.ui_in.value = byte

    def _outputs(self):
        # Purpose: read the outputs: (corner count, uio pins).  Example: (6, 0b1000_0000)
        return int(self.tt.uo_out.value), int(self.tt.uio_out.value)

    # ---- the protocol: the same steps as the chip tests ----
    def _pulse(self, bits):
        # Purpose: raise some pins, then lower them: one rising edge for the chip.
        # Each pin change from MicroPython takes far longer than 3 chip clocks,
        # so no extra delay is needed here.
        self._set_uio(bits)
        self._set_uio(bits & ~(STROBE | START))
        self._set_uio(0)

    def _wait_idle(self):
        # Purpose: wait until BUSY (uio[6]) is 0, so the chip is ready for the next byte.
        # loop: check BUSY over and over, giving up after 1000 tries
        for _ in range(1000):
            if not (self._outputs()[1] >> 6) & 1:
                return
        raise RuntimeError("chip stayed busy")

    def start(self):
        # Purpose: begin a new scan (clears the count).
        self._pulse(START)

    def set_threshold(self, degrees):
        # Purpose: change the threshold.  Example: set_threshold(25)
        self._set_data(degrees)
        self._pulse(STROBE | CFG)
        self._wait_idle()

    def reading(self, value):
        # Purpose: send one reading, return the CORNER flag after it (1 = inside a corner).
        #   Example: reading(135) -> 0
        self._set_data(value)
        self._pulse(STROBE)
        self._wait_idle()
        return (self._outputs()[1] >> 7) & 1

    def count(self):
        # Purpose: how many corners the chip has counted.  Example: 6
        return self._outputs()[0]


class SimChip:
    # Purpose: stand-in for the chip on a computer: the bit-exact Python model,
    # with the same 4 functions as BoardChip.

    def __init__(self):
        import chip_model
        self.chip = chip_model.Chip()

    def start(self):
        self.chip.start()

    def set_threshold(self, degrees):
        self.chip.set_threshold(degrees)

    def reading(self, value):
        return int(self.chip.reading(value))

    def count(self):
        return self.chip.count


# =====================================================================
# CHECK: lidar. RPLIDAR C1, standard SCAN command, 460800 baud.
# =====================================================================
class Lidar:
    # Purpose: read spins from the RPLIDAR C1 over its serial line (UART).

    def __init__(self, uart_id=1, tx_pin=None, rx_pin=None):
        # Purpose: open the serial line and tell the lidar to start scanning.
        from machine import UART, Pin                    # CHECK: which free RP2040 pins go to the lidar
        self.uart = UART(uart_id, baudrate=460800, tx=Pin(tx_pin), rx=Pin(rx_pin))
        self.uart.write(bytes([0xA5, 0x20]))             # SCAN command
        self._read_exact(7)                              # response descriptor, not needed
        self.buf = bytearray()

    def _read_exact(self, n):
        # Purpose: read exactly n bytes from the lidar.
        out = bytearray()
        # keep reading until we have all n bytes
        while len(out) < n:
            chunk = self.uart.read(n - len(out))
            if chunk:
                out.extend(chunk)
        return out

    def _packets(self):
        # Purpose: decode the lidar's 5-byte packets, one measurement each.
        #   Example: yields (False, 12.95, 2604.25) = (new spin?, angle in degrees, distance in mm)
        # loop forever: one packet per pass
        while True:
            p = self._read_exact(5)
            s = p[0] & 1
            not_s = (p[0] >> 1) & 1
            check = p[1] & 1
            if s == not_s or check != 1:
                # Out of step with the packets: drop one byte and try again.
                self._read_exact(1)
                continue
            angle = ((p[2] << 7) | (p[1] >> 1)) / 64.0
            dist = ((p[4] << 8) | p[3]) / 4.0
            yield s == 1, angle, dist

    def spins(self, how_many):
        # Purpose: read full spins, each lined up to 500 directions (millimeters).
        #   Example: spins(6) -> 6 lists of 500 distances
        result = []
        current = None
        # collect measurements; a "new spin" flag closes the spin we were filling
        for new_spin, angle, dist in self._packets():
            if new_spin:
                if current is not None:
                    result.append(line_up(current))
                    if len(result) == how_many:
                        return result
                current = []
            if current is not None:
                current.append((angle, dist))


def line_up(measurements):
    # Purpose: one spin of (angle, distance) pairs -> exactly 500 readings, one per direction.
    # The C1 doesn't measure at exactly 0, 0.72, 1.44 ... degrees, and its angles
    # shift a little each spin, so the same direction needs lining up across spins.
    #   Example: [(0.31, 2600.0), (1.02, 2603.5), (1.80, 2598.0), ...]
    #            -> [2600.0, 2603.5, 2598.0, ...]   (direction 0, 1, 2 ...)
    spin = [0.0] * PER_SPIN
    have = [False] * PER_SPIN
    # loop 1: put each measurement in its nearest direction (0.31 deg -> 0, 1.02 deg -> 1)
    for angle, dist in measurements:
        if dist <= 0:                 # 0 means "no echo"
            continue
        i = int(round(angle / STEP_DEG)) % PER_SPIN
        spin[i] = dist
        have[i] = True
    if not any(have):
        raise RuntimeError("lidar gave no readings")
    # loop 2: fill each empty direction from its nearest neighbor that has a reading
    for i in range(PER_SPIN):
        if not have[i]:
            # look 1 away, then 2 away, ... on both sides
            for step in range(1, PER_SPIN):
                if have[(i - step) % PER_SPIN]:
                    spin[i] = spin[(i - step) % PER_SPIN]
                    break
                if have[(i + step) % PER_SPIN]:
                    spin[i] = spin[(i + step) % PER_SPIN]
                    break
    return spin


# =====================================================================
# The main job: same on the board and in simulation.
# =====================================================================
def run_scan(chip, readings, threshold=THRESHOLD):
    # Purpose: send one scan to the chip: the 500 readings, then the first 60 again.
    # Returns (corner count, list of 560 CORNER flags, one after each reading).
    #   Example: run_scan(chip, readings) -> (6, [0, 0, ..., 1, 1, 1, ..., 0, ...])
    chip.set_threshold(threshold)
    chip.start()
    flags = []
    # j % 500 makes readings 500..559 repeat readings 0..59
    for j in range(READINGS_PER_SCAN):
        flags.append(chip.reading(readings[j % PER_SPIN]))
    return chip.count(), flags


def corner_directions(flags):
    # Purpose: where each corner is (direction number), from the CORNER flags.
    # A run of 1s is one corner; its middle, minus 10, is the corner's direction.
    #   Example: flags 1 from reading 102 to 115 -> middle 108.5 -> corner at 98.5
    out = []
    run_start = None
    # go through the flags, marking where each run of 1s starts and ends
    for j in range(TURNS_START, WINDOW_END + 1):
        if flags[j] and run_start is None:
            run_start = j
        if not flags[j] and run_start is not None:
            if WINDOW_START <= j <= WINDOW_END:
                out.append(((run_start + j - 1) / 2 - K) % PER_SPIN)
            run_start = None
    return out


def scan_room(chip, spins_mm):
    # Purpose: the whole job for one scan: average the spins, run the chip, draw the room.
    # spins_mm: a list of spins, each 500 distances in mm.
    # Returns (corner count, room corners, the clean readings).
    #   Example: -> (6, [(139.9, 60.1), (49.7, 130.1), ...], [135, 135, ...])
    readings = mc.to_units(mc.average_spins(spins_mm))
    count, flags = run_scan(chip, readings)
    dirs = corner_directions(flags)
    if len(dirs) != count:
        print("warning: %d corners counted but %d found in the flags" % (count, len(dirs)))
    outline = mc.draw_room(readings, dirs)
    return count, outline, readings


def print_room(count, outline):
    # Purpose: print the corners in units and in meters.
    print("Corners found:", count)
    print("Room corners (units of 2 cm, robot at 0,0):")
    # one line per corner
    for x, y in outline:
        print("  (%6.1f, %6.1f)   = (%5.2f m, %5.2f m)" % (x, y, x * 0.02, y * 0.02))


def main_board():
    # Purpose: on the real board: scan, find corners, print the room, forever.
    chip = BoardChip()
    lidar = Lidar()                                      # CHECK: pass the UART pins
    # one scan per pass, forever
    while True:
        count, outline, _ = scan_room(chip, lidar.spins(SPINS))
        print_room(count, outline)


def main_sim(seed=7):
    # Purpose: on a computer: run the practice room through the Python chip and
    # save a picture, to check everything without hardware.
    import random
    import room_sim
    rng = random.Random(seed)
    spins = room_sim.scan_spins(room_sim.PRACTICE_ROOM, room_sim.PRACTICE_ROBOT, SPINS, rng)
    count, outline, readings = scan_room(SimChip(), spins)
    print_room(count, outline)
    rx, ry = room_sim.PRACTICE_ROBOT
    print("True corners:")
    # the real corners, moved so the robot is at (0, 0), to compare
    for x, y in room_sim.PRACTICE_ROOM:
        print("  (%6.1f, %6.1f)" % (x - rx, y - ry))
    with open("practice_room.svg", "w") as f:
        f.write(mc.room_svg(outline, readings))
    print("Picture saved to practice_room.svg")


if __name__ == "__main__":
    if "--sim" in sys.argv or sys.implementation.name != "micropython":
        main_sim()
    else:
        main_board()
