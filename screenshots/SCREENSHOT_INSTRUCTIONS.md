# Screenshot Capture Instructions

Capture **actual screenshots** of the running application using Windows Snipping Tool (`Win + Shift + S`) or your browser screenshot tool and save them inside the `screenshots/` directory. Do not fabricate or edit metric values.

## Prerequisites Before Capturing

1. Confirm Floci is running at `http://127.0.0.1:4566` with `genomic-data/genomic_data.csv` uploaded.
2. Start the Flask backend on port `5001`:
   ```powershell
   python backend\app.py
   ```
3. Start the React + Vite frontend on port `5173`:
   ```powershell
   cd frontend
   npm run dev
   ```
4. Open `http://127.0.0.1:5173` (or `http://localhost:5173`) in your browser.

---

## Recommended Screenshots to Capture

1. **`01_dashboard_brca1_results.png`**
   - Enter `BRCA1` in the **Gene Name** field (or click the **BRCA1** quick test button) and click **Execute Query**.
   - Ensure the screenshot clearly shows:
     - The **GenomeQuery** header and **Local Serverless Simulation** badge
     - All 4 summary cards (`Total Records: 500`, `Matching Records: 41`, `Execution Time`, `S3 Connection Status: Connected`)
     - The green success banner and the paginated results table showing `BRCA1` rows.

2. **`02_validation_error_invalid_chromosome.png`**
   - Enter `99` in the **Chromosome** field (clear other fields) and click **Execute Query**.
   - Capture the red **Input Validation Error** banner stating the accepted chromosome values (`1-22, X, or Y`).

3. **`03_valid_query_zero_matches.png`**
   - Enter `XYZ999` in the **Gene Name** field (clear other fields) and click **Execute Query**.
   - Capture the amber **No Matching Records Found (Valid Query)** banner and `Matching Records: 0` card, demonstrating the distinction between an invalid query and a valid query with zero matches.

4. **`04_architecture_and_table_search.png`**
   - Run a broad query (e.g., leave all inputs empty or filter by `Chromosome: 17`, `Mutation: SNP`), type a term in **Search within results...**, and scroll slightly so the paginated table and **System Architecture Flow** section are clearly visible.

5. **`05_backend_tests_terminal.png`**
   - Run `python tests\test_backend.py` in PowerShell and capture the terminal output showing all passing tests and `test_results.csv` generation.
