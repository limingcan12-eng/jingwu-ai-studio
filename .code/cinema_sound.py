"""Create a local score with accents aligned to a 24 fps storyboard."""

import json
import sys
import wave
from pathlib import Path

import numpy as np


def score(shots, path):
    rate = 24000
    lengths = np.array([shot["frames"] for shot in shots]) / 24
    time = np.arange(round(sum(lengths)*rate)) / rate
    mix = np.zeros(time.size)
    rng = np.random.default_rng(71)
    for timecode in np.arange(0, sum(lengths), .5):
        dt = np.maximum(time-timecode, 0)
        mix += .095*np.sin(2*np.pi*(51*dt + 2.9*(1-np.exp(-25*dt))))*np.exp(-15*dt)
    boundaries = np.r_[0, np.cumsum(lengths)[:-1]]
    for index, (start, length) in enumerate(zip(boundaries, lengths)):
        dt = np.maximum(time-start, 0)
        envelope = np.minimum(dt*6, 1)*np.clip((length+.22-dt)*2.6, 0, 1)
        base = (55, 55, 65.41, 49, 55)[index % 5]
        for harmonic in (1, 2, 3, 4.5):
            mix += (.031/np.sqrt(harmonic))*envelope*np.sin(2*np.pi*base*harmonic*time+.9*harmonic)
        if index < 1:
            continue
        attack = np.exp(-11*dt)*(time >= start)
        mix += .22*attack*np.sin(2*np.pi*(43*dt + 4*(1-np.exp(-22*dt))))
        rise = np.clip((time-start+.45)/.45, 0, 1)*(time < start)
        mix += rng.normal(0, 1, time.size) * (.04*rise**3 + .035*attack)
    mix *= np.minimum(np.minimum(time*12, 1), (sum(lengths)-time)*1.6).clip(0, 1)
    right = np.r_[np.zeros(55), mix[:-55]]*.15 + mix*.85
    samples = np.stack((mix, right), axis=1)
    with wave.open(str(path), "wb") as wav:
        wav.setparams((2, 2, rate, 0, "NONE", "not compressed"))
        wav.writeframes(np.rint(np.clip(samples, -1, 1)*32767).astype("<i2").tobytes())


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    campaign = json.loads((folder/"storyboard.json").read_text(encoding="utf-8"))
    score(campaign["shots"], folder/"media"/"score.wav")
