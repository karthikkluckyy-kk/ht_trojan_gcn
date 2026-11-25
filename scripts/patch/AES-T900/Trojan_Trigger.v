// PATCHED for ht_multi_v3 (synthesis fix, same defect classes as paper Section 4.2):
// Trojan_Trigger.v: the encryption counter was "always @(rst, out)" -- it incremented on any CHANGE of the
// ciphertext, with no clock: not synthesizable as a counter (a combinational loop Counter = Counter + 1).
// It is now a clocked counter, "always @(posedge clk or posedge rst)". The AES core is fully pipelined and
// produces one ciphertext per clock, so one count per clock is one count per encryption, as intended.
// The 'out' port is kept (unused) so the instantiation is unchanged apart from the added clk. The comparison
// with 128'hffff...ffff is unchanged, so the trigger still never fires in any realistic run (by design).
module Trojan_Trigger(
    input clk,
    input rst,
    input [127:0] out,
    output Tj_Trig
    );
	reg Tj_Trig;
	reg [127:0] Counter;
	always @(posedge clk or posedge rst)
	begin
		if (rst == 1) begin
			Counter <= 0;
		end else begin
			Counter <= Counter + 1;
		end
	end
	always @(*)
	begin
		if (rst == 1) begin
			Tj_Trig = 0;
		end else if (Counter == 128'hffff_ffff_ffff_ffff_ffff_ffff_ffff_ffff) begin
			Tj_Trig = 1;
		end else begin
			Tj_Trig = 0;
		end
	end
endmodule
