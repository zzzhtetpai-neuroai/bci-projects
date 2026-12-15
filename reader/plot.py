import sys, glob
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

FS = 250

# 1. pick the file: given name, or the newest recording
f = sys.argv[1] if len(sys.argv) > 1 else sorted(glob.glob("data/raw/rec_*.csv"))[-1]
d = np.genfromtxt(f, delimiter=",", names=True)
t = d["sample"] / FS


def clean(x, low=1.0, high=40.0):
    """Keep only 1-40 Hz: removes the big offset/drift and the 50 Hz power-line hum."""
    x = x - np.mean(x)
    spec = np.fft.rfft(x)
    freqs = np.fft.rfftfreq(len(x), 1 / FS)
    spec[(freqs < low) | (freqs > high)] = 0
    return np.fft.irfft(spec, n=len(x))


ch1 = clean(d["ch1_uV"])
ch2 = clean(d["ch2_uV"])

# 2. relative alpha on CH2: alpha (8-12 Hz) power divided by total (1-40 Hz) power,
#    in 2 s windows that move 1 s at a time
win, step = 2 * FS, FS
freqs = np.fft.rfftfreq(win, 1 / FS)
alpha_band = (freqs >= 8) & (freqs <= 12)
total_band = (freqs >= 1) & (freqs <= 40)
times, rel_alpha = [], []
for start in range(0, len(ch2) - win, step):
    seg = ch2[start:start + win] * np.hanning(win)
    p = np.abs(np.fft.rfft(seg)) ** 2
    rel_alpha.append(p[alpha_band].sum() / p[total_band].sum())
    times.append((start + win / 2) / FS)
rel_alpha = np.array(rel_alpha)
smooth = np.convolve(rel_alpha, np.ones(3) / 3, mode="same")  # 3 s smoothing

# 3. draw
fig, ax = plt.subplots(3, 1, figsize=(13, 9), sharex=True)
lim1 = max(100, np.percentile(np.abs(ch1), 99.5) * 1.2)
ax[0].plot(t, ch1, lw=0.5, color="tab:red")
ax[0].set_ylim(-lim1, lim1)
ax[0].set_title("CH1 (Fp2, forehead), filtered 1-40 Hz: blinks = big spikes")
ax[0].set_ylabel("µV")

lim2 = max(50, np.percentile(np.abs(ch2), 99.5) * 1.2)
ax[1].plot(t, ch2, lw=0.5, color="tab:green")
ax[1].set_ylim(-lim2, lim2)
ax[1].set_title("CH2 (O1, back of head), filtered 1-40 Hz")
ax[1].set_ylabel("µV")

ax[2].plot(times, rel_alpha, ".", color="gray", alpha=0.5, label="each window")
ax[2].plot(times, smooth, color="tab:blue", lw=2, label="smoothed")
ax[2].set_title("CH2 relative alpha (8-12 Hz share of 1-40 Hz): should rise with eyes closed")
ax[2].set_ylabel("alpha share")
ax[2].set_xlabel("time (s)")
ax[2].legend(loc="upper right")
for a in ax:
    a.grid(alpha=0.3)

plt.tight_layout()
out = f.replace(".csv", ".png")
plt.savefig(out, dpi=150)
print("Saved plot ->", out)
print(f"Relative alpha: min {rel_alpha.min():.2f}  median {np.median(rel_alpha):.2f}  max {rel_alpha.max():.2f}")