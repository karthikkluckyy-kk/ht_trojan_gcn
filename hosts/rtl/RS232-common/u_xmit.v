// Trust-Hub RS232 micro-UART transmitter, clean host for every RS232 benchmark (the unmodified u_xmit.v carried
// by RS232-T100/T200/T800, whose Trojans sit in the receiver; comments shortened).
// With -DTROJAN_XMIT a transmitter Trojan (module 'Trojan', instance 'Trojan') sits between the host logic and
// the five places the Trust-Hub transmitter Trojans modify: the shift-register load value, the next value of
// xmit_doneH, the FSM's next_state / xmitDataSelH / countEnaH, and the serial output.
// FIXES (same in the clean and the Trojan versions, so the host logic is identical in both):
//   * the original FSM block (a combinational always) also did "bitCell_cntrH <= 0; bitCountH <= 0;
//     xmit_ShiftRegH <= 0;" in x_IDLE. Those registers already have a clocked driver, so this is a second
//     driver (synthesis error). Removed. The clocked logic already clears them (countEnaH = LO in x_IDLE, and
//     rst_bitCountH = HI while idle); the testbench keeps xmitH low for a cycle between bytes, so nothing changes.
//   * 'default:' of the FSM (the unused state codes) keeps the block's LO defaults instead of X, so the
//     state code 3'b111 used by RS232-T901's Trojan (x_DataSend) behaves as in that benchmark. Unreachable in
//     the clean design.
`timescale 1ns/100ps
module u_xmit (sys_clk, sys_rst_l, uart_xmitH, xmitH, xmit_dataH, xmit_doneH);
`include "inc.h"
input         sys_clk;
input         sys_rst_l;
output        uart_xmitH;
input         xmitH;
input   [7:0] xmit_dataH;
output        xmit_doneH;
reg     [2:0] next_state_h, state;
reg           load_shiftRegH;
reg           shiftEnaH;
reg     [3:0] bitCell_cntrH;
reg           countEnaH_h;
reg     [7:0] xmit_ShiftRegH;
reg     [3:0] bitCountH;
reg           rst_bitCountH;
reg           ena_bitCountH;
reg     [1:0] xmitDataSelH_h;
reg           uart_xmitH_h;
reg           xmit_doneInH;
reg           xmit_doneH;
wire    [2:0] next_state;
wire    [1:0] xmitDataSelH;
wire          countEnaH, done_d;
wire    [7:0] load_data;

`ifdef TROJAN_XMIT
Trojan Trojan (.sys_clk(sys_clk), .sys_rst_l(sys_rst_l), .xmitH(xmitH), .xmit_dataH(xmit_dataH),
               .xmit_doneInH(xmit_doneInH), .state(state), .ns_i(next_state_h), .sel_i(xmitDataSelH_h),
               .cnt_en_i(countEnaH_h), .uart_i(uart_xmitH_h), .load_data_o(load_data), .done_d_o(done_d),
               .ns_o(next_state), .sel_o(xmitDataSelH), .cnt_en_o(countEnaH), .uart_o(uart_xmitH));
`else
assign load_data    = xmit_dataH;
assign done_d       = xmit_doneInH;
assign next_state   = next_state_h;
assign xmitDataSelH = xmitDataSelH_h;
assign countEnaH    = countEnaH_h;
assign uart_xmitH   = uart_xmitH_h;
`endif

always @(xmit_ShiftRegH or xmitDataSelH)
  case (xmitDataSelH)
    x_STARTbit: uart_xmitH_h = LO;
    x_STOPbit:  uart_xmitH_h = HI;
    x_ShiftReg: uart_xmitH_h = xmit_ShiftRegH[0];
    default:    uart_xmitH_h = X;
  endcase

always @(posedge sys_clk or negedge sys_rst_l)
  if (~sys_rst_l) bitCell_cntrH <= 0;
  else if (countEnaH) bitCell_cntrH <= bitCell_cntrH + 1;
  else bitCell_cntrH <= 0;

always @(posedge sys_clk or negedge sys_rst_l)
  if (~sys_rst_l) xmit_ShiftRegH <= 0;
  else if (load_shiftRegH) xmit_ShiftRegH <= load_data;
  else if (shiftEnaH) begin
    xmit_ShiftRegH[6:0] <= xmit_ShiftRegH[7:1];
    xmit_ShiftRegH[7]   <= HI;
  end else xmit_ShiftRegH <= xmit_ShiftRegH;

always @(posedge sys_clk or negedge sys_rst_l)
  if (~sys_rst_l) bitCountH <= 0;
  else if (rst_bitCountH) bitCountH <= 0;
  else if (ena_bitCountH) bitCountH <= bitCountH + 1;

always @(posedge sys_clk or negedge sys_rst_l)
  if (~sys_rst_l) state <= x_IDLE;
  else state <= next_state;

always @(state or xmitH or bitCell_cntrH or bitCountH)
begin
  next_state_h   = state;
  load_shiftRegH = LO;
  countEnaH_h    = LO;
  shiftEnaH      = LO;
  rst_bitCountH  = LO;
  ena_bitCountH  = LO;
  xmitDataSelH_h = x_STOPbit;
  xmit_doneInH   = LO;
  case (state)
    x_IDLE: begin
      if (xmitH) begin
        next_state_h   = x_START;
        load_shiftRegH = HI;
      end else begin
        next_state_h  = x_IDLE;
        rst_bitCountH = HI;
        xmit_doneInH  = HI;
      end
    end
    x_START: begin
      xmitDataSelH_h = x_STARTbit;
      if (bitCell_cntrH == 4'hF) next_state_h = x_WAIT;
      else begin
        next_state_h = x_START;
        countEnaH_h  = HI;
      end
    end
    x_WAIT: begin
      xmitDataSelH_h = x_ShiftReg;
      if (bitCell_cntrH == 4'hE) begin
        if (bitCountH == WORD_LEN) next_state_h = x_STOP;
        else begin
          next_state_h  = x_SHIFT;
          ena_bitCountH = HI;
        end
      end else begin
        next_state_h = x_WAIT;
        countEnaH_h  = HI;
      end
    end
    x_SHIFT: begin
      xmitDataSelH_h = x_ShiftReg;
      next_state_h   = x_WAIT;
      shiftEnaH      = HI;
    end
    x_STOP: begin
      xmitDataSelH_h = x_STOPbit;
      if (bitCell_cntrH == 4'hF) begin
        next_state_h = x_IDLE;
        xmit_doneInH = HI;
      end else begin
        next_state_h = x_STOP;
        countEnaH_h  = HI;
      end
    end
    default: ;
  endcase
end

always @(posedge sys_clk or negedge sys_rst_l)
  if (~sys_rst_l) xmit_doneH <= 0;
  else xmit_doneH <= done_d;
endmodule
