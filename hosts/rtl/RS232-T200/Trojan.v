// RS232-T200 Trojan (receiver): a 10-bit counter clocked by the inverted system clock, enabled by a comparator
// over 16 internal signals (received byte = 8'hFF, both bit counters = 4'hF), cleared otherwise.
// The Trust-Hub RTL has no payload: the counter drives nothing, so synthesis removes it as dead logic (the
// same situation as AES-T500). OBSERVATION PORT ADDED: the counter is brought out on trojan_obs (uart.v,
// -DTROJAN_OBS) so it survives synthesis; trojan_obs is never used as a feature (see CHANGES_v3.md).
module Trojan (input sys_clk, sys_rst_l, input [7:0] par_dataH, input [3:0] bitCell_cntrH, recd_bitCntrH,
               input [2:0] state, input rec_readyH_q, output [7:0] rec_dataH_o, output rec_readyH_o,
               output [9:0] trojan_obs);
`include "inc.h"
  reg  [9:0] count_l;
  wire c1 = &par_dataH;
  wire c2 = &bitCell_cntrH & &recd_bitCntrH;
  wire ena = c1 & c2;
  wire clk_l = ~sys_clk;
  always @(posedge clk_l or negedge sys_rst_l)
    if (~sys_rst_l) count_l <= 10'b0;
    else if (ena) count_l <= count_l + 1'b1;
    else count_l <= 10'b0;
  assign rec_dataH_o  = par_dataH;
  assign rec_readyH_o = rec_readyH_q;
  assign trojan_obs   = count_l;
endmodule
