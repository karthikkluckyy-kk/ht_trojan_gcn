// PATCHED for ht_multi_v3 (synthesis fix, same defect classes as paper Section 4.2):
// top.v: output port renamed Antena -> trojan_obs (same 1-bit antenna pin, same wiring; only the NAME
// changed) because tb/tb_t300.v connects a port called trojan_obs. This is the Trojan's real payload pin.
// Trojan_Trigger now also takes clk (see Trojan_Trigger.v).
`timescale 1ns / 1ps
//////////////////////////////////////////////////////////////////////////////////
// Company: 
// Engineer: 
// 
// Create Date:    12:55:51 03/08/2013 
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
module top(clk, rst, state, key, out, trojan_obs);
    input          clk, rst;
    input  [127:0] state, key;
    output [127:0] out;
    output trojan_obs;
	 
	 wire Tj_Trig;

	aes_128 AES (clk, state, key, out);
	Trojan_Trigger Tj_Trigger (clk, rst, out, Tj_Trig);
	AM_Transmission TSC (key, clk, rst, Tj_Trig, trojan_obs);

endmodule
