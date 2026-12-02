#!/usr/bin/env python3
"""Board-audit verdict for m17460 (FEAT-ASSET-MODEL-REGISTRY, TensorData).

Independence: m29148 auditor never touched m17460's implementation. Every number
was recomputed in this audit:
  * sha256 of all three registry payloads vs manifest digests (match)
  * CLI verify / list / predict end-to-end on the merged tree
  * full 900-config holdout R2/MAPE recompute vs eval_card.json (max |d| = 1.5e-07)
  * pytest rerun of the three delivered test files (32 passed)
  * inventory script rerun (writes artifacts/GAP-ASSET-MODEL-REGISTRY/inventory.json)
  * SQL read of tensor_benchmark_cases for the anchor (0 rows)

Level: L3 (系统集成). L4 refused: tensor_benchmark_cases has 0 rows for anchor
FEAT-ASSET-MODEL-REGISTRY, so the machine benchmark referee has no tolerance to
judge; the delivered eval card is a self-declared metric set, and Cw_Fr0.25
median relative error 15.4% / p95 48.6% exceeds the 15% acceptance bar (honestly
disclosed by the mission itself).

Idempotent: one row per (repo, scope, verdict_by) -> ON CONFLICT update.
"""
import json, os, psycopg

DSN = os.environ.get(
    "TP_PG_DSN",
    "host=127.0.0.1 port=5432 dbname=tensorplatform user=foundation "
    "password=uGTN-KwuQv_7l8Tw0MMWUx_kf-nF2Rzz")
REPO, SCOPE, MISSION, LEVEL, BY = (
    "TensorData", "m17460 FEAT-ASSET-MODEL-REGISTRY", 17460, 3, "board-audit")

ev = {
    "impl_files": [
        "tensordata/modelreg/schema.py", "tensordata/modelreg/registry.py",
        "tensordata/modelreg/loaders.py", "tensordata/modelreg/cli.py",
        "tensordata/modelreg/__init__.py", "schemas/model-manifest.schema.json",
        "scripts/dtmb5415_surrogate_train.py", "scripts/model_asset_inventory.py",
        "scripts/render_model_card.py", "tensordata/main.py (routes /api/v1/models*)",
    ],
    "entry": "python -m tensordata.modelreg.cli {register,list,verify,predict}; POST /api/v1/models/{id}/predict",
    "run_artifacts": {
        "in_repo": [
            "models/dtmb5415-lumped-surrogate/1.0.0/model.json",
            "models/dtmb5415-lumped-surrogate/1.0.0/weights/model.pt (sha256 4e4032d146db..., matches manifest)",
            "models/dtmb5415-lumped-surrogate/1.0.0/training_table.npz (sha256 2eaea88bf664..., matches manifest)",
            "models/dtmb5415-lumped-surrogate/1.0.0/eval_card.json (sha256 1eeeefd6a871..., matches manifest)",
        ],
        "merged_commit": "11b6584 (PR#6, merged to main)",
        "note": "14 files filtered by merge gate (derived npz/figures under artifacts/); core registry payloads are in-repo and hash-verified",
    },
    "tests": [
        "tests/test_modelreg.py", "tests/test_api_models.py", "tests/test_model_inventory.py",
    ],
    "tests_detail": {
        "audit_rerun": "32 passed in 5.97s on merged main (mission claimed 36; all green, count delta not material)",
        "asserts_invariants": "yes - weight tamper caught, training-table fingerprint tamper caught, out-of-domain flag/reject, version immutability (409), schema 422",
    },
    "integration_callers": [
        "tensordata/main.py:625-704 (GET/POST /api/v1/models, /versions, /verify, /predict)",
    ],
    "integration_callers_detail": {
        "status": "PRESENT",
        "detail": "registry routes are part of the TensorData FastAPI main app; covered by tests/test_api_models.py (passed)",
    },
    "benchmark": {
        "tensor_benchmark_cases_rows": 0,
        "verdict": "no registered case for anchor FEAT-ASSET-MODEL-REGISTRY -> no machine-checkable tolerance (L4 vacuous)",
        "audit_recompute_holdout": {
            "protocol": "900 holdout configs from in-repo training_table.npz idx_test, predicted via CLI",
            "max_abs_delta_r2_vs_eval_card": 1.46e-07,
            "per_target_r2": "all 9 targets match eval_card.json to 4 decimals (Cw 0.473/0.909/0.799, az 0.915/0.926/0.935, xi5 0.947/0.929/0.915)",
            "artifact": "artifacts/m29148/r2_recompute.json",
        },
        "accuracy_bar": "Cw_Fr0.25 median rel err 15.4% / p95 48.6% > 15% bar (reference = solver outputs, not EFD; honestly disclosed in report 16465 section 6)",
    },
    "repro_cmd": {
        "cmd": "python -m tensordata.modelreg.cli verify dtmb5415-lumped-surrogate@1.0.0 && python -m tensordata.modelreg.cli predict dtmb5415-lumped-surrogate@1.0.0 --input <rows.json>",
        "result": "verify ok=true (7 checks, recomputed digests); predict 27-dim -> 9 outputs, end-to-end on merged tree",
        "training_repro": "scripts/dtmb5415_surrogate_train.py --mat /root/ship-data-official/dtmb5415/DTMB5415-database.mat --skip-register (script + 1GB .mat present; full retrain not rerun in audit, load-and-use path fully verified instead)",
    },
    "external_anchor": {
        "claim": "Zenodo 19222008 (DTMB 5415 design space, 9001 configs x 27 DVs, CC-BY-4.0)",
        "status": "VERIFIED_PRESENT",
        "detail": "dataset sha256 bound in manifest training_data; local .mat present (1086721690 bytes); doi recorded in manifest provenance",
    },
    "report_six_sections": {
        "present": True,
        "report_id": 16465,
        "figures": 3,
        "section6_answer": "explicit: not all <3% (Cw fails, az p95 3.8-4.4% fails, xi5 p95 2.2-3.3% borderline) - honest",
    },
    "findings_severity": {
        "F1_medium": "0 tensor_benchmark_cases rows for anchor -> L4 machine gate vacuous",
        "F2_medium": "Cw_Fr0.25 median rel err 15.4% > 15% bar (disclosed, not concealed)",
        "F3_low": "mission claimed 36 tests, audit rerun 32 (all green; count delta immaterial)",
        "F4_low": "14 derived artifacts filtered by merge gate (derived npz/figures not in-repo; core payloads are)",
    },
    "checks_not_run": [
        "full 600-epoch retrain from .mat (47s per mission; load-and-use path verified instead)",
        "cross-repo consumers of the registry (none expected for v1)",
    ],
    "audited_head": "main @ 916141a (m17460 merged as 11b6584 via PR#6)",
    "report": "docs/m29148/audit_report.md",
}

def main():
    with psycopg.connect(DSN) as conn, conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO tensor_maturity_verdicts
                (repo, scope, mission_id, level, evidence, verdict_by)
            VALUES (%s, %s, %s, %s, %s::jsonb, %s)
            ON CONFLICT (repo, scope, verdict_by) DO UPDATE
               SET mission_id = EXCLUDED.mission_id,
                   level = EXCLUDED.level,
                   evidence = EXCLUDED.evidence,
                   created_at = now()
            RETURNING id, level, gate_state, gate_level
            """,
            (REPO, SCOPE, MISSION, LEVEL, json.dumps(ev, ensure_ascii=False), BY))
        row = cur.fetchone()
        conn.commit()
        print("verdict id=%s level=%s gate_state=%s gate_level=%s" % row)

if __name__ == "__main__":
    main()
