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

| Folder / file | What it is |
|---|---|
| `src/corner_finder.v` | The chip, in Verilog (top module `tt_um_corner_finder`) |
| `test/` | Tests: feed simulated rooms into the chip and check every output against the Python model |
| `python/chip_model.py` | Bit-exact Python copy of the chip. The tests compare against it |
| `python/microcontroller.py` | Averaging, units, line fitting and drawing (runs in MicroPython too) |
| `python/demo_board.py` | The demo-board program: lidar → chip → room. `--sim` runs it on a computer |
| `python/room_sim.py` | Makes rooms and fake lidar scans with noise |
| `python/stress_test.py` | Runs hundreds of random rooms through the chip model and scores it |
| `docs/info.md` | The datasheet page Tiny Tapeout publishes |
| `info.yaml` | Tiny Tapeout project settings and pin list |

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
