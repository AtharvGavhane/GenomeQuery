# GenomeQuery — Case 2: Serverless Genomic Data Query Platform

A lightweight, full-stack local cloud computing prototype demonstrating a **Serverless Genomic Data Query Platform** powered by **React + Vite**, **Python Flask + Pandas + Boto3**, and **Floci Local S3**.

> **Note:** Serverless execution is implemented as a **local simulation** (`execute_serverless_genomic_query` in `backend/app.py`) that executes on demand per API request and fetches the CSV dataset directly from Floci S3.

---

## Project Structure

```text
Case2-Genomic/
├── backend/
│   ├── app.py                   # Flask REST API + local serverless query function (Port 5001)
│   ├── generate_dataset.py      # Existing synthetic dataset generator & S3 uploader (unmodified)
│   └── genomic_data.csv         # 500 synthetic genomic records
├── frontend/
│   ├── index.html
│   ├── package.json
│   ├── vite.config.js           # Vite dev server (Port 5173)
│   └── src/
│       ├── App.jsx              # GenomeQuery research dashboard
│       ├── main.jsx
│       ├── index.css
│       └── components/
│           └── ArchitectureDiagram.jsx
├── tests/
│   └── test_backend.py          # Automated end-to-end tests against Floci S3 & Flask API
├── docs/
│   ├── ORIGINAL_PROMPT.md       # Original assignment prompt
│   └── VIVA_EXPLANATION.md      # Code walkthrough & viva Q&A
├── screenshots/
│   └── SCREENSHOT_INSTRUCTIONS.md
├── ARCHITECTURE.md              # Mermaid & ASCII architecture diagrams
├── requirements.txt             # Python dependencies
├── test_results.csv             # Actual recorded expected vs. actual test outputs
└── README.md
```

---

## Prerequisites

- **Floci Local S3** running at `http://127.0.0.1:4566`
  - Bucket: `genomic-data`
  - Object: `genomic_data.csv` (500 synthetic records uploaded via `backend/generate_dataset.py`)
  - Credentials: `aws_access_key_id=test`, `aws_secret_access_key=test`, `region=us-east-1`
- **Python 3.10+** (verified on Python 3.15.2)
- **Node.js & npm** (verified on Node v24.22.0 / npm 11.19.1)

---

## Installation

### 1. Backend Dependencies (Python)
From the project root (`Case2-Genomic/`):

```powershell
pip install -r requirements.txt
```

*(If `python` is not on your global PATH on Windows, use the full Python path, e.g. `C:\Users\athar\AppData\Local\Python\bin\python.exe`.)*

### 2. Frontend Dependencies (React + Vite)
From `Case2-Genomic/frontend/`:

```powershell
cd frontend
npm install
```

---

## Running the Application

Open two terminals:

### Terminal 1 — Start the Flask Backend (Port 5001)
```powershell
cd D:\CloudImplementation\Case2-Genomic
python backend\app.py
```

The backend listens on `http://127.0.0.1:5001` and exposes:
- `GET /api/health` (and `GET /health`) — Verifies Floci S3 connectivity and returns dataset metadata.
- `GET /api/query` / `POST /api/query` — Validates filters (`gene`, `chromosome`, `mutation`, `min_expression`) and invokes the simulated serverless Python query function against Floci S3.

### Terminal 2 — Start the React + Vite Frontend (Port 5173)
```powershell
cd D:\CloudImplementation\Case2-Genomic\frontend
npm run dev
```

Open `http://127.0.0.1:5173` in your browser to use the **GenomeQuery** dashboard.

---

## Running Automated Backend Tests

Ensure Floci (`http://127.0.0.1:4566`) and the Flask backend (`http://127.0.0.1:5001`) are running, then run from `Case2-Genomic/`:

```powershell
python tests\test_backend.py
```

This verifies:
1. Direct Floci S3 retrieval of `genomic_data.csv` (500 records).
2. `/api/health` S3 connectivity status.
3. Querying `BRCA1` and matching actual S3 records.
4. Rejecting invalid chromosome input (`chromosome=99`) with HTTP `400` (`validation_error`).
5. Querying nonexistent gene `XYZ999` and returning HTTP `200` with `0` matching records (`no_results`).
6. Combined multi-filter querying (`chromosome=17`, `mutation=SNP`, `min_expression=5.0`).
7. Rejecting invalid negative `min_expression`.
8. Graceful HTTP `503` handling when S3 is unreachable.

Expected and actual outcomes are written separately to [`test_results.csv`](test_results.csv).
