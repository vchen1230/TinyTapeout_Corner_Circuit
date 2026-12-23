# Lesson 5: lining up spins and real noise.
# Reads spins from the RPLIDAR C1 and lines each one up to exactly 500 directions.
# Runs on the microcontroller (MicroPython).
# NOT TESTED ON HARDWARE YET: lines marked CHECK need checking against the C1 manual.
#
#   Lidar ..... talk to the C1 over its serial line
#   line_up ... one spin of (angle, distance) pairs -> 500 readings

PER_SPIN = 500
STEP_DEG = 0.72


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
