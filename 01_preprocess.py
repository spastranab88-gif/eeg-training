"""Practical 2, script 1: preprocess one HydroCel GSN recording with MNE-Python.

Steps: load -> filter -> flag bad channels -> ICA for blinks -> interpolate
-> average reference -> save. Settings at the top belong in the protocol and
should be the same for every participant.

Set RAW_FILE to a .mff recording to run on real data. Left as None, the script
uses a simulated recording (eeg_sim.py) so every step can be tried safely.
"""
from pathlib import Path
import numpy as np
import mne
from eeg_sim import simulate_recording, nearest_channels

RAW_FILE = None          # e.g. Path("data/sub-001_task-oddball.mff")
OUT_FILE = Path("sub-sim_clean_raw.fif")
L_FREQ, H_FREQ = 0.1, 40.0
Z_THRESH = 3.5          # robust z-score of log channel SD (too noisy or too flat)
CORR_MIN = 0.4          # median correlation with the 6 nearest neighbors
N_ICA = 15

# 1. Load ---------------------------------------------------------------------
if RAW_FILE is None:
    raw = simulate_recording()
else:
    raw = mne.io.read_raw_egi(RAW_FILE, preload=True)
    if raw.get_montage() is None:
        raw.set_montage("GSN-HydroCel-129", match_case=False)
print(raw)

# 2. Filter the continuous data -------------------------------------------------
raw.filter(l_freq=L_FREQ, h_freq=H_FREQ, picks="eeg", verbose=False)

# 3. Flag bad channels with two checks; always confirm by eye with raw.plot() -----
picks = mne.pick_types(raw.info, eeg=True)
names = [raw.ch_names[i] for i in picks]
eeg = raw.get_data(picks=picks)
log_sd = np.log(eeg.std(axis=1))
z = (log_sd - np.median(log_sd)) / (1.4826 * np.median(np.abs(log_sd - np.median(log_sd))))
pos = np.array([raw.info["chs"][i]["loc"][:3] for i in picks])
dist = np.linalg.norm(pos[:, None] - pos[None], axis=2)
neighbors = np.argsort(dist, axis=1)[:, 1:7]
corr = np.corrcoef(eeg)
neighbor_r = np.array([np.median(corr[i, nb]) for i, nb in enumerate(neighbors)])
raw.info["bads"] = [ch for ch, zz, r in zip(names, z, neighbor_r) if abs(zz) > Z_THRESH or r < CORR_MIN]
for ch in raw.info["bads"]:
    i = names.index(ch)
    print(f"Bad: {ch}  SD z = {z[i]:+.1f}  neighbor r = {neighbor_r[i]:.2f}")

# 4. ICA for blinks: fit on a 1 Hz high-passed copy, apply to the data ----------
ica_raw = raw.copy().filter(l_freq=1.0, h_freq=None, verbose=False)
ica = mne.preprocessing.ICA(n_components=N_ICA, method="infomax", fit_params=dict(extended=True),
                            random_state=97, max_iter=1000, verbose="error")
ica.fit(ica_raw, picks="eeg", verbose=False)
eye_chs = nearest_channels(raw.info, ["Fp1", "Fp2"])
eog_idx, scores = ica.find_bads_eog(raw, ch_name=eye_chs, verbose=False)
print("Eye reference channels:", eye_chs, "-> components removed:", [int(i) for i in eog_idx])
ica.exclude = eog_idx
ica.apply(raw, verbose=False)

# 5. Interpolate bad channels, then re-reference to the average -----------------
raw.interpolate_bads(reset_bads=True, verbose=False)
raw.set_eeg_reference("average", verbose=False)

# 6. Save ------------------------------------------------------------------------
raw.save(OUT_FILE, overwrite=True, verbose=False)
print("Saved", OUT_FILE)
