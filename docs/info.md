How it works

A single-layer neural network (64 inputs -> 10 outputs, no hidden layer) classifies 8x8 images of handwritten digits. The network was trained with a from-scratch MLP written in C (sigmoid + MSE + SGD, topology 64-10) on MNIST images downsampled from 28x28 to 8x8. The 640 trained weights were quantised to integers in [-3, 3] (3 bits) and the 10 biases to integers; they are hard-wired in the logic. Pixels are quantised to 2 bits (4 grey levels).

Accuracy on the 10,000 MNIST test images (measured in Python with the same integer model that the hardware implements): float weights 90.8 %, quantised weights and 2-bit pixels 86.6 %.

The 128-bit image is shifted in serially. Inference is bit-serial: 128 clock cycles per class, 1280 cycles in total, a single accumulator and a running arg-max. The sigmoid is not needed because it is monotonic: the arg-max of the pre-activation equals the arg-max of the output.

How to test
Reset (rst_n low, then high).
For each of the 128 image bits (pixel 0 first, 2 bits per pixel, most significant bit first, 64 pixels in row-major order): set ui[0] to the bit, then pulse ui[1] high and low.
Pulse ui[2] high and low to start. Wait ~1300 clock cycles.
uio[5] / uo[7] goes high when done; the predicted digit is on uio[3:0] and on the 7-segment display.
External hardware

None required. The demo board's 7-segment display shows the result; the image is sent from the RP2040 (MicroPython).
