"""Module 4, Python demonstration 2: what filters do to waveforms.

Builds a continuous recording with a slow late positivity after each event,
filters it with different high-pass cutoffs, then epochs and averages.
Requires numpy, matplotlib and mne (pip install mne).
"""
import numpy as np
import matplotlib.pyplot as plt
import mne

sfreq = 500
rng = np.random.default_rng(1)

# --- A continuous recording: one event every 3 s for 4 minutes --------------
n_events = 80
isi = 3.0
n = int(sfreq * isi * (n_events + 2))
times = np.arange(n) / sfreq
onsets = (np.arange(n_events) + 1) * isi

def late_positivity(t):
    """A slow positive component peaking near 600 ms, in volts."""
    return 5e-6 * np.exp(-0.5 * ((t - 0.6) / 0.15) ** 2)

data = 1e-6 * rng.standard_normal(n)  # small background noise
for on in onsets:
    rel = times - on
    window = (rel > -0.5) & (rel < 1.5)
    data[window] += late_positivity(rel[window])

# --- Look at a filter before using it ----------------------------------------
h = mne.filter.create_filter(data, sfreq, l_freq=1.0, h_freq=None, verbose=False)
mne.viz.plot_filter(h, sfreq, freq=None, gain=None, title="High-pass at 1 Hz (FIR)", flim=(0.01, 5), compensate=True)

# --- Filter the continuous data, then epoch and average ----------------------
def average(x):
    ep = []
    for on in onsets:
        i0 = int((on - 0.2) * sfreq)
        seg = x[i0 : i0 + int(1.2 * sfreq)]
        ep.append(seg - seg[: int(0.2 * sfreq)].mean())  # baseline -200 to 0 ms
    return np.mean(ep, axis=0)

t_ep = np.arange(int(1.2 * sfreq)) / sfreq - 0.2
plt.figure(figsize=(8, 4.5))
for l_freq in (None, 0.1, 0.5, 1.0):
    y = data if l_freq is None else mne.filter.filter_data(data, sfreq, l_freq=l_freq, h_freq=None, phase="zero", verbose=False)
    avg = average(y) * 1e6
    label = "unfiltered" if l_freq is None else f"high-pass {l_freq} Hz"
    plt.plot(t_ep * 1000, avg, label=label)
    early = avg[(t_ep > 0.2) & (t_ep < 0.4)].min()
    print(f"{label:18s} peak {avg.max():5.2f} µV; dip at 200-400 ms {early:5.2f} µV")
plt.axhline(0, color="k", lw=0.5)
plt.xlabel("Time (ms)")
plt.ylabel("µV")
plt.legend()
plt.title("Stronger high-pass filters shrink the slow component and add deflections")
plt.show()
# Expected: the peak shrinks as the cutoff rises, and negative dips appear before
# and after it. Those dips were never in the "brain" signal.
