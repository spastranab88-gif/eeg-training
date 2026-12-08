"""Practical 2, script 3: resting-state spectra, band power and peak alpha frequency.

Set RAW_FILE to a resting recording that has gone through 01_preprocess.py.
With the simulated data it reads the practice oddball file, which also has alpha.
Band edges and the PAF window belong in the protocol.
"""
from pathlib import Path
import numpy as np
import mne
from eeg_sim import nearest_channels

RAW_FILE = Path("sub-sim_clean_raw.fif")
BANDS = {"delta": (1, 4), "theta": (4, 8), "alpha": (8, 13), "beta": (13, 30)}
PAF_WINDOW = (7, 13)

raw = mne.io.read_raw_fif(RAW_FILE, preload=True, verbose=False)
posterior = nearest_channels(raw.info, ["O1", "Oz", "O2", "P3", "Pz", "P4"])
spec = raw.compute_psd(method="welch", fmin=1, fmax=40, n_fft=int(4 * raw.info["sfreq"]),
                       picks=posterior, verbose=False)
psd, freqs = spec.get_data(return_freqs=True)
psd = psd.mean(axis=0) * 1e12          # average posterior channels, µV²/Hz
total = np.trapezoid(psd, freqs)
for band, (lo, hi) in BANDS.items():
    m = (freqs >= lo) & (freqs < hi)
    power = np.trapezoid(psd[m], freqs[m])
    print(f"{band:6s} absolute {power:7.2f} µV²  relative {power / total:5.2f}  log10 {np.log10(power):5.2f}")
m = (freqs >= PAF_WINDOW[0]) & (freqs <= PAF_WINDOW[1])
paf = np.sum(freqs[m] * psd[m]) / np.sum(psd[m])
print(f"Peak alpha frequency (center of gravity {PAF_WINDOW[0]}-{PAF_WINDOW[1]} Hz): {paf:.2f} Hz")
