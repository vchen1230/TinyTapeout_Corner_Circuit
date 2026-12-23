# The chip (Verilog)

Each reading goes through these files in this order:
pins → direction of the reading → distance becomes a dot (trig) → heading (trig) → turn → corner yes/no → count.

| File | Lesson | Takes in | Gives out |
|---|---|---|---|
| `chip_top.v` | 12 | Distances on the pins, one at a time | Corner count on the pins; CORNER pin = 1 while inside a corner |
| `read_control_pins.v` | 12 | STROBE / START / CFG pins | One clean pulse each time a pin goes 0 → 1 |
| `reading_direction.v` | 9 | "A reading arrived" | That reading's direction: 0, 0.72, 1.44 … degrees |
| `step_controller.v` | 9–11 | A distance and its direction | Runs the steps: distance → dot → heading → turn check |
| `trig_one_round.v` | 9–10 | An arrow (x, y) and an angle | The arrow after one small turn (12 of these = one sin/cos) |
| `remember_last_10.v` | 8 | A new dot or heading | The one from 10 readings ago |
| `find_and_count_corners.v` | 11 | Heading now and heading 10 readings ago | Turn → corner yes/no → corner count |

Two words used above:
- **heading** = which way the wall is going at a spot, in degrees (0 = right, 90 = down). Measured as the direction of the arrow from the dot 10 readings back to the current dot.
- **turn** = how much the heading changed over the last 10 readings: heading now minus heading 10 readings ago. About 0 on a straight wall, up to about 90 at a square corner.

Each file also starts with a longer description: what goes in, what comes out, and an example.
