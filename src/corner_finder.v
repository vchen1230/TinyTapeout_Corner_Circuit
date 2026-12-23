// Corner finder chip: finds and counts the corners of a room from a lidar scan.
// Python twin (same math, bit for bit): python/chip_model.py
//
// Lab lessons in this file:
//   Lesson 12  Pins and top module ......... module ports, input pins, outputs
//   Lesson 9   CORDIC: readings to dots .... S_ROT state
//   Lesson 10  CORDIC: measuring direction . S_VEC state
//   Lesson 11  Corner detector and counter . S_UPD state
//   Lesson 8   Shift register .............. dot and heading memories (bottom)

`default_nettype none

// ===========================================================================
// Lesson 12: the top module. Tiny Tapeout requires exactly these ports.
//   ui_in   = 8 input pins      (we use them for the data byte)
//   uo_out  = 8 output pins     (we use them for the corner count)
//   uio_*   = 8 two-way pins    (we use 3 as inputs, 2 as outputs)
// ===========================================================================
module tt_um_corner_finder (
    input  wire [7:0] ui_in,    // a reading (0-255, units of 2 cm), or the threshold in degrees when CFG = 1
    output wire [7:0] uo_out,   // number of corners counted so far
    input  wire [7:0] uio_in,   // [0] STROBE, [1] START, [2] CFG
    output wire [7:0] uio_out,  // [6] BUSY, [7] CORNER
    output wire [7:0] uio_oe,   // which uio pins are outputs (1 = output)
    input  wire       ena,      // always 1 when our project is selected; not needed
    input  wire       clk,      // clock
    input  wire       rst_n     // reset, active low (0 = reset)
);

  // ---- Settings. These must match python/chip_model.py. ----
  localparam integer K = 10;                    // compare dots 10 readings apart
  localparam [9:0]  K_N = 10'd10;               // the same 10, sized to compare with n
  localparam [3:0]  LAST_ITER = 4'd11;          // CORDIC does rounds 0..11 (12 rounds)
  localparam [9:0]  TURNS_START  = 10'd20;      // first reading with a real turn (2K): heading needs K, turn needs another K
  localparam [9:0]  WINDOW_START = 10'd60;      // a corner counts only if it ENDS at reading 60...
  localparam [9:0]  WINDOW_END   = 10'd559;     // ...through 559 (exactly one spin of 500)
  localparam [31:0] PHASE_STEP   = 32'd8589935; // 0.72 degrees as a 32-bit angle (2^32 / 500)
  localparam [7:0]  DEFAULT_THRESHOLD = 8'd30;  // degrees

  // ---- The 4 steps the chip goes through for each reading ----
  // Example of one reading: IDLE (wait) -> ROT (12 clocks) -> VEC (12 clocks) -> UPD (1 clock) -> IDLE
  localparam [1:0] S_IDLE = 2'd0;   // waiting for the microcontroller to send a reading
  localparam [1:0] S_ROT  = 2'd1;   // Lesson 9:  turn the reading into an (x, y) dot
  localparam [1:0] S_VEC  = 2'd2;   // Lesson 10: find the heading from the dot 10 readings back
  localparam [1:0] S_UPD  = 2'd3;   // Lesson 11: find the turn, track corners, count

  // ===========================================================================
  // Lesson 12: input pins.
  // The microcontroller's pins change at random times compared to our clock,
  // so each pin goes through 2 flip-flops first (a "synchronizer") so it is steady.
  // Then we look for a rising edge: the pin was 0 last clock and is 1 now.
  //   Example: strobe_s over 4 clocks: 000 -> 001 -> 011 -> 111
  //            strobe_rise is 1 only on the clock where strobe_s = 011
  // ===========================================================================
  reg [2:0] strobe_s;
  reg [2:0] start_s;
  reg [1:0] cfg_s;
  always @(posedge clk) begin
    if (!rst_n) begin
      strobe_s <= 3'b000;
      start_s  <= 3'b000;
      cfg_s    <= 2'b00;
    end else begin
      // shift each pin's newest value in on the right
      strobe_s <= {strobe_s[1:0], uio_in[0]};
      start_s  <= {start_s[1:0], uio_in[1]};
      cfg_s    <= {cfg_s[0], uio_in[2]};
    end
  end
  wire strobe_rise = strobe_s[1] & ~strobe_s[2];   // "a new byte is on ui_in"
  wire start_rise  = start_s[1] & ~start_s[2];     // "begin a new scan"
  wire cfg         = cfg_s[1];                     // "the byte is the threshold, not a reading"

  // ===========================================================================
  // Lessons 9 and 10: the CORDIC angle table.
  // Each CORDIC round turns the arrow by a smaller angle: atan(1), atan(1/2), atan(1/4) ...
  // Angles here are "binary angles": 65536 = 360 degrees.
  //   Example: round 0 -> 8192 = 45 degrees, round 1 -> 4836 = 26.6 degrees
  // ===========================================================================
  reg [15:0] atan_i;   // the angle for the current round
  reg [3:0]  it;       // which round we are on: 0..11
  always @(*) begin
    case (it)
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

  // ===========================================================================
  // Everything the chip remembers.
  // ===========================================================================
  reg [1:0]  state;                // which of the 4 steps we're on
  reg signed [17:0] cx;            // CORDIC working x
  reg signed [17:0] cy;            // CORDIC working y
  reg [15:0] cz;                   // CORDIC working angle
  reg signed [15:0] px;            // the newest dot's x (1/32 units)
  reg signed [15:0] py;            // the newest dot's y
  reg [15:0] hnew;                 // the newest heading (binary angle)
  reg [9:0]  n;                    // readings received this scan: 0, 1, 2 ... 559
  reg [31:0] phase;                // direction of the next reading; top 16 bits = binary angle
                                   //   Example: reading 0 -> 0, reading 1 -> 131 (0.72 deg), reading 250 -> 32768 (180 deg)
  reg [7:0]  count;                // corners counted so far
  reg        in_corner;            // 1 while the turn says "we are inside a corner"
  reg [7:0]  thr;                  // threshold in degrees, e.g. 30

  // Lesson 8: the last 10 dots and the last 10 headings (shift registers, see bottom).
  //   [0] = the newest one stored, [K-1] = the one from 10 readings ago
  reg signed [15:0] dot_x [0:K-1];
  reg signed [15:0] dot_y [0:K-1];
  reg [15:0] head [0:K-1];

  // ===========================================================================
  // Lessons 9 and 10: one CORDIC round. Both modes share this same hardware.
  // Each round turns the arrow (cx, cy) a little, using only shifts and adds:
  //   turn one way:      x - y/2^i,  y + x/2^i,  angle - atan_i
  //   turn the other way: x + y/2^i, y - x/2^i,  angle + atan_i
  // Which way?
  //   Rotation mode (ROT):  keep turning until the angle left (cz) is 0
  //   Vectoring mode (VEC): keep turning until the arrow is flat (cy is 0); cz adds up the angle turned
  // ===========================================================================
  wire signed [17:0] xs = cx >>> it;                       // x / 2^i
  wire signed [17:0] ys = cy >>> it;                       // y / 2^i
  wire sub = (state == S_ROT) ? ~cz[15] : cy[17];          // ROT: angle left >= 0?   VEC: y < 0?
  wire signed [17:0] nx = sub ? (cx - ys) : (cx + ys);     // next x
  wire signed [17:0] ny = sub ? (cy + xs) : (cy - xs);     // next y
  wire [15:0]        nz = sub ? (cz - atan_i) : (cz + atan_i);  // next angle

  // ===========================================================================
  // Lesson 9: setup for turning a reading into a dot.
  // Start with the arrow (distance, 0) pointing right, then rotate it by the reading's direction.
  // CORDIC can only rotate up to about +-99 degrees, so for directions on the left half
  // (90 to 270 degrees) we start with the arrow pointing left and rotate 180 degrees less.
  // ===========================================================================
  wire [15:0]        angle = phase[31:16];                                     // this reading's direction
  wire               left_half = (angle[15:14] == 2'b01) || (angle[15:14] == 2'b10);  // 90 to 270 degrees
  wire signed [17:0] d_scaled = {5'b00000, ui_in, 5'b00000};                  // distance x 32 (5 bits after the point)
                                                                               //   Example: reading 100 -> 3200

  // ===========================================================================
  // Lesson 10: setup for finding a heading.
  // The arrow from the dot 10 readings ago to the new dot.
  //   Example: old dot (3200, 0), new dot (3150, 400)  ->  arrow (-50, 400)
  // ===========================================================================
  wire signed [17:0] vx = nx - {{2{dot_x[K-1][15]}}, dot_x[K-1]};   // right
  wire signed [17:0] vy = ny - {{2{dot_y[K-1][15]}}, dot_y[K-1]};   // down

  // ===========================================================================
  // Lesson 11: the turn and the two thresholds.
  // turn = new heading - heading 10 readings earlier. In binary angles this wraps
  // around 360 degrees by itself (no "if t > 180" needed like in Python).
  //   Example: threshold 30 degrees -> high = 30 x 182 = 5460, low = 2730 (15 degrees)
  // ===========================================================================
  wire [15:0] turn = hnew - head[K-1];
  wire signed [16:0] turn_s = {turn[15], turn};      // as a signed number, so a left turn is negative
  wire [15:0] high = {8'd0, thr} * 16'd182;          // degrees -> binary angles (182 per degree)
  wire [15:0] low  = {1'b0, high[15:1]};             // half of high: a 1-bit shift, no divider needed
  wire signed [16:0] high_s = {1'b0, high};
  wire signed [16:0] low_s  = {1'b0, low};

  // ===========================================================================
  // The main step-by-step machine: runs once per clock.
  // ===========================================================================
  always @(posedge clk) begin
    if (!rst_n) begin
      // ---- Reset pin: clear everything, threshold back to 30 ----
      state     <= S_IDLE;
      it        <= 4'd0;
      cx        <= 18'sd0;
      cy        <= 18'sd0;
      cz        <= 16'd0;
      px        <= 16'sd0;
      py        <= 16'sd0;
      hnew      <= 16'd0;
      n         <= 10'd0;
      phase     <= 32'd0;
      count     <= 8'd0;
      in_corner <= 1'b0;
      thr       <= DEFAULT_THRESHOLD;
    end else if (start_rise) begin
      // ---- START pin: begin a new scan (keeps the threshold) ----
      state     <= S_IDLE;
      n         <= 10'd0;
      phase     <= 32'd0;
      count     <= 8'd0;
      in_corner <= 1'b0;
    end else begin
      case (state)

        // ---- IDLE: wait for a byte; it's either the threshold or a reading ----
        S_IDLE: begin
          if (strobe_rise) begin
            if (cfg) begin
              // the byte is a new threshold in degrees
              thr <= ui_in;
            end else begin
              // the byte is a reading: set up the CORDIC rotation (Lesson 9)
              if (left_half) begin
                cx <= -d_scaled;            // start pointing left
                cz <= angle ^ 16'h8000;     // and rotate 180 degrees less
              end else begin
                cx <= d_scaled;             // start pointing right
                cz <= angle;                // rotate by the full direction
              end
              cy    <= 18'sd0;
              it    <= 4'd0;
              phase <= phase + PHASE_STEP;  // next reading is 0.72 degrees further round
              state <= S_ROT;
            end
          end
        end

        // ---- ROT (Lesson 9): 12 rounds turn the reading into a dot ----
        S_ROT: begin
          if (it == LAST_ITER) begin
            // last round: the arrow's tip is the new dot
            px <= nx[15:0];
            py <= ny[15:0];
            if (n >= K_N) begin
              // we have a dot from 10 readings ago, so set up the heading (Lesson 10).
              // Vectoring only works for arrows pointing right, so flip left-pointing
              // arrows and start the angle at 180 degrees.
              if (vx[17]) begin
                cx <= -vx;
                cy <= -vy;
                cz <= 16'h8000;
              end else begin
                cx <= vx;
                cy <= vy;
                cz <= 16'd0;
              end
              it    <= 4'd0;
              state <= S_VEC;
            end else begin
              // first 10 readings: no old dot yet, so no heading
              state <= S_UPD;
            end
          end else begin
            // not the last round: keep the round's result and go to the next round
            cx <= nx;
            cy <= ny;
            cz <= nz;
            it <= it + 4'd1;
          end
        end

        // ---- VEC (Lesson 10): 12 rounds flatten the arrow; the angle turned is the heading ----
        S_VEC: begin
          if (it == LAST_ITER) begin
            hnew  <= nz;
            state <= S_UPD;
          end else begin
            cx <= nx;
            cy <= ny;
            cz <= nz;
            it <= it + 4'd1;
          end
        end

        // ---- UPD (Lesson 11): use the turn to track and count corners ----
        S_UPD: begin
          if (n >= K_N) begin
            if (n >= TURNS_START) begin
              if (!in_corner && (turn_s > high_s)) begin
                // turn went above the threshold: a corner starts
                in_corner <= 1'b1;
              end else if (in_corner && (turn_s < low_s)) begin
                // turn dropped below half the threshold: the corner ends
                in_corner <= 1'b0;
                // count it only if it ends inside the one-spin window,
                // so no corner is counted twice
                if ((n >= WINDOW_START) && (n <= WINDOW_END)) begin
                  count <= count + 8'd1;
                end
              end
            end
          end
          // count this reading (stop at 1023 so n never wraps back to 0)
          if (n != 10'd1023) begin
            n <= n + 10'd1;
          end
          state <= S_IDLE;
        end

        default: begin
          state <= S_IDLE;
        end
      endcase
    end
  end

  // ===========================================================================
  // Lesson 8: the dot and heading memories (shift registers).
  // At the end of each reading, everything moves one place down and the newest goes in at [0].
  //   Example (headings, 3 places shown):  before  [h7, h6, h5]  ->  after  [h8, h7, h6]
  // So [K-1] is always the one from 10 readings ago.
  // No reset: every place gets filled before anything reads it, and
  // flip-flops without a reset are smaller.
  // ===========================================================================
  wire shift_now = rst_n && !start_rise && (state == S_UPD);
  integer m;
  always @(posedge clk) begin
    if (shift_now) begin
      // headings: only from reading 10 on, when there is a heading to store
      if (n >= K_N) begin
        for (m = K - 1; m > 0; m = m - 1) begin
          head[m] <= head[m-1];
        end
        head[0] <= hnew;
      end
      // dots: every reading
      for (m = K - 1; m > 0; m = m - 1) begin
        dot_x[m] <= dot_x[m-1];
        dot_y[m] <= dot_y[m-1];
      end
      dot_x[0] <= px;
      dot_y[0] <= py;
    end
  end

  // ===========================================================================
  // Lesson 12: outputs.
  // ===========================================================================
  wire busy = (state != S_IDLE);                       // microcontroller waits while this is 1
  assign uo_out  = count;
  assign uio_out = {in_corner, busy, 6'b000000};       // [7] CORNER, [6] BUSY
  assign uio_oe  = 8'b1100_0000;                       // uio[7:6] are outputs, the rest inputs

  wire _unused = &{ena, uio_in[7:3], 1'b0};            // pins we don't use (keeps the tools quiet)

endmodule
