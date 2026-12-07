"""Automated end-to-end test suite for GenomeQuery (Case 2).

Verifies:
1. Direct Floci S3 retrieval of genomic_data.csv (path-style addressing).
2. Backend /api/health endpoint.
3. BRCA1 query returning actual matching records from S3.
4. Invalid chromosome value returning HTTP 400 validation failure.
5. Nonexistent gene XYZ999 returning HTTP 200 with 0 matching records.
6. Multi-filter query (chromosome + mutation + min_expression).
7. Invalid minimum expression returning HTTP 400 validation failure.
8. Graceful S3 connection failure handling (HTTP 503 s3_error).

Writes expected and actual results separately to test_results.csv.
"""

import csv
import io
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

import boto3
import pandas as pd
import requests
from botocore.config import Config

PROJECT_ROOT = Path(__file__).resolve().parent.parent
BACKEND_DIR = PROJECT_ROOT / "backend"
RESULTS_CSV_PATH = PROJECT_ROOT / "test_results.csv"

BACKEND_BASE_URL = os.getenv("BACKEND_BASE_URL", "http://127.0.0.1:5001")
S3_ENDPOINT_URL = os.getenv("S3_ENDPOINT_URL", "http://127.0.0.1:4566")
S3_BUCKET = os.getenv("S3_BUCKET", "genomic-data")
S3_OBJECT_KEY = os.getenv("S3_OBJECT_KEY", "genomic_data.csv")


def run_tests():
    results = []
    timestamp = datetime.now(timezone.utc).isoformat()

    def record(test_id, test_name, target, params, expected, actual, passed, exec_ms=""):
        results.append(
            {
                "test_id": test_id,
                "test_name": test_name,
                "endpoint_or_target": target,
                "input_parameters": params,
                "expected_result": expected,
                "actual_result": actual,
                "status": "PASS" if passed else "FAIL",
                "execution_time_ms": exec_ms,
                "timestamp_utc": timestamp,
            }
        )

    # ------------------------------------------------------------------
    # TC-01: Verify dataset is retrieved from actual Floci S3 bucket
    # ------------------------------------------------------------------
    s3_df = None
    try:
        s3 = boto3.client(
            "s3",
            endpoint_url=S3_ENDPOINT_URL,
            aws_access_key_id="test",
            aws_secret_access_key="test",
            region_name="us-east-1",
            config=Config(s3={"addressing_style": "path"}, connect_timeout=3, read_timeout=5),
        )
        obj = s3.get_object(Bucket=S3_BUCKET, Key=S3_OBJECT_KEY)
        raw_csv = obj["Body"].read().decode("utf-8")
        s3_df = pd.read_csv(io.StringIO(raw_csv))
        expected = "500 rows with columns [gene_id, gene, chromosome, position, mutation, expression] from Floci S3"
        actual = f"{len(s3_df)} rows with columns {list(s3_df.columns)} (ETag={obj.get('ETag', '').strip('\"')})"
        passed = len(s3_df) == 500 and list(s3_df.columns) == [
            "gene_id",
            "gene",
            "chromosome",
            "position",
            "mutation",
            "expression",
        ]
        record("TC-01", "Verify Floci S3 Dataset Retrieval", f"s3://{S3_BUCKET}/{S3_OBJECT_KEY}", "addressing_style=path", expected, actual, passed)
    except Exception as exc:
        record(
            "TC-01",
            "Verify Floci S3 Dataset Retrieval",
            f"s3://{S3_BUCKET}/{S3_OBJECT_KEY}",
            "addressing_style=path",
            "500 rows from Floci S3",
            f"Exception: {exc}",
            False,
        )

    # ------------------------------------------------------------------
    # TC-02: Health check endpoint
    # ------------------------------------------------------------------
    try:
        resp = requests.get(f"{BACKEND_BASE_URL}/api/health", timeout=8)
        data = resp.json()
        expected = "HTTP 200, status=healthy, s3_connected=True, total_records=500"
        actual = (
            f"HTTP {resp.status_code}, status={data.get('status')}, "
            f"s3_connected={data.get('s3_connected')}, total_records={data.get('total_records')}"
        )
        passed = (
            resp.status_code == 200
            and data.get("status") == "healthy"
            and data.get("s3_connected") is True
            and data.get("total_records") == 500
        )
        record("TC-02", "Backend Health & S3 Check", "GET /api/health", "none", expected, actual, passed, data.get("s3_fetch_time_ms", ""))
    except Exception as exc:
        record("TC-02", "Backend Health & S3 Check", "GET /api/health", "none", "HTTP 200 healthy", f"Exception: {exc}", False)

    # ------------------------------------------------------------------
    # TC-03: Query BRCA1 and verify matching records
    # ------------------------------------------------------------------
    try:
        expected_brca1_count = int((s3_df["gene"] == "BRCA1").sum()) if s3_df is not None else 41
        resp = requests.get(f"{BACKEND_BASE_URL}/api/query", params={"gene": "BRCA1"}, timeout=10)
        data = resp.json()
        records_out = data.get("records", [])
        all_brca1 = len(records_out) > 0 and all(r.get("gene") == "BRCA1" for r in records_out)
        expected = (
            f"HTTP 200, status=success, record_count={expected_brca1_count}, "
            "all records gene=BRCA1, execution_mode=local_serverless_simulation"
        )
        actual = (
            f"HTTP {resp.status_code}, status={data.get('status')}, "
            f"record_count={data.get('record_count')}, all_brca1={all_brca1}, "
            f"execution_mode={data.get('execution_mode')}"
        )
        passed = (
            resp.status_code == 200
            and data.get("status") == "success"
            and data.get("record_count") == expected_brca1_count
            and all_brca1
            and data.get("execution_mode") == "local_serverless_simulation"
        )
        record("TC-03", "Query BRCA1 Matching Records", "GET /api/query", "gene=BRCA1", expected, actual, passed, data.get("execution_time_ms", ""))
    except Exception as exc:
        record("TC-03", "Query BRCA1 Matching Records", "GET /api/query", "gene=BRCA1", "HTTP 200 matching BRCA1 records", f"Exception: {exc}", False)

    # ------------------------------------------------------------------
    # TC-04: Invalid chromosome value -> validation failure
    # ------------------------------------------------------------------
    try:
        resp = requests.get(f"{BACKEND_BASE_URL}/api/query", params={"chromosome": "99"}, timeout=10)
        data = resp.json()
        expected = "HTTP 400, success=False, status=validation_error, query_status=invalid_query, record_count=0"
        actual = (
            f"HTTP {resp.status_code}, success={data.get('success')}, "
            f"status={data.get('status')}, query_status={data.get('query_status')}, "
            f"record_count={data.get('record_count')}, error={data.get('error')}"
        )
        passed = (
            resp.status_code == 400
            and data.get("success") is False
            and data.get("status") == "validation_error"
            and data.get("query_status") == "invalid_query"
            and data.get("record_count") == 0
        )
        record("TC-04", "Invalid Chromosome Validation Failure", "GET /api/query", "chromosome=99", expected, actual, passed, data.get("execution_time_ms", ""))
    except Exception as exc:
        record("TC-04", "Invalid Chromosome Validation Failure", "GET /api/query", "chromosome=99", "HTTP 400 validation_error", f"Exception: {exc}", False)

    # ------------------------------------------------------------------
    # TC-05: Nonexistent gene XYZ999 -> valid query, 0 matching records
    # ------------------------------------------------------------------
    try:
        resp = requests.get(f"{BACKEND_BASE_URL}/api/query", params={"gene": "XYZ999"}, timeout=10)
        data = resp.json()
        expected = "HTTP 200, success=True, status=no_results, query_status=no_matching_records, record_count=0"
        actual = (
            f"HTTP {resp.status_code}, success={data.get('success')}, "
            f"status={data.get('status')}, query_status={data.get('query_status')}, "
            f"record_count={data.get('record_count')}"
        )
        passed = (
            resp.status_code == 200
            and data.get("success") is True
            and data.get("status") == "no_results"
            and data.get("query_status") == "no_matching_records"
            and data.get("record_count") == 0
            and data.get("records") == []
        )
        record("TC-05", "Nonexistent Gene Zero Matches", "GET /api/query", "gene=XYZ999", expected, actual, passed, data.get("execution_time_ms", ""))
    except Exception as exc:
        record("TC-05", "Nonexistent Gene Zero Matches", "GET /api/query", "gene=XYZ999", "HTTP 200 no_results", f"Exception: {exc}", False)

    # ------------------------------------------------------------------
    # TC-06: Combined multi-filter query (chromosome + mutation + min_expression)
    # ------------------------------------------------------------------
    try:
        params = {"chromosome": "17", "mutation": "SNP", "min_expression": "5.0"}
        resp = requests.get(f"{BACKEND_BASE_URL}/api/query", params=params, timeout=10)
        data = resp.json()
        recs = data.get("records", [])
        filters_ok = len(recs) > 0 and all(
            str(r.get("chromosome")) == "17"
            and r.get("mutation") == "SNP"
            and float(r.get("expression", 0)) >= 5.0
            for r in recs
        )
        expected = "HTTP 200, status=success, all records have chr=17, mutation=SNP, expression>=5.0"
        actual = (
            f"HTTP {resp.status_code}, status={data.get('status')}, "
            f"record_count={data.get('record_count')}, filters_ok={filters_ok}"
        )
        passed = resp.status_code == 200 and data.get("status") == "success" and filters_ok
        record("TC-06", "Combined Multi-Filter Query", "GET /api/query", "chromosome=17,mutation=SNP,min_expression=5.0", expected, actual, passed, data.get("execution_time_ms", ""))
    except Exception as exc:
        record("TC-06", "Combined Multi-Filter Query", "GET /api/query", "chromosome=17,mutation=SNP,min_expression=5.0", "HTTP 200 filtered records", f"Exception: {exc}", False)

    # ------------------------------------------------------------------
    # TC-07: Invalid negative expression -> validation failure
    # ------------------------------------------------------------------
    try:
        resp = requests.get(f"{BACKEND_BASE_URL}/api/query", params={"min_expression": "-2.5"}, timeout=10)
        data = resp.json()
        expected = "HTTP 400, success=False, status=validation_error"
        actual = f"HTTP {resp.status_code}, success={data.get('success')}, status={data.get('status')}, error={data.get('error')}"
        passed = resp.status_code == 400 and data.get("success") is False and data.get("status") == "validation_error"
        record("TC-07", "Invalid Min Expression Validation", "GET /api/query", "min_expression=-2.5", expected, actual, passed, data.get("execution_time_ms", ""))
    except Exception as exc:
        record("TC-07", "Invalid Min Expression Validation", "GET /api/query", "min_expression=-2.5", "HTTP 400 validation_error", f"Exception: {exc}", False)

    # ------------------------------------------------------------------
    # TC-08: Graceful S3 connection failure handling (isolated via test client)
    # ------------------------------------------------------------------
    try:
        sys.path.insert(0, str(BACKEND_DIR))
        import app as backend_app

        client = backend_app.app.test_client()
        with patch.object(backend_app, "S3_ENDPOINT_URL", "http://127.0.0.1:59999"):
            resp = client.get("/api/query?gene=BRCA1")
            data = resp.get_json()
        expected = "HTTP 503, success=False, status=s3_error, query_status=s3_connection_failed"
        actual = (
            f"HTTP {resp.status_code}, success={data.get('success')}, "
            f"status={data.get('status')}, query_status={data.get('query_status')}"
        )
        passed = (
            resp.status_code == 503
            and data.get("success") is False
            and data.get("status") == "s3_error"
            and data.get("query_status") == "s3_connection_failed"
        )
        record("TC-08", "Graceful S3 Failure Handling", "GET /api/query (unreachable S3)", "gene=BRCA1, S3=127.0.0.1:59999", expected, actual, passed)
    except Exception as exc:
        record("TC-08", "Graceful S3 Failure Handling", "GET /api/query (unreachable S3)", "gene=BRCA1, S3=127.0.0.1:59999", "HTTP 503 s3_error", f"Exception: {exc}", False)

    # Write results to test_results.csv
    fieldnames = [
        "test_id",
        "test_name",
        "endpoint_or_target",
        "input_parameters",
        "expected_result",
        "actual_result",
        "status",
        "execution_time_ms",
        "timestamp_utc",
    ]
    with open(RESULTS_CSV_PATH, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(results)

    print(f"Wrote {len(results)} test results to {RESULTS_CSV_PATH}")
    passed_count = sum(1 for r in results if r["status"] == "PASS")
    for r in results:
        print(f"[{r['status']}] {r['test_id']} - {r['test_name']}: {r['actual_result']}")
    print(f"\nSummary: {passed_count}/{len(results)} tests passed.")

    if passed_count != len(results):
        sys.exit(1)


if __name__ == "__main__":
    run_tests()
