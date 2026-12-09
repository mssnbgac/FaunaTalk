"""Audio loading and acoustic feature extraction (v0, numpy-only).

Loads WAV/FLAC/OGG via soundfile; anything else (MP3, MP4, MOV, ...) is
routed through a bundled ffmpeg binary to extract the audio track, so
uploaded video clips work without a system-wide ffmpeg install.

All features are computed on a 16 kHz mono resample. Every value is raw
physics, no interpretation — interpretation lives in the per-species
heuristic modules.
"""

from __future__ import annotations

import subprocess
import tempfile
from dataclasses import dataclass, asdict
from pathlib import Path

import numpy as np
import soundfile as sf

TARGET_SR = 16_000
VIDEO_EXTS = {".mp4", ".mov", ".mkv", ".webm", ".avi", ".m4v", ".3gp"}
AUDIO_EXTS = {".wav", ".flac", ".ogg", ".aiff", ".aif", ".mp3", ".m4a", ".aac", ".wma"}


@dataclass
class AudioFeatures:
    duration_s: float
    rms: float                  # overall level (0-1 scale)
    peak: float
    silence_ratio: float        # fraction of frames below threshold
    zcr: float                  # zero-crossing rate (noisiness proxy)
    f0_hz: float                # dominant fundamental (0 if none found)
    f0_var_hz: float            # contour variability
    centroid_hz: float          # spectral centroid
    rolloff_hz: float           # 85% spectral rolloff
    bandwidth_hz: float
    peak_energy_hz: float       # strongest spectral bin
    voiced_ratio: float         # fraction of frames with clear pitch
    burst_count: int            # loud onset events (bark-like segmentation)
    burst_rate_hz: float        # bursts per second
    snr_db: float               # level above noise floor estimate

    def summary(self) -> dict:
        return asdict(self)


def _resample(x: np.ndarray, sr_in: int, sr_out: int = TARGET_SR) -> np.ndarray:
    if sr_in == sr_out:
        return x
    n_out = int(len(x) * sr_out / sr_in)
    return np.interp(np.linspace(0, len(x) - 1, n_out), np.arange(len(x)), x)


def load_audio(path: Path) -> tuple[np.ndarray, int, bool]:
    """Return (mono samples at TARGET_SR, sample_rate, converted_from_video)."""
    ext = path.suffix.lower()
    converted = False
    if ext in VIDEO_EXTS or ext not in AUDIO_EXTS:
        # Extract/convert the audio track with bundled ffmpeg.
        import imageio_ffmpeg

        exe = imageio_ffmpeg.get_ffmpeg_exe()
        out_wav = Path(tempfile.gettempdir()) / f"faunatalk_{path.stem}.wav"
        cmd = [
            exe, "-y", "-i", str(path), "-vn", "-ac", "1",
            "-ar", str(TARGET_SR), "-t", "120", str(out_wav),
        ]
        proc = subprocess.run(cmd, capture_output=True, timeout=120)
        if proc.returncode != 0 or not out_wav.exists():
            raise ValueError(
                "Could not extract an audio track from this file. "
                f"ffmpeg said: {proc.stderr.decode(errors='replace')[-300:]}"
            )
        path, converted = out_wav, ext in VIDEO_EXTS
    x, sr = sf.read(str(path), dtype="float32", always_2d=False)
    if x.ndim > 1:
        x = x.mean(axis=1)
    return _resample(np.asarray(x, dtype=np.float64), sr), TARGET_SR, converted


def _frames(x: np.ndarray, win: int = 512, hop: int = 256):
    n = 1 + max(0, (len(x) - win) // hop)
    idx = np.arange(win)[None, :] + hop * np.arange(n)[:, None]
    return np.lib.stride_tricks.as_strided(x, (n, win), (x.strides[0] * hop, x.strides[0])).copy()


def _autocorr_f0(frame: np.ndarray, sr: int, fmin=60, fmax=2000) -> float:
    frame = frame - frame.mean()
    energy = float(np.sum(frame * frame))
    if energy < 1e-5:
        return 0.0
    corr = np.correlate(frame, frame, mode="full")[len(frame) - 1:]
    corr /= corr[0] if corr[0] > 0 else 1.0
    lag_min, lag_max = int(sr / fmax), int(sr / fmin)
    if lag_max >= len(corr):
        return 0.0
    seg = corr[lag_min:lag_max]
    if not len(seg):
        return 0.0
    peak = int(np.argmax(seg))
    if seg[peak] < 0.45:  # weak periodicity = not pitched
        return 0.0
    return sr / (lag_min + peak)


def extract_features(x: np.ndarray, sr: int = TARGET_SR) -> AudioFeatures:
    if len(x) < sr // 4:
        raise ValueError("clip too short: at least 0.25 s of audio required")
    duration = len(x) / sr

    # Frame-level level statistics
    frames = _frames(x)
    rms_f = np.sqrt((frames ** 2).mean(axis=1))
    peak = float(np.abs(x).max())
    silence_ratio = float((rms_f < 0.005).mean())

    # Noise floor = 10th percentile of frame RMS; SNR proxy
    noise = max(float(np.percentile(rms_f, 10)), 1e-6)
    snr_db = 20.0 * np.log10(max(float(rms_f.mean()), 1e-6) / noise)

    # Spectral features
    spec = np.abs(np.fft.rfft(frames * np.hanning(frames.shape[1]), axis=1))
    freqs = np.fft.rfftfreq(frames.shape[1], 1 / sr)
    centroid = float((spec * freqs).sum(axis=1).mean() / max(spec.sum(), 1e-9))
    cum = np.cumsum(spec, axis=1)
    # guard: silent frames make the count hit bin-count, so clamp the index
    n_bins = spec.shape[1]
    rolloff_idx = np.minimum(
        (cum <= 0.85 * cum[:, -1:]).sum(axis=1), n_bins - 1
    )
    rolloff = float(freqs[rolloff_idx].mean())
    spec_mean = spec.mean(axis=0)
    peak_energy_hz = float(freqs[int(np.argmax(spec_mean))])

    # Zero-crossing rate
    zcr = float((np.diff(np.signbit(frames), axis=1).sum(axis=1) / frames.shape[1]).mean())

    # Pitch contour on voiced frames
    f0s, voiced = [], 0
    for i in range(0, len(frames), 4):  # subsample frames for speed
        f0 = _autocorr_f0(frames[i], sr)
        if f0 > 0:
            f0s.append(f0)
            voiced += 1
    checked = len(range(0, len(frames), 4))
    voiced_ratio = voiced / max(checked, 1)
    f0_arr = np.array(f0s) if f0s else np.array([0.0])
    f0_hz = float(np.median(f0_arr))
    f0_var = float(f0_arr.std())

    # Burst (onset) detection for bark-like segmentation
    if len(rms_f) > 3:
        above = rms_f > (noise + 0.25 * (rms_f.max() - noise))
        bursts = int(np.sum(above[1:] & ~above[:-1]) + (1 if above[0] else 0))
    else:
        bursts = 0
    burst_rate = bursts / max(duration, 0.01)

    return AudioFeatures(
        duration_s=round(duration, 2),
        rms=round(float(np.sqrt((x ** 2).mean())), 4),
        peak=round(peak, 4),
        silence_ratio=round(silence_ratio, 3),
        zcr=round(zcr, 4),
        f0_hz=round(f0_hz, 1),
        f0_var_hz=round(f0_var, 1),
        centroid_hz=round(centroid, 1),
        rolloff_hz=round(rolloff, 1),
        bandwidth_hz=round(rolloff - centroid, 1),
        peak_energy_hz=round(peak_energy_hz, 1),
        voiced_ratio=round(voiced_ratio, 3),
        burst_count=bursts,
        burst_rate_hz=round(burst_rate, 2),
        snr_db=round(float(snr_db), 1),
    )
