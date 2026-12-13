"""Pose curves for Rabu's offline 3D bake. Coordinates in metres, Z up."""

from dataclasses import dataclass
from math import cos, exp, pi, sin


def ramp(t, a, b):
    u = max(0.0, min(1.0, (t - a) / (b - a)))
    return u * u * (3 - 2 * u)


@dataclass(frozen=True)
class Pose:
    sway: float = 0
    height: float = 0
    stretch: float = 1
    backpack: float = 0
    gaze: float = 0
    eyelid: float = 1
    arm: float = 0
    angle: float = 0
    stick: float = 0
    tuck: float = 0


def pose_at(action, t):
    if action == "stand":
        breath = (1 - cos(2 * pi * t)) / 2
        return Pose(
            sway=0.021 * sin(2 * pi * t),
            stretch=1 + 0.023 * breath,
            backpack=-0.008 * sin(2 * pi * t),
            gaze=0.35 * sin(2 * pi * t),
            arm=0.035 * breath,
        )
    if action == "point":
        draw = ramp(t, 0.14, 0.66)
        lift = draw + 0.08 * sin(pi * ramp(t, 0.46, 0.84))
        return Pose(
            stretch=1 - 0.044 * sin(pi * ramp(t, 0, 0.34)) + 0.018 * sin(pi * ramp(t, 0.34, 0.76)),
            backpack=-0.024 * sin(2 * pi * ramp(t, 0.15, 0.87)),
            gaze=ramp(t, 0, 0.23),
            arm=0.61 * lift,
            angle=-12 + 39 * lift,
            stick=ramp(t, 0.12, 0.39),
        )
    if action != "reach":
        raise ValueError(action)
    # Launch and land on exact sample boundaries. Half a second in flight at 24 fps.
    u = min(1, max(0, (t - 0.25) / 0.5))
    height = 4 * 0.133 * u * (1 - u)
    prep = sin(pi * ramp(t, 0.02, 0.24))
    extension = sin(pi * ramp(t, 0.17, 0.39))
    impact = sin(pi * ramp(t, 0.72, 0.90))
    rebound = sin(pi * ramp(t, 0.85, 1))
    pack = -0.026 * sin(2 * pi * ramp(t, 0.1, 0.58))
    if t > 0.73:
        elapsed = t - 0.73
        pack = -0.045 * exp(-11 * elapsed) * sin(29 * elapsed) * (1 - ramp(t, 0.88, 1))
    return Pose(
        height=height,
        stretch=1 - 0.117 * prep + 0.054 * extension - 0.09 * impact + 0.018 * rebound,
        backpack=pack,
        gaze=ramp(t, 0, 0.24) * (1 - ramp(t, 0.63, 0.92)),
        eyelid=1 - 0.85 * impact,
        arm=ramp(t, 0.13, 0.45) * (1 - ramp(t, 0.61, 0.97)),
        tuck=sin(pi * u),
    )
