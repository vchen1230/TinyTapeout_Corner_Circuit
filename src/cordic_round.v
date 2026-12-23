// Lessons 9 and 10: one round of CORDIC trig, using only shifts and adds.
//
// Each round turns the arrow (x, y) by a smaller angle: 45, 26.6, 14.0 ... degrees.
//   turn one way:       x - y/2^i,  y + x/2^i,  angle - atan_i
//   turn the other way: x + y/2^i,  y - x/2^i,  angle + atan_i
// Which way?
//   Rotation mode  (Lesson 9):  turn until the angle left (z) is 0     -> reading becomes a dot
//   Vectoring mode (Lesson 10): turn until the arrow is flat (y is 0) -> z adds up the heading
// The controller runs this 12 times per mode, feeding each answer back in.
// No flip-flops here: it is pure wiring and gates.

`default_nettype none

module cordic_round (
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
