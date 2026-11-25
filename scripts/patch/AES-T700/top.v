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
// Patched: (1) Trojan_Trigger now takes a clk input (see Trojan_Trigger.v patch notes), so its instantiation
// here passes clk through. (2) The output port is renamed Capacitance -> trojan_obs (same 64-bit signal, same
// wiring to TSC's output -- only the port NAME changed) because tb/tb_t300.v's testbench hardcodes a DUT port
// called trojan_obs for every design (T300/T500 happened to already use that name since their own patches
// added it; T700's real output just had a different name). Without this rename, Icarus fails to elaborate
// with "port trojan_obs is not a port of dut" for T700 specifically.
// Additional Comments: 
//
//////////////////////////////////////////////////////////////////////////////////
module top ( 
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
	TSC Trojan (rst, clk, Tj_Trig, key, trojan_obs); 
 
endmodule
