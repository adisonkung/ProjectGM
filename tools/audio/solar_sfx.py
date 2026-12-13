"""Original Solar Oculus one-shots. Run with python3, numpy, scipy and ffmpeg."""
from pathlib import Path
import subprocess

import numpy as np
from scipy.signal import butter, sosfilt

OUT = Path(__file__).resolve().parents[2] / 'public' / 'sfx'
RATE = 48000
t = np.arange(int(2 * RATE)) / RATE
rng = np.random.default_rng(730)


def osc(hz):
    return np.sin(2 * np.pi * np.cumsum(hz + t * 0) / RATE)


def air(low, high):
    band = butter(3, [low, high], 'bandpass', fs=RATE, output='sos')
    x = sosfilt(band, rng.normal(size=len(t)))
    return x / x.std()


def env(attack, decay, delay=0):
    age = np.maximum(t - delay, 0)
    return (1 - np.exp(-age / attack)) * np.exp(-age / decay)


def chime(note, delay=0):
    # Slightly inharmonic partials for the glassy rim of the astrolabe.
    return sum(osc(note * ratio) * env(.004, .32 / ratio, delay) / ratio
               for ratio in [1, 2.01, 3.86, 5.42])


def swell(root, peak, rise):
    hz = root + (peak - root) * np.minimum(t / rise, 1) ** 1.7
    return (osc(hz) + .46 * osc(hz * 1.5) + .25 * osc(hz * 2.007)
            + .24 * air(490, 2300)) * env(rise / 2, rise) * np.exp(-np.maximum(t-rise, 0)*8)


def strike(base):
    # Transient, weight, then diffuse debris. No scheduled subsequent hits.
    hz = base + 185 * np.exp(-t * 38) + 32 * np.exp(-t * 7)
    return ((osc(hz) + .55 * osc(hz*2) + .3 * osc(hz*3)) * env(.004, .23)
            + .65 * air(75, 420) * env(.007, .17)
            + .53 * air(1700, 8200) * env(.001, .035)
            + .25 * air(450, 2200) * env(.025, .23))


def save(name, seconds, sound):
    # Short reflections keep tails soft without covering the next pulse.
    wet = sound.copy()
    for delay, level in [(.047, .19), (.086, .14), (.143, .10), (.224, .07)]:
        n = round(RATE * delay)
        wet[n:] += sound[:-n] * level
    x = wet[:round(seconds * RATE)]
    x = np.tanh(1.55 * x / np.max(abs(x))) * .86
    x *= np.minimum(1, np.linspace(seconds, 0, len(x)) / .12) ** 2
    for ext, codec in [('webm', 'libopus'), ('mp3', 'libmp3lame')]:
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(RATE),
                        '-ac', '1', '-i', '-', '-c:a', codec, '-b:a', '112k',
                        str(OUT / f'solar-{name}.{ext}')], input=x.astype('<f4').tobytes(), check=True)


save('bolt', .42, osc(185+920*np.exp(-t*24))*env(.003,.085) + .3*chime(880))
save('charge', .92, swell(146.83, 440, .55) + .2*chime(587.33))
save('mark', 1.12, chime(880)+.83*chime(1320,.086)+.57*chime(1760,.21))
save('seal', 1.04, strike(73.4)+.58*chime(587.33,.02)+.28*chime(1174.66,.106))
save('focus', 1.35, swell(110, 293.67, .9)+.32*chime(440)+.17*chime(660,.18))
carrier = 102 + 670*np.exp(-t*23) + 17*osc(8)
save('beam', .82, .48*strike(86) + env(.005,.34)*(
    osc(carrier) + .47*osc(carrier*3.01) + air(600,4800)*(.38+.14*osc(22))))
save('eclipse', 1.86, swell(55,110,1.15) + .52*swell(82.4,164.8,1.2)
     + .35*chime(293.66) + .24*chime(440,.14) + .14*chime(880,.36))
save('judgement', 1.22, strike(49) + .62*osc(73.4)*env(.018,.34)
     + .51*chime(293.66) + .36*chime(440,.035) + .27*chime(1174.66,.09))
save('break', .86, strike(92)*.65 + osc(90+670*np.exp(-t*8))*env(.004,.16)
     + sum(.4*chime(f,i*.028) for i,f in enumerate([1975,1760,1318,932,880])))
