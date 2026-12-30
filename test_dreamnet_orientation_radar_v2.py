import unittest

from dreamnet_orientation_radar_v2 import (
    classify_action_boundary,
    detect_tunnel_vision_alerts,
    make_default_dreamnet_inventory,
    rank_bottleneck_unlocks,
)


class TestDreamNetOrientationRadarV2(unittest.TestCase):
    def test_01_critical_path_leverage_ranking_matches_dreamnet_topology(self):
        inv = make_default_dreamnet_inventory()
        ranked = rank_bottleneck_unlocks(inv)
        roots = [r for r in ranked if r["is_root_blocker"]]
        self.assertEqual(
            [(r["node_id"], r["unlock_fanout"]) for r in roots],
            [
                ("brandon1_v181_cutover", 5),
                ("d_drive_smb_mount", 3),
                ("phi4_11434_port", 2),
                ("verity_host_numpy", 1),
            ],
        )

    def test_02_dag_rejects_cycles_and_unknown_dependencies_fail_closed(self):
        cyclic = [
            {"node_id": "a", "status": "BUILT-UNWIRED", "gate_owner": "AGENT", "depends_on": ["b"]},
            {"node_id": "b", "status": "BUILT-UNWIRED", "gate_owner": "AGENT", "depends_on": ["a"]},
        ]
        with self.assertRaises(ValueError):
            rank_bottleneck_unlocks(cyclic)

        missing = [{"node_id": "a", "status": "BUILT-UNWIRED", "gate_owner": "AGENT", "depends_on": ["ghost"]}]
        with self.assertRaises(ValueError):
            rank_bottleneck_unlocks(missing)

    def test_03_detects_storage_misrouting_and_host_blocked_overpolish(self):
        telemetry = {
            "storage": {"target": "dropbox", "artifact_bytes": 12_000_000, "is_media": True, "dropbox_fill_pct": 74.0, "bulk_tier_fill_pct": 0.27},
            "workstreams": [{"id": "hoffman_eval", "consecutive_agent_cycles": 4, "upstream_gate_owner": "VERITY_HOST"}],
        }
        codes = {a["code"] for a in detect_tunnel_vision_alerts(telemetry)}
        self.assertIn("MISROUTED_STORAGE_CULVERT", codes)
        self.assertIn("HOST_BLOCKED_OVERPOLISH", codes)

    def test_04_detects_ttl_cliff_burn_inversion_and_unverified_handoff(self):
        telemetry = {
            "beads": [{"id": "BEAD-77", "state": "UNDER_AUDIT", "ttl_remaining_hours": 2.5}],
            "dispatch": {"selected_tier": "openrouter_paid", "healthy_free_or_local_available": True, "max_spend_usd": 0.0},
            "handoff": {"claimed_complete": True, "sha256_verified": False, "leak_hits": 1},
        }
        codes = {a["code"] for a in detect_tunnel_vision_alerts(telemetry)}
        self.assertEqual(codes, {"TTL_CLIFF_IMMINENT", "BURN_ORDER_INVERSION", "UNVERIFIED_HANDOFF"})

    def test_05_clean_telemetry_emits_zero_tunnel_vision_alerts(self):
        clean = {
            "storage": {"target": "gdrive-vault", "artifact_bytes": 50_000_000, "bulk_tier_fill_pct": 0.27},
            "workstreams": [{"id": "local_lab", "consecutive_agent_cycles": 1, "upstream_gate_owner": "AGENT"}],
            "beads": [{"id": "BEAD-88", "state": "UNDER_AUDIT", "ttl_remaining_hours": 18.0}],
            "dispatch": {"selected_tier": "nim_free", "healthy_free_or_local_available": True, "max_spend_usd": 0.0},
            "handoff": {"claimed_complete": True, "sha256_verified": True, "leak_hits": 0},
        }
        self.assertEqual(detect_tunnel_vision_alerts(clean), [])

    def test_06_autonomy_classifier_separates_auto_safe_vs_human_gated(self):
        for act in ("local_build", "unit_test", "primary_research", "staged_diff"):
            res = classify_action_boundary(act)
            self.assertEqual(res["classification"], "AUTO_SAFE")
            self.assertFalse(res["requires_human"])
        for act in ("live_deploy", "git_push", "paid_spend", "external_post", "host_port_edit"):
            res = classify_action_boundary(act)
            self.assertEqual(res["classification"], "HUMAN_GATED")
            self.assertTrue(res["requires_human"])

    def test_07_unknown_action_fails_closed_as_human_gated(self):
        res = classify_action_boundary("experimental_cluster_nuke")
        self.assertEqual(res["classification"], "HUMAN_GATED")
        self.assertTrue(res["requires_human"])
        self.assertEqual(res["reason"], "FAIL_CLOSED_UNKNOWN_ACTION")

    def test_08_p3_nan_and_inf_telemetry_fails_closed_with_ttl_and_numeric_alerts(self):
        bad_telemetry = {
            "beads": [{"id": "BEAD-NAN", "state": "UNDER_AUDIT", "ttl_remaining_hours": float("nan")}],
            "dispatch": {"selected_tier": "openrouter_paid", "healthy_free_or_local_available": False, "max_spend_usd": float("inf")},
        }
        codes = {a["code"] for a in detect_tunnel_vision_alerts(bad_telemetry)}
        self.assertIn("NON_FINITE_TELEMETRY_ERROR", codes)
        self.assertIn("TTL_CLIFF_IMMINENT", codes)
        self.assertIn("BURN_ORDER_INVERSION", codes)


if __name__ == "__main__":
    unittest.main()
