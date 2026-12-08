"""Practical 2, script 2: epochs, rejection, averaging and an ERP measure.

Reads the file saved by 01_preprocess.py. Event codes, windows and the
rejection threshold belong in the protocol.
"""
from pathlib import Path
import mne
from eeg_sim import nearest_channels

CLEAN_FILE = Path("sub-sim_clean_raw.fif")
EVENT_ID = {"standard": 1, "target": 2}
TMIN, TMAX = -0.2, 0.8
REJECT_UV = 150          # peak-to-peak, microvolts
WINDOW = (0.30, 0.50)    # P3 measurement window, seconds

raw = mne.io.read_raw_fif(CLEAN_FILE, preload=True, verbose=False)
events = mne.find_events(raw, stim_channel="STI 014", verbose=False)
epochs = mne.Epochs(raw, events, EVENT_ID, tmin=TMIN, tmax=TMAX, baseline=(TMIN, 0),
                    reject=dict(eeg=REJECT_UV * 1e-6), preload=True, verbose=False)
for cond in EVENT_ID:
    print(f"{cond:9s} kept {len(epochs[cond]):3d} of {sum(events[:, 2] == EVENT_ID[cond]):3d} epochs")

pz = nearest_channels(raw.info, ["Pz"])[0]
evokeds = {cond: epochs[cond].average() for cond in EVENT_ID}
for cond, ev in evokeds.items():
    amp = ev.copy().pick([pz]).crop(*WINDOW).data.mean() * 1e6
    print(f"{cond:9s} mean amplitude {WINDOW[0]*1000:.0f}-{WINDOW[1]*1000:.0f} ms at {pz} (≈ Pz): {amp:5.2f} µV")
diff = mne.combine_evoked([evokeds["target"], evokeds["standard"]], weights=[1, -1])
print(f"target minus standard: {diff.copy().pick([pz]).crop(*WINDOW).data.mean() * 1e6:5.2f} µV")
mne.write_evokeds("sub-sim-ave.fif", list(evokeds.values()), overwrite=True, verbose=False)
# diff.plot_joint()  # uncomment to see the topography and waveform
