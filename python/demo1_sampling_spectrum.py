"""Module 4, Python demonstration 1: sampling, aliasing and reading a power spectrum.

Requires numpy, scipy, matplotlib and mne (pip install mne).
Run it, read the printed lines, then look at the figures.
"""
import numpy as np
import matplotlib.pyplot as plt
from scipy import signal
import mne

rng = np.random.default_rng(0)

# --- Part A: aliasing -------------------------------------------------------
# A "continuous" signal, simulated at 5000 Hz: 10 Hz alpha plus 60 Hz line noise.
fs_fine = 5000
t = np.arange(0, 4, 1 / fs_fine)
x = np.sin(2 * np.pi * 10 * t) + 0.5 * np.sin(2 * np.pi * 60 * t)

fig, axes = plt.subplots(3, 1, figsize=(8, 7), constrained_layout=True)
for ax, fs, anti_alias in zip(axes, (250, 100, 100), (False, False, True)):
    if anti_alias:
        # resample_poly low-pass filters below the new Nyquist before keeping samples,
        # which is what the amplifier's anti-aliasing filter does in hardware.
        xs = signal.resample_poly(x, up=1, down=fs_fine // fs)
        label = f"{fs} Hz with anti-aliasing filter"
    else:
        xs = x[:: fs_fine // fs]  # keep every n-th sample, no filter
        label = f"{fs} Hz, no anti-aliasing filter"
    f, p = signal.welch(xs, fs=fs, nperseg=fs)  # 1-s windows -> 1 Hz resolution
    idx, _ = signal.find_peaks(p, height=0.05 * p.max())
    peaks = f[idx]
    print(f"{label:38s} Nyquist = {fs / 2:5.1f} Hz; peaks at {peaks} Hz")
    ax.semilogy(f, p)
    ax.set(title=label, xlabel="Frequency (Hz)", ylabel="Power")
# Expected: at 250 Hz both 10 and 60 Hz are correct. At 100 Hz without a filter,
# 60 Hz folds back to 40 Hz (100 - 60). With the filter, it is removed instead.

# --- Part B: a realistic spectrum -------------------------------------------
fs = 500
n = fs * 120  # two minutes
white = rng.standard_normal(n)
# 1/f background: shape white noise in the frequency domain
spec = np.fft.rfft(white)
freqs = np.fft.rfftfreq(n, 1 / fs)
spec[1:] /= freqs[1:] ** 0.8
spec[0] = 0
background = np.fft.irfft(spec, n)
background /= background.std()
tt = np.arange(n) / fs
alpha = np.sin(2 * np.pi * 10 * tt) * (1 + 0.5 * np.sin(2 * np.pi * 0.1 * tt))
line = 0.3 * np.sin(2 * np.pi * 60 * tt)
eeg = 10e-6 * (background + 0.6 * alpha + line)  # volts, as MNE expects

psd, f = mne.time_frequency.psd_array_welch(eeg, sfreq=fs, fmin=1, fmax=100, n_fft=2 * fs, verbose=False)
plt.figure(figsize=(8, 4))
plt.semilogy(f, psd)
plt.xlabel("Frequency (Hz)")
plt.ylabel("Power (V²/Hz)")
plt.title("1/f decline, alpha peak near 10 Hz, line noise at 60 Hz")
print("Largest peak above 20 Hz:", f[f > 20][np.argmax(psd[f > 20])], "Hz (line noise)")
plt.show()
