`timescale 1ns / 1ps
//////////////////////////////////////////////////////////////////////////////////
// Company:
// Engineer:
//
// Create Date:    13:40:39 03/08/2013
// Design Name:
// Module Name:    Trojan_Trigger
// Project Name:
// Target Devices:
// Tool versions:
// Description:
//
// Dependencies:
//
// Revision:
// Revision 0.01 - File Created
// Patched for synthesis (same issue class as TSC.v in AES-T300/AES-T500): the original always block was
// "always @(rst, state)" -- LEVEL-sensitive with no clock, which a synthesis tool turns into an asynchronous
// latch rather than the intended sticky flip-flop. Standard-cell libraries vary in whether a usable latch cell
// is available for mapping, so this is made a normal edge-triggered register instead: added a clk input (the
// signal is already present everywhere else in this design) and changed the sensitivity list to
// "posedge clk or posedge rst". Functionally equivalent (Tj_Trig still latches high the cycle it sees the
// trigger state and stays high until rst), just synchronous instead of asynchronous.
// Additional Comments:
//
//////////////////////////////////////////////////////////////////////////////////
module Trojan_Trigger(
    input clk,
    input rst,
    input [127:0] state,
    output Tj_Trig
    );

	reg Tj_Trig;

	always @(posedge clk or posedge rst)
	begin
		if (rst == 1) begin
			Tj_Trig <= 0;
		end else if (state == 128'h00112233_44556677_8899aabb_ccddeeff) begin
			Tj_Trig <= 1;
		end
	end

endmodule
