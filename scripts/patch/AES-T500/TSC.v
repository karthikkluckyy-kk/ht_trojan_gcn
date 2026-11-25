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
// Patched for synthesis (same two problems TSC.v had in AES-T300):
//   1) "always @(rst, clk)" / "always @(rst, state)" are LEVEL-sensitive, not edge-triggered, so a
//      synthesis tool infers latches (or optimizes the logic away) instead of the intended flip-flops.
//      Changed both to "always @(posedge clk or posedge rst)".
//   2) The module had no output port at all -- every internal register is dead logic with no observable
//      effect, so Genus/Yosys removes the whole Trojan as unused. Added trojan_obs, driven by every
//      register the Trojan has (DynamicPower, State0..3, Tj_Trig), and wired it out through top.v.
//      No gates were added to the Trojan itself; trojan_obs only makes its existing registers visible.
// Additional Comments:
//
//////////////////////////////////////////////////////////////////////////////////
module TSC(
    input clk,
    input rst,
    input [127:0] state,
    output [132:0] trojan_obs
    );

	 reg 	[127:0] DynamicPower;
	 reg 	State0, State1, State2, State3;
	 reg 	Tj_Trig;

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
			State0 <= 0;
			State1 <= 0;
			State2 <= 0;
			State3 <= 0;
		end else if (state == 128'h3243f6a8_885a308d_313198a2_e0370734) begin
			State0 <= 1;
		end else if ((state == 128'h00112233_44556677_8899aabb_ccddeeff) && (State0 == 1)) begin
			State1 <= 1;
		end else if ((state == 128'h0) && (State1 == 1)) begin
			State2 <= 1;
		end else if ((state == 128'h1) && (State2 == 1)) begin
			State3 <= 1;
		end
	 end

	always @(*)
	begin
		Tj_Trig <= State0 & State1 & State2 & State3;
	end

	assign trojan_obs = {DynamicPower, State0, State1, State2, State3, Tj_Trig};

endmodule
