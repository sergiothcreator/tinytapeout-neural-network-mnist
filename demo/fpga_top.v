// FPGA test wrapper for tt_um_mnist8 (Artix-7, 100 MHz board clock).
// PC -> FPGA : 8 bytes over UART (115200 8N1) = the 64 pixels, byte 0 first, MSB of each byte first
//              (so the first bit sent is pixel 0, row-major 8x8, 1 = ink).
// FPGA -> PC : 1 byte, ASCII '0'..'9' with the predicted digit.
// The prediction is also shown on the rightmost 7-segment digit; LED0 = done.
// The wrapper drives the chip pins exactly as the RP2040 would: DIN/STROBE for each bit, then GO.
`default_nettype none

module fpga_top #(
    parameter integer CLK_HZ = 100_000_000,
    parameter integer BAUD   = 115_200
) (
    input  wire       clk,          // 100 MHz
    input  wire       rst_btn_n,    // CPU_RESETN (active low)
    input  wire       uart_rx,      // from PC
    output wire       uart_tx,      // to PC
    output wire [6:0] seg_n,        // CA..CG, active low
    output wire       dp_n,
    output wire [7:0] an_n,         // anodes, active low
    output wire [3:0] led
);
    localparam integer DIV = CLK_HZ / BAUD;

    // ---------------- reset ----------------
    reg [1:0] rs = 2'b00;
    always @(posedge clk) rs <= {rs[0], rst_btn_n};
    wire rst_n = rs[1];

    // ---------------- UART RX ----------------
    reg [1:0]  rx_s = 2'b11;
    always @(posedge clk) rx_s <= {rx_s[0], uart_rx};
    wire rx = rx_s[1];
    reg [15:0] rx_cnt = 0;
    reg [3:0]  rx_bit = 0;
    reg [7:0]  rx_sh  = 0;
    reg        rx_busy = 0, rx_valid = 0;
    reg [7:0]  rx_byte = 0;
    always @(posedge clk) begin
        rx_valid <= 1'b0;
        if (!rx_busy) begin
            if (!rx) begin rx_busy <= 1'b1; rx_cnt <= DIV/2; rx_bit <= 0; end
        end else if (rx_cnt != 0) rx_cnt <= rx_cnt - 1'b1;
        else begin
            rx_cnt <= DIV - 1;
            if (rx_bit == 0) begin
                if (rx) rx_busy <= 1'b0;            // false start
                rx_bit <= 1;
            end else if (rx_bit <= 8) begin
                rx_sh <= {rx, rx_sh[7:1]};          // LSB first on the wire
                rx_bit <= rx_bit + 1'b1;
            end else begin                          // stop bit
                rx_busy <= 1'b0;
                if (rx) begin rx_byte <= rx_sh; rx_valid <= 1'b1; end
            end
        end
    end

    // ---------------- UART TX ----------------
    reg [15:0] tx_cnt = 0;
    reg [3:0]  tx_bit = 0;
    reg [9:0]  tx_sh  = 10'h3FF;
    reg        tx_busy = 0, tx_start = 0;
    reg [7:0]  tx_byte = 0;
    always @(posedge clk) begin
        if (!tx_busy) begin
            if (tx_start) begin tx_sh <= {1'b1, tx_byte, 1'b0}; tx_busy <= 1'b1; tx_cnt <= DIV - 1; tx_bit <= 0; end
        end else if (tx_cnt != 0) tx_cnt <= tx_cnt - 1'b1;
        else begin
            tx_cnt <= DIV - 1;
            tx_sh  <= {1'b1, tx_sh[9:1]};
            if (tx_bit == 9) tx_busy <= 1'b0; else tx_bit <= tx_bit + 1'b1;
        end
    end
    assign uart_tx = tx_sh[0];

    // ---------------- the design under test ----------------
    reg  [7:0] ui_in = 0;
    wire [7:0] uo_out, uio_out, uio_oe;
    tt_um_mnist8 dut (
        .ui_in(ui_in), .uo_out(uo_out), .uio_in(8'h00), .uio_out(uio_out), .uio_oe(uio_oe),
        .ena(1'b1), .clk(clk), .rst_n(rst_n)
    );
    wire       done  = uio_out[5];
    wire [3:0] digit = uio_out[3:0];

    // ---------------- sequencer: 8 bytes -> 64 DIN/STROBE pulses -> GO -> wait done -> send ----------------
    localparam S_RX = 0, S_BIT = 1, S_GO = 2, S_WAIT = 3, S_SEND = 4;
    reg [2:0]  st = S_RX;
    reg [63:0] img = 0;
    reg [3:0]  nbytes = 0;
    reg [6:0]  nbit = 0;
    reg [3:0]  ph = 0;                  // phase counter inside one pin operation
    reg [3:0]  shown = 4'hF;            // digit on the display (F = blank)

    always @(posedge clk) begin
        tx_start <= 1'b0;
        if (!rst_n) begin
            st <= S_RX; nbytes <= 0; ui_in <= 0; shown <= 4'hF;
        end else case (st)
            S_RX: if (rx_valid) begin
                img <= {img[55:0], rx_byte};
                if (nbytes == 7) begin nbytes <= 0; st <= S_BIT; nbit <= 0; ph <= 0; end
                else nbytes <= nbytes + 1'b1;
            end
            S_BIT: begin                 // DIN set, STROBE high for 4 clk, low for 4 clk
                ph <= ph + 1'b1;
                case (ph)
                    4'd0:  ui_in[0] <= img[63];
                    4'd4:  ui_in[1] <= 1'b1;
                    4'd8:  ui_in[1] <= 1'b0;
                    4'd12: begin
                        img <= {img[62:0], 1'b0}; ph <= 0;
                        if (nbit == 63) st <= S_GO; else nbit <= nbit + 1'b1;
                    end
                    default: ;
                endcase
            end
            S_GO: begin
                ph <= ph + 1'b1;
                if (ph == 4'd0) ui_in[2] <= 1'b1;
                if (ph == 4'd6) begin ui_in[2] <= 1'b0; ph <= 0; st <= S_WAIT; end
            end
            S_WAIT: if (done) begin
                shown <= digit; tx_byte <= 8'h30 + digit; st <= S_SEND;
            end
            S_SEND: if (!tx_busy) begin tx_start <= 1'b1; st <= S_RX; end
            default: st <= S_RX;
        endcase
    end

    // ---------------- display (rightmost digit only) ----------------
    reg [6:0] seg;  // {g,f,e,d,c,b,a} active high
    always @(*) begin
        case (shown)
            4'd0: seg = 7'h3F; 4'd1: seg = 7'h06; 4'd2: seg = 7'h5B; 4'd3: seg = 7'h4F;
            4'd4: seg = 7'h66; 4'd5: seg = 7'h6D; 4'd6: seg = 7'h7D; 4'd7: seg = 7'h07;
            4'd8: seg = 7'h7F; 4'd9: seg = 7'h6F; default: seg = 7'h40;   // '-' before the first result
        endcase
    end
    assign seg_n = ~seg;
    assign dp_n  = 1'b1;
    assign an_n  = 8'b1111_1110;
    assign led   = {rx_busy, (st != S_RX), rst_n, done};
endmodule
