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
	 output [63:0] trojan_obs   // PATCH: was 'Capacitance'; renamed to the port name tb/tb_t300.v connects (same 64-bit Trojan output)
    );

	aes_128 AES  (clk, state, key, out); 
	TSC Trojan (rst, clk, key, trojan_obs); 

endmodule
