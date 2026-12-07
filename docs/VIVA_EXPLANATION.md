# GenomeQuery — Code Explanation for Viva

## 1. Project Concept & Cloud Mapping
- **Problem Statement**: Genomic datasets (mutations, chromosome positions, gene expression values) are typically stored in object storage (like Amazon S3) and queried on demand without provisioning an always-on database server.
- **Cloud Architecture Equivalent**:
  - **React + Vite (`frontend/`)** -> Static web frontend hosted on CDN/S3
  - **Flask API (`backend/app.py`)** -> API Gateway / HTTP trigger
  - **`execute_serverless_genomic_query()`** -> **Local Serverless Simulation** of an AWS Lambda function (stateless, on-demand per request)
  - **Floci (`http://127.0.0.1:4566`)** -> Local S3-compatible object storage holding `s3://genomic-data/genomic_data.csv` (500 synthetic records)

---

## 2. Backend Walkthrough (`backend/app.py`)

### A. Path-Style S3 Connection (`create_s3_client`)
```python
boto3.client(
    "s3",
    endpoint_url=S3_ENDPOINT_URL,
    aws_access_key_id="test",
    aws_secret_access_key="test",
    region_name="us-east-1",
    config=Config(s3={"addressing_style": "path"}, ...),
)
```
- **Why path-style addressing?** Virtual-hosted style (`genomic-data.127.0.0.1:4566`) fails local DNS resolution. Path-style sends requests to `http://127.0.0.1:4566/genomic-data/genomic_data.csv`, which works directly with Floci.

### B. Live S3 Retrieval (`fetch_dataset_from_s3`)
- Calls `s3_client.get_object(Bucket="genomic-data", Key="genomic_data.csv")`, reads UTF-8 bytes, and loads them into a Pandas `DataFrame` via `io.StringIO`.
- Verifies that all expected columns (`gene_id`, `gene`, `chromosome`, `position`, `mutation`, `expression`) exist.
- Catches `BotoCoreError`, `ClientError`, and `OSError`, raising `S3ConnectionError` so the API returns a clean HTTP `503` JSON error instead of crashing.

### C. Input Validation (`validate_query_inputs`)
- Normalizes and validates optional filters before running any query:
  - `gene`: stripped & uppercased; must match `^[A-Za-z0-9_-]{1,20}$`.
  - `chromosome`: must be in `1`–`22`, `X`, or `Y` (rejects invalid inputs like `99` or `abc` with HTTP `400`).
  - `mutation`: case-insensitive match against `SNP`, `Insertion`, or `Deletion`.
  - `min_expression`: finite non-negative float (`>= 0`).

### D. Simulated Serverless Query Function (`execute_serverless_genomic_query`)
- Uses `time.perf_counter()` to measure end-to-end execution latency in milliseconds (`execution_time_ms`), plus separate `s3_fetch_time_ms` and `filter_time_ms`.
- Applies Pandas boolean masks dynamically for whichever filters were provided.
- **Distinct Outcomes**:
  1. **Invalid Input** -> HTTP `400`, `status: "validation_error"`, `query_status: "invalid_query"`.
  2. **Valid Query with 0 Matches (e.g., `XYZ999`)** -> HTTP `200`, `status: "no_results"`, `query_status: "no_matching_records"`, `record_count: 0`.
  3. **Valid Query with Matches (e.g., `BRCA1`)** -> HTTP `200`, `status: "success"`, `query_status: "matching_records_found"`.
  4. **S3 Unreachable** -> HTTP `503`, `status: "s3_error"`, `query_status: "s3_connection_failed"`.

### E. Health Check Endpoint (`/api/health`)
- Checks live S3 connectivity and returns `s3_connected`, `total_records` (500), S3 metadata (`bucket`, `key`, `endpoint`, `etag`), and available gene/chromosome/mutation metadata.

---

## 3. Frontend Walkthrough (`frontend/src/`)

- **`App.jsx`**:
  - On mount, calls `GET http://127.0.0.1:5001/api/health` to populate the **Total Records** and **S3 Connection Status** cards.
  - Renders 4 summary cards (**Total Records**, **Matching Records**, **Execution Time**, **S3 Connection Status**).
  - Provides filter inputs (`Gene Name`, `Chromosome`, `Mutation Type`, `Minimum Expression`), **Execute Query** and **Reset** buttons, plus quick test presets (`BRCA1`, `XYZ999`, `Chr 99`).
  - Displays distinct UI banners for **Loading**, **Success**, **No Results**, and **Error** (distinguishing Validation Error vs S3 Connection Error).
  - Renders a client-side searchable and paginated results table (`10`, `25`, or `50` rows per page) with visual expression level bars.
- **`components/ArchitectureDiagram.jsx`**:
  - Visualizes the 4-stage pipeline: **React + Vite UI (5173) -> Flask API Gateway (5001) -> Query Function (Local Serverless Simulation) -> Floci Local S3 (4566)**.

---

## 4. Common Viva Questions & Answers

1. **Why is the serverless function called a "local simulation"?**
   - In production AWS, API Gateway triggers an isolated AWS Lambda container that reads from S3. Here, `execute_serverless_genomic_query()` runs inside the local Python Flask process on port 5001, simulating stateless, per-request S3 retrieval and execution timing without requiring AWS cloud deployment.
2. **Why not store the CSV in memory permanently instead of fetching from S3 each time?**
   - Serverless functions are stateless across cold/independent invocations and always treat object storage (S3) as the source of truth. Fetching on demand demonstrates genuine S3 integration and realistic S3 + filter latency measurement.
3. **How do you distinguish an invalid query from a query with no matching records?**
   - Validation happens before execution: invalid chromosome `99` returns HTTP `400` with `status="validation_error"`. A valid gene name like `XYZ999` passes validation, queries S3, finds 0 rows, and returns HTTP `200` with `status="no_results"` and `record_count=0`.
4. **Why is `addressing_style="path"` required?**
   - Local S3 emulators such as Floci run on `127.0.0.1:4566` without wildcard subdomain DNS (`bucket.127.0.0.1`). Path-style addressing routes requests to `127.0.0.1:4566/genomic-data/genomic_data.csv`.
