## How it works

A robot stands somewhere inside a convex room it has never seen. A lidar on the
robot spins and measures the distance to the wall in 500 directions, one every
0.72 degrees. This chip finds the room's corners from those 500 distances.

For each distance it gets, the chip:

1. **Turns the distance into a dot.** Using CORDIC trig, the reading
   (distance, direction) becomes an (x, y) dot, with the robot at (0, 0).
   After this step every wall is a straight row of dots.
2. **Finds the wall's direction (heading).** The heading of the arrow from the
   dot 10 readings ago to the new dot, again with CORDIC (vectoring mode, same hardware).
3. **Finds the turn.** The new heading minus the heading 10 readings earlier.
   Along a straight wall the turn is near 0. At a corner it jumps.
4. **Tracks corners with hysteresis.** A corner starts when the turn goes above
   the threshold (30 degrees unless changed) and ends when it drops below half
   of it. This stops noise from splitting one corner into two.
5. **Counts each corner once,** when it ends inside a window of exactly one spin.

One scan is 560 readings: the full spin of 500, then the first 60 again. The
first 60 warm up the comparisons, so a corner sitting at the 0/360 degree seam
is still found exactly once.

Numbers inside the chip:
- dots are signed 16-bit numbers in 1/32 units,
- angles are 16-bit "binary angles", where 65536 = 360 degrees, so they wrap around by themselves,
- the CORDIC runs 12 rounds; one reading takes about 30 clocks.

Tested spec (400 random rooms in simulation, 6 spins averaged, robot at least 1 m from every wall):

| Gentlest corner in the room | Rooms counted exactly right |
|---|---|
| turns 60 degrees or more | 100% |
| 50 to 60 degrees | 97% |
| 30 to 50 degrees | about 90% |
| under 30 degrees | too flat: drawn as a straight wall |

## How to test

The microcontroller on the demo board does this (see `python/run_on_demo_board.py`):

1. Pulse **START** (`uio[1]`) high then low.
2. Optional: to change the threshold, put the degrees on `ui_in`, hold **CFG**
   (`uio[2]`) high and pulse **STROBE** (`uio[0]`).
3. For each of the 560 readings (`readings[j % 500]` for j = 0..559):
   put the reading (0-255, units of 2 cm) on `ui_in`, pulse **STROBE**, and wait
   until **BUSY** (`uio[6]`) goes low.
4. Read the corner count on `uo_out`.

Hold each pulse high for at least 3 clocks and low for at least 3 clocks.

Outputs: `uo_out` = corners counted so far, `uio[6]` = BUSY, `uio[7]` = CORNER
(high while inside a corner). Writing down CORNER after each reading tells you
where each corner is: the middle of each run of 1s, minus 10 readings.

Without a lidar, `python3 run_on_demo_board.py --sim` runs the whole thing on a computer.

## External hardware

- SLAMTEC RPLIDAR C1 (360-degree lidar, UART at 460800 baud) connected to the
  demo board's RP2040. Which RP2040 pins it uses is still to be checked.
