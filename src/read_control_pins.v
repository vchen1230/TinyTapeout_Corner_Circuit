// READ THE CONTROL PINS (Lesson 12)
//
// Takes in:  the STROBE, START and CFG pins, straight from the microcontroller.
// Gives out: strobe_rise = 1 for exactly one clock when STROBE goes 0 -> 1 ("new byte")
//            start_rise  = 1 for exactly one clock when START goes 0 -> 1 ("new scan")
//            cfg         = steady copy of CFG ("the byte is the threshold, not a distance")
//
// Why: the microcontroller changes its pins at random moments compared to our clock.
// Each pin goes through 2 flip-flops first so it's steady, then we look for 0 -> 1.
//   Example: STROBE over 4 clocks: 0, 1, 1, 1  ->  strobe_rise: 0, 1, 0, 0
//            (one pulse, even though the pin stays high)

`default_nettype none

module read_control_pins (
    input  wire       clk,
    input  wire       rst_n,
    input  wire [2:0] pins,         // [0] STROBE, [1] START, [2] CFG, straight from uio_in
    output wire       strobe_rise,  // 1 for one clock: "a new byte is on ui_in"
    output wire       start_rise,   // 1 for one clock: "begin a new scan"
    output wire       cfg           // steady copy of CFG: "the byte is the threshold"
);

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
      strobe_s <= {strobe_s[1:0], pins[0]};
      start_s  <= {start_s[1:0], pins[1]};
      cfg_s    <= {cfg_s[0], pins[2]};
    end
  end

  assign strobe_rise = strobe_s[1] & ~strobe_s[2];
  assign start_rise  = start_s[1] & ~start_s[2];
  assign cfg         = cfg_s[1];

endmodule
