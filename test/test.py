# Lesson 13: testing the chip against your code.
# Feeds fake scans into the Verilog through its pins, the way the microcontroller
# will, and checks every CORNER flag and the final count against the Python model.
# Run with:  make

import os
import random

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import ClockCycles

import chip_copy
import average_spins
import fake_rooms_and_lidar

STROBE, START, CFG = 0x01, 0x02, 0x04    # uio[0], uio[1], uio[2]

# The gate-level test (GATES=yes, run by GitHub after the layout is built)
# simulates every real gate, which is much slower, so it tests fewer rooms.
GATE_LEVEL = os.environ.get("GATES") == "yes"


# ===========================================================================
# Helpers: act like the microcontroller
# ===========================================================================


async def reset(dut):
    # Purpose: start the clock and hold the reset pin low for 5 clocks.
    clock = Clock(dut.clk, 100, "ns")   # 10 MHz
    cocotb.start_soon(clock.start())
    dut.ena.value = 1
    dut.ui_in.value = 0
    dut.uio_in.value = 0
    dut.rst_n.value = 0
    await ClockCycles(dut.clk, 5)
    dut.rst_n.value = 1
    await ClockCycles(dut.clk, 3)


def busy(dut):
    # Purpose: read the BUSY pin (uio[6]).  Example: 1 while working on a reading
    return (int(dut.uio_out.value) >> 6) & 1


def corner_flag(dut):
    # Purpose: read the CORNER pin (uio[7]).  Example: 1 while inside a corner
    return (int(dut.uio_out.value) >> 7) & 1


async def pulse(dut, bits):
    # Purpose: raise some pins for 3 clocks, then lower them for 3 clocks: one rising edge.
    #   Example: pulse(dut, STROBE | CFG)
    dut.uio_in.value = bits
    await ClockCycles(dut.clk, 3)
    dut.uio_in.value = bits & ~(STROBE | START)
    await ClockCycles(dut.clk, 3)
    dut.uio_in.value = 0


async def wait_idle(dut):
    # Purpose: wait until BUSY is 0. Fail if it takes more than 200 clocks.
    # loop: check BUSY once per clock
    for _ in range(200):
        if not busy(dut):
            return
        await ClockCycles(dut.clk, 1)
    raise AssertionError("chip stayed busy")


async def set_threshold(dut, degrees):
    # Purpose: change the threshold through the CFG pin.  Example: set_threshold(dut, 60)
    dut.ui_in.value = degrees
    await pulse(dut, STROBE | CFG)
    await wait_idle(dut)


async def run_scan(dut, readings):
    # Purpose: send one scan (560 readings) the way the microcontroller will.
    # Returns (count, flags):  Example: (6, [False, False, ..., True, ...])
    await pulse(dut, START)
    flags = []
    # one reading per pass; write down the CORNER pin after each
    for j in range(chip_copy.READINGS_PER_SCAN):
        dut.ui_in.value = readings[j % chip_copy.PER_SPIN]
        await pulse(dut, STROBE)
        await wait_idle(dut)
        flags.append(bool(corner_flag(dut)))
    return int(dut.uo_out.value), flags


def make_readings(room, robot, spins, seed):
    # Purpose: a fake scan, averaged and in 2 cm units, like the microcontroller makes.
    #   Example: -> [129, 129, 130, ...]  (500 numbers)
    rng = random.Random(seed)
    return average_spins.to_units(average_spins.average_spins(fake_rooms_and_lidar.scan_spins(room, robot, spins, rng)))


async def check_room(dut, readings, threshold, label):
    # Purpose: run one scan on the chip AND the Python model, and fail if any
    # flag or the count is different.
    count, flags = await run_scan(dut, readings)
    want_count, want_flags = chip_copy.scan(readings, threshold)
    # compare the flags reading by reading, so a failure says exactly where
    for j, (got, want) in enumerate(zip(flags, want_flags)):
        assert got == want, "%s: corner flag after reading %d is %d, model says %d" % (label, j, got, want)
    assert count == want_count, "%s: chip counted %d corners, model counted %d" % (label, count, want_count)
    return count


# ===========================================================================
# The tests
# ===========================================================================

@cocotb.test()
async def test_practice_room(dut):
    """The lab's practice room: 6 corners."""
    # Purpose: the chip matches the model AND finds the right answer (6) in the lab's room.
    await reset(dut)
    readings = make_readings(fake_rooms_and_lidar.PRACTICE_ROOM, fake_rooms_and_lidar.PRACTICE_ROBOT, 6, seed=7)
    count = await check_room(dut, readings, chip_copy.DEFAULT_THRESHOLD, "practice room")
    assert count == 6, "practice room: found %d corners, the room has 6" % count
    dut._log.info("Practice room: %d corners, every flag matches the model", count)


@cocotb.test()
async def test_random_rooms(dut):
    """Random rooms within the spec: every flag and count must match the model."""
    # Purpose: 12 random rooms (robot 1 m+ from walls, no corner flatter than 40 degrees).
    await reset(dut)
    rng = random.Random(2027)
    matches_truth = 0
    rooms = 3 if GATE_LEVEL else 12
    # one room per pass
    for r in range(rooms):
        room, robot = fake_rooms_and_lidar.random_room(rng, min_turn=40)
        readings = make_readings(room, robot, 6, seed=100 + r)
        count = await check_room(dut, readings, chip_copy.DEFAULT_THRESHOLD, "room %d" % r)
        matches_truth += count == len(room)
        dut._log.info("Room %d: %d corners found, %d in the room", r, count, len(room))
    dut._log.info("Chip matched the model in all %d rooms; right corner count in %d", rooms, matches_truth)


@cocotb.test()
async def test_threshold_setting(dut):
    """Changing the threshold through the CFG pin works like the model."""
    # Purpose: at 60 degrees the gentle corners are skipped; at 15 all are found.
    await reset(dut)
    readings = make_readings(fake_rooms_and_lidar.PRACTICE_ROOM, fake_rooms_and_lidar.PRACTICE_ROBOT, 6, seed=7)
    # try two thresholds on the same room
    for degrees in (60, 15):
        await set_threshold(dut, degrees)
        count, flags = await run_scan(dut, readings)
        want_count, want_flags = chip_copy.scan(readings, degrees)
        assert flags == want_flags, "threshold %d: flags differ from the model" % degrees
        assert count == want_count, "threshold %d: chip %d, model %d" % (degrees, count, want_count)
        dut._log.info("Threshold %d degrees: %d corners (matches model)", degrees, count)


@cocotb.test()
async def test_start_resets_count(dut):
    """START in the middle of a scan clears the count."""
    # Purpose: after a full scan the count is 6; one START pulse must make it 0.
    await reset(dut)
    readings = make_readings(fake_rooms_and_lidar.PRACTICE_ROOM, fake_rooms_and_lidar.PRACTICE_ROBOT, 6, seed=7)
    await run_scan(dut, readings)
    assert int(dut.uo_out.value) > 0
    await pulse(dut, START)
    await ClockCycles(dut.clk, 2)
    assert int(dut.uo_out.value) == 0, "count not cleared by START"
