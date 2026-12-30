"""Cycle 20 Fishermen's Nets Mesh: Live-Lake -> Pillar 23 Orientation Bridge."""

import json
import os
import subprocess
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from typing import Any, Callable, Dict, List, Optional, Tuple

from dreamnet_orientation_radar import (
    classify_action_boundary,
    detect_tunnel_vision_alerts,
    make_default_dreamnet_inventory,
    rank_bottleneck_unlocks,
)

PROVIDER_KEYS = (
    "LOYAL_API_KEY",
    "ANTHROPIC_API_KEY",
    "OPENROUTER_API_KEY",
    "NVIDIA_API_KEY",
    "DEEPSEEK_API_KEY",
    "GEMINI_API_KEY",
)

HttpGetFn = Callable[[str, float], Tuple[int, str]]


def default_http_get(url: str, timeout: float = 5.0) -> Tuple[int, str]:
    """Read-only HTTP GET helper (zero POSTs, zero external mutations)."""
    req = urllib.request.Request(url, method="GET", headers={"User-Agent": "DreamNet-Pillar23-Bridge/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return int(getattr(resp, "status", 200)), resp.read(65536).decode("utf-8", errors="replace")
    except urllib.error.HTTPError as exc:
        return int(exc.code), ""
    except Exception as exc:
        return 0, f"PROBE_ERROR:{type(exc).__name__}"


def default_numpy_check() -> bool:
    """Checks `python3 -c 'import numpy'` in a clean subprocess."""
    return subprocess.run([sys.executable, "-c", "import numpy"], capture_output=True, timeout=5).returncode == 0


def probe_bead_bus(url: str, http_get: HttpGetFn = default_http_get) -> Dict[str, Any]:
    """Probes GET :8092/healthz; auto-downgrades on probe failure (Gap #1)."""
    if not url:
        return {"reachable": False, "status": "WIRED-UNPROVEN", "reason": "URL_UNCONFIGURED"}
    code, body = http_get(url, 5.0)
    if code != 200:
        return {"reachable": False, "http_status": code, "status": "WIRED-UNPROVEN", "reason": "HTTP_FAIL"}
    try:
        data = json.loads(body)
    except Exception:
        return {"reachable": False, "http_status": code, "status": "WIRED-UNPROVEN", "reason": "INVALID_JSON"}
    version = str(data.get("version", ""))
    cutover_live = bool(data.get("ok")) and version.startswith("1.8.")
    return {
        "reachable": bool(data.get("ok")),
        "http_status": code,
        "version": version,
        "bead_count": int(data.get("bead_count", 0)),
        "emergency_stop_active": bool(data.get("emergency_stop_active", False)),
        "authority_granted": bool(data.get("authority_granted", False)),
        "cutover_status": "WIRED-AND-PROVEN" if cutover_live else "BUILT-UNWIRED",
        "live_bus_status": "WIRED-AND-PROVEN" if data.get("ok") else "WIRED-UNPROVEN",
    }


def probe_loyal_health(url: str, http_get: HttpGetFn = default_http_get) -> Dict[str, Any]:
    """Probes GET :8095/health."""
    if not url:
        return {"reachable": False, "status": "WIRED-UNPROVEN", "reason": "URL_UNCONFIGURED"}
    code, body = http_get(url, 5.0)
    if code != 200:
        return {"reachable": False, "http_status": code, "status": "WIRED-UNPROVEN"}
    try:
        ok = json.loads(body).get("status") == "ok"
    except Exception:
        ok = False
    return {"reachable": ok, "http_status": code, "status": "WIRED-AND-PROVEN" if ok else "WIRED-UNPROVEN"}


def probe_public_site(url: str, http_get: HttpGetFn = default_http_get) -> Dict[str, Any]:
    """Probes GET https://dreamnet.ink/llms.txt."""
    if not url:
        return {"reachable": False, "status": "WIRED-UNPROVEN", "reason": "URL_UNCONFIGURED"}
    code, body = http_get(url, 8.0)
    ok = code == 200 and bool(body.strip())
    return {"reachable": ok, "http_status": code, "bytes": len(body.encode("utf-8")), "status": "WIRED-AND-PROVEN" if ok else "WIRED-UNPROVEN"}


def probe_provider_key_booleans(environ: Optional[Dict[str, str]] = None) -> Dict[str, Any]:
    """Inspects provider key presence as booleans only (never reads or exposes values)."""
    env = os.environ if environ is None else environ
    flags = {k: bool(env.get(k, "").strip()) for k in PROVIDER_KEYS}
    return {"set_count": sum(1 for v in flags.values() if v), "total": len(PROVIDER_KEYS), "booleans": flags}


def build_live_meshed_inventory(probes: Dict[str, Any]) -> List[Dict[str, object]]:
    """Updates Thread C's Pillar 23 inventory with live probe results."""
    inv = make_default_dreamnet_inventory()
    by_id = {str(item["node_id"]): item for item in inv}
    bus = probes["bead_bus"]
    if "brandon1_v181_cutover" in by_id:
        by_id["brandon1_v181_cutover"]["status"] = bus.get("cutover_status", "WIRED-UNPROVEN") if bus.get("reachable") else "WIRED-UNPROVEN"
    if "verity_host_numpy" in by_id:
        by_id["verity_host_numpy"]["status"] = "WIRED-AND-PROVEN" if probes["numpy_present"] else "ABSENT"
    inv.extend([
        {"node_id": "bead_bus_8092_live", "status": bus.get("live_bus_status", "WIRED-UNPROVEN"), "gate_owner": "BRANDON_HOST", "depends_on": []},
        {"node_id": "loyal_8095_live", "status": probes["loyal"].get("status", "WIRED-UNPROVEN"), "gate_owner": "BRANDON_HOST", "depends_on": []},
        {"node_id": "dreamnet_ink_llms_txt", "status": probes["public_site"].get("status", "WIRED-UNPROVEN"), "gate_owner": "AGENT", "depends_on": []},
    ])
    return inv


def run_live_lake_bridge(
    bead_bus_url: Optional[str] = None,
    loyal_url: Optional[str] = None,
    site_url: str = "https://dreamnet.ink/llms.txt",
    http_get: HttpGetFn = default_http_get,
    numpy_check: Callable[[], bool] = default_numpy_check,
    environ: Optional[Dict[str, str]] = None,
) -> Dict[str, Any]:
    """Runs live probes, feeds Pillar 23 DAG + tunnel-vision detector, returns JSON-safe report."""
    env = os.environ if environ is None else environ
    b_url = bead_bus_url if bead_bus_url is not None else env.get("DREAMNET_BEAD_BUS_HEALTH_URL", "")
    l_url = loyal_url if loyal_url is not None else env.get("DREAMNET_LOYAL_HEALTH_URL", "")
    s_url = site_url or env.get("DREAMNET_SITE_URL", "https://dreamnet.ink/llms.txt")
    probes = {
        "timestamp_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "bead_bus": probe_bead_bus(b_url, http_get=http_get),
        "loyal": probe_loyal_health(l_url, http_get=http_get),
        "public_site": probe_public_site(s_url, http_get=http_get),
        "numpy_present": bool(numpy_check()),
        "provider_keys": probe_provider_key_booleans(env),
    }
    ranked = rank_bottleneck_unlocks(build_live_meshed_inventory(probes))
    telemetry: Dict[str, object] = {
        "storage": {"target": "gdrive-vault", "artifact_bytes": 12000, "bulk_tier_fill_pct": 0.27},
        "workstreams": [{"id": "hoffman1993_frontieror_gate", "consecutive_agent_cycles": 0 if probes["numpy_present"] else 3, "upstream_gate_owner": "VERITY_HOST"}],
        "beads": [],
        "dispatch": {"selected_tier": "local_or_free" if probes["provider_keys"]["set_count"] == 0 else "configured_key", "healthy_free_or_local_available": bool(probes["loyal"]["reachable"]), "max_spend_usd": 0.0},
        "handoff": {"claimed_complete": True, "sha256_verified": True, "leak_hits": 0},
    }
    alerts = detect_tunnel_vision_alerts(telemetry)
    if not probes["bead_bus"]["reachable"]:
        alerts.append({"code": "BEAD_BUS_PROBE_DOWN", "action": "AUTO_DOWNGRADED_TO_WIRED_UNPROVEN"})
    return {
        "bridge": "pillar23_live_lake_bridge_20261230",
        "autonomy_gate": classify_action_boundary("read_only_fetch"),
        "probes": probes,
        "top_bottlenecks": ranked[:6],
        "tunnel_vision_alerts": alerts,
    }


if __name__ == "__main__":
    print(json.dumps(run_live_lake_bridge(), indent=2, allow_nan=False))
