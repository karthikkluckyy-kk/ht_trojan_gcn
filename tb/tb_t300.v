// Testbench for the AES-T300 flow. Works on the RTL and on the Genus gate-level netlist.
//   Trojan design : compile with +define+TROJAN   (top module `top`, has rst + trojan_obs)
//   Clean design  : compile without it            (top module `aes_128`)
// Phase 1: Trust-Hub known-answer test (same vectors and timing as the original test_aes_128.v).
//          The Trojan is held in reset. Prints "KAT PASS" / "KAT FAIL".
// Phase 2: random plaintext + key every clock, reset released, VCD dumped ONLY during this phase.
//          Pass the VCD file name with  +VCD=vcd/<name>.vcd
// v3: +MODE=<n> selects the phase-2 stimulus (stimulus-contrast activity, idea 3):
//          0 (default, unchanged) plaintext and key both random every clock
//          1 'keyvar' : key random every clock, plaintext held at a fixed value
//          2 'ptvar'  : plaintext random every clock, key held at a fixed value
`timescale 1ns / 1ps

module tb_t300;
  reg clk;
  reg rst;
  reg [127:0] state;
  reg [127:0] key;
  wire [127:0] out;

`ifdef TROJAN
  wire [63:0] trojan_obs;
  top dut (.clk(clk), .rst(rst), .state(state), .key(key), .out(out), .trojan_obs(trojan_obs));
`else
  aes_128 dut (.clk(clk), .state(state), .key(key), .out(out));
`endif

  always #5 clk = ~clk;

  integer i;
  integer errors;
  integer NCYC;
  integer MODE;
  reg [1023:0] vcdname;

  task check;
    input [127:0] expected;
    begin
      if (out !== expected) begin
        errors = errors + 1;
        $display("KAT mismatch at %0t: got %h expected %h", $time, out, expected);
      end
    end
  endtask

  initial begin
    if (!$value$plusargs("VCD=%s", vcdname)) vcdname = "vcd/tb_t300.vcd";
    if (!$value$plusargs("NCYC=%d", NCYC)) NCYC = 1500;
    if (!$value$plusargs("MODE=%d", MODE)) MODE = 0;
    errors = 0;
    clk = 0;
    rst = 1;
    state = 0;
    key = 0;

    $dumpfile(vcdname);
    $dumpvars(0, dut);
    $dumpoff;

    // ---------------- phase 1: known-answer test ----------------
    #100;
    @(negedge clk); #2;
    state = 128'h3243f6a8_885a308d_313198a2_e0370734;  key = 128'h2b7e1516_28aed2a6_abf71588_09cf4f3c;  #10;
    state = 128'h00112233_44556677_8899aabb_ccddeeff;  key = 128'h00010203_04050607_08090a0b_0c0d0e0f;  #10;
    state = 128'h0;                                    key = 128'h0;                                    #10;
    state = 128'h0;                                    key = 128'h1;                                    #10;
    state = 128'h1;                                    key = 128'h0;                                    #170;
    check(128'h3925841d02dc09fbdc118597196a0b32);  #10;
    check(128'h69c4e0d86a7b0430d8cdb78070b4c55a);  #10;
    check(128'h66e94bd4ef8a2c3b884cfa59ca342b2e);  #10;
    check(128'h0545aad56da2a97c3663d1432a3d1c84);  #10;
    check(128'h58e2fccefa7e3061367f1d57a4e7455a);
    if (errors == 0) $display("KAT PASS"); else $display("KAT FAIL (%0d errors)", errors);

    // ---------------- phase 2: random activity, VCD on ----------------
    rst = 0;
    $dumpon;
    for (i = 0; i < NCYC; i = i + 1) begin
      @(negedge clk); #2;
      state = (MODE == 1) ? 128'h3243f6a8_885a308d_313198a2_e0370734 : {$random, $random, $random, $random};
      key   = (MODE == 2) ? 128'h2b7e1516_28aed2a6_abf71588_09cf4f3c : {$random, $random, $random, $random};
    end
    @(negedge clk);
    $dumpoff;
    $display("SIM DONE cycles=%0d mode=%0d", NCYC, MODE);
    $finish;
  end
endmodule
