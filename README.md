![](../../workflows/gds/badge.svg) ![](../../workflows/docs/badge.svg) ![](../../workflows/test/badge.svg)
 
# MNIST digit classifier on a Tiny Tapeout chip
 
A tiny neural network that recognises handwritten digits, designed to be manufactured on a real chip
through [Tiny Tapeout](https://tinytapeout.com) (SKY130, one 1x1 tile).
 
You send it an 8x8 black-and-white picture of a digit and it shows the digit it recognises on a 7-segment display.
 
## The idea
 
The network was trained with my own neural network written from scratch in C
([Neural-Network-from-Scratch-in-C-for-MNIST](https://github.com/sergiothcreator/Neural-Network-from-Scratch-in-C-for-MNIST)),
then made small enough to fit in about 900 logic cells. The training and export code for this chip is in
[Neural-Network-from-Scratch-in-C-for-TinyTapeout](https://github.com/sergiothcreator/Neural-Network-from-Scratch-in-C-for-TinyTapeout):
 
- the MNIST images are shrunk from 28x28 to 8x8 pixels and turned black and white;
- the network is a single layer, 64 inputs to 10 outputs;
- after training, the 640 weights are rounded to whole numbers from -2 to 2 and built directly into the logic.
| Network | Accuracy on the MNIST test set |
|---|---|
| My original network (784-128-64-10, 28x28, PC) | 92.5 % |
| Small version (64-10, 8x8, PC) | 86.0 % |
| Small version with rounded weights (this chip) | 82.8 % |
 
The chip reads the picture one pixel at a time and computes a score for each digit using only additions,
so no multipliers are needed. A full answer takes 640 clock cycles. It uses about 54 % of the tile.
 
## Repository
 
| Path | Contents |
|---|---|
| `src/project.v` | The chip design (Verilog), with the trained weights |
| `test/` | Automatic tests (cocotb): send MNIST images and check the predicted digit |
| `demo/` | Draw-a-digit program for the PC and the FPGA test setup (Nexys A7) |
| `docs/info.md` | Datasheet page: how it works and how to test it |
| `info.yaml` | Tiny Tapeout project information and pinout |
 
## Pins
 
| Pin | Function |
|---|---|
| `ui[0]` | Pixel value (1 = ink) |
| `ui[1]` | Strobe: a rising edge stores the pixel |
| `ui[2]` | Go: a rising edge starts the recognition |
| `uo[6:0]` | 7-segment display (segments a to g) |
| `uo[7]` | Done (decimal point) |
| `uio[3:0]` | Predicted digit in binary |
| `uio[4]` / `uio[5]` | Busy / done |
 
## Testing it
 
- **Simulation:** `cd test && make` (needs cocotb and Icarus Verilog).
- **FPGA:** the design was tested on a Digilent Nexys A7 before tape-out: draw a digit on the PC with
  `demo/draw_and_send.py` and the board answers with the predicted digit. See `demo/README.md`.
- **Real chip:** on the Tiny Tapeout demo board the RP2040 sends the picture and the result appears on the
  on-board 7-segment display.
## About Tiny Tapeout
 
Tiny Tapeout is an educational project that makes it easier and cheaper than ever to get digital and analog
designs manufactured on a real chip. To learn more, visit https://tinytapeout.com.
 
