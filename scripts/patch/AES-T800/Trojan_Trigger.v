// PATCHED for ht_multi_v3 (synthesis fix, same defect classes as paper Section 4.2):
// Trojan_Trigger.v: the 4-stage plaintext-sequence FSM was "always @(rst, state)" -- LEVEL-sensitive with no
// clock, which synthesizes to latches, not the intended sticky flip-flops (same defect as AES-T500/AES-T700).
// Added a clk input; the FSM is now "always @(posedge clk or posedge rst)". Same sequence, same sticky states,
// same AND of the four stages; only synchronous instead of asynchronous.
module Trojan_Trigger(
    input clk,
    input rst,
    input [127:0] state,
    output Tj_Trig
    );
	reg Tj_Trig;
	reg State0, State1, State2, State3;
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
		Tj_Trig = State0 & State1 & State2 & State3;
	end
endmodule
