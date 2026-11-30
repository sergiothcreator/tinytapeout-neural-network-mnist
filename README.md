# Demo and test code

## draw_and_send.py (PC)

Draw a digit on an 8x8 grid (or freehand with `--free`), send it to the board and see the prediction.
The PC also computes the prediction with the same weights, so you can check that the hardware agrees.

```
pip install numpy pillow pyserial
python draw_and_send.py --list            # find the serial port
python draw_and_send.py --port COM5       # 8x8 grid
python draw_and_send.py --port COM5 --free
```

## FPGA test setup (Digilent Nexys A7)

`fpga_top.v` plays the role of the demo board: it receives the 64 pixels from the PC over the USB-UART
(115200 baud, 8 bytes), drives the project's pins exactly like the RP2040 would (DIN/STROBE, then GO),
and sends the predicted digit back. It is also shown on the 7-segment display.

Vivado sources: `fpga_top.v` + `../src/project.v`, constraints: `nexys_a7.xdc`, top module: `fpga_top`.
