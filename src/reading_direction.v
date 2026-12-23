// THE DIRECTION OF EACH READING (Lesson 9, part 1)
//
// Takes in:  start (new scan) and next (a reading arrived).
// Gives out: angle = the direction of the reading being worked on now.
//            Reading 0 = 0 degrees, and each reading after is 0.72 degrees further round.
//
// Angles are "binary angles": 65536 = 360 degrees.
//   Example: reading 0 -> 0, reading 1 -> 131 (0.72 deg), reading 250 -> 32768 (180 deg)
// Kept in 32 bits inside so 0.72 degrees adds up exactly enough over 500 readings.

`default_nettype none

module reading_direction (
    input  wire        clk,
    input  wire        rst_n,
    input  wire        start,      // new scan: back to 0 degrees
    input  wire        next,       // a reading arrived: move on 0.72 degrees afterwards
    output wire [15:0] angle       // direction of the reading being worked on now
);

  localparam [31:0] PHASE_STEP = 32'd8589935;   // 0.72 degrees as a 32-bit angle (2^32 / 500)

  reg [31:0] phase;

  always @(posedge clk) begin
    if (!rst_n) begin
      phase <= 32'd0;
    end else if (start) begin
      phase <= 32'd0;
    end else if (next) begin
      phase <= phase + PHASE_STEP;
    end
  end

  assign angle = phase[31:16];

endmodule
