// Lesson 12: reading the control pins.
//
// The microcontroller changes its pins at random times compared to our clock,
// so each pin goes through 2 flip-flops first (a "synchronizer") so it is steady.
// Then we look for a rising edge: the pin was 0 last clock and is 1 now.
//   Example: strobe_s over 4 clocks: 000 -> 001 -> 011 -> 111
//            strobe_rise is 1 only on the clock where strobe_s = 011

`default_nettype none

module pin_edges (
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
