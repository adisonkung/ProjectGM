"""Render the soft fantasy UI cues at 48 kHz with the Python standard library."""

from array import array
from math import exp, sin, tau
from pathlib import Path
from random import Random
import sys
import wave


SAMPLE_RATE = 48000


def add_pluck(samples, *, start, frequency, decay, strength):
    """A plucked string with a woody attack and quickly damped upper harmonics."""
    first = round(start * SAMPLE_RATE)
    for index in range(first, len(samples)):
        time = (index - first) / SAMPLE_RATE
        attack = 1 - exp(-time / 0.0023)
        phase = tau * frequency * time
        body = (sin(phase) + 0.12 * sin(phase * 0.994)) * exp(-time / decay)
        upper = 0.32 * sin(2 * phase) + 0.14 * sin(3 * phase) + 0.05 * sin(4 * phase)
        samples[index] += strength * attack * (body + upper * exp(-2.6 * time / decay))


def add_chime(samples, *, start, frequency, decay, strength):
    """A quiet pair of resonances that blooms just after the plucked notes."""
    first = round(start * SAMPLE_RATE)
    for index in range(first, len(samples)):
        time = (index - first) / SAMPLE_RATE
        envelope = (1 - exp(-time / 0.009)) * exp(-time / decay)
        phase = tau * frequency * time
        tone = sin(phase) + 0.16 * sin(phase * 1.51)
        samples[index] += strength * envelope * tone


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
    tap = [0.0] * round(0.105 * SAMPLE_RATE)
    add_pluck(tap, start=0, frequency=440, decay=0.017, strength=1)
    add_chime(tap, start=0.009, frequency=880, decay=0.024, strength=0.17)
    add_texture(tap, start=0, duration=0.025, strength=0.59)
    write_cue(directory, "tap", tap, peak_db=-13)

    opened = [0.0] * round(0.300 * SAMPLE_RATE)
    add_pluck(opened, start=0, frequency=293.66, decay=0.039, strength=0.70)
    add_pluck(opened, start=0.038, frequency=440, decay=0.045, strength=0.82)
    add_pluck(opened, start=0.075, frequency=587.33, decay=0.051, strength=0.92)
    add_chime(opened, start=0.067, frequency=880, decay=0.073, strength=0.28)
    add_chime(opened, start=0.100, frequency=1174.66, decay=0.052, strength=0.14)
    add_texture(opened, start=0, duration=0.120, strength=0.43)
    write_cue(directory, "open", opened, peak_db=-13)

    closed = [0.0] * round(0.245 * SAMPLE_RATE)
    add_pluck(closed, start=0, frequency=440, decay=0.026, strength=0.68)
    add_pluck(closed, start=0.031, frequency=369.99, decay=0.035, strength=0.72)
    add_pluck(closed, start=0.061, frequency=293.66, decay=0.045, strength=0.90)
    add_chime(closed, start=0.052, frequency=587.33, decay=0.050, strength=0.21)
    add_texture(closed, start=0, duration=0.095, strength=0.42)
    write_cue(directory, "close", closed, peak_db=-14)


if __name__ == "__main__":
    render(Path(sys.argv[1]))
