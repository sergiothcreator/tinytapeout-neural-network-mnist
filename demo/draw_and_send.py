"""Draw an 8x8 black/white digit, predict it on the PC with the same integer weights as the chip,
and send it to the FPGA, which answers with its own prediction.

    pip install numpy pillow pyserial
    python draw_and_send.py                 # PC prediction only
    python draw_and_send.py --port COM5     # 8x8 grid, also send to the FPGA (Linux: /dev/ttyUSB1)
    python draw_and_send.py --port COM5 --free   # freehand drawing
    python draw_and_send.py --list          # list serial ports

Default: the left panel is an 8x8 grid. Left button = ink, right button = erase, drag to paint.
The grid is centred (by centre of mass, like the training digits) before it is sent;
the small panel on the right shows exactly what is sent. With --free you draw freehand and it is reduced to 8x8 like the
training images. Enter / "Send" = classify, C / "Clear" = clear.
"""
import argparse, sys, tkinter as tk
import numpy as np
from PIL import Image, ImageDraw

# Integer weights in [-2,2] and integer biases: exactly the table hard-wired in src/project.v
W = np.array([
    [ 0, 0,-1,-1,-1,-1,-1, 0, 0,-1,-1, 0, 1, 1, 0,-1, 0, 0, 0, 0, 0, 1, 0, 0,-1, 1, 1, 0,-2, 0, 1, 1,-1, 1, 1,-1,-2,-1, 1, 1,-1, 1, 2,-1,-1, 0, 0, 0,-1, 0, 1, 1, 0,-1, 0, 0,-1, 0, 0, 0, 0,-1,-2, 0],
    [ 0, 0,-1,-2,-2,-2,-1,-1, 0,-1,-2, 0,-1, 0, 0,-1, 0,-1,-2,-1, 0,-2,-1,-2, 0, 0,-2,-1, 2,-1,-2, 0, 0,-1,-2, 0, 1,-2,-1, 0,-1,-2, 0, 1,-1,-2,-1,-1, 0, 0, 0,-1, 0,-1,-2, 0,-1,-1,-1,-1,-1, 0, 0, 0],
    [ 0, 0, 2, 1, 1, 0, 0, 0,-1, 0, 1, 1, 1, 0, 0,-1,-1, 0, 0, 0, 0, 0, 0,-1,-2,-2,-2,-2,-1, 0, 0, 0,-1, 0, 1, 0, 0,-1,-1, 1, 0, 1, 1, 1, 1, 0, 0, 2, 1, 0, 1, 0, 0, 1, 1, 2, 0,-1,-1,-1,-1, 0, 2, 1],
    [ 0, 1, 0, 1, 0, 0,-1, 0, 1, 1, 1, 1, 1, 0,-1,-2, 1, 1,-1,-1, 1, 1, 0,-2, 0,-2,-2, 1, 2, 0,-1, 0, 0,-1, 0, 0, 0, 0, 0, 0, 2, 0,-2,-2,-1, 1, 1,-2, 2, 1, 0, 0, 0, 0, 0,-1, 0, 2, 1, 0, 0, 0,-1, 0],
    [ 0,-2,-2,-2,-2,-2,-1,-1, 0, 0, 0, 0,-2, 0, 1, 1,-1, 0, 0,-1,-2, 0, 0,-1,-1, 0, 1, 1, 0, 0, 0,-2, 1, 1, 1, 1, 1, 1, 1,-1,-2, 0, 0, 0, 1, 0,-1,-2,-1,-2,-2,-1,-1, 0, 0,-1, 0, 0,-1,-1,-1,-1,-1, 0],
    [ 0, 0,-1,-1,-1,-1, 0,-1,-1,-2, 0, 0, 0, 0, 1, 2,-1,-1, 1, 0, 0,-1, 0, 2, 0, 1, 1, 1,-1,-2,-2,-2,-1,-1, 0, 0,-1, 0, 0,-2,-1, 1,-2,-1,-1, 0, 0, 0,-1, 0, 1, 0, 0, 0, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0],
    [ 0, 1, 0, 1, 1, 2, 2, 1, 0,-1, 0,-1,-1, 0,-1,-1,-1,-1, 0, 0,-1,-2,-2,-2,-1, 1, 0, 1,-1, 0, 1, 1,-1, 0, 1, 1, 0, 0, 1, 0,-1,-1, 1, 2, 0, 1, 0,-1, 0,-2,-1, 1, 1, 0,-1,-1, 0, 0,-2,-2,-2,-2,-1, 0],
    [ 0,-1,-1,-1,-1, 0, 0, 0, 0, 0, 0, 0,-1,-1,-1,-1, 2, 1, 1, 1, 1, 1, 0,-1, 2, 0,-1,-1,-1, 1, 0,-1, 0, 0,-1,-2,-1, 0, 1, 0, 0,-2,-2, 0, 0, 0,-2,-1,-1,-2,-1, 0,-1,-2,-2,-1, 0, 1, 0, 0, 1, 0,-1, 0],
    [ 0, 0,-1,-1,-2,-1,-1, 0, 0,-1, 0, 0, 1, 0, 0, 0,-1, 0, 1, 1,-1, 0, 1, 1, 0, 1, 0, 2, 1, 1, 1, 2, 0,-2,-1, 2, 1,-1,-1,-1,-1, 0, 2, 1, 0, 0, 0,-2,-2, 0, 0, 0, 0, 0, 0,-2, 0, 0, 0, 1, 1, 1, 1, 0],
    [ 0, 1, 0,-1,-2,-2, 0, 1, 0,-2,-1, 0, 2, 0,-1,-2,-2,-1, 0, 1, 1, 0, 0,-2, 0, 1, 1, 0, 0, 2, 1,-2, 1, 0, 1, 1, 1, 0,-2,-2,-1,-1, 0, 0, 0, 0,-1,-1, 0,-2,-2,-1,-1,-1,-1, 0, 0,-1, 0, 0, 0, 1, 2, 0]
])
B = np.array([-5, 2, -3, -5, -2, 0, -4, 0, -9, -5])

CANVAS = 280      # drawing area, 10x the MNIST 28x28 grid
PEN = 22          # pen width in canvas pixels (MNIST strokes are ~2-3 px of 28)
THR = 100         # binarisation threshold used in training (0..255 after normalisation)

def to_mnist28(img):
    """Canvas (white ink on black) -> 28x28 like MNIST: digit fitted in a 20x20 box, centred by mass."""
    a = np.asarray(img, dtype=np.float64)
    ys, xs = np.nonzero(a > 0)
    if len(xs) == 0:
        return None
    a = a[ys.min():ys.max()+1, xs.min():xs.max()+1]
    h, w = a.shape; s = 20.0 / max(h, w)
    small = Image.fromarray(a.astype(np.uint8)).resize((max(1, round(w*s)), max(1, round(h*s))), Image.LANCZOS)
    a = np.asarray(small, dtype=np.float64)
    out = np.zeros((28, 28))
    h, w = a.shape; y0, x0 = (28-h)//2, (28-w)//2
    out[y0:y0+h, x0:x0+w] = a
    tot = out.sum(); yy, xx = np.indices(out.shape)
    cy, cx = (yy*out).sum()/tot, (xx*out).sum()/tot
    dy, dx = int(round(14-cy)), int(round(14-cx))
    out = np.roll(np.roll(out, dy, 0), dx, 1)
    return out

def to_bits(m28):
    """28x28 -> crop 24x24 -> 3x3 block average -> 8x8 -> normalise to max 255 -> threshold. Same as training."""
    y = m28[2:26, 2:26].reshape(8, 3, 8, 3).mean(axis=(1, 3))
    if y.max() > 0: y = y / y.max() * 255
    return (np.rint(y) >= THR).astype(int).reshape(64)

COM_ROW, COM_COL = 3.66, 3.68   # average centre of mass of the 8x8 training digits

def centre(bits):
    """Shift the 8x8 image (zero fill, no wrap) so its centre of mass sits where the training digits sit."""
    a = np.asarray(bits).reshape(8, 8)
    if a.sum() == 0:
        return np.asarray(bits)
    yy, xx = np.indices((8, 8))
    dy = int(round(COM_ROW - (a*yy).sum()/a.sum())); dx = int(round(COM_COL - (a*xx).sum()/a.sum()))
    out = np.zeros_like(a)
    ys, xs = np.nonzero(a)
    ok = (ys+dy >= 0) & (ys+dy < 8) & (xs+dx >= 0) & (xs+dx < 8)
    out[ys[ok]+dy, xs[ok]+dx] = 1
    return out.reshape(64)

def predict(bits):
    scores = W @ bits + B
    return int(np.argmax(scores)), scores        # first maximum, like the hardware

def pack(bits):
    """64 bits -> 8 bytes; pixel 0 is the MSB of byte 0 (the order the FPGA wrapper shifts in)."""
    return bytes(int("".join(map(str, bits[i:i+8])), 2) for i in range(0, 64, 8))

class App:
    """Left: big 8x8 grid (default) or freehand canvas (--free). Right: the 8x8 image actually sent."""
    def __init__(self, root, ser, free):
        self.ser, self.free = ser, free
        root.title("MNIST 8x8 - chip test")
        self.c = tk.Canvas(root, width=CANVAS, height=CANVAS, bg="black", cursor="cross", highlightthickness=0)
        self.c.grid(row=0, column=0, rowspan=4, padx=8, pady=8)
        self.p = tk.Canvas(root, width=160, height=160, bg="gray20", highlightthickness=0)
        self.p.grid(row=0, column=1, columnspan=2, padx=8, pady=8)
        self.res = tk.Label(root, text="Draw a digit", font=("Helvetica", 16), justify="left")
        self.res.grid(row=1, column=1, columnspan=2, sticky="w", padx=8)
        tk.Button(root, text="Send (Enter)", command=self.send, width=12).grid(row=2, column=1, padx=4)
        tk.Button(root, text="Clear (C)", command=self.clear, width=12).grid(row=2, column=2, padx=4)
        self.sc = tk.Label(root, text="", font=("Courier", 10), justify="left")
        self.sc.grid(row=3, column=1, columnspan=2, sticky="nw", padx=8)
        self.bits = np.zeros(64, dtype=int)
        self.img = Image.new("L", (CANVAS, CANVAS), 0); self.d = ImageDraw.Draw(self.img); self.last = None
        if free:
            self.c.bind("<B1-Motion>", self.draw)
            self.c.bind("<ButtonRelease-1>", lambda e: setattr(self, "last", None))
        else:
            for ev, v in (("<Button-1>", 1), ("<B1-Motion>", 1), ("<Button-3>", 0), ("<B3-Motion>", 0)):
                self.c.bind(ev, lambda e, v=v: self.paint(e, v))
        root.bind("<Return>", lambda e: self.send()); root.bind("c", lambda e: self.clear())
        self.redraw()

    # ---- grid mode ----
    def paint(self, e, v):
        cell = CANVAS // 8
        x, y = e.x // cell, e.y // cell
        if 0 <= x < 8 and 0 <= y < 8 and self.bits[y*8+x] != v:
            self.bits[y*8+x] = v; self.redraw()

    def grid_on(self, canvas, size, bits=None):
        cell = size // 8
        for i, v in enumerate(self.bits if bits is None else bits):
            y, x = divmod(i, 8)
            canvas.create_rectangle(x*cell, y*cell, x*cell+cell-1, y*cell+cell-1,
                                    fill="white" if v else "black", outline="gray30")

    def redraw(self):
        self.p.delete("all"); self.grid_on(self.p, 160)
        if not self.free:
            self.c.delete("all"); self.grid_on(self.c, CANVAS)

    # ---- freehand mode ----
    def draw(self, e):
        if self.last:
            self.c.create_line(*self.last, e.x, e.y, fill="white", width=PEN, capstyle=tk.ROUND, smooth=True)
            self.d.line([self.last, (e.x, e.y)], fill=255, width=PEN)
        r = PEN // 2
        self.d.ellipse([e.x-r, e.y-r, e.x+r, e.y+r], fill=255)
        self.last = (e.x, e.y)

    def clear(self):
        self.bits[:] = 0
        if self.free:
            self.c.delete("all"); self.d.rectangle([0, 0, CANVAS, CANVAS], fill=0)
        self.redraw()
        self.res.config(text="Draw a digit"); self.sc.config(text="")

    def send(self):
        if self.free:
            m = to_mnist28(self.img)
            if m is None: return
            self.bits = to_bits(m); self.redraw()      # freehand -> same preprocessing as training
        bits = self.bits.copy() if self.free else centre(self.bits)   # grid mode: centred like training
        self.sent = bits; self.p.delete("all"); self.grid_on(self.p, 160, bits)
        pc, scores = predict(bits)
        txt = f"PC (same weights): {pc}"
        if self.ser:
            self.ser.reset_input_buffer(); self.ser.write(pack(bits)); r = self.ser.read(1)
            if r and r[:1].isdigit():
                fp = int(r); txt += f"\nFPGA: {fp}" + ("   (match)" if fp == pc else "   (DIFFERENT!)")
            else:
                txt += "\nFPGA: no answer (port? bitstream? reset?)"
        self.res.config(text=txt)
        self.sc.config(text="scores: " + " ".join(f"{d}:{s}" for d, s in enumerate(scores)))
        print("".join(map(str, bits)), txt.replace("\n", " | "))

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port"); ap.add_argument("--baud", type=int, default=115200)
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--free", action="store_true", help="freehand drawing instead of the 8x8 grid")
    a = ap.parse_args()
    if a.list:
        from serial.tools import list_ports
        for p in list_ports.comports(): print(p.device, "-", p.description)
        return
    ser = None
    if a.port:
        import serial
        ser = serial.Serial(a.port, a.baud, timeout=1.0)
    root = tk.Tk(); App(root, ser, a.free); root.mainloop()

if __name__ == "__main__":
    main()
