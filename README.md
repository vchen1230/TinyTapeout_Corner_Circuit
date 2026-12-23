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

Two words used below:
- **heading** = which way the wall is going at a spot, in degrees (0 = right, 90 = down). Measured as the direction of the arrow from the dot 10 readings back to the current dot.
- **turn** = how much the heading changed over the last 10 readings: heading now minus heading 10 readings ago. About 0 on a straight wall, up to about 90 at a square corner.

### The chip (`src/`, Verilog)

| File | Lesson | Takes in | Gives out |
|---|---|---|---|
| `chip_top.v` | 12 | Distances on the pins, one at a time | Corner count on the pins; CORNER pin = 1 while inside a corner |
| `read_control_pins.v` | 12 | STROBE / START / CFG pins | One clean pulse each time a pin goes 0 → 1 |
| `reading_direction.v` | 9 | "A reading arrived" | That reading's direction: 0, 0.72, 1.44 … degrees |
| `step_controller.v` | 9–11 | A distance and its direction | Runs the steps: distance → dot → heading → turn check |
| `trig_one_round.v` | 9–10 | An arrow (x, y) and an angle | The arrow after one small turn (12 of these = one sin/cos) |
| `remember_last_10.v` | 8 | A new dot or heading | The one from 10 readings ago |
| `find_and_count_corners.v` | 11 | Heading now and heading 10 readings ago | Turn → corner yes/no → corner count |

### The Python (`python/`)

| File | Lesson | Takes in | Gives out |
|---|---|---|---|
| `average_spins.py` | 1 | 6 noisy spins (500 distances each, mm) | 1 clean spin (500 distances, 2 cm units) |
| `readings_to_dots.py` | 2 | 500 distances | 500 dots (x, y), robot at (0, 0) |
| `turn_at_each_dot.py` | 3 | 500 dots | The turn at each dot, in degrees (500 numbers) |
| `find_corners.py` | 4 | 500 turns and a threshold (30°) | Direction of each corner; how many there are |
| `read_lidar.py` | 5 | Raw bytes from the lidar | Spins of exactly 500 distances, lined up by direction |
| `check_many_random_rooms.py` | 6 | Number of rooms, spins, threshold | How many random rooms the chip counted exactly right, plus fake and missed corners |
| `chip_copy_trig.py` | 9–10 | Same as the chip's trig | Same answers as the chip's trig, to the last bit |
| `chip_copy.py` | 8, 11 | 500 distances | Exactly what the chip outputs: corner count + CORNER pin after every reading. The tests check the chip against this |
| `run_on_demo_board.py` | 16 | 6 spins from the lidar | The room's corners in meters, robot at (0, 0). `--sim` runs it with a fake room |
| `draw_room.py` | – | Clean spin + rough corner directions | Exact (x, y) of each corner |
| `fake_rooms_and_lidar.py` | – | A random seed | Fake rooms and fake noisy lidar spins, for testing |

Also: `test/test.py` (Lesson 13: feeds fake rooms to the chip and checks every output against `chip_copy.py`), `docs/info.md` (datasheet page), `info.yaml` (Tiny Tapeout settings).

## Run it

```bash
# Python side (needs only Python 3)
cd python
python3 run_on_demo_board.py --sim          # practice room: prints 6 corners and saves a picture
python3 check_many_random_rooms.py 400 6 30      # 400 random rooms, 6 spins, threshold 30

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
  check are marked `CHECK` in `python/run_on_demo_board.py`.
