import io
import math
import os
import sys
import unittest
from contextlib import redirect_stderr, redirect_stdout

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import cameraexposurekit as cek


class ParseFormatTests(unittest.TestCase):
    def test_parse_aperture_forms(self):
        self.assertEqual(cek.parse_aperture("f/2.8"), 2.8)
        self.assertEqual(cek.parse_aperture("F8"), 8.0)
        self.assertEqual(cek.parse_aperture(5.6), 5.6)

    def test_parse_aperture_invalid(self):
        with self.assertRaises(ValueError):
            cek.parse_aperture("wide open")
        with self.assertRaises(ValueError):
            cek.parse_aperture(0)

    def test_parse_shutter_fraction(self):
        self.assertAlmostEqual(cek.parse_shutter("1/125"), 0.008)
        self.assertAlmostEqual(cek.parse_shutter("1/60s"), 1 / 60)

    def test_parse_shutter_seconds_and_minutes(self):
        self.assertEqual(cek.parse_shutter("2s"), 2.0)
        self.assertEqual(cek.parse_shutter('30"'), 30.0)
        self.assertEqual(cek.parse_shutter("1m30s"), 90.0)
        self.assertAlmostEqual(cek.parse_shutter("0.5"), 0.5)

    def test_parse_shutter_invalid(self):
        with self.assertRaises(ValueError):
            cek.parse_shutter("bulb")
        with self.assertRaises(ValueError):
            cek.parse_shutter(-1)

    def test_format_shutter(self):
        self.assertEqual(cek.format_shutter(1 / 125), "1/125")
        self.assertEqual(cek.format_shutter(2.0), "2s")
        self.assertEqual(cek.format_shutter(0.5), "1/2")

    def test_format_aperture(self):
        self.assertEqual(cek.format_aperture(2.8), "f/2.8")
        self.assertEqual(cek.format_aperture(8), "f/8")


class ExposureValueTests(unittest.TestCase):
    def test_sunny16(self):
        # f/16 at 1/100 s, ISO 100 is the classic sunny-day EV ~14.6.
        self.assertAlmostEqual(cek.ev100(16, 1 / 100), 14.64, places=2)

    def test_ev100_known_pair(self):
        self.assertAlmostEqual(cek.ev100(8, 1 / 125), 12.97, places=2)

    def test_iso_shifts_ev(self):
        base = cek.exposure_value(8, 1 / 125, 100)
        self.assertAlmostEqual(cek.exposure_value(8, 1 / 125, 400), base - 2)
        self.assertAlmostEqual(cek.exposure_value(8, 1 / 125, 50), base + 1)

    def test_one_stop_aperture(self):
        self.assertAlmostEqual(
            cek.ev100(4, 1 / 125) - cek.ev100(2.8284271247461903, 1 / 125), 1.0)

    def test_shutter_for_ev_roundtrip(self):
        t = cek.shutter_for_ev(12.97, 8, 100)
        self.assertAlmostEqual(cek.exposure_value(8, t, 100), 12.97, places=6)

    def test_aperture_for_ev_roundtrip(self):
        n = cek.aperture_for_ev(10, 1 / 250, 400)
        self.assertAlmostEqual(cek.exposure_value(n, 1 / 250, 400), 10, places=6)

    def test_iso_for_ev_roundtrip(self):
        iso = cek.iso_for_ev(9, 2.8, 1 / 60)
        self.assertAlmostEqual(cek.exposure_value(2.8, 1 / 60, iso), 9, places=6)

    def test_stops_between(self):
        self.assertEqual(cek.stops_between(100, 400), 2.0)
        self.assertEqual(cek.stops_between(1 / 60, 1 / 240), -2.0)

    def test_invalid_inputs_raise(self):
        with self.assertRaises(ValueError):
            cek.ev100(0, 1 / 125)
        with self.assertRaises(ValueError):
            cek.exposure_value(8, 1 / 125, 0)


class EquivalentExposureTests(unittest.TestCase):
    def test_all_rows_same_exposure(self):
        rows = cek.equivalent_exposures(8, 1 / 125, 100)
        evs = {round(cek.exposure_value(r["aperture"], r["shutter_seconds"],
                                        r["iso"]), 9) for r in rows}
        self.assertEqual(len(evs), 1)

    def test_known_equivalent(self):
        rows = cek.equivalent_exposures(8, 1 / 125, 100, apertures=[4.0])
        self.assertAlmostEqual(rows[0]["shutter_seconds"], 1 / 500)

    def test_multi_iso(self):
        rows = cek.equivalent_exposures(8, 1 / 125, 100, apertures=[8.0],
                                        isos=[100, 400])
        self.assertAlmostEqual(rows[1]["shutter_seconds"], 1 / 500)

    def test_nearest_standard_values(self):
        self.assertEqual(cek.nearest_standard_shutter(1 / 130), 1 / 125)
        self.assertEqual(cek.nearest_standard_aperture(3.0), 2.8)


class NdFilterTests(unittest.TestCase):
    def test_factor_to_stops(self):
        self.assertEqual(cek.nd_stops_from_factor(64), 6.0)
        self.assertAlmostEqual(cek.nd_stops_from_factor(1000), 9.97, places=2)

    def test_stops_to_factor(self):
        self.assertEqual(cek.nd_factor_from_stops(10), 1024.0)

    def test_density_conversions(self):
        self.assertAlmostEqual(cek.nd_density_to_stops(0.9), 2.99, places=2)
        self.assertAlmostEqual(cek.nd_stops_to_density(10), 3.01, places=2)
        self.assertAlmostEqual(
            cek.nd_stops_to_density(cek.nd_density_to_stops(1.8)), 1.8)

    def test_parse_nd(self):
        self.assertEqual(cek.parse_nd("ND64"), 6.0)
        self.assertAlmostEqual(cek.parse_nd("ND0.9"), 2.99, places=2)
        self.assertAlmostEqual(cek.parse_nd("nd1000"), 9.97, places=2)
        with self.assertRaises(ValueError):
            cek.parse_nd("polarizer")

    def test_apply_nd(self):
        self.assertEqual(cek.apply_nd(1 / 125, 10), 8.192)
        self.assertAlmostEqual(cek.apply_nd(0.5, 3), 4.0)


class SensorOpticsTests(unittest.TestCase):
    def test_crop_factors(self):
        self.assertAlmostEqual(cek.crop_factor("full_frame"), 1.0)
        self.assertAlmostEqual(cek.crop_factor("aps_c"), 1.53, places=2)
        self.assertAlmostEqual(cek.crop_factor("m43"), 2.0, places=2)
        self.assertAlmostEqual(cek.crop_factor("aps_c_canon"), 1.61, places=2)

    def test_sensor_aliases_and_unknown(self):
        self.assertIs(cek.get_sensor("ff"), cek.SENSORS["full_frame"])
        self.assertIs(cek.get_sensor("DX"), cek.SENSORS["aps_c"])
        with self.assertRaises(ValueError):
            cek.get_sensor("large_format_8x10")

    def test_equivalent_focal_length(self):
        self.assertAlmostEqual(cek.equivalent_focal_length(25, "m43"), 50, places=0)
        self.assertAlmostEqual(
            cek.equivalent_focal_length(35, "aps_c"), 53.7, places=1)

    def test_angle_of_view_50mm(self):
        self.assertAlmostEqual(cek.angle_of_view(50), 46.8, places=1)
        self.assertAlmostEqual(
            cek.angle_of_view(50, orientation="horizontal"), 39.6, places=1)
        self.assertAlmostEqual(
            cek.angle_of_view(50, orientation="vertical"), 27.0, places=1)

    def test_angle_of_view_wide_vs_tele(self):
        self.assertGreater(cek.angle_of_view(16), 100)
        self.assertLess(cek.angle_of_view(200), 13)
        with self.assertRaises(ValueError):
            cek.angle_of_view(50, orientation="sideways")

    def test_circle_of_confusion(self):
        self.assertEqual(cek.circle_of_confusion("full_frame"), 0.029)
        self.assertLess(cek.circle_of_confusion("m43"),
                        cek.circle_of_confusion("full_frame"))


class DepthOfFieldTests(unittest.TestCase):
    def test_hyperfocal_known_value(self):
        # 50 mm at f/8 on full frame: ~10.83 m.
        self.assertAlmostEqual(cek.hyperfocal_distance(50, 8), 10.83, places=2)

    def test_hyperfocal_smaller_sensor_longer(self):
        self.assertGreater(cek.hyperfocal_distance(50, 8, "m43"),
                           cek.hyperfocal_distance(50, 8, "full_frame"))

    def test_depth_of_field_limits(self):
        result = cek.depth_of_field(50, 2.8, 3.0)
        self.assertAlmostEqual(result.near_m, 2.738, places=3)
        self.assertAlmostEqual(result.far_m, 3.318, places=3)
        self.assertAlmostEqual(result.total_m, 0.580, places=3)

    def test_focus_at_hyperfocal_far_is_infinity(self):
        hyper = cek.hyperfocal_distance(24, 11)
        result = cek.depth_of_field(24, 11, hyper)
        self.assertTrue(math.isinf(result.far_m))
        self.assertAlmostEqual(result.near_m, hyper / 2, delta=0.05)

    def test_stopping_down_widens_dof(self):
        wide = cek.depth_of_field(50, 1.8, 3.0).total_m
        narrow = cek.depth_of_field(50, 11, 3.0).total_m
        self.assertGreater(narrow, wide)

    def test_focus_too_close_raises(self):
        with self.assertRaises(ValueError):
            cek.depth_of_field(50, 2.8, 0.04)


class SafeShutterTests(unittest.TestCase):
    def test_reciprocal_rule_full_frame(self):
        self.assertAlmostEqual(cek.safe_shutter_seconds(50), 1 / 50)

    def test_crop_tightens_limit(self):
        self.assertAlmostEqual(cek.safe_shutter_seconds(50, "m43"), 1 / 100,
                               places=3)

    def test_stabilization_relaxes_limit(self):
        self.assertAlmostEqual(
            cek.safe_shutter_seconds(50, stabilization_stops=3), 8 / 50)


class CliTests(unittest.TestCase):
    def run_cli(self, argv):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = cek.main(argv)
        return code, out.getvalue(), err.getvalue()

    def test_cli_ev(self):
        code, out, _ = self.run_cli(
            ["ev", "--aperture", "f/8", "--shutter", "1/125"])
        self.assertEqual(code, 0)
        self.assertIn("EV100 = 12.97", out)

    def test_cli_equiv(self):
        code, out, _ = self.run_cli(
            ["equiv", "--aperture", "8", "--shutter", "1/125"])
        self.assertEqual(code, 0)
        self.assertIn("f/4", out)
        self.assertIn("1/500", out)

    def test_cli_nd(self):
        code, out, _ = self.run_cli(["nd", "ND1000", "--shutter", "1/125"])
        self.assertEqual(code, 0)
        self.assertIn("9.97 stops", out)
        self.assertIn("8s", out)

    def test_cli_dof_and_fov_and_safe(self):
        code, out, _ = self.run_cli(
            ["dof", "--focal", "50", "--aperture", "2.8", "--focus", "3"])
        self.assertEqual(code, 0)
        self.assertIn("near limit: 2.738 m", out)
        code, out, _ = self.run_cli(["fov", "--focal", "25", "--sensor", "m43"])
        self.assertEqual(code, 0)
        self.assertIn("equivalent focal: 50.0 mm", out)
        code, out, _ = self.run_cli(["safe", "--focal", "50"])
        self.assertEqual(code, 0)
        self.assertIn("1/50", out)

    def test_cli_error_returns_2(self):
        code, _, err = self.run_cli(["nd", "polarizer"])
        self.assertEqual(code, 2)
        self.assertIn("error:", err)


if __name__ == "__main__":
    unittest.main()
