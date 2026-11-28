"""Convert a mono 16-bit WAV into the PROGMEM byte array the sketch includes.

Both clips must end up at the same sample rate; the sketch sets the I2S rate
once at boot.

Run:  python wav_to_header.py "lantern power down sound.wav" powerdown 22050
      python wav_to_header.py                                  (self-check only)
"""
import math
import struct
import sys
import wave

PER_LINE = 32   # keep lines short for Arduino's prototype generator


def lowpass(x, fc, taps=63):
    """Windowed-sinc FIR, cutoff fc in cycles/sample. Unity DC gain."""
    m = taps // 2
    h = []
    for n in range(taps):
        k = n - m
        s = 2 * fc if k == 0 else math.sin(2 * math.pi * fc * k) / (math.pi * k)
        h.append(s * (0.54 - 0.46 * math.cos(2 * math.pi * n / (taps - 1))))
    g = sum(h)
    h = [v / g for v in h]
    out = []
    for i in range(len(x)):
        acc = 0.0
        for j, c in enumerate(h):
            p = i + j - m
            if 0 <= p < len(x):
                acc += c * x[p]
        out.append(acc)
    return out


def convert(path, rate_out):
    w = wave.open(path)
    assert w.getnchannels() == 1, f"{path} is not mono"
    assert w.getsampwidth() == 2, f"{path} is not 16-bit"
    rate_in = w.getframerate()
    x = list(struct.unpack(f"<{w.getnframes()}h", w.readframes(w.getnframes())))
    w.close()
    if rate_in == rate_out:
        return x
    assert rate_in % rate_out == 0, f"{rate_in} -> {rate_out} is not whole-number"
    step = rate_in // rate_out
    y = lowpass(x, 0.5 / step * 0.95)
    return [max(-32768, min(32767, int(round(v)))) for v in y[::step]]


def write_header(samples, name, out):
    data = struct.pack(f"<{len(samples)}h", *samples)
    lines = [f"const unsigned int {name}_len={len(data)};",
             f"const unsigned char {name}_pcm[] PROGMEM={{"]
    for i in range(0, len(data), PER_LINE):
        row = ",".join(str(b) for b in data[i:i + PER_LINE])
        lines.append(row + ("," if i + PER_LINE < len(data) else ""))
    lines.append("};")
    with open(out, "w", newline="\r\n") as f:
        f.write("\n".join(lines) + "\n")
    return len(data)


def demo():
    """A 1 kHz tone must survive 2:1 decimation; a 15 kHz one must not alias up.
    The emitted header must also parse back to the samples that went in."""
    def tone(hz, rate, n):
        return [int(20000 * math.sin(2 * math.pi * hz * i / rate)) for i in range(n)]

    def peak(s):
        return max(abs(v) for v in s)

    keep = lowpass(tone(1000, 44100, 2000), 0.5 / 2 * 0.95)[::2]
    assert 0.9 < peak(keep) / 20000 < 1.1, f"1 kHz lost: {peak(keep)}"
    kill = lowpass(tone(15000, 44100, 2000), 0.5 / 2 * 0.95)[500:-500][::2]
    assert peak(kill) < 20000 * 0.1, f"15 kHz not rejected: {peak(kill)}"

    import os
    import tempfile
    want = [0, 1, -1, 32767, -32768, 1234, -1234, 7]
    tmp = os.path.join(tempfile.gettempdir(), "_wth_check.h")
    n = write_header(want, "chk", tmp)
    text = open(tmp).read()
    os.remove(tmp)
    body = text.split("{", 1)[1].rsplit("}", 1)[0]
    got = [b for b in (v.strip() for v in body.replace("\n", "").split(",")) if b]
    assert n == len(want) * 2 == len(got), f"{n} bytes, {len(got)} values"
    back = struct.unpack(f"<{len(want)}h", bytes(int(v) for v in got))
    assert list(back) == want, back
    assert max(len(l) for l in text.splitlines()) < 200, "lines still too long"
    print("resampler ok")


if __name__ == "__main__":
    if len(sys.argv) == 1:
        demo()
    else:
        src, name, rate = sys.argv[1], sys.argv[2], int(sys.argv[3])
        s = convert(src, rate)
        n = write_header(s, name, f"lantern_audio/{name}.h")
        print(f"{src} -> lantern_audio/{name}.h: {len(s)} samples @ {rate} Hz, "
              f"{len(s) / rate:.3f} s, {n} bytes, peak {max(abs(v) for v in s)}")
