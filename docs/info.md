## How it works

A single-layer neural network (64 inputs -> 10 outputs, no hidden layer) classifies 8x8 black-and-white images of handwritten digits.

The network was trained with my from-scratch MLP written in C (sigmoid activation, MSE loss, SGD, topology 64-10) on MNIST images downsampled from 28x28 to 8x8 and binarised. After training, the 640 weights were quantised to integers in [-2, 2] (3 bits) and the 10 biases to small integers; they are hard-wired in the logic (no weight memory).

Accuracy on the 10,000 MNIST test images (8x8, black/white), measured with the same integer model the chip implements:

| Model | Accuracy |
|---|---|
| Original network (784-128-64-10, 28x28, float) | 92.5 % |
| 64-10, 8x8 binary pixels, float weights | 86.0 % |
| 64-10, 8x8 binary pixels, weights in [-2, 2] (on chip) | 82.8 % |

The 64-bit image is shifted in serially. Inference is serial: one pixel per clock, 64 clocks per class, 640 clocks in total, with a single accumulator and a running arg-max. There are no multipliers: the pixel is 0/1, so each step either adds the weight (-2..2) to the accumulator or does nothing. The sigmoid is not needed in hardware: it is monotonic, so the arg-max of the pre-activation equals the arg-max of the output.

## How to test

1. Reset (rst_n low, then high).
2. For each of the 64 pixels (pixel 0 first, row-major 8x8, 1 = ink): set ui[0] to the pixel, then pulse ui[1] high and low.
3. Pulse ui[2] high and low to start. Wait ~700 clock cycles.
4. uio[5] / uo[7] goes high when done; the predicted digit is on uio[3:0] and on the 7-segment display.

## External hardware

None required. The demo board's 7-segment display shows the result; the image is sent from the RP2040 (MicroPython).
