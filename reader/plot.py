import sys, glob
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

FS = 250
f = sys.argv[1] if len(sys.argv) > 1 else sorted(glob.glob("data/raw/rec_*.csv"))[-1]
d = np.genfromtxt(f, delimiter=",", names=True)
t = d["sample"] / FS

# remove slow drift with a 1 s moving average
ch1 = d["ch1_uV"] - np.convolve(d["ch1_uV"], np.ones(FS) / FS, mode="same")

# alpha (8-12 Hz) power on CH2 in 1 s windows
ch2 = d["ch2_uV"]
freqs = np.fft.rfftfreq(FS, 1 / FS)
band = (freqs >= 8) & (freqs <= 12)
alpha = []
for k in range(len(ch2) // FS):
    seg = ch2[k*FS:(k+1)*FS]
    seg = (seg - seg.mean()) * np.hanning(FS)
    alpha.append(np.mean(np.abs(np.fft.rfft(seg))[band] ** 2))

fig, ax = plt.subplots(2, 1, figsize=(12, 6))
ax[0].plot(t, ch1, lw=0.6)
ax[0].set_title("CH1 (Fp2): blinks appear as large spikes")
ax[0].set_ylabel("µV")
ax[1].plot(np.arange(len(alpha)), alpha, marker="o")
ax[1].set_title("CH2 (O1): alpha 8-12 Hz power, should rise with eyes closed")
ax[1].set_xlabel("time (s)")
plt.tight_layout()
out = f.replace(".csv", ".png")
plt.savefig(out, dpi=150)
print("Saved plot ->", out)