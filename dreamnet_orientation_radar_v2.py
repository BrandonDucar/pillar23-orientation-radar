"""
Pillar 23 v2: DreamNet Anti-Tunnel-Vision Orientation & Critical-Path Bottleneck Radar.
Hardened against Thread D G3w P3 (MEDIUM): finite-float enforcement on all numeric telemetry.
Pure Python standard library only ($0.00, zero external dependencies).
"""

import math
from collections import deque
from typing import Dict, List, Set, Tuple


VALID_STATUSES = {"WIRED-AND-PROVEN", "WIRED-UNPROVEN", "BUILT-UNWIRED", "ABSENT"}
VALID_GATE_OWNERS = {"AGENT", "VERITY_HOST", "BRANDON_HOST"}


def _finite_number(val: object, field: str, alerts: List[Dict[str, str]]) -> Tuple[bool, float]:
    """Fail-closed numeric guard: flags NaN, Inf, bool, or unparseable telemetry explicitly."""
    if isinstance(val, bool):
        alerts.append({"code": "NON_FINITE_TELEMETRY_ERROR", "target": field, "action": "REJECT_BOOL_IN_NUMERIC_FIELD"})
        return False, 0.0
    try:
        num = float(val)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        alerts.append({"code": "NON_FINITE_TELEMETRY_ERROR", "target": field, "action": "REJECT_NON_NUMERIC_TELEMETRY"})
        return False, 0.0
    if not math.isfinite(num):
        alerts.append({"code": "NON_FINITE_TELEMETRY_ERROR", "target": field, "action": "REJECT_NAN_OR_INF_TELEMETRY"})
        return False, 0.0
    return True, num


def make_default_dreamnet_inventory() -> List[Dict[str, object]]:
    """Grounded Dec 30 DreamNet wiring inventory separating proven local builds from host gates."""
    return [
        # Root host blockers
        {"node_id": "brandon1_v181_cutover", "status": "BUILT-UNWIRED", "gate_owner": "BRANDON_HOST", "depends_on": []},
        {"node_id": "d_drive_smb_mount", "status": "BUILT-UNWIRED", "gate_owner": "BRANDON_HOST", "depends_on": []},
        {"node_id": "phi4_11434_port", "status": "BUILT-UNWIRED", "gate_owner": "BRANDON_HOST", "depends_on": []},
        {"node_id": "verity_host_numpy", "status": "ABSENT", "gate_owner": "VERITY_HOST", "depends_on": []},
        # Built-but-unwired downstream work gated by brandon1_v181_cutover (5 downstream nodes)
        {"node_id": "v182_expiry_economy", "status": "BUILT-UNWIRED", "gate_owner": "AGENT", "depends_on": ["brandon1_v181_cutover"]},
        {"node_id": "offbox_chain_anchor", "status": "BUILT-UNWIRED", "gate_owner": "AGENT", "depends_on": ["brandon1_v181_cutover"]},
        {"node_id": "instinct_lane_live", "status": "BUILT-UNWIRED", "gate_owner": "AGENT", "depends_on": ["brandon1_v181_cutover"]},
        {"node_id": "pass_closed_ledger_proof", "status": "BUILT-UNWIRED", "gate_owner": "AGENT", "depends_on": ["v182_expiry_economy", "offbox_chain_anchor"]},
        {"node_id": "dreamnet_v2_verify_live", "status": "BUILT-UNWIRED", "gate_owner": "BRANDON_HOST", "depends_on": ["pass_closed_ledger_proof"]},
        # Built-but-unwired downstream work gated by d_drive_smb_mount (3 downstream nodes)
        {"node_id": "nuc_encrypted_replica", "status": "BUILT-UNWIRED", "gate_owner": "BRANDON_HOST", "depends_on": ["d_drive_smb_mount"]},
        {"node_id": "cold_restore_drill", "status": "BUILT-UNWIRED", "gate_owner": "BRANDON_HOST", "depends_on": ["nuc_encrypted_replica"]},
        {"node_id": "zero_dropbox_media_archive", "status": "BUILT-UNWIRED", "gate_owner": "AGENT", "depends_on": ["d_drive_smb_mount"]},
        # Built-but-unwired downstream work gated by phi4_11434_port (2 downstream nodes)
        {"node_id": "loyal_phi4_dual_judge", "status": "BUILT-UNWIRED", "gate_owner": "AGENT", "depends_on": ["phi4_11434_port"]},
        {"node_id": "founding_jury_calibration", "status": "BUILT-UNWIRED", "gate_owner": "VERITY_HOST", "depends_on": ["loyal_phi4_dual_judge"]},
        # Built-but-unwired downstream work gated by verity_host_numpy (1 downstream node)
        {"node_id": "hoffman1993_frontieror_gate", "status": "BUILT-UNWIRED", "gate_owner": "VERITY_HOST", "depends_on": ["verity_host_numpy"]},
        # Local proven artifacts
        {"node_id": "pillar20_offline_verify_html", "status": "WIRED-AND-PROVEN", "gate_owner": "AGENT", "depends_on": []},
        {"node_id": "pillar21_hydrology_gitriver_v2", "status": "WIRED-AND-PROVEN", "gate_owner": "AGENT", "depends_on": []},
        {"node_id": "pillar22_preflight_gate", "status": "WIRED-AND-PROVEN", "gate_owner": "AGENT", "depends_on": []},
    ]


def _validate_dag(inventory: List[Dict[str, object]]) -> Tuple[Dict[str, Dict[str, object]], Dict[str, List[str]]]:
    nodes: Dict[str, Dict[str, object]] = {}
    for item in inventory:
        nid = str(item["node_id"])
        if nid in nodes:
            raise ValueError(f"DUPLICATE_NODE:{nid}")
        if item["status"] not in VALID_STATUSES:
            raise ValueError(f"INVALID_STATUS:{item['status']}")
        if item["gate_owner"] not in VALID_GATE_OWNERS:
            raise ValueError(f"INVALID_GATE_OWNER:{item['gate_owner']}")
        nodes[nid] = item

    rev_adj: Dict[str, List[str]] = {nid: [] for nid in nodes}
    for nid, item in nodes.items():
        for dep in item.get("depends_on", []):
            if dep not in nodes:
                raise ValueError(f"UNKNOWN_DEPENDENCY:{nid}->{dep}")
            rev_adj[dep].append(nid)

    color: Dict[str, int] = {nid: 0 for nid in nodes}

    def dfs(u: str) -> None:
        color[u] = 1
        for v in rev_adj[u]:
            if color[v] == 1:
                raise ValueError(f"CYCLE_DETECTED:{u}->{v}")
            if color[v] == 0:
                dfs(v)
        color[u] = 2

    for nid in nodes:
        if color[nid] == 0:
            dfs(nid)
    return nodes, rev_adj


def rank_bottleneck_unlocks(inventory: List[Dict[str, object]]) -> List[Dict[str, object]]:
    """Computes exact transitive downstream unlock count for every unresolved node."""
    nodes, rev_adj = _validate_dag(inventory)
    ranked: List[Dict[str, object]] = []

    for nid, item in nodes.items():
        if item["status"] == "WIRED-AND-PROVEN":
            continue
        seen: Set[str] = set()
        q = deque(rev_adj[nid])
        while q:
            cur = q.popleft()
            if cur in seen:
                continue
            seen.add(cur)
            for nxt in rev_adj[cur]:
                if nxt not in seen:
                    q.append(nxt)
        unresolved_unlocked = sorted(x for x in seen if nodes[x]["status"] != "WIRED-AND-PROVEN")
        is_root_blocker = len(item.get("depends_on", [])) == 0
        ranked.append({
            "node_id": nid,
            "status": item["status"],
            "gate_owner": item["gate_owner"],
            "is_root_blocker": is_root_blocker,
            "unlock_fanout": len(unresolved_unlocked),
            "unlocked_nodes": unresolved_unlocked,
        })

    ranked.sort(key=lambda r: (-int(r["unlock_fanout"]), -int(bool(r["is_root_blocker"])), str(r["node_id"])))
    return ranked


def detect_tunnel_vision_alerts(telemetry: Dict[str, object]) -> List[Dict[str, str]]:
    """P3 Hardened: Catches 5 operational anti-patterns and fails closed on NaN/Inf numeric telemetry."""
    alerts: List[Dict[str, str]] = []

    # 1. Storage Misrouting
    storage = telemetry.get("storage", {})
    if storage.get("target") == "dropbox":
        ok_b, art_bytes = _finite_number(storage.get("artifact_bytes", 0), "storage.artifact_bytes", alerts)
        ok_d, dbx_pct = _finite_number(storage.get("dropbox_fill_pct", 0.0), "storage.dropbox_fill_pct", alerts)
        ok_k, bulk_pct = _finite_number(storage.get("bulk_tier_fill_pct", 100.0), "storage.bulk_tier_fill_pct", alerts)
        is_media = bool(storage.get("is_media", False))
        too_big = (not ok_b) or (art_bytes > 5_000_000)
        dbx_hot = (not ok_d) or (dbx_pct >= 70.0)
        bulk_idle = ok_k and (bulk_pct < 50.0)
        if (too_big or is_media or dbx_hot) and bulk_idle:
            alerts.append({"code": "MISROUTED_STORAGE_CULVERT", "action": "DIVERT_TO_GDRIVE_OR_SMB"})

    # 2. Host-Blocked Overpolish
    for work in telemetry.get("workstreams", []):
        wid = str(work.get("id", "unknown"))
        ok_c, cyc = _finite_number(work.get("consecutive_agent_cycles", 0), f"workstreams.{wid}.consecutive_agent_cycles", alerts)
        if ((not ok_c) or cyc >= 3) and work.get("upstream_gate_owner") in ("BRANDON_HOST", "VERITY_HOST"):
            alerts.append({
                "code": "HOST_BLOCKED_OVERPOLISH",
                "target": wid,
                "action": "STOP_POLISHING_HAND_OFF_ONE_HOST_STEP",
            })

    # 3. Imminent UNDER_AUDIT TTL Cliff (< 4.0h remaining OR non-finite TTL -> fail closed)
    for bead in telemetry.get("beads", []):
        bid = str(bead.get("id", "unknown"))
        if bead.get("state") == "UNDER_AUDIT":
            ok_t, ttl_h = _finite_number(bead.get("ttl_remaining_hours", 99.0), f"beads.{bid}.ttl_remaining_hours", alerts)
            if (not ok_t) or (ttl_h < 4.0):
                alerts.append({
                    "code": "TTL_CLIFF_IMMINENT",
                    "target": bid,
                    "action": "PRIORITIZE_VERIFICATION_OR_EXPIRY_BEFORE_WINDOW",
                })

    # 4. Budget / Paid-Tier Inversion
    dispatch = telemetry.get("dispatch", {})
    if dispatch.get("selected_tier") == "openrouter_paid":
        ok_s, max_spend = _finite_number(dispatch.get("max_spend_usd", 0.0), "dispatch.max_spend_usd", alerts)
        if (not ok_s) or bool(dispatch.get("healthy_free_or_local_available", False)) or max_spend <= 0.0:
            alerts.append({"code": "BURN_ORDER_INVERSION", "action": "BLOCK_PAID_ROUTE_TO_FREE_OR_LOCAL"})

    # 5. Unverified Handoff Drift
    handoff = telemetry.get("handoff", {})
    if handoff.get("claimed_complete"):
        ok_l, leak_hits = _finite_number(handoff.get("leak_hits", 1), "handoff.leak_hits", alerts)
        if (not ok_l) or (not handoff.get("sha256_verified", False)) or leak_hits != 0:
            alerts.append({"code": "UNVERIFIED_HANDOFF", "action": "RUN_R01_R02_R03_GATE_BEFORE_REPORT"})

    return alerts


AUTO_SAFE_ACTIONS = {
    "local_build",
    "unit_test",
    "primary_research",
    "peer_audit",
    "staged_diff",
    "read_only_fetch",
    "preflight_lint",
}

HUMAN_GATED_ACTIONS = {
    "live_deploy",
    "git_push",
    "paid_spend",
    "external_post",
    "external_email",
    "delete_resource",
    "host_port_edit",
    "credential_edit",
    "cutover_restart",
}


def classify_action_boundary(action_type: str) -> Dict[str, object]:
    """Fail-closed autonomy classifier: unknown actions default to HUMAN_GATED."""
    norm = str(action_type).strip().lower()
    if norm in AUTO_SAFE_ACTIONS:
        return {"action": norm, "classification": "AUTO_SAFE", "reversible": True, "requires_human": False}
    if norm in HUMAN_GATED_ACTIONS:
        return {"action": norm, "classification": "HUMAN_GATED", "reversible": False, "requires_human": True}
    return {
        "action": norm,
        "classification": "HUMAN_GATED",
        "reversible": False,
        "requires_human": True,
        "reason": "FAIL_CLOSED_UNKNOWN_ACTION",
    }
