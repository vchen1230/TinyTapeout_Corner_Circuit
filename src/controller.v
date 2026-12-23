// The step-by-step machine: runs the 4 steps for every reading,
// and uses the one CORDIC round (cordic_round.v) for both kinds of trig.
//
//   IDLE (wait for a byte) -> ROT (12 clocks) -> VEC (12 clocks) -> UPD (1 clock) -> IDLE
//   ROT = Lesson 9:  turn the reading into an (x, y) dot
//   VEC = Lesson 10: find the heading from the dot 10 readings back to the new dot
//   UPD = Lesson 11: corner_tracker uses the new heading; the memories shift (Lesson 8)

`default_nettype none

module controller #(
    parameter integer K = 10            // compare dots 10 readings apart
) (
    input  wire               clk,
    input  wire               rst_n,
    input  wire               start,         // new scan
    input  wire               strobe,        // a new byte is on the data pins
    input  wire               cfg,           // the byte is the threshold, not a reading
    input  wire        [7:0]  data,          // the byte: a reading (0-255, units of 2 cm)
    input  wire        [15:0] angle,         // this reading's direction (from angle_counter)
    input  wire signed [15:0] old_x,         // the dot from 10 readings ago (from shift_memory)
    input  wire signed [15:0] old_y,
    // the CORDIC round: what we send it, and what it sends back
    output reg  signed [17:0] cx,
    output reg  signed [17:0] cy,
    output reg         [15:0] cz,
    output reg         [3:0]  it,            // which round: 0..11
    output wire               rotate,        // 1 = rotation mode (ROT), 0 = vectoring mode (VEC)
    input  wire signed [17:0] nx,
    input  wire signed [17:0] ny,
    input  wire        [15:0] nz,
    // results
    output reg  signed [15:0] px,            // the newest dot (1/32 units)
    output reg  signed [15:0] py,
    output reg         [15:0] h_new,         // the newest heading (binary angle)
    output reg         [9:0]  n,             // readings received this scan: 0, 1, 2 ... 559
    // signals to the other parts
    output wire               next_angle,    // angle_counter: move on 0.72 degrees
    output wire               load_thr,      // corner_tracker: take a new threshold
    output wire               update,        // corner_tracker: a reading is finished
    output wire               shift_dots,    // shift_memory (dots): store the new dot
    output wire               shift_heads,   // shift_memory (headings): store the new heading
    output wire               busy           // BUSY pin: microcontroller waits while this is 1
);

  localparam [9:0] K_N       = K[9:0];      // the same 10, sized to compare with n
  localparam [3:0] LAST_ITER = 4'd11;       // CORDIC does rounds 0..11 (12 rounds)

  localparam [1:0] S_IDLE = 2'd0;
  localparam [1:0] S_ROT  = 2'd1;
  localparam [1:0] S_VEC  = 2'd2;
  localparam [1:0] S_UPD  = 2'd3;

  reg [1:0] state;

  // ===========================================================================
  // Lesson 9: setup for turning a reading into a dot.
  // Start with the arrow (distance, 0) pointing right, then rotate it by the reading's direction.
  // CORDIC can only rotate up to about +-99 degrees, so for directions on the left half
  // (90 to 270 degrees) we start with the arrow pointing left and rotate 180 degrees less.
  // ===========================================================================
  wire               left_half = (angle[15:14] == 2'b01) || (angle[15:14] == 2'b10);
  wire signed [17:0] d_scaled  = {5'b00000, data, 5'b00000};    // distance x 32 (5 bits after the point)
                                                                  //   Example: reading 100 -> 3200

  // ===========================================================================
  // Lesson 10: setup for finding a heading.
  // The arrow from the dot 10 readings ago to the new dot (the new dot is the last round's answer).
  //   Example: old dot (3200, 0), new dot (3150, 400)  ->  arrow (-50, 400)
  // ===========================================================================
  wire signed [17:0] vx = nx - {{2{old_x[15]}}, old_x};   // right
  wire signed [17:0] vy = ny - {{2{old_y[15]}}, old_y};   // down

  // ===========================================================================
  // The machine: runs once per clock.
  // ===========================================================================
  always @(posedge clk) begin
    if (!rst_n) begin
      // ---- reset pin: clear everything ----
      state <= S_IDLE;
      it    <= 4'd0;
      cx    <= 18'sd0;
      cy    <= 18'sd0;
      cz    <= 16'd0;
      px    <= 16'sd0;
      py    <= 16'sd0;
      h_new <= 16'd0;
      n     <= 10'd0;
    end else if (start) begin
      // ---- START pin: begin a new scan ----
      state <= S_IDLE;
      n     <= 10'd0;
    end else begin
      case (state)

        // ---- IDLE: wait for a reading (a threshold byte is handled by corner_tracker) ----
        S_IDLE: begin
          if (strobe && !cfg) begin
            // set up the CORDIC rotation (Lesson 9)
            if (left_half) begin
              cx <= -d_scaled;            // start pointing left
              cz <= angle ^ 16'h8000;     // and rotate 180 degrees less
            end else begin
              cx <= d_scaled;             // start pointing right
              cz <= angle;                // rotate by the full direction
            end
            cy    <= 18'sd0;
            it    <= 4'd0;
            state <= S_ROT;
          end
        end

        // ---- ROT (Lesson 9): 12 rounds turn the reading into a dot ----
        S_ROT: begin
          if (it == LAST_ITER) begin
            // last round: the arrow's tip is the new dot
            px <= nx[15:0];
            py <= ny[15:0];
            if (n >= K_N) begin
              // there is a dot from 10 readings ago, so set up the heading (Lesson 10).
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
            // not the last round: keep the round's answer and go to the next round
            cx <= nx;
            cy <= ny;
            cz <= nz;
            it <= it + 4'd1;
          end
        end

        // ---- VEC (Lesson 10): 12 rounds flatten the arrow; the angle turned is the heading ----
        S_VEC: begin
          if (it == LAST_ITER) begin
            h_new <= nz;
            state <= S_UPD;
          end else begin
            cx <= nx;
            cy <= ny;
            cz <= nz;
            it <= it + 4'd1;
          end
        end

        // ---- UPD: corner_tracker and the memories use this clock; count the reading ----
        S_UPD: begin
          // stop at 1023 so n never wraps back to 0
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

  // ---- signals to the other parts ----
  wire idle_byte = rst_n && !start && (state == S_IDLE) && strobe;
  assign next_angle  = idle_byte && !cfg;
  assign load_thr    = idle_byte && cfg;
  assign update      = (state == S_UPD);
  assign shift_dots  = rst_n && !start && (state == S_UPD);
  assign shift_heads = shift_dots && (n >= K_N);
  assign rotate      = (state == S_ROT);
  assign busy        = (state != S_IDLE);

endmodule
