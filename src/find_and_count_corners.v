// WORKS OUT THE TURN, DECIDES "CORNER OR NOT", COUNTS CORNERS (Lesson 11)
//
// Takes in:  h_new = the heading now (which way the wall is going here),
//            h_old = the heading 10 readings ago, and the threshold (default 30 degrees).
// Gives out: in_corner = 1 while inside a corner; count = corners counted this scan.
//
// turn = h_new - h_old = how many degrees the wall turned over the last 10 readings.
//   Straight wall: about 0.  Square corner: up to about 90.
// Rule (hysteresis): a corner STARTS when the turn goes above 30 degrees, and ENDS only
// when it drops below 15. It's counted when it ends, if it ends at reading 60-559
// (exactly one spin), so no corner is counted twice.
//   Example (degrees): turns     2  5  35  60  22  58  12  3
//                      in_corner 0  0   1   1   1   1   0  0   -> count goes up by 1

`default_nettype none

module find_and_count_corners (
    input  wire        clk,
    input  wire        rst_n,
    input  wire        start,        // new scan: clear the count
    input  wire        update,       // 1 for one clock when a reading is finished
    input  wire [9:0]  n,            // which reading this is: 0 .. 559
    input  wire [15:0] h_new,        // the newest heading
    input  wire [15:0] h_old,        // the heading from 10 readings ago
    input  wire        load_thr,     // 1 = take a new threshold from thr_in
    input  wire [7:0]  thr_in,       // threshold in degrees
    output reg  [7:0]  count,        // corners counted so far
    output reg         in_corner     // 1 while inside a corner
);

  localparam [9:0] TURNS_START  = 10'd20;    // first reading with a real turn (2 x 10)
  localparam [9:0] WINDOW_START = 10'd60;    // a corner counts only if it ENDS at reading 60...
  localparam [9:0] WINDOW_END   = 10'd559;   // ...through 559 (exactly one spin of 500)
  localparam [7:0] DEFAULT_THRESHOLD = 8'd30;

  reg [7:0] thr;   // threshold in degrees, e.g. 30

  // ---- the turn and the two thresholds ----
  wire [15:0] turn   = h_new - h_old;
  wire signed [16:0] turn_s = {turn[15], turn};   // as a signed number, so a left turn is negative
  wire [15:0] high   = {8'd0, thr} * 16'd182;     // degrees -> binary angles (182 per degree)
  wire [15:0] low    = {1'b0, high[15:1]};        // half of high: a 1-bit shift, no divider needed
  wire signed [16:0] high_s = {1'b0, high};
  wire signed [16:0] low_s  = {1'b0, low};

  // ---- the threshold setting ----
  always @(posedge clk) begin
    if (!rst_n) begin
      thr <= DEFAULT_THRESHOLD;
    end else if (load_thr) begin
      thr <= thr_in;
    end
  end

  // ---- corner tracking and counting ----
  always @(posedge clk) begin
    if (!rst_n) begin
      count     <= 8'd0;
      in_corner <= 1'b0;
    end else if (start) begin
      count     <= 8'd0;
      in_corner <= 1'b0;
    end else if (update && (n >= TURNS_START)) begin
      if (!in_corner && (turn_s > high_s)) begin
        // turn went above the threshold: a corner starts
        in_corner <= 1'b1;
      end else if (in_corner && (turn_s < low_s)) begin
        // turn dropped below half the threshold: the corner ends
        in_corner <= 1'b0;
        // count it only if it ends inside the one-spin window, so no corner counts twice
        if ((n >= WINDOW_START) && (n <= WINDOW_END)) begin
          count <= count + 8'd1;
        end
      end
    end
  end

endmodule
