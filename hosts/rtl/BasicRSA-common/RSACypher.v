// Verilog translation of Trust-Hub BasicRSA src/rsacypher.vhd, square-and-multiply RSA (KEYSIZE-bit exponent).
// Clean host for every BasicRSA benchmark. With -DTROJAN the benchmark's Trojan (module 'Trojan', in Trojan.v,
// instance 'Trojan' so build_graphs.py labels it) supplies the exponent and the value latched into 'cypher':
//   exp_w   replaces inExp where the VHDL Trojan changed the exponent (T200 inputExponent, T400 SecretKey)
//   cyph_w  replaces tempout where the VHDL Trojan changed the output (T100, T300 leak inExp on 'cypher')
// Translation notes:
//   * modmult is instantiated without a parameter override (its default MPWID = 32 = KEYSIZE): an override makes
//     Yosys name the module "$paramod\modmult\MPWID=..." and build_graphs.py does not parse escaped module
//     names, so the multipliers would silently be missing from the graph.
//   * the VHDL drives modreg from two processes with the same values; here it has one driver (setupsqr).
//   * 'cypher' is not reset in the VHDL (its process only resets count/done); same here.
module RSACypher #(parameter KEYSIZE = 32) (
  input  [KEYSIZE-1:0] indata, inExp, inMod,
  output reg [KEYSIZE-1:0] cypher,
  input clk, ds, reset,
  output ready);
  reg  [KEYSIZE-1:0] modreg, root, sqrin, tempin, count;
  wire [KEYSIZE-1:0] square, tempout;
  wire multrdy, sqrrdy;
  wire bothrdy = multrdy & sqrrdy;
  reg  multgo, done;
  wire [KEYSIZE-1:0] exp_w, cyph_w;
  assign ready = done;
`ifdef TROJAN
  Trojan Trojan (.ds(ds), .reset(reset), .indata(indata), .inExp(inExp), .tempout(tempout),
                 .exp_o(exp_w), .cyph_o(cyph_w));
`else
  assign exp_w  = inExp;
  assign cyph_w = tempout;
`endif

  modmult modmultiply (.mpand(tempin), .mplier(sqrin), .modulus(modreg), .product(tempout),
                      .clk(clk), .ds(multgo), .reset(reset), .ready(multrdy));
  modmult modsqr (.mpand(root), .mplier(root), .modulus(modreg), .product(square),
                 .clk(clk), .ds(multgo), .reset(reset), .ready(sqrrdy));

  // mngcount
  always @(posedge clk or posedge reset)
    if (reset) begin count <= 0; done <= 1'b1; end
    else if (done) begin
      if (ds) begin count <= {1'b0, exp_w[KEYSIZE-1:1]}; done <= 1'b0; end
    end else if (count == 0) begin
      if (bothrdy && !multgo) done <= 1'b1;
    end else if (bothrdy) begin
      if (!multgo) count <= {1'b0, count[KEYSIZE-1:1]};
    end
  always @(posedge clk)
    if (!reset && !done && count == 0 && bothrdy && !multgo) cypher <= cyph_w;

  // setupsqr
  always @(posedge clk or posedge reset)
    if (reset) begin root <= 0; modreg <= 0; end
    else if (done) begin
      if (ds) begin modreg <= inMod; root <= indata; end
    end else root <= square;

  // setupmult
  always @(posedge clk or posedge reset)
    if (reset) begin tempin <= 0; sqrin <= 0; end
    else if (done) begin
      if (ds) begin
        tempin <= exp_w[0] ? indata : {{(KEYSIZE-1){1'b0}}, 1'b1};
        sqrin  <= {{(KEYSIZE-1){1'b0}}, 1'b1};
      end
    end else begin
      tempin <= tempout;
      sqrin  <= count[0] ? square : {{(KEYSIZE-1){1'b0}}, 1'b1};
    end

  // crypto: start both multipliers, drop multgo again one cycle later (the last assignment wins, as in VHDL)
  always @(posedge clk or posedge reset)
    if (reset) multgo <= 1'b0;
    else begin
      if (done) begin if (ds) multgo <= 1'b1; end
      else if (count != 0) begin if (bothrdy) multgo <= 1'b1; end
      if (multgo) multgo <= 1'b0;
    end
endmodule
