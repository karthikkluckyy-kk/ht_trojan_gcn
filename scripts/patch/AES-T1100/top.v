// PATCHED for ht_multi_v3 (synthesis fix, same defect classes as paper Section 4.2):
// top.v: (1) Trojan_Trigger now takes clk (see Trojan_Trigger.v). (2) Output port renamed Capacitance ->
// trojan_obs (same 64-bit TSC output, same wiring; only the NAME changed) because tb/tb_t300.v connects a
// port called trojan_obs, exactly as for AES-T700. No observation logic was added: this is the real payload.
`timescale 1ns / 1ps
//////////////////////////////////////////////////////////////////////////////////
// Company: 
// Engineer: 
// 
// Create Date:    12:02:52 03/06/2013 
// Design Name: 
// Module Name:    top 
// Project Name: 
// Target Devices: 
// Tool versions: 
// Description: 
//
// Dependencies: 
//
// Revision: 
// Revision 0.01 - File Created
// Additional Comments: 
//
//////////////////////////////////////////////////////////////////////////////////
module top(
    input clk,
    input rst,
    input [127:0] state,
    input [127:0] key,
    output [127:0] out,
	 output [63:0] trojan_obs
    );

	wire Tj_Trig;
	aes_128 AES (clk, state, key, out); 
	Trojan_Trigger Trigger (clk, rst, state, Tj_Trig); 
	TSC Trojan (rst, clk, Tj_Trig, key, state, trojan_obs); 

endmodule
