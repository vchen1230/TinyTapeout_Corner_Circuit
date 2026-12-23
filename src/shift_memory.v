// Lesson 8: a shift register that remembers the last DEPTH values.
//
// Each time `shift` is 1, everything moves one place down and the new value goes
// in at the front. So `oldest` is always the value from DEPTH shifts ago.
//   Example (DEPTH = 3):   [h7, h6, h5]  --shift in h8-->  [h8, h7, h6]   oldest = h6
// Used 3 times: dot x, dot y, and heading, each remembering the last 10.
// No reset: every place gets filled before anything reads it, and
// flip-flops without a reset are smaller.

`default_nettype none

module shift_memory #(
    parameter integer WIDTH = 16,
    parameter integer DEPTH = 10
) (
    input  wire             clk,
    input  wire             shift,
    input  wire [WIDTH-1:0] in,
    output wire [WIDTH-1:0] oldest
);

  reg [WIDTH-1:0] mem [0:DEPTH-1];   // mem[0] = newest, mem[DEPTH-1] = oldest
  integer m;

  always @(posedge clk) begin
    if (shift) begin
      // move everything one place toward the old end
      for (m = DEPTH - 1; m > 0; m = m - 1) begin
        mem[m] <= mem[m-1];
      end
      mem[0] <= in;
    end
  end

  assign oldest = mem[DEPTH-1];

endmodule
