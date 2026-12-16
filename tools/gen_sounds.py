# 効果音を生成するスクリプト（wav はリポジトリに含めないため、ここから再生成する）
# 使い方: python3 tools/gen_sounds.py  -> src/sounds/ に5つの wav を作る
import math
import os
import struct
import wave

RATE = 44100
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "sounds")


def sine_tone(freq, dur, amp=12000):
    n = int(RATE * dur)
    return [int(amp * math.sin(2 * math.pi * freq * i / RATE) * (1.0 - 0.5 * (i / n))) for i in range(n)]


def square_tone(freq, dur, amp=9000):
    n = int(RATE * dur)
    out = []
    for i in range(n):
        phase = (i * freq / RATE) % 1.0
        v = amp if phase < 0.5 else -amp
        out.append(int(v * (1.0 - 0.3 * (i / n))))
    return out


def save(name, samples):
    path = os.path.join(OUT, name + ".wav")
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(b"".join(struct.pack("<h", s) for s in samples))
    print("wrote", path)


def main():
    os.makedirs(OUT, exist_ok=True)
    save("ok", sine_tone(1046, 0.15))          # 正解
    save("move", sine_tone(660, 0.15))         # カーソル移動
    save("start", sine_tone(880, 0.15))        # 開始
    save("ng", square_tone(349, 0.12) + square_tone(262, 0.20))  # 不正解ブザー（小さいスピーカーでも聞こえる矩形波）
    fanfare = []
    for freq, dur in ((523, 0.11), (659, 0.11), (784, 0.11), (1046, 0.28)):
        fanfare += sine_tone(freq, dur, amp=11000)
    save("fanfare", fanfare)                   # クリア時


if __name__ == "__main__":
    main()
