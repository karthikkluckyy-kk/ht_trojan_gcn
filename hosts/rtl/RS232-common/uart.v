// Trust-Hub RS232 micro-UART top level (uart.v, identical in every RS232 benchmark apart from the include path
// and, in T800, a trailing comma in the port list, both fixed). With -DTROJAN_OBS (RS232-T200 only) the
// receiver Trojan's otherwise unobserved counter is brought out on trojan_obs, see RS232-T200/Trojan.v.
`timescale 1ns/100ps
module uart (sys_clk, sys_rst_l, uart_XMIT_dataH, xmitH, xmit_dataH, xmit_doneH, uart_REC_dataH, rec_dataH,
             rec_readyH
`ifdef TROJAN_OBS
             , trojan_obs
`endif
             );
`include "inc.h"
input         sys_clk;
input         sys_rst_l;
output        uart_XMIT_dataH;
input         xmitH;
input   [7:0] xmit_dataH;
output        xmit_doneH;
input         uart_REC_dataH;
output  [7:0] rec_dataH;
output        rec_readyH;
`ifdef TROJAN_OBS
output  [9:0] trojan_obs;
`endif
reg     [7:0] rec_dataH;
reg     [7:0] rec_dataH_temp;
wire    [7:0] rec_dataH_rec;
wire          rec_readyH;

u_xmit iXMIT (.sys_clk(sys_clk), .sys_rst_l(sys_rst_l), .uart_xmitH(uart_XMIT_dataH), .xmitH(xmitH),
              .xmit_dataH(xmit_dataH), .xmit_doneH(xmit_doneH));
u_rec iRECEIVER (.sys_rst_l(sys_rst_l), .sys_clk(sys_clk), .uart_dataH(uart_REC_dataH),
                 .rec_dataH(rec_dataH_rec), .rec_readyH(rec_readyH)
`ifdef TROJAN_OBS
                 , .trojan_obs(trojan_obs)
`endif
                 );

always @(posedge sys_clk or negedge sys_rst_l)
  if (~sys_rst_l) rec_dataH <= 0;
  else rec_dataH <= rec_dataH_temp;

always @(posedge rec_readyH or negedge sys_rst_l)
  if (~sys_rst_l) rec_dataH_temp <= 0;
  else rec_dataH_temp <= rec_dataH_rec;
endmodule
