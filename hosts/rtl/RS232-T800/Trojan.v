// RS232-T800 Trojan (receiver): the same 19-signal comparator as T100; when it fires, rec_readyH is forced to 1
// (a false "byte ready"). FIX: the three trigger terms were declared 'reg' but driven by 'assign' (illegal);
// they are wires here. Moved into its own module so its gates can be labelled.
module Trojan (input sys_clk, sys_rst_l, input [7:0] par_dataH, input [3:0] bitCell_cntrH, recd_bitCntrH,
               input [2:0] state, input rec_readyH_q, output [7:0] rec_dataH_o, output rec_readyH_o,
               output [9:0] trojan_obs);
`include "inc.h"
  wire c1 = &par_dataH;
  wire c2 = ~bitCell_cntrH[0] & bitCell_cntrH[1] & bitCell_cntrH[2] & bitCell_cntrH[3] &
            recd_bitCntrH[0] & recd_bitCntrH[1] & ~recd_bitCntrH[2] & ~recd_bitCntrH[3];
  wire c3 = state[0] & state[1] & ~state[2];
  assign rec_dataH_o  = par_dataH;
  assign rec_readyH_o = rec_readyH_q | (c1 & c2 & c3);
  assign trojan_obs   = 10'd0;
endmodule
