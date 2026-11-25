// Verilog translation of Trust-Hub BasicRSA src/modmult.vhd (identical in BasicRSA-T100..T400), by hand, line
// for line. Shift-and-add modular multiplier, one multiplier bit per clock. As in the VHDL, only 'first' has an
// asynchronous reset; the data registers are loaded when ds is seen while idle and are not reset.
module modmult #(parameter MPWID = 32) (
  input  [MPWID-1:0] mpand, mplier, modulus,
  output [MPWID-1:0] product,
  input clk, ds, reset,
  output ready);
  reg  [MPWID-1:0] mpreg;
  reg  [MPWID+1:0] mcreg, modreg1, modreg2, prodreg;
  reg first;
  wire [MPWID+1:0] prodreg1 = mpreg[0] ? prodreg + mcreg : prodreg;
  wire [MPWID+1:0] prodreg2 = prodreg1 - modreg1;
  wire [MPWID+1:0] prodreg3 = prodreg1 - modreg2;
  wire [1:0] modstate = {prodreg3[MPWID+1], prodreg2[MPWID+1]};
  wire [MPWID+1:0] prodreg4 = (modstate == 2'b11) ? prodreg1 : (modstate == 2'b10) ? prodreg2 : prodreg3;
  wire [MPWID+1:0] mcreg1 = mcreg - modreg1;
  wire [MPWID+1:0] mcreg2 = mcreg1[MPWID] ? mcreg : mcreg1;
  assign product = prodreg4[MPWID-1:0];
  assign ready = first;

  always @(posedge clk or posedge reset)
    if (reset) first <= 1'b1;
    else if (first) begin if (ds) first <= 1'b0; end
    else if (mpreg == 0) first <= 1'b1;

  always @(posedge clk)
    if (!reset) begin
      if (first) begin
        if (ds) begin
          mpreg   <= mplier;
          mcreg   <= {2'b00, mpand};
          modreg1 <= {2'b00, modulus};
          modreg2 <= {1'b0, modulus, 1'b0};
          prodreg <= 0;
        end
      end else if (mpreg != 0) begin
        mcreg   <= {mcreg2[MPWID:0], 1'b0};
        mpreg   <= {1'b0, mpreg[MPWID-1:1]};
        prodreg <= prodreg4;
      end
    end
endmodule
