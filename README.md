# Pillar 23 — Orientation Radar & Live Lake Bridge

Orientation layer over a work inventory: DAG unlock-leverage ranking and
tunnel-vision alerts (incl. TTL cliff). **This is not the live-flow Bottleneck
Radar** (see the `bottleneck-radar` repo / SPEC V1) — PILLAR23 ranks a
maintained inventory; the SPEC V1 engine watches live flow.

**Status: PROPOSED — published at github.com/BrandonDucar/pillar23-orientation-radar.** Evidence level: v2 is an author
revision, checker-executed **8/8 OK** in the Cycle 23 check (D's P3 finding —
NaN telemetry silently dropping the TTL alert — is fixed fail-closed). The
live lake bridge was checker-executed **5/5 OK** in the Cycle 22 check and
imports Thread C's actual radar module rather than re-casting it.

## Files

| File | What | Graded SHA-256 |
|---|---|---|
| `dreamnet_orientation_radar_v2.py` | Radar v2 (head) | `231b451b…` ✓ matches record |
| `test_dreamnet_orientation_radar_v2.py` | Unit suite | `9ad91794…` ✓ matches record |
| `history/dreamnet_orientation_radar.py` + tests | v1 radar | no hash was recorded at grade time |
| `bridge/pillar23_live_lake_bridge_20261230.py` + tests | Live lake bridge (standalone drops) | as dropped on disk |

## Run the tests

```bash
python3 -m unittest test_dreamnet_orientation_radar_v2 -v
# The bridge imports the v1 radar module and Thread C's gate v1 by bare
# module name (workspace-layout dependency, as authored):
cd bridge && PYTHONPATH=../history:../../preflight-gate/history:. \
  python3 -m unittest test_pillar23_live_lake_bridge_20261230 -v
```

> **License: MIT.** The `LICENSE` file in this repo is MIT, staged
> 2026-12-29 and published with this repo at
> github.com/BrandonDucar/pillar23-orientation-radar.

## Provenance

Staged locally 2026-12-29 from the graded DreamNet thread artifacts of
2026-12-30 (Cycles 20–26). Code was extracted from the markdown drops exactly
as graded; every file whose graded SHA-256 was on record reproduces that hash
byte-for-byte (see the staging packet). The source drops in
`~/workspace/dreamnet/dropbox-check-20261229/` remain the graded record.
This repo is published at github.com/BrandonDucar/pillar23-orientation-radar.
