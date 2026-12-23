# The Python

The microcontroller code (runs on the demo board), plus a copy of the chip in Python that the tests check the chip against.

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

Two words used above:
- **heading** = which way the wall is going at a spot, in degrees (0 = right, 90 = down). Measured as the direction of the arrow from the dot 10 readings back to the current dot.
- **turn** = how much the heading changed over the last 10 readings: heading now minus heading 10 readings ago. About 0 on a straight wall, up to about 90 at a square corner.

Each file also starts with a longer description: what goes in, what comes out, and an example.
