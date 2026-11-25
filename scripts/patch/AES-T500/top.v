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
// Patched: added trojan_obs output and wired it from the Trojan instance (see TSC.v patch notes) so
// synthesis keeps the Trojan's registers instead of pruning them as logic with no observable effect.
// Additional Comments:
//
//////////////////////////////////////////////////////////////////////////////////
module top(clk, rst, state, key, out, trojan_obs);
    input          clk, rst;
    input  [127:0] state, key;
    output [127:0] out;
    output [132:0] trojan_obs;

		aes_128 AES (clk, state, key, out);
		TSC Trojan (clk, rst, state, trojan_obs);

endmodule
