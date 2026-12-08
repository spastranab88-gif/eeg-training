"""Simulated HydroCel GSN 129 recordings for practising the Practical 2 scripts.

Real recordings replace this: set RAW_FILE in each script to your .mff file.
"""
import numpy as np
import mne


# Approximate 10-20 equivalents on the HydroCel GSN 129 net. Check them against
# the net's documentation before using them in a study protocol.
GSN129_1020 = {"Fp1": "E22", "Fp2": "E9", "F7": "E33", "F3": "E24", "Fz": "E11", "F4": "E124",
               "F8": "E122", "T7": "E45", "C3": "E36", "Cz": "Cz", "C4": "E104", "T8": "E108",
               "P7": "E58", "P3": "E52", "Pz": "E62", "P4": "E92", "P8": "E96",
               "O1": "E70", "Oz": "E75", "O2": "E83"}


def nearest_channels(info, names_1020):
    """HydroCel channel names for 10-20 labels, e.g. ["Pz"] -> ["E62"].

    Recordings exported with the reference as "VREF" or "E129" are handled too.
    """
    out = []
    for name in names_1020:
        ch = GSN129_1020[name]
        if ch == "Cz" and ch not in info["ch_names"]:
            ch = next(c for c in ("VREF", "E129") if c in info["ch_names"])
        out.append(ch)
    return out


def simulate_recording(minutes=4.0, seed=0):
    """Oddball recording: posterior alpha, frontal blinks, P3 to targets, one noisy and one flat channel."""
    rng = np.random.default_rng(seed)
    montage = mne.channels.make_standard_montage("GSN-HydroCel-129")
    sfreq = 250.0
    info = mne.create_info(montage.ch_names, sfreq, "eeg")
    info.set_montage(montage)
    pos = np.array([info["chs"][i]["loc"][:3] for i in range(len(info["chs"]))])
    unit = pos / np.linalg.norm(pos, axis=1, keepdims=True)
    n = int(minutes * 60 * sfreq)
    t = np.arange(n) / sfreq

    def weights(name, width):
        center = unit[info["ch_names"].index(GSN129_1020[name])]
        d = np.arccos(np.clip(unit @ center, -1, 1))
        return np.exp(-0.5 * (d / width) ** 2)

    data = 1e-6 * rng.standard_normal((len(pos), n))                       # sensor noise
    # spatially smooth background: 30 broad sources with 1/f time courses
    freqs = np.fft.rfftfreq(n, 1 / sfreq)
    for _ in range(30):
        center = rng.standard_normal(3)
        center /= np.linalg.norm(center)
        spatial = np.exp(-0.5 * (np.arccos(np.clip(unit @ center, -1, 1)) / 0.5) ** 2)
        spec = (rng.standard_normal(len(freqs)) + 1j * rng.standard_normal(len(freqs))) / np.maximum(freqs, 0.5)
        course = np.fft.irfft(spec, n)
        data += 4e-6 * np.outer(spatial, course / course.std())
    alpha = np.sin(2 * np.pi * 10 * t) * (1 + 0.5 * np.sin(2 * np.pi * 0.2 * t))
    data += 12e-6 * np.outer(weights("Oz", 0.6), alpha)                     # posterior alpha
    blink = np.zeros(n)
    for tb in np.arange(2.0, t[-1] - 1, 3.7):
        blink += np.exp(-0.5 * ((t - tb) / 0.08) ** 2)
    data += 120e-6 * np.outer(0.5 * (weights("Fp1", 0.45) + weights("Fp2", 0.45)), blink)                  # blinks
    # events: standards (1) and targets (2) every ~1.2 s, targets 20 %
    onsets = np.arange(1.0, t[-1] - 1.0, 1.2)
    codes = np.where(rng.random(len(onsets)) < 0.2, 2, 1)
    p3 = np.zeros(n)
    for on, c in zip(onsets, codes):
        amp = 8e-6 if c == 2 else 2e-6
        p3 += amp * np.exp(-0.5 * ((t - on - 0.35) / 0.08) ** 2)
    data += np.outer(weights("Pz", 0.5), p3)
    names = info["ch_names"]
    data[names.index("E45")] += 40e-6 * rng.standard_normal(n)              # noisy channel
    data[names.index("E92")] = 0.1e-6 * rng.standard_normal(n)              # flat channel
    raw = mne.io.RawArray(data, info, verbose=False)
    stim_info = mne.create_info(["STI 014"], sfreq, "stim")
    stim = np.zeros((1, n))
    stim[0, (onsets * sfreq).astype(int)] = codes
    raw.add_channels([mne.io.RawArray(stim, stim_info, verbose=False)], force_update_info=True)
    return raw
