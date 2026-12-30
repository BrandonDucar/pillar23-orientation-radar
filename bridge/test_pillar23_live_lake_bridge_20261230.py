"""Unit tests for pillar23_live_lake_bridge_20261230.py (meshes into Thread C's Pillar 23)."""

import json
import unittest
from pathlib import Path

from pillar23_live_lake_bridge_20261230 import (
    probe_provider_key_booleans,
    run_live_lake_bridge,
)
from thread_c_preflight_gate import r01_scan_leaks


def _mock_http_healthy(url: str, timeout: float):
    if "8092" in url:
        return 200, json.dumps({
            "ok": True,
            "version": "1.7.1-bead-master-wired",
            "bead_count": 329,
            "emergency_stop_active": False,
            "authority_granted": False,
        })
    if "8095" in url:
        return 200, json.dumps({"status": "ok"})
    return 200, "# dreamnet.ink llms.txt\n"


class TestPillar23LiveLakeBridge(unittest.TestCase):
    def test_01_live_mesh_ranks_brandon1_v181_top_and_flags_numpy_overpolish(self):
        rep = run_live_lake_bridge(
            bead_bus_url="http://mock-bus:8092/healthz",
            loyal_url="http://mock-loyal:8095/health",
            site_url="https://dreamnet.ink/llms.txt",
            http_get=_mock_http_healthy,
            numpy_check=lambda: False,
            environ={},
        )
        top = rep["top_bottlenecks"][0]
        self.assertEqual(top["node_id"], "brandon1_v181_cutover")
        self.assertEqual(top["unlock_fanout"], 5)
        self.assertEqual(top["status"], "BUILT-UNWIRED")
        self.assertEqual(rep["probes"]["provider_keys"]["set_count"], 0)
        codes = {a["code"] for a in rep["tunnel_vision_alerts"]}
        self.assertIn("HOST_BLOCKED_OVERPOLISH", codes)

    def test_02_auto_downgrades_brandon1_cutover_when_v18x_live(self):
        def _v181_http(url: str, timeout: float):
            if "8092" in url:
                return 200, json.dumps({"ok": True, "version": "1.8.1-expiry", "bead_count": 340})
            return _mock_http_healthy(url, timeout)

        rep = run_live_lake_bridge(
            bead_bus_url="http://mock-bus:8092/healthz",
            loyal_url="http://mock-loyal:8095/health",
            http_get=_v181_http,
            numpy_check=lambda: True,
            environ={"GEMINI_API_KEY": "dummy-not-printed"},
        )
        node_ids = {r["node_id"] for r in rep["top_bottlenecks"]}
        self.assertNotIn("brandon1_v181_cutover", node_ids)
        self.assertNotIn("verity_host_numpy", node_ids)
        self.assertEqual(rep["top_bottlenecks"][0]["node_id"], "d_drive_smb_mount")
        self.assertEqual(rep["tunnel_vision_alerts"], [])

    def test_03_unreachable_bus_downgrades_to_wired_unproven_and_alerts(self):
        def _down_http(url: str, timeout: float):
            return 0, "PROBE_ERROR:URLError"

        rep = run_live_lake_bridge(
            bead_bus_url="http://mock-bus:8092/healthz",
            loyal_url="http://mock-loyal:8095/health",
            http_get=_down_http,
            numpy_check=lambda: False,
            environ={},
        )
        self.assertEqual(rep["probes"]["bead_bus"]["status"] if "status" in rep["probes"]["bead_bus"] else rep["probes"]["bead_bus"]["live_bus_status"], "WIRED-UNPROVEN")
        codes = {a["code"] for a in rep["tunnel_vision_alerts"]}
        self.assertIn("BEAD_BUS_PROBE_DOWN", codes)

    def test_04_provider_keys_booleans_only_never_expose_secret_values(self):
        secret_sentinel = "SUPER_SECRET_SENTINEL_XYZ_987"
        res = probe_provider_key_booleans({"GEMINI_API_KEY": secret_sentinel})
        self.assertEqual(res["set_count"], 1)
        self.assertTrue(res["booleans"]["GEMINI_API_KEY"])
        self.assertNotIn(secret_sentinel, json.dumps(res))

    def test_05_bridge_source_passes_r01_leak_scan_and_autonomy_is_auto_safe(self):
        src = Path(__file__).with_name("pillar23_live_lake_bridge_20261230.py").read_text(encoding="utf-8")
        self.assertEqual(r01_scan_leaks(src), [])
        rep = run_live_lake_bridge(
            bead_bus_url="http://mock-bus:8092/healthz",
            loyal_url="http://mock-loyal:8095/health",
            http_get=_mock_http_healthy,
            numpy_check=lambda: False,
            environ={},
        )
        self.assertEqual(rep["autonomy_gate"]["classification"], "AUTO_SAFE")
        self.assertFalse(rep["autonomy_gate"]["requires_human"])


if __name__ == "__main__":
    unittest.main()
