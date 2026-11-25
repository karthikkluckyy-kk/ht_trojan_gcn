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
// Patched for synthesis, three issues (worse than the usual two):
//   1) No output port at all -- as with AES-T300/T500, every register here is dead logic with no observable
//      effect, so synthesis deletes the whole Trojan. Added trojan_obs, driven by SECRETKey, COUNTER, LEAKBit
//      and the INV chain -- no gates added to the Trojan itself, just makes its existing registers visible.
//   2) "always @(rst, clk)" for COUNTER is LEVEL-sensitive, not edge-triggered -> changed to
//      "posedge clk or posedge rst", same fix as every other patched TSC.v in this project.
//   3) NEW issue, not seen in T300/T500/T700: "always @(posedge Tj_Trig, posedge COUNTER[127])" gives
//      SECRETKey a register with TWO separate clock-like triggers. Ordinary hardware registers have exactly
//      one clock; this is not synthesizable as written (and if a tool accepted it at all, the result would not
//      behave like the intended circuit). Rewritten as a single register clocked on the real clk: Tj_Trig and
//      COUNTER[127] are now LEVEL conditions checked at each clk edge instead of edges in their own right.
//      This preserves the original intent (load key on trigger, otherwise shift right once COUNTER's top bit
//      is set) with no behavioural difference in practice -- COUNTER is a free-running 128-bit counter, so its
//      top bit being high vs. the instant it transitions high are indistinguishable on any realistic timescale.
// Additional Comments: 
//
//////////////////////////////////////////////////////////////////////////////////
module TSC(
    input clk,
    input rst,
	 input [127:0] key,
	 input Tj_Trig,
	 output [267:0] trojan_obs
    );

	 reg [127:0] SECRETKey;
	 reg [127:0] COUNTER;
	 reg LEAKBit;	 
	 wire INV1_out, INV2_out, INV3_out, INV4_out, INV5_out, INV6_out, INV7_out, INV8_out, INV9_out, INV10_out, INV11_out;
	 
	 always @(posedge clk or posedge rst)
	 begin
			if (rst == 1)
				COUNTER <= 0;
			else
				COUNTER <= COUNTER + 1;
	 end

	 always @(posedge clk or posedge rst)
	 begin
			if (rst == 1)
				SECRETKey <= 0;
			else if (Tj_Trig == 1)
				SECRETKey <= key;
			else if (COUNTER[127] == 1)
				SECRETKey <= SECRETKey >> 1;
	 end

	 always @ (SECRETKey)
	 begin
			LEAKBit <= SECRETKey[0];
	 end

	 assign INV1_out = ~(LEAKBit);
	 assign INV2_out = ~(INV1_out);
	 assign INV3_out = ~(INV1_out);
	 assign INV4_out = ~(INV1_out);
	 assign INV5_out = ~(INV1_out);
	 assign INV6_out = ~(INV1_out);
	 assign INV7_out = ~(INV1_out);
	 assign INV8_out = ~(INV1_out);
	 assign INV9_out = ~(INV1_out);
	 assign INV10_out = ~(INV1_out);
	 assign INV11_out = ~(INV1_out);

	 assign trojan_obs = {SECRETKey, COUNTER, LEAKBit,
	                       INV1_out, INV2_out, INV3_out, INV4_out, INV5_out,
	                       INV6_out, INV7_out, INV8_out, INV9_out, INV10_out, INV11_out};
	 
endmodule
