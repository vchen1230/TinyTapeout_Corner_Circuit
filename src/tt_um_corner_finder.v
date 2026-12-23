// Corner finder chip: finds and counts the corners of a room from a lidar scan.
// Python twin (same math, bit for bit): python/chip_model.py and python/cordic_model.py
//
// Lesson 12: the top module. It connects the parts; each part is its own file:
//   pin_edges.v ........ Lesson 12  read the control pins
//   angle_counter.v .... Lesson 9   which direction each reading points
//   controller.v ....... Lessons 9-11  the step-by-step machine (IDLE -> ROT -> VEC -> UPD)
//   cordic_round.v ..... Lessons 9-10  one round of CORDIC trig
//   shift_memory.v ..... Lesson 8   remember the last 10 dots and headings
//   corner_tracker.v ... Lesson 11  turn, hysteresis, counting
//
// Pins (Tiny Tapeout requires exactly these ports):
//   ui_in[7:0]   a reading (0-255, units of 2 cm), or the threshold in degrees when CFG = 1
//   uo_out[7:0]  number of corners counted so far
//   uio[0] STROBE in   rising edge = new byte on ui_in
//   uio[1] START  in   rising edge = begin a new scan
//   uio[2] CFG    in   1 during a strobe = the byte is the threshold
//   uio[6] BUSY   out  1 while working on a reading
//   uio[7] CORNER out  1 while inside a corner

`default_nettype none

module tt_um_corner_finder (
    input  wire [7:0] ui_in,
    output wire [7:0] uo_out,
    input  wire [7:0] uio_in,
    output wire [7:0] uio_out,
    output wire [7:0] uio_oe,
    input  wire       ena,      // always 1 when our project is selected; not needed
    input  wire       clk,
    input  wire       rst_n     // reset, active low (0 = reset)
);

  localparam integer K = 10;    // compare dots 10 readings apart

  // ---- wires between the parts ----
  wire        strobe_rise, start_rise, cfg;
  wire [15:0] angle;
  wire        next_angle, load_thr, update, shift_dots, shift_heads, busy, rotate;
  wire signed [17:0] cx, cy, nx, ny;
  wire [15:0] cz, nz;
  wire [3:0]  it;
  wire signed [15:0] px, py, old_x, old_y;
  wire [15:0] h_new, h_old;
  wire [9:0]  n;
  wire [7:0]  count;
  wire        in_corner;

  // Lesson 12: control pins -> clean one-clock pulses
  pin_edges control_pins (
      .clk(clk), .rst_n(rst_n), .pins(uio_in[2:0]),
      .strobe_rise(strobe_rise), .start_rise(start_rise), .cfg(cfg)
  );

  // Lesson 9: direction of each reading
  angle_counter angles (
      .clk(clk), .rst_n(rst_n), .start(start_rise), .next(next_angle), .angle(angle)
  );

  // The step-by-step machine
  controller #(.K(K)) control (
      .clk(clk), .rst_n(rst_n), .start(start_rise), .strobe(strobe_rise), .cfg(cfg),
      .data(ui_in), .angle(angle), .old_x(old_x), .old_y(old_y),
      .cx(cx), .cy(cy), .cz(cz), .it(it), .rotate(rotate),
      .nx(nx), .ny(ny), .nz(nz),
      .px(px), .py(py), .h_new(h_new), .n(n),
      .next_angle(next_angle), .load_thr(load_thr), .update(update),
      .shift_dots(shift_dots), .shift_heads(shift_heads), .busy(busy)
  );

  // Lessons 9 and 10: one CORDIC round, shared by both modes
  cordic_round cordic (
      .x(cx), .y(cy), .z(cz), .i(it), .rotate(rotate),
      .x_next(nx), .y_next(ny), .z_next(nz)
  );

  // Lesson 8: the last 10 dots (x and y) and the last 10 headings
  shift_memory #(.WIDTH(16), .DEPTH(K)) dots_x (
      .clk(clk), .shift(shift_dots), .in(px), .oldest(old_x)
  );
  shift_memory #(.WIDTH(16), .DEPTH(K)) dots_y (
      .clk(clk), .shift(shift_dots), .in(py), .oldest(old_y)
  );
  shift_memory #(.WIDTH(16), .DEPTH(K)) headings (
      .clk(clk), .shift(shift_heads), .in(h_new), .oldest(h_old)
  );

  // Lesson 11: turns, hysteresis, counting
  corner_tracker corners (
      .clk(clk), .rst_n(rst_n), .start(start_rise), .update(update), .n(n),
      .h_new(h_new), .h_old(h_old), .load_thr(load_thr), .thr_in(ui_in),
      .count(count), .in_corner(in_corner)
  );

  // Lesson 12: outputs
  assign uo_out  = count;
  assign uio_out = {in_corner, busy, 6'b000000};   // [7] CORNER, [6] BUSY
  assign uio_oe  = 8'b1100_0000;                   // uio[7:6] are outputs, the rest inputs

  wire _unused = &{ena, uio_in[7:3], 1'b0};        // pins we don't use (keeps the tools quiet)

endmodule
