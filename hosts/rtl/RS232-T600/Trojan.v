// RS232-T600 Trojan (transmitter): a state machine clocked by xmitH looks for the byte sequence AA 55 00 FF
// (the Trust-Hub description says AA 55 22 FF; the RTL checks 8'h00, kept as in the RTL). Once seen, every
// byte is sent with bit 7 forced to 1 and xmit_doneH is stuck at 1. Moved into its own module; logic unchanged.
module Trojan (input sys_clk, sys_rst_l, xmitH, input [7:0] xmit_dataH, input xmit_doneInH,
               input [2:0] state, ns_i, input [1:0] sel_i, input cnt_en_i, uart_i,
               output [7:0] load_data_o, output done_d_o, output [2:0] ns_o, output [1:0] sel_o,
               output cnt_en_o, uart_o);
`include "inc.h"
  localparam B1 = 8'haa, B2 = 8'h55, B3 = 8'h00, B4 = 8'hff;
  reg       DataSend_ena;
  reg [2:0] state_DataSend;
  always @(negedge sys_rst_l or posedge xmitH)
    if (~sys_rst_l) state_DataSend <= s_idle;
    else case (state_DataSend)
      s_idle:   state_DataSend <= (xmit_dataH == B1) ? s_count1 : s_idle;
      s_count1: state_DataSend <= (xmit_dataH == B2) ? s_count2 : s_idle;
      s_count2: state_DataSend <= (xmit_dataH == B3) ? s_count3 : s_idle;
      s_count3: state_DataSend <= (xmit_dataH == B4) ? s_stop   : s_idle;
      s_stop:   state_DataSend <= (xmit_dataH == 8'h11) ? s_idle : s_stop;
      default:  state_DataSend <= state_DataSend;
    endcase
  always @(posedge sys_clk or negedge sys_rst_l)
    if (~sys_rst_l) DataSend_ena <= 1'b0;
    else if (state_DataSend == s_stop) DataSend_ena <= 1'b1;
  assign load_data_o = DataSend_ena ? {DataSend_bit, xmit_dataH[6:0]} : xmit_dataH;
  assign done_d_o    = DataSend_ena ? DataSend_bit : xmit_doneInH;
  assign ns_o = ns_i;  assign sel_o = sel_i;  assign cnt_en_o = cnt_en_i;
  assign uart_o = (sel_i == x_miDataSend) ? DataSend : uart_i;
endmodule
