// RS232-T100 Trojan (receiver): comparator over 19 internal signals (received byte = 8'hFF, bit-cell counter =
// 4'hE, received-bit counter = 3, FSM in r_WAIT); when it fires, rec_readyH is held at 0 and the received byte
// at 0. Moved into its own module so its gates can be labelled.
// FIX: the original compared the module OUTPUT rec_dataH, which the payload itself sets to 0 when the trigger
// fires -> a combinational loop (oscillates when par_dataH = 8'hFF). Compared on par_dataH, the received byte.
module Trojan (input sys_clk, sys_rst_l, input [7:0] par_dataH, input [3:0] bitCell_cntrH, recd_bitCntrH,
               input [2:0] state, input rec_readyH_q, output [7:0] rec_dataH_o, output rec_readyH_o,
               output [9:0] trojan_obs);
`include "inc.h"
  wire c1 = &par_dataH;
  wire c2 = ~bitCell_cntrH[0] & bitCell_cntrH[1] & bitCell_cntrH[2] & bitCell_cntrH[3] &
            recd_bitCntrH[0] & recd_bitCntrH[1] & ~recd_bitCntrH[2] & ~recd_bitCntrH[3];
  wire c3 = state[0] & state[1] & ~state[2];
  wire ena = c1 & c2 & c3;
  assign rec_dataH_o  = ena ? 8'd0 : par_dataH;
  assign rec_readyH_o = ena ? 1'b0 : rec_readyH_q;
  assign trojan_obs   = 10'd0;
endmodule
