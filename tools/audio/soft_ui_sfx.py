"""Render the short, soft UI cue masters at 48 kHz with the Python standard library."""

from array import array
from math import exp, sin, tau
from pathlib import Path
from random import Random
import sys
import wave


SAMPLE_RATE = 48000


def add_note(samples, *, start, frequency, decay, strength):
    """A rounded resonant strike with quiet upper partials."""
    first = round(start * SAMPLE_RATE)
    for index in range(first, len(samples)):
        time = (index - first) / SAMPLE_RATE
        attack = 1 - exp(-time / 0.0019)
        phase = tau * frequency * time
        body = sin(phase) * exp(-time / decay)
        partials = (0.32 * sin(1.97 * phase) + 0.09 * sin(2.88 * phase))
        samples[index] += strength * attack * (body + partials * exp(-2 * time / decay))


def add_texture(samples, *, start, duration, strength):
    """A quiet band-limited contact sound underneath the note."""
    random = Random(24)
    first = round(start * SAMPLE_RATE)
    length = round(duration * SAMPLE_RATE)
    low = high = 0.0
    for index in range(length):
        noise = random.uniform(-1, 1)
        high += 0.12 * (noise - high)
        low += 0.035 * (noise - low)
        progress = index / length
        envelope = sin(tau * progress / 2) ** 2
        samples[first + index] += (high - low) * envelope * strength


def write_cue(directory, name, samples, peak_db):
    fade = round(0.02 * SAMPLE_RATE)
    for index in range(fade):
        samples[-fade + index] *= 0.5 + 0.5 * sin(tau * (0.25 + index / (2 * (fade - 1))))
    scale = 32767 * 10 ** (peak_db / 20) / max(map(abs, samples))
    pcm = array("h", (round(sample * scale) for sample in samples))
    if sys.byteorder == "big":
        pcm.byteswap()
    with wave.open(str(directory / f"{name}_soft.wav"), "wb") as output:
        output.setparams((1, 2, SAMPLE_RATE, 0, "NONE", "not compressed"))
        output.writeframes(pcm.tobytes())


def render(directory):
    directory.mkdir(parents=True, exist_ok=True)
    tap = [0.0] * round(0.085 * SAMPLE_RATE)
    add_note(tap, start=0, frequency=388, decay=0.014, strength=1)
    add_texture(tap, start=0, duration=0.019, strength=0.62)
    write_cue(directory, "tap", tap, peak_db=-12)

    opened = [0.0] * round(0.250 * SAMPLE_RATE)
    add_note(opened, start=0, frequency=330, decay=0.034, strength=0.7)
    add_note(opened, start=0.052, frequency=440, decay=0.045, strength=1)
    add_texture(opened, start=0, duration=0.100, strength=0.45)
    write_cue(directory, "open", opened, peak_db=-13)

    closed = [0.0] * round(0.200 * SAMPLE_RATE)
    add_note(closed, start=0, frequency=392, decay=0.022, strength=0.62)
    add_note(closed, start=0.043, frequency=262, decay=0.034, strength=1)
    add_texture(closed, start=0, duration=0.078, strength=0.42)
    write_cue(directory, "close", closed, peak_db=-14)


if __name__ == "__main__":
    render(Path(sys.argv[1]))
