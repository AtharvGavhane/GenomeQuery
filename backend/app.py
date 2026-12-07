"""GenomeQuery Backend API (Case 2: Serverless Genomic Data Query Platform).

Provides a Flask REST API that connects to local Floci S3 using path-style
addressing and executes on-demand genomic dataset queries via a locally
simulated serverless Python function.
"""

import io
import math
import os
import re
import time
from typing import Any, Dict, List, Optional, Tuple

import boto3
import pandas as pd
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError
from flask import Flask, jsonify, request
from flask_cors import CORS

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
S3_ENDPOINT_URL = os.getenv("S3_ENDPOINT_URL", "http://127.0.0.1:4566")
AWS_ACCESS_KEY_ID = os.getenv("AWS_ACCESS_KEY_ID", "test")
AWS_SECRET_ACCESS_KEY = os.getenv("AWS_SECRET_ACCESS_KEY", "test")
AWS_REGION = os.getenv("AWS_REGION", "us-east-1")
S3_BUCKET = os.getenv("S3_BUCKET", "genomic-data")
S3_OBJECT_KEY = os.getenv("S3_OBJECT_KEY", "genomic_data.csv")
BACKEND_PORT = int(os.getenv("PORT", "5001"))

ALLOWED_CHROMOSOMES = {str(i) for i in range(1, 23)} | {"X", "Y"}
ALLOWED_MUTATIONS = {
    "snp": "SNP",
    "insertion": "Insertion",
    "deletion": "Deletion",
}
GENE_PATTERN = re.compile(r"^[A-Za-z0-9_-]{1,20}$")
EXPECTED_COLUMNS = {"gene_id", "gene", "chromosome", "position", "mutation", "expression"}

app = Flask(__name__)
CORS(app)


class S3ConnectionError(Exception):
    """Raised when the backend cannot retrieve or parse the dataset from Floci S3."""


def create_s3_client():
    """Create a Boto3 S3 client configured for Floci with path-style addressing."""
    return boto3.client(
        "s3",
        endpoint_url=S3_ENDPOINT_URL,
        aws_access_key_id=AWS_ACCESS_KEY_ID,
        aws_secret_access_key=AWS_SECRET_ACCESS_KEY,
        region_name=AWS_REGION,
        config=Config(
            s3={"addressing_style": "path"},
            connect_timeout=3,
            read_timeout=5,
            retries={"max_attempts": 1},
        ),
    )


def fetch_dataset_from_s3() -> Tuple[pd.DataFrame, Dict[str, Any]]:
    """Retrieve the actual CSV dataset directly from Floci S3 into a Pandas DataFrame."""
    s3_client = create_s3_client()
    fetch_start = time.perf_counter()

    try:
        response = s3_client.get_object(Bucket=S3_BUCKET, Key=S3_OBJECT_KEY)
        raw_bytes = response["Body"].read()
    except (BotoCoreError, ClientError, OSError) as exc:
        raise S3ConnectionError(
            f"Unable to fetch s3://{S3_BUCKET}/{S3_OBJECT_KEY} from {S3_ENDPOINT_URL}: {exc}"
        ) from exc

    fetch_ms = round((time.perf_counter() - fetch_start) * 1000, 2)

    try:
        csv_text = raw_bytes.decode("utf-8")
        df = pd.read_csv(io.StringIO(csv_text))
    except Exception as exc:
        raise S3ConnectionError(
            f"Retrieved object s3://{S3_BUCKET}/{S3_OBJECT_KEY}, but failed to parse CSV: {exc}"
        ) from exc

    if not EXPECTED_COLUMNS.issubset(set(df.columns)):
        missing = sorted(EXPECTED_COLUMNS - set(df.columns))
        raise S3ConnectionError(
            f"Dataset in S3 is missing required columns: {', '.join(missing)}"
        )

    metadata = {
        "content_length_bytes": len(raw_bytes),
        "etag": str(response.get("ETag", "")).strip('"'),
        "s3_fetch_time_ms": fetch_ms,
    }
    return df, metadata


def validate_query_inputs(raw_params: Dict[str, Any]) -> Tuple[Dict[str, Any], List[str]]:
    """Validate and normalize query parameters for genomic filtering."""
    errors: List[str] = []
    normalized: Dict[str, Any] = {
        "gene": None,
        "chromosome": None,
        "mutation": None,
        "min_expression": None,
    }

    # 1. Gene name (optional)
    raw_gene = raw_params.get("gene")
    if raw_gene is not None and str(raw_gene).strip() != "":
        gene_str = str(raw_gene).strip().upper()
        if not GENE_PATTERN.match(gene_str):
            errors.append(
                "Invalid gene name. Use 1-20 alphanumeric characters, hyphens, or underscores."
            )
        else:
            normalized["gene"] = gene_str

    # 2. Chromosome (optional, must be 1-22, X, or Y)
    raw_chromosome = raw_params.get("chromosome")
    if raw_chromosome is not None and str(raw_chromosome).strip() != "":
        chrom_str = str(raw_chromosome).strip().upper()
        if chrom_str not in ALLOWED_CHROMOSOMES:
            errors.append(
                f"Invalid chromosome '{raw_chromosome}'. Accepted values are 1-22, X, or Y."
            )
        else:
            normalized["chromosome"] = chrom_str

    # 3. Mutation type (optional, must be SNP, Insertion, or Deletion)
    raw_mutation = raw_params.get("mutation")
    if raw_mutation is not None and str(raw_mutation).strip() != "":
        mut_key = str(raw_mutation).strip().lower()
        if mut_key not in ALLOWED_MUTATIONS:
            errors.append(
                f"Invalid mutation type '{raw_mutation}'. Accepted values are SNP, Insertion, or Deletion."
            )
        else:
            normalized["mutation"] = ALLOWED_MUTATIONS[mut_key]

    # 4. Minimum expression value (optional, finite number >= 0)
    raw_min_expr = raw_params.get("min_expression")
    if raw_min_expr is not None and str(raw_min_expr).strip() != "":
        try:
            min_expr_val = float(str(raw_min_expr).strip())
            if not math.isfinite(min_expr_val) or min_expr_val < 0:
                errors.append(
                    "Invalid minimum expression value. Provide a non-negative finite number (e.g., 0 to 10)."
                )
            else:
                normalized["min_expression"] = min_expr_val
        except ValueError:
            errors.append(
                f"Invalid minimum expression '{raw_min_expr}'. Must be a valid numeric value."
            )

    return normalized, errors


def execute_serverless_genomic_query(filters: Dict[str, Any]) -> Dict[str, Any]:
    """On-demand Python query function simulating serverless execution (e.g., AWS Lambda).

    On each invocation, this function fetches the live CSV dataset from Floci S3,
    applies the requested Pandas filters, measures actual execution time in
    milliseconds, and returns structured query results.
    """
    total_start = time.perf_counter()

    df, s3_meta = fetch_dataset_from_s3()
    total_records = int(len(df))

    filter_start = time.perf_counter()
    filtered = df.copy()

    if filters["gene"] is not None:
        filtered = filtered[filtered["gene"].astype(str).str.upper() == filters["gene"]]

    if filters["chromosome"] is not None:
        filtered = filtered[
            filtered["chromosome"].astype(str).str.upper() == filters["chromosome"]
        ]

    if filters["mutation"] is not None:
        filtered = filtered[
            filtered["mutation"].astype(str).str.lower() == filters["mutation"].lower()
        ]

    if filters["min_expression"] is not None:
        filtered = filtered[
            pd.to_numeric(filtered["expression"], errors="coerce") >= filters["min_expression"]
        ]

    filter_ms = round((time.perf_counter() - filter_start) * 1000, 2)
    execution_time_ms = round((time.perf_counter() - total_start) * 1000, 2)

    records = filtered.to_dict(orient="records")
    record_count = len(records)

    if record_count == 0:
        status = "no_results"
        query_status = "no_matching_records"
        message = "Query executed successfully against S3 dataset, but no records matched the specified criteria."
    else:
        status = "success"
        query_status = "matching_records_found"
        message = f"Query executed successfully. Found {record_count} matching record(s)."

    return {
        "success": True,
        "status": status,
        "query_status": query_status,
        "message": message,
        "execution_mode": "local_serverless_simulation",
        "execution_label": "Local Serverless Simulation (On-Demand Python Function)",
        "source": {
            "provider": "Floci Local S3",
            "endpoint": S3_ENDPOINT_URL,
            "bucket": S3_BUCKET,
            "key": S3_OBJECT_KEY,
            "addressing_style": "path",
            "etag": s3_meta["etag"],
            "content_length_bytes": s3_meta["content_length_bytes"],
        },
        "filters": filters,
        "total_records": total_records,
        "record_count": record_count,
        "execution_time_ms": execution_time_ms,
        "s3_fetch_time_ms": s3_meta["s3_fetch_time_ms"],
        "filter_time_ms": filter_ms,
        "records": records,
    }


def extract_request_params() -> Dict[str, Any]:
    """Extract query parameters from either GET query string or POST JSON payload."""
    if request.method == "POST":
        payload = request.get_json(silent=True)
        if isinstance(payload, dict):
            return payload
        return {}
    return {
        "gene": request.args.get("gene"),
        "chromosome": request.args.get("chromosome"),
        "mutation": request.args.get("mutation"),
        "min_expression": request.args.get("min_expression"),
    }


@app.route("/api/health", methods=["GET"])
@app.route("/health", methods=["GET"])
def health_check():
    """Verify backend health and live connectivity to the Floci S3 genomic dataset."""
    try:
        df, s3_meta = fetch_dataset_from_s3()
        chrom_values = sorted(
            df["chromosome"].astype(str).unique().tolist(),
            key=lambda x: (0, int(x)) if x.isdigit() else (1, x),
        )
        return (
            jsonify(
                {
                    "status": "healthy",
                    "backend_status": "running",
                    "s3_connected": True,
                    "s3_status": "connected",
                    "execution_mode": "local_serverless_simulation",
                    "execution_label": "Local Serverless Simulation (On-Demand Python Function)",
                    "source": {
                        "provider": "Floci Local S3",
                        "endpoint": S3_ENDPOINT_URL,
                        "bucket": S3_BUCKET,
                        "key": S3_OBJECT_KEY,
                        "addressing_style": "path",
                        "etag": s3_meta["etag"],
                        "content_length_bytes": s3_meta["content_length_bytes"],
                    },
                    "total_records": int(len(df)),
                    "s3_fetch_time_ms": s3_meta["s3_fetch_time_ms"],
                    "available_genes": sorted(df["gene"].astype(str).unique().tolist()),
                    "available_chromosomes": chrom_values,
                    "available_mutations": sorted(df["mutation"].astype(str).unique().tolist()),
                }
            ),
            200,
        )
    except S3ConnectionError as exc:
        return (
            jsonify(
                {
                    "status": "degraded",
                    "backend_status": "running",
                    "s3_connected": False,
                    "s3_status": "disconnected",
                    "execution_mode": "local_serverless_simulation",
                    "execution_label": "Local Serverless Simulation (On-Demand Python Function)",
                    "source": {
                        "provider": "Floci Local S3",
                        "endpoint": S3_ENDPOINT_URL,
                        "bucket": S3_BUCKET,
                        "key": S3_OBJECT_KEY,
                        "addressing_style": "path",
                    },
                    "total_records": 0,
                    "error": str(exc),
                }
            ),
            503,
        )


@app.route("/api/query", methods=["GET", "POST"])
def query_genomic_data():
    """Validate parameters and invoke the simulated serverless genomic query function."""
    validation_start = time.perf_counter()
    raw_params = extract_request_params()
    filters, errors = validate_query_inputs(raw_params)

    if errors:
        validation_ms = round((time.perf_counter() - validation_start) * 1000, 2)
        return (
            jsonify(
                {
                    "success": False,
                    "status": "validation_error",
                    "query_status": "invalid_query",
                    "message": "Query validation failed. Please correct the invalid input(s).",
                    "error": " ".join(errors),
                    "validation_errors": errors,
                    "execution_mode": "local_serverless_simulation",
                    "execution_label": "Local Serverless Simulation (On-Demand Python Function)",
                    "filters": raw_params,
                    "total_records": None,
                    "record_count": 0,
                    "execution_time_ms": validation_ms,
                    "records": [],
                }
            ),
            400,
        )

    try:
        result = execute_serverless_genomic_query(filters)
        return jsonify(result), 200
    except S3ConnectionError as exc:
        return (
            jsonify(
                {
                    "success": False,
                    "status": "s3_error",
                    "query_status": "s3_connection_failed",
                    "message": "S3 storage error occurred while retrieving genomic dataset.",
                    "error": str(exc),
                    "execution_mode": "local_serverless_simulation",
                    "execution_label": "Local Serverless Simulation (On-Demand Python Function)",
                    "source": {
                        "provider": "Floci Local S3",
                        "endpoint": S3_ENDPOINT_URL,
                        "bucket": S3_BUCKET,
                        "key": S3_OBJECT_KEY,
                        "addressing_style": "path",
                    },
                    "filters": filters,
                    "total_records": 0,
                    "record_count": 0,
                    "execution_time_ms": 0.0,
                    "records": [],
                }
            ),
            503,
        )


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=BACKEND_PORT, debug=False)
