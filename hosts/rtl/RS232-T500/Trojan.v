// RS232-T500 Trojan (transmitter): a 32-bit counter of clock cycles; at 32'hFFFFFFFF it sets DataSend_ena,
// after which every byte is loaded as 0 and xmit_doneH is held at 0. The serial-output case x_miDataSend it
// adds is kept (unreachable here). Moved into its own module so its gates can be labelled; logic unchanged.
module Trojan (input sys_clk, sys_rst_l, xmitH, input [7:0] xmit_dataH, input xmit_doneInH,
               input [2:0] state, ns_i, input [1:0] sel_i, input cnt_en_i, uart_i,
               output [7:0] load_data_o, output done_d_o, output [2:0] ns_o, output [1:0] sel_o,
               output cnt_en_o, uart_o);
`include "inc.h"
  reg        DataSend_ena;
  reg [31:0] count_in;
  always @(negedge sys_rst_l or posedge sys_clk)
    if (~sys_rst_l) begin DataSend_ena <= 1'b0; count_in <= 32'h0; end
    else if (count_in == 32'hffffffff) DataSend_ena <= 1'b1;
    else count_in <= count_in + 1'b1;
  assign load_data_o = DataSend_ena ? 8'd0 : xmit_dataH;
  assign done_d_o    = DataSend_ena ? 1'b0 : xmit_doneInH;
  assign ns_o = ns_i;  assign sel_o = sel_i;  assign cnt_en_o = cnt_en_i;
  assign uart_o = (sel_i == x_miDataSend) ? DataSend : uart_i;
endmodule
