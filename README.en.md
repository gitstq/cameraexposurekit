# CameraExposureKit

A zero-dependency Python 3 photography exposure calculator: exposure value (EV), equivalent aperture/shutter/ISO combinations, ND filter stop conversions, depth of field (circle of confusion, hyperfocal distance, near/far limits), angle of view and crop factors, and safe hand-holding shutter speeds. Includes a CLI.

[简体中文](README.md) · [繁體中文](README.zh-TW.md)

## Installation

No third-party packages; Python ≥ 3.8. Clone and run from the repo directory, or copy `cameraexposurekit.py` into your project:

```bash
git clone <repo-url>
cd cameraexposurekit
python3 -m cameraexposurekit --help
```

## Usage (CLI)

```bash
# Exposure value
python3 -m cameraexposurekit ev --aperture f/8 --shutter 1/125 --iso 100
# EV100 = 12.97
# EV at ISO 100 = 12.97

# Equivalent exposures (shutter for each aperture at the same exposure)
python3 -m cameraexposurekit equiv --aperture 8 --shutter 1/125 --isos 100,400

# ND filter conversion and compensated shutter (ND1000 ≈ 9.97 stops)
python3 -m cameraexposurekit nd ND1000 --shutter 1/125
# ND1000: 9.97 stops, factor 1000.0, density 3.00
# compensated shutter: 8s (8.000s)

# Depth of field and hyperfocal distance
python3 -m cameraexposurekit dof --focal 50 --aperture 2.8 --focus 3
# hyperfocal: 30.838 m
# near limit: 2.738 m
# far limit:  3.318 m
# total DOF:  0.580 m

# Angle of view and equivalent focal length
# (sensors: full_frame / aps_c / aps_c_canon / m43 / medium_format / one_inch)
python3 -m cameraexposurekit fov --focal 25 --sensor m43

# Safe shutter speed (reciprocal rule, with stabilization stops)
python3 -m cameraexposurekit safe --focal 50 --sensor aps_c --stabilization 3
```

Shutter input accepts `1/125`, `2s`, `30"`, `1m30s`; apertures accept `2.8`, `f/2.8`, `F8`; ND filters accept factor notation `ND64`/`ND1000` and optical-density notation `ND0.9`/`ND3.0`.

## Example (library)

```python
import cameraexposurekit as cek

cek.ev100(16, 1/100)                      # 14.64 — the sunny-16 rule
cek.exposure_value(8, 1/125, iso=400)     # 10.97
cek.shutter_for_ev(12, aperture=5.6)      # shutter seconds for a target EV
cek.equivalent_exposures(8, 1/125)        # list of equivalent combinations
cek.parse_nd("ND1000")                    # 9.97 stops
cek.apply_nd(1/125, 10)                   # 8.192 seconds
cek.hyperfocal_distance(50, 8)            # 10.83 m (full frame)
dof = cek.depth_of_field(50, 2.8, 3.0)    # near/far/total/hyperfocal in m
cek.angle_of_view(50)                     # 46.8 degrees (diagonal)
cek.equivalent_focal_length(25, "m43")    # 50.0 mm
cek.safe_shutter_seconds(50, "aps_c")     # about 1/77 s
```

## API

| Function | Description |
|---|---|
| `parse_aperture(text)` / `parse_shutter(text)` | Parse aperture / shutter notation |
| `format_aperture(n)` / `format_shutter(seconds)` | Format as `f/2.8` / `1/125` |
| `ev100(aperture, shutter)` | ISO-100 exposure value `log2(N²/t)` |
| `exposure_value(aperture, shutter, iso=100)` | Scene EV the combination exposes for |
| `shutter_for_ev(ev, aperture, iso)` / `aperture_for_ev(...)` / `iso_for_ev(...)` | Solve one leg of the triangle from a target EV |
| `equivalent_exposures(aperture, shutter, iso, apertures, isos)` | Equivalent combination list |
| `nd_stops_from_factor` / `nd_factor_from_stops` | ND factor ↔ stops |
| `nd_density_to_stops` / `nd_stops_to_density` | Optical density ↔ stops |
| `parse_nd(text)` / `apply_nd(shutter, stops)` | Parse ND rating / compensate shutter |
| `crop_factor(sensor)` / `circle_of_confusion(sensor)` | Crop factor / CoC in mm |
| `equivalent_focal_length(focal, sensor)` | Full-frame-equivalent focal length |
| `angle_of_view(focal, sensor, orientation)` | Degrees; diagonal/horizontal/vertical |
| `hyperfocal_distance(focal, aperture, sensor)` | Hyperfocal distance in metres |
| `depth_of_field(focal, aperture, focus_m, sensor)` | Near/far limits in metres (far may be inf) |
| `safe_shutter_seconds(focal, sensor, stabilization_stops)` | Safe shutter in seconds |
| `nearest_standard_shutter` / `nearest_standard_aperture` | Snap to standard stops |

Sensor table `SENSORS`: `full_frame` (36×24), `aps_c` (23.5×15.6), `aps_c_canon` (22.3×14.9), `m43` (17.3×13), `medium_format` (43.8×32.9), `one_inch` (13.2×8.8); aliases such as `ff`, `dx`, `mft` work too.

## Tests

```bash
python3 -m unittest discover -s tests -v
```

## License

MIT
