"""CameraExposureKit — zero-dependency photography exposure calculator.

Covers exposure value (EV), equivalent aperture/shutter/ISO combinations,
ND filter stop conversions, depth of field (circle of confusion, hyperfocal
distance, near/far limits), angle of view across sensor formats, and the
hand-holding "safe shutter" rule. Standard library only.
"""

from __future__ import annotations

import argparse
import math
import re
import sys
from dataclasses import dataclass

__version__ = "1.0.0"

__all__ = [
    "STANDARD_APERTURES",
    "STANDARD_SHUTTERS",
    "STANDARD_ISOS",
    "SENSORS",
    "Sensor",
    "DepthOfField",
    "parse_aperture",
    "parse_shutter",
    "format_shutter",
    "format_aperture",
    "ev100",
    "exposure_value",
    "shutter_for_ev",
    "aperture_for_ev",
    "iso_for_ev",
    "equivalent_exposures",
    "stops_between",
    "nd_stops_from_factor",
    "nd_factor_from_stops",
    "nd_density_to_stops",
    "nd_stops_to_density",
    "parse_nd",
    "apply_nd",
    "get_sensor",
    "crop_factor",
    "circle_of_confusion",
    "equivalent_focal_length",
    "angle_of_view",
    "hyperfocal_distance",
    "depth_of_field",
    "safe_shutter_seconds",
    "nearest_standard_shutter",
    "nearest_standard_aperture",
    "main",
]

STANDARD_APERTURES = (1.0, 1.4, 2.0, 2.8, 4.0, 5.6, 8.0, 11.0, 16.0, 22.0, 32.0)
STANDARD_SHUTTERS = (
    30.0, 15.0, 8.0, 4.0, 2.0, 1.0, 0.5, 0.25, 1 / 8, 1 / 15, 1 / 30,
    1 / 60, 1 / 125, 1 / 250, 1 / 500, 1 / 1000, 1 / 2000, 1 / 4000, 1 / 8000,
)
STANDARD_ISOS = (50, 100, 200, 400, 800, 1600, 3200, 6400, 12800, 25600)


@dataclass(frozen=True)
class Sensor:
    """A sensor format: physical size in mm and a conventional CoC in mm."""

    name: str
    width_mm: float
    height_mm: float
    coc_mm: float

    @property
    def diagonal_mm(self) -> float:
        return math.hypot(self.width_mm, self.height_mm)


# CoC values are the commonly used conventions for each format.
SENSORS = {
    "full_frame": Sensor("full_frame", 36.0, 24.0, 0.029),
    "aps_c": Sensor("aps_c", 23.5, 15.6, 0.019),
    "aps_c_canon": Sensor("aps_c_canon", 22.3, 14.9, 0.018),
    "m43": Sensor("m43", 17.3, 13.0, 0.015),
    "medium_format": Sensor("medium_format", 43.8, 32.9, 0.037),
    "one_inch": Sensor("one_inch", 13.2, 8.8, 0.011),
}

_SENSOR_ALIASES = {
    "ff": "full_frame", "fullframe": "full_frame", "35mm": "full_frame",
    "apsc": "aps_c", "aps-c": "aps_c", "dx": "aps_c",
    "canon": "aps_c_canon", "mft": "m43", "micro_four_thirds": "m43",
    "mf": "medium_format", "1inch": "one_inch", "1_inch": "one_inch",
}


def _positive(value: float, label: str) -> float:
    value = float(value)
    if not math.isfinite(value) or value <= 0:
        raise ValueError(f"{label} must be a positive number, got {value!r}")
    return value


# ---------------------------------------------------------------- parsing

def parse_aperture(text) -> float:
    """Parse an f-number from forms like ``2.8``, ``f/2.8`` or ``F2.8``."""
    if isinstance(text, (int, float)):
        return _positive(text, "aperture")
    m = re.fullmatch(r"\s*(?:f\s*/?\s*)?(\d+(?:\.\d+)?)\s*", str(text), re.I)
    if not m:
        raise ValueError(f"cannot parse aperture: {text!r}")
    return _positive(float(m.group(1)), "aperture")


def parse_shutter(text) -> float:
    """Parse a shutter speed into seconds.

    Accepts fractions (``1/125``), seconds (``2s``, ``2"``, ``0.5``) and
    minute forms (``1m30s``).
    """
    if isinstance(text, (int, float)):
        return _positive(text, "shutter")
    s = str(text).strip().lower().replace("″", '"').replace(" ", "")
    m = re.fullmatch(r"(\d+(?:\.\d+)?)m(?:(\d+(?:\.\d+)?)s?)?", s)
    if m:
        total = float(m.group(1)) * 60 + float(m.group(2) or 0)
        return _positive(total, "shutter")
    m = re.fullmatch(r"(\d+(?:\.\d+)?)/(\d+(?:\.\d+)?)s?", s)
    if m:
        return _positive(float(m.group(1)) / float(m.group(2)), "shutter")
    m = re.fullmatch(r'(\d+(?:\.\d+)?)(?:s|"|sec|seconds?)?', s)
    if m:
        return _positive(float(m.group(1)), "shutter")
    raise ValueError(f"cannot parse shutter speed: {text!r}")


def format_shutter(seconds: float) -> str:
    """Format seconds the way cameras display them, e.g. ``1/125`` or ``2s``."""
    seconds = _positive(seconds, "shutter")
    if seconds >= 1:
        value = f"{seconds:.3f}".rstrip("0").rstrip(".")
        return f"{value}s"
    return f"1/{round(1 / seconds)}"


def format_aperture(aperture: float) -> str:
    aperture = _positive(aperture, "aperture")
    value = f"{aperture:.2f}".rstrip("0").rstrip(".")
    return f"f/{value}"


# ------------------------------------------------------------- exposure EV

def ev100(aperture: float, shutter_seconds: float) -> float:
    """Exposure value of a setting pair, referenced to ISO 100.

    EV100 = log2(N^2 / t) where N is the f-number and t seconds.
    """
    n = _positive(aperture, "aperture")
    t = _positive(shutter_seconds, "shutter")
    return math.log2(n * n / t)


def exposure_value(aperture: float, shutter_seconds: float, iso: float = 100) -> float:
    """Scene EV that the given aperture/shutter/ISO combination exposes for.

    Doubling ISO lets the same pair expose a scene one stop darker, so the
    effective EV drops by log2(iso/100).
    """
    iso = _positive(iso, "iso")
    return ev100(aperture, shutter_seconds) - math.log2(iso / 100.0)


def shutter_for_ev(ev: float, aperture: float, iso: float = 100) -> float:
    """Shutter seconds needed for scene *ev* at the given aperture/ISO."""
    n = _positive(aperture, "aperture")
    iso = _positive(iso, "iso")
    return n * n / (2 ** (ev + math.log2(iso / 100.0)))


def aperture_for_ev(ev: float, shutter_seconds: float, iso: float = 100) -> float:
    """F-number needed for scene *ev* at the given shutter/ISO."""
    t = _positive(shutter_seconds, "shutter")
    iso = _positive(iso, "iso")
    return math.sqrt(t * 2 ** (ev + math.log2(iso / 100.0)))


def iso_for_ev(ev: float, aperture: float, shutter_seconds: float) -> float:
    """ISO needed for scene *ev* at the given aperture/shutter."""
    return 100.0 * 2 ** (ev100(aperture, shutter_seconds) - ev)


def stops_between(value_a: float, value_b: float) -> float:
    """Signed stops from *value_a* to *value_b* for a linear quantity."""
    return math.log2(_positive(value_b, "value_b") / _positive(value_a, "value_a"))


def equivalent_exposures(aperture, shutter_seconds, iso=100, apertures=None,
                         isos=None):
    """All aperture/shutter pairs (per ISO) giving the same exposure.

    Returns a list of dicts with ``aperture``, ``shutter_seconds`` and
    ``iso`` keys, sorted by ISO then aperture.
    """
    n0 = _positive(aperture, "aperture")
    t0 = _positive(shutter_seconds, "shutter")
    iso0 = _positive(iso, "iso")
    apertures = STANDARD_APERTURES if apertures is None else apertures
    isos = (iso0,) if isos is None else isos
    rows = []
    for iso_value in isos:
        iso_value = _positive(iso_value, "iso")
        for n in apertures:
            n = _positive(n, "aperture")
            t = t0 * (n / n0) ** 2 * (iso0 / iso_value)
            rows.append({"aperture": n, "shutter_seconds": t, "iso": iso_value})
    rows.sort(key=lambda r: (r["iso"], r["aperture"]))
    return rows


def nearest_standard_shutter(seconds: float) -> float:
    seconds = _positive(seconds, "shutter")
    return min(STANDARD_SHUTTERS, key=lambda s: abs(math.log2(s / seconds)))


def nearest_standard_aperture(aperture: float) -> float:
    aperture = _positive(aperture, "aperture")
    return min(STANDARD_APERTURES, key=lambda a: abs(math.log2(a / aperture)))


# ---------------------------------------------------------------- ND filters

def nd_stops_from_factor(factor: float) -> float:
    """Stops of light cut by an ND factor: ND64 -> 6 stops."""
    return math.log2(_positive(factor, "nd factor"))


def nd_factor_from_stops(stops: float) -> float:
    """ND factor for a stop count: 10 stops -> 1024 (≈ ND1000)."""
    return 2.0 ** float(stops)


def nd_density_to_stops(density: float) -> float:
    """Optical density to stops: 0.3 -> ~1, 0.9 -> ~3, 3.0 -> ~10."""
    return _positive(density, "density") / math.log10(2)


def nd_stops_to_density(stops: float) -> float:
    return float(stops) * math.log10(2)


def parse_nd(text) -> float:
    """Parse an ND designation into stops.

    ``ND64``/``ND1000`` are factors; ``ND0.9``/``ND3.0`` (with a decimal
    point) are optical densities. A bare number is treated as a factor.
    """
    if isinstance(text, (int, float)):
        return nd_stops_from_factor(text)
    m = re.fullmatch(r"\s*(?:nd\s*-?\s*)?(\d+(?:\.\d+)?)\s*", str(text), re.I)
    if not m:
        raise ValueError(f"cannot parse ND filter: {text!r}")
    token = m.group(1)
    if "." in token:
        return nd_density_to_stops(float(token))
    return nd_stops_from_factor(float(token))


def apply_nd(shutter_seconds: float, stops: float) -> float:
    """Shutter seconds after adding an ND filter of *stops* stops."""
    return _positive(shutter_seconds, "shutter") * 2.0 ** float(stops)


# --------------------------------------------------------- sensors and optics

def get_sensor(sensor) -> Sensor:
    """Resolve a sensor name/alias (or pass a Sensor through)."""
    if isinstance(sensor, Sensor):
        return sensor
    key = str(sensor).strip().lower().replace(" ", "_")
    key = _SENSOR_ALIASES.get(key, key)
    if key not in SENSORS:
        raise ValueError(
            f"unknown sensor {sensor!r}; choose from {sorted(SENSORS)}")
    return SENSORS[key]


def crop_factor(sensor="full_frame") -> float:
    """Crop factor relative to full frame (43.27 mm diagonal)."""
    return SENSORS["full_frame"].diagonal_mm / get_sensor(sensor).diagonal_mm


def circle_of_confusion(sensor="full_frame") -> float:
    """Conventional circle-of-confusion diameter in mm for the format."""
    return get_sensor(sensor).coc_mm


def equivalent_focal_length(focal_mm: float, sensor="full_frame") -> float:
    """Full-frame-equivalent focal length for a lens on *sensor*."""
    return _positive(focal_mm, "focal length") * crop_factor(sensor)


def angle_of_view(focal_mm: float, sensor="full_frame",
                  orientation: str = "diagonal") -> float:
    """Angle of view in degrees for *orientation* (diagonal/horizontal/vertical)."""
    focal = _positive(focal_mm, "focal length")
    s = get_sensor(sensor)
    dims = {"diagonal": s.diagonal_mm, "horizontal": s.width_mm,
            "vertical": s.height_mm}
    if orientation not in dims:
        raise ValueError(f"orientation must be one of {sorted(dims)}")
    return math.degrees(2 * math.atan(dims[orientation] / (2 * focal)))


def hyperfocal_distance(focal_mm: float, aperture: float,
                        sensor="full_frame", coc_mm: float = None) -> float:
    """Hyperfocal distance in metres: H = f^2/(N*c) + f."""
    f = _positive(focal_mm, "focal length")
    n = _positive(aperture, "aperture")
    c = _positive(coc_mm, "circle of confusion") if coc_mm else circle_of_confusion(sensor)
    return (f * f / (n * c) + f) / 1000.0


@dataclass(frozen=True)
class DepthOfField:
    near_m: float
    far_m: float          # math.inf when focus reaches the hyperfocal distance
    total_m: float        # math.inf likewise
    hyperfocal_m: float
    focus_m: float


def depth_of_field(focal_mm: float, aperture: float, focus_distance_m: float,
                   sensor="full_frame", coc_mm: float = None) -> DepthOfField:
    """Near/far acceptable-sharpness limits for a focus distance, in metres."""
    f_mm = _positive(focal_mm, "focal length")
    focus = _positive(focus_distance_m, "focus distance")
    hyper = hyperfocal_distance(f_mm, aperture, sensor, coc_mm)
    f = f_mm / 1000.0
    if focus <= f:
        raise ValueError("focus distance must exceed the focal length")
    near = focus * (hyper - f) / (hyper + focus - 2 * f)
    if focus >= hyper:
        far = math.inf
    else:
        far = focus * (hyper - f) / (hyper - focus)
    total = far - near if math.isfinite(far) else math.inf
    return DepthOfField(near_m=near, far_m=far, total_m=total,
                        hyperfocal_m=hyper, focus_m=focus)


def safe_shutter_seconds(focal_mm: float, sensor="full_frame",
                         stabilization_stops: float = 0.0) -> float:
    """Reciprocal-rule hand-holding limit: 1/(equivalent focal length).

    Image stabilization of *stabilization_stops* stops stretches the
    allowed time by 2**stops.
    """
    equiv = equivalent_focal_length(focal_mm, sensor)
    return (1.0 / equiv) * 2.0 ** float(stabilization_stops)


# --------------------------------------------------------------------- CLI

def _fmt_distance(metres: float) -> str:
    return "inf" if math.isinf(metres) else f"{metres:.3f} m"


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="cameraexposurekit",
        description="Photography exposure calculator (EV, ND, depth of field, FOV).")
    parser.add_argument("--version", action="version",
                        version=f"cameraexposurekit {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("ev", help="exposure value of aperture/shutter/ISO")
    p.add_argument("--aperture", required=True)
    p.add_argument("--shutter", required=True)
    p.add_argument("--iso", type=float, default=100)

    p = sub.add_parser("equiv", help="equivalent exposure combinations")
    p.add_argument("--aperture", required=True)
    p.add_argument("--shutter", required=True)
    p.add_argument("--iso", type=float, default=100)
    p.add_argument("--isos", help="comma-separated ISOs, e.g. 100,400,1600")

    p = sub.add_parser("nd", help="ND filter conversion / compensated shutter")
    p.add_argument("filter", help="e.g. ND64, ND1000, ND0.9")
    p.add_argument("--shutter", help="base shutter to compensate")

    p = sub.add_parser("dof", help="depth of field and hyperfocal distance")
    p.add_argument("--focal", type=float, required=True, help="focal length mm")
    p.add_argument("--aperture", required=True)
    p.add_argument("--focus", type=float, required=True, help="focus distance m")
    p.add_argument("--sensor", default="full_frame")

    p = sub.add_parser("fov", help="angle of view and equivalent focal length")
    p.add_argument("--focal", type=float, required=True)
    p.add_argument("--sensor", default="full_frame")

    p = sub.add_parser("safe", help="hand-holding safe shutter speed")
    p.add_argument("--focal", type=float, required=True)
    p.add_argument("--sensor", default="full_frame")
    p.add_argument("--stabilization", type=float, default=0.0,
                   help="image stabilization in stops")

    args = parser.parse_args(argv)
    try:
        if args.command == "ev":
            n, t = parse_aperture(args.aperture), parse_shutter(args.shutter)
            print(f"EV100 = {ev100(n, t):.2f}")
            print(f"EV at ISO {args.iso:g} = {exposure_value(n, t, args.iso):.2f}")
        elif args.command == "equiv":
            n, t = parse_aperture(args.aperture), parse_shutter(args.shutter)
            isos = ([float(x) for x in args.isos.split(",") if x.strip()]
                    if args.isos else None)
            for row in equivalent_exposures(n, t, args.iso, isos=isos):
                print(f"ISO {row['iso']:g}  {format_aperture(row['aperture']):>7}  "
                      f"{format_shutter(row['shutter_seconds'])}")
        elif args.command == "nd":
            stops = parse_nd(args.filter)
            print(f"{args.filter}: {stops:.2f} stops, "
                  f"factor {nd_factor_from_stops(stops):.1f}, "
                  f"density {nd_stops_to_density(stops):.2f}")
            if args.shutter:
                t = apply_nd(parse_shutter(args.shutter), stops)
                print(f"compensated shutter: {format_shutter(t)} ({t:.3f}s)")
        elif args.command == "dof":
            result = depth_of_field(args.focal, parse_aperture(args.aperture),
                                    args.focus, args.sensor)
            print(f"hyperfocal: {_fmt_distance(result.hyperfocal_m)}")
            print(f"near limit: {_fmt_distance(result.near_m)}")
            print(f"far limit:  {_fmt_distance(result.far_m)}")
            print(f"total DOF:  {_fmt_distance(result.total_m)}")
        elif args.command == "fov":
            print(f"crop factor: {crop_factor(args.sensor):.2f}x")
            print(f"equivalent focal: "
                  f"{equivalent_focal_length(args.focal, args.sensor):.1f} mm")
            for orient in ("diagonal", "horizontal", "vertical"):
                print(f"{orient} angle of view: "
                      f"{angle_of_view(args.focal, args.sensor, orient):.1f} deg")
        elif args.command == "safe":
            t = safe_shutter_seconds(args.focal, args.sensor, args.stabilization)
            print(f"safe shutter: {format_shutter(t)} ({t:.4f}s)")
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
