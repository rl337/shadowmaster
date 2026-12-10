"""One clock for picture and sound.

Every time value is an integer sample on submediant's 24 kHz clock. At 24 fps a
video frame is exactly 1000 samples, so picture cues and audio notes can be
compared without rounding.
"""

SAMPLE_RATE = 24_000
FPS = 24
SAMPLES_PER_FRAME = SAMPLE_RATE // FPS


def frame_of(sample: int) -> int:
    """Video frame index that shows the given sample."""
    return int(sample) // SAMPLES_PER_FRAME


def sample_of(frame: int) -> int:
    """First sample of a video frame."""
    return int(frame) * SAMPLES_PER_FRAME


def seconds_to_samples(seconds: float) -> int:
    return int(round(seconds * SAMPLE_RATE))
