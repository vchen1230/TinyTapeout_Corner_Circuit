# Corner Finder: a Tiny Tapeout chip

A robot in a convex room it has never seen spins a lidar once. This chip finds
the room's corners. A microcontroller then draws the room with the robot as a
dot at (0, 0).

```
lidar ──► microcontroller ──560 readings──► CHIP ──► corner count + corner flags
          (average spins,                  (trig, heading,       │
           2 cm units)                      turn, corners)       ▼
                                                     microcontroller draws the room
```

## What's in here

The chip (`src/`, Verilog), one file per part:

| File | Lesson | What it does |
|---|---|---|
| `tt_um_corner_finder.v` | 12 | Top module: the pins, and wires the parts together |
| `pin_edges.v` | 12 | Cleans up the STROBE / START / CFG pins into one-clock pulses |
| `angle_counter.v` | 9 | Which direction each reading points (0, 0.72, 1.44 ... degrees) |
| `controller.v` | 9-11 | The step-by-step machine: IDLE -> ROT -> VEC -> UPD for every reading |
| `cordic_round.v` | 9-10 | One round of CORDIC trig, shared by "reading to dot" and "heading" |
| `shift_memory.v` | 8 | Remembers the last 10 values (used for dot x, dot y, heading) |
| `corner_tracker.v` | 11 | Turn, hysteresis and counting; holds the threshold |

The Python (`python/`):

| File | Lesson | What it does |
|---|---|---|
| `averaging.py` | 1 | Average each direction across spins; convert to 2 cm units |
| `dots.py` | 2 | Readings to (x, y) dots with trig |
| `turns.py` | 3 | Heading between dots and how much the wall turns |
| `corners.py` | 4 | Group big turns into corners |
| `lidar.py` | 5 | Read the RPLIDAR C1 and line each spin up to 500 directions |
| `stress_test.py` | 6 | Score the chip model on hundreds of random rooms |
| `cordic_model.py` | 9-10 | The chip's CORDIC trig, bit for bit |
| `chip_model.py` | 8, 11 | The whole chip, bit for bit; the tests compare against it |
| `demo_board.py` | 16 | Demo-board program: lidar -> chip -> room. `--sim` runs it on a computer |
| `drawing.py` | - | Fits a line to each wall and draws the room |
| `room_sim.py` | - | Fake rooms and fake lidar scans, for testing |

Also: `test/` (the chip tests, lesson 13), `docs/info.md` (datasheet page), `info.yaml` (Tiny Tapeout settings).

## Run it

```bash
# Python side (needs only Python 3)
cd python
python3 demo_board.py --sim          # practice room: prints 6 corners and saves a picture
python3 stress_test.py 400 6 30      # 400 random rooms, 6 spins, threshold 30

# Chip tests (needs Icarus Verilog and cocotb)
#   sudo apt install iverilog
#   pip install -r test/requirements.txt
cd test
make                                 # 4 tests, about 20 seconds; also saves tb.fst to look at in GTKWave or Surfer
```

## Checks on GitHub

Every push runs the template's checks (the Actions tab):
- **test**: the 4 chip tests in `test/`
- **gds**: builds the real chip layout, checks it fits and follows the factory rules, then re-runs the tests on the real gates
- **docs**: checks `info.yaml` and `docs/info.md`

If gds says the design doesn't fit, change `tiles` in `info.yaml` to the next size up.

## Status

- Python model, chip Verilog and tests: done; the chip matches the model on every reading.
- Tile size: 3x2 passed every check (about 40% full); trying 2x2.
- Demo board and lidar code: written, not yet run on real hardware. Lines to
  check are marked `CHECK` in `python/demo_board.py`.
