`timescale 1ns / 1ps
//////////////////////////////////////////////////////////////////////////////////
// Company: 
// Engineer: 
// 
// Create Date:    18:35:35 03/08/2013 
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
// Patched: added trojan_obs output (matches the other patched designs' tb/tb_t300.v port name) wired from
// TSC's new output; Tj_Trig given an explicit wire declaration (harmless, was implicit before).
// Additional Comments: 
//
//////////////////////////////////////////////////////////////////////////////////
module top(clk, rst, state, key, out, trojan_obs);
    input          clk, rst;
    input  [127:0] state, key;
    output [127:0] out;
    output [267:0] trojan_obs;

	 wire Tj_Trig;

		aes_128 AES (clk, state, key, out);
		Trojan_Trigger Trigger(rst, clk, state, Tj_Trig);
		TSC Trojan (clk, rst, key, Tj_Trig, trojan_obs);

endmodule
