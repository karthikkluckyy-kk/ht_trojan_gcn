// Gate-level testbench for the Trust-Hub RS232 micro-UART (module uart). The serial output is looped back into
// the receiver; NBYTES bytes are sent one after another and every received byte is checked (known-answer check).
// The UART has no secret key, so the idea-3 stimulus modes contrast the data against the control:
//   +MODE=0  random bytes (default)
//   +MODE=1  random bytes as well -- "data varies"   (used where AES uses key-only)
//   +MODE=2  the same byte (8'h5A) every time -- "data fixed", only the control/timing logic is exercised
//   +MODE=3  trigger test only: sends AA 55 00 FF AA 00 55 FF (RS232-T600 / T901 sequences), then random bytes
// Prints "KAT PASS" when every byte came back unchanged and "NO X" when the outputs never became undefined.
`timescale 1ns/1ps
module tb_uart;
  reg clk = 0, rst_l = 0, xmitH = 0;
  reg [7:0] xd;
  wire txd, done, rdy;
  wire [7:0] rd;
  integer MODE, NBYTES, i, bad, xs, cyc;
  reg [8*256-1:0] vcdfile;
  uart dut (.sys_clk(clk), .sys_rst_l(rst_l), .uart_XMIT_dataH(txd), .xmitH(xmitH), .xmit_dataH(xd),
            .xmit_doneH(done), .uart_REC_dataH(txd), .rec_dataH(rd), .rec_readyH(rdy));
  always #5 clk = ~clk;
  always @(posedge clk) cyc = cyc + 1;

  initial begin
    if (!$value$plusargs("MODE=%d", MODE)) MODE = 0;
    if (!$value$plusargs("NBYTES=%d", NBYTES)) NBYTES = 40;
    if ($value$plusargs("VCD=%s", vcdfile)) begin $dumpfile(vcdfile); $dumpvars(0, tb_uart.dut); end
    bad = 0; xs = 0; cyc = 0; xd = 8'h00;
    repeat (3) @(negedge clk);
    rst_l = 1;
    repeat (3) @(negedge clk);
    for (i = 0; i < NBYTES; i = i + 1) begin
      xd = (MODE == 2) ? 8'h5A : $random;
      if (MODE == 3 && i < 8) xd = (64'hAA5500FF_AA0055FF >> (8 * (7 - i)));
      wait (done == 1'b1);
      @(negedge clk) xmitH = 1;
      @(negedge clk) xmitH = 0;
      wait (done == 1'b0);
      wait (done == 1'b1);
      repeat (24) @(negedge clk);
      if (^{rd, txd, done, rdy} === 1'bx) xs = xs + 1;
      if (rd !== xd) bad = bad + 1;
    end
    if (bad == 0) $display("KAT PASS (%0d bytes)", NBYTES);
    else $display("KAT MISMATCH %0d of %0d", bad, NBYTES);
    if (xs == 0) $display("NO X");
    $display("SIM DONE mode %0d, %0d cycles", MODE, cyc);
    $finish;
  end
  initial begin #50000000 $display("TIMEOUT"); $finish; end
endmodule
