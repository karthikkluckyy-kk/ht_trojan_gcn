// Gate-level testbench for BasicRSA (RSACypher, KEYSIZE = 32). NENC encryptions, each checked against a
// reference modular exponentiation computed here (known-answer check). Same stimulus modes as tb/tb_t300.v:
//   +MODE=0  plaintext, exponent (key) and modulus all random per encryption (default)
//   +MODE=1  only the exponent (key) varies; plaintext and modulus fixed       (idea 3, key-only)
//   +MODE=2  only the plaintext varies; exponent and modulus fixed             (idea 3, plaintext-only)
// Prints "KAT PASS" when every ciphertext matches. A Trojan design whose payload fires (T300 leaks the key on
// 'cypher' after 2 encryptions, T400 replaces the key) is expected to report mismatches; "NO X" says the
// outputs never became undefined, which every design must satisfy.
`timescale 1ns/1ps
module tb_rsa;
  reg clk = 0, ds = 0, reset = 1;
  reg  [31:0] indata, inExp, inMod;
  wire [31:0] cypher;
  wire ready;
  integer MODE, NENC, i, bad, xs, cyc;
  reg [8*256-1:0] vcdfile;
  RSACypher dut (.indata(indata), .inExp(inExp), .inMod(inMod), .cypher(cypher), .clk(clk), .ds(ds),
                 .reset(reset), .ready(ready));
  always #5 clk = ~clk;
  always @(posedge clk) cyc = cyc + 1;

  function [31:0] modexp(input [31:0] m, input [31:0] e, input [31:0] n);
    reg [63:0] r, b; integer k;
    begin
      r = 1; b = m % n;
      for (k = 0; k < 32; k = k + 1) begin
        if (e[k]) r = (r * b) % n;
        b = (b * b) % n;
      end
      modexp = r[31:0];
    end
  endfunction

  task pick;   // modulus: random, odd, top bit set (full 32-bit operands); plaintext below the modulus
    input integer which;   // 0 = all, 1 = exponent only, 2 = plaintext only
    begin
      if (which != 2) inExp = $random | 32'h1;
      if (which == 0) inMod = $random | 32'h80000001;
      if (which != 1) begin indata = $random; if (indata >= inMod) indata = indata - inMod; end
    end
  endtask

  initial begin
    if (!$value$plusargs("MODE=%d", MODE)) MODE = 0;
    if (!$value$plusargs("NENC=%d", NENC)) NENC = 12;
    if ($value$plusargs("VCD=%s", vcdfile)) begin $dumpfile(vcdfile); $dumpvars(0, tb_rsa.dut); end
    bad = 0; xs = 0; cyc = 0;
    inMod = 32'hC34F_A7B5; inExp = 32'h0001_0001; indata = 32'h1234_5678;   // fixed values for MODE 1/2
    if (MODE == 0) pick(0);
    repeat (3) @(negedge clk);
    reset = 0;
    for (i = 0; i < NENC; i = i + 1) begin
      if (i > 0) pick(MODE);
      @(negedge clk) ds = 1;
      @(negedge clk) ds = 0;
      wait (ready == 1'b0);
      wait (ready == 1'b1);
      @(negedge clk);
      if (^cypher === 1'bx) xs = xs + 1;
      if (cypher !== modexp(indata, inExp, inMod)) bad = bad + 1;
      $display("enc %0d: m=%h e=%h n=%h -> c=%h (ref %h)", i, indata, inExp, inMod, cypher,
               modexp(indata, inExp, inMod));
    end
    if (bad == 0) $display("KAT PASS (%0d encryptions)", NENC);
    else $display("KAT MISMATCH %0d of %0d", bad, NENC);
    if (xs == 0) $display("NO X");
    $display("SIM DONE mode %0d, %0d cycles", MODE, cyc);
    $finish;
  end
  initial begin #200000000 $display("TIMEOUT"); $finish; end
endmodule
