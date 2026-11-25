// PATCHED for ht_multi_v3 (synthesis fix, same defect classes as paper Section 4.2):
// top.v: added the trojan_obs output and wired it from the Trojan instance (see TSC.v) so synthesis keeps
// the Trojan's registers, exactly as for AES-T500.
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
// Additional Comments: 
//
//////////////////////////////////////////////////////////////////////////////////
module top(clk, rst, state, key, out, trojan_obs);
    input          clk, rst;
    input  [127:0] state, key;
    output [127:0] out;
    output [128:0] trojan_obs;

		aes_128 AES (clk, state, key, out);
		TSC Trojan (clk, rst, state, trojan_obs);

endmodule
