// ONE ROUND OF THE TRIG TRICK, CORDIC (Lessons 9-10)
//
// The chip can't do sin or cos. Instead it turns an arrow (x, y) in 12 small steps,
// each step a smaller angle: 45, 26.6, 14.0, 7.1 ... degrees. Each step only needs
// adding and halving, which is cheap in hardware. This file is ONE step.
//
// Takes in:  arrow (x, y), angle z, which step i (0-11), and which mode.
// Gives out: the arrow and angle after this step.
//
// Two modes:
//   rotate = 1 (Lesson 9, reading -> dot): start with (distance, 0) and the reading's
//            direction in z. Each step turns the arrow toward that direction.
//            After 12 steps the arrow's tip IS the dot.
//   rotate = 0 (Lesson 10, heading): start with the arrow between two dots, z = 0.
//            Each step turns the arrow toward flat. After 12 steps, z = how far it
//            turned = the arrow's direction = the heading.
//
//   Example (rotate = 1): (3200, 0), z = 90 degrees -> after 12 steps: (0, 5273)
//            (5273 = 3200 x 1.647: CORDIC makes everything 1.647x bigger; harmless)

`default_nettype none

module trig_one_round (
    input  wire signed [17:0] x,
    input  wire signed [17:0] y,
    input  wire        [15:0] z,          // angle (binary angle: 65536 = 360 degrees)
    input  wire        [3:0]  i,          // which round: 0..11
    input  wire               rotate,     // 1 = rotation mode, 0 = vectoring mode
    output wire signed [17:0] x_next,
    output wire signed [17:0] y_next,
    output wire        [15:0] z_next
);

  // ---- the angle each round turns by: atan(1/2^i) ----
  //   Example: round 0 -> 8192 = 45 degrees, round 1 -> 4836 = 26.6 degrees
  reg [15:0] atan_i;
  always @(*) begin
    case (i)
      4'd0:    atan_i = 16'd8192;   // 45.0 degrees
      4'd1:    atan_i = 16'd4836;   // 26.6
      4'd2:    atan_i = 16'd2555;   // 14.0
      4'd3:    atan_i = 16'd1297;   //  7.1
      4'd4:    atan_i = 16'd651;    //  3.6
      4'd5:    atan_i = 16'd326;    //  1.8
      4'd6:    atan_i = 16'd163;    //  0.9
      4'd7:    atan_i = 16'd81;     //  0.45
      4'd8:    atan_i = 16'd41;     //  0.22
      4'd9:    atan_i = 16'd20;     //  0.11
      4'd10:   atan_i = 16'd10;     //  0.05
      4'd11:   atan_i = 16'd5;      //  0.03
      default: atan_i = 16'd0;
    endcase
  end

  // ---- the round itself ----
  wire signed [17:0] xs = x >>> i;                    // x / 2^i
  wire signed [17:0] ys = y >>> i;                    // y / 2^i
  wire sub = rotate ? ~z[15] : y[17];                 // rotation: angle left >= 0?   vectoring: y < 0?

  assign x_next = sub ? (x - ys) : (x + ys);
  assign y_next = sub ? (y + xs) : (y - xs);
  assign z_next = sub ? (z - atan_i) : (z + atan_i);

endmodule
