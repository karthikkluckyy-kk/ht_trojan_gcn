// BasicRSA-T300 Trojan: a 32-bit counter clocked by the rising edge of ds counts encryptions; when it reaches
// 2 the private exponent inExp is latched into 'cypher' (key leak). Logic unchanged except:
// FIX: TjEnable was a level-sensitive latch (process (reset, TrojanCounter): reset -> 1, counter == 2 -> 0).
// Because the counter stops once TjEnable is 0, TjEnable == (TrojanCounter != 2) after reset; implemented so.
module Trojan (input ds, reset, input [31:0] indata, inExp, tempout, output [31:0] exp_o, cyph_o);
  reg [31:0] TrojanCounter;
  wire TjEnable = (TrojanCounter != 32'h00000002);
  always @(posedge ds or posedge reset)
    if (reset) TrojanCounter <= 32'h00000000;
    else if (TjEnable) TrojanCounter <= TrojanCounter + 1;
  assign exp_o  = inExp;
  assign cyph_o = (TrojanCounter == 32'h00000002) ? inExp : tempout;
endmodule
