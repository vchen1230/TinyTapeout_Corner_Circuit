// REMEMBERS THE LAST 10 VALUES (Lesson 8, shift register)
//
// Takes in:  a new value, and shift = 1 when it should be stored.
// Gives out: oldest = the value stored 10 shifts ago.
//
// Every shift, everything moves one place and the new value goes in front:
//   Example (3 places shown):   [h7, h6, h5]  --store h8-->  [h8, h7, h6]   oldest = h6
//
// Used 3 times: dot x, dot y, and heading. That's how the chip gets
// "the dot from 10 readings ago" and "the heading from 10 readings ago".

`default_nettype none

module remember_last_10 #(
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
