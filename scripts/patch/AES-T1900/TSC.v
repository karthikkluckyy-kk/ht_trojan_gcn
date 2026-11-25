// PATCHED for ht_multi_v3 (synthesis fix, same defect classes as paper Section 4.2):
// TSC.v, two issues (same as AES-T500):
//   1) No output port: DynamicPower and the trigger have no path to any output, so synthesis deletes the whole
//      Trojan as dead logic. Added trojan_obs = {DynamicPower, Tj_Trig} (129 bits). No gates were added to the
//      Trojan itself; trojan_obs only makes its existing registers visible. Never used as a feature (it would
//      give the label away; see docs/CHANGES.md).
//   2) "always @(rst, clk)" and the trigger block are LEVEL-sensitive -> "always @(posedge clk or posedge rst)".
//   3) The encryption counter was "always @(rst, out)" (counts on any ciphertext change, no clock); it is now a
//      clocked counter. One ciphertext per clock in this pipelined core, so one count per encryption. The
//      Tj_Trig comparison block, "always @(rst, Counter)", is clocked too (it becomes a registered compare,
//      one cycle later -- irrelevant, since the count of 2^128-1 is never reached).
`timescale 1ns / 1ps
//////////////////////////////////////////////////////////////////////////////////
// Company: 
// Engineer: 
// 
// Create Date:    18:18:26 03/08/2013 
// Design Name: 
// Module Name:    TSC 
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
module TSC(
    input clk,
    input rst,
    input [127:0] out,
    output [128:0] trojan_obs
    );

	reg	[127:0] DynamicPower; 
	reg [127:0] Counter;
	reg	Tj_Trig;
	 
	always @(posedge clk or posedge rst)
	begin
		if (rst == 1)
			DynamicPower <= 128'haaaaaaaa_aaaaaaaa_aaaaaaaa_aaaaaaaa;
		else if (Tj_Trig == 1)
			DynamicPower <= {DynamicPower[0],DynamicPower[127:1]}; 	
	end

	always @(posedge clk or posedge rst)
	begin
		if (rst == 1) begin
			Counter <= 0;
		end else begin
			Counter <= Counter + 1;
		end
	end

	always @(posedge clk or posedge rst)
	begin
		if (rst == 1) begin
			Tj_Trig <= 0;
		end else if (Counter == 128'hffff_ffff_ffff_ffff_ffff_ffff_ffff_ffff) begin
			Tj_Trig <= 1;
		end 
	end

	assign trojan_obs = {DynamicPower, Tj_Trig};
endmodule
