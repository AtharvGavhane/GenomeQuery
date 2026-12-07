import React, { useCallback, useEffect, useMemo, useState } from "react";
import {
  Activity,
  AlertCircle,
  CheckCircle2,
  Clock,
  Cpu,
  Database,
  Dna,
  Filter,
  Loader2,
  RefreshCw,
  RotateCcw,
  Search,
  SearchX,
} from "lucide-react";
import ArchitectureDiagram from "./components/ArchitectureDiagram.jsx";

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:5001";

const INITIAL_FILTERS = {
  gene: "",
  chromosome: "",
  mutation: "",
  min_expression: "",
};

export default function App() {
  const [filters, setFilters] = useState(INITIAL_FILTERS);
  const [health, setHealth] = useState({
    loading: true,
    s3Connected: false,
    totalRecords: null,
    bucket: "genomic-data",
    key: "genomic_data.csv",
    endpoint: "http://127.0.0.1:4566",
    error: null,
  });

  const [queryState, setQueryState] = useState({
    status: "idle", // idle | loading | success | no_results | error
    errorType: null, // validation_error | s3_error | network_error
    message: "",
    records: [],
    recordCount: null,
    executionTimeMs: null,
    s3FetchTimeMs: null,
    filterTimeMs: null,
    totalRecords: null,
    executionLabel: "Local Serverless Simulation (On-Demand Python Function)",
  });

  const [tableSearch, setTableSearch] = useState("");
  const [currentPage, setCurrentPage] = useState(1);
  const [pageSize, setPageSize] = useState(10);

  const checkHealth = useCallback(async () => {
    setHealth((prev) => ({ ...prev, loading: true }));
    try {
      const response = await fetch(`${API_BASE_URL}/api/health`);
      const data = await response.json();
      setHealth({
        loading: false,
        s3Connected: Boolean(data.s3_connected),
        totalRecords: data.total_records ?? null,
        bucket: data.source?.bucket || "genomic-data",
        key: data.source?.key || "genomic_data.csv",
        endpoint: data.source?.endpoint || "http://127.0.0.1:4566",
        error: data.error || null,
      });
    } catch (err) {
      setHealth((prev) => ({
        ...prev,
        loading: false,
        s3Connected: false,
        error: `Backend unreachable at ${API_BASE_URL}: ${err.message}`,
      }));
    }
  }, []);

  useEffect(() => {
    checkHealth();
  }, [checkHealth]);

  const executeQuery = async (customFilters = null) => {
    const activeFilters = customFilters || filters;
    setQueryState((prev) => ({
      ...prev,
      status: "loading",
      errorType: null,
      message: "Invoking local serverless query function and fetching CSV from Floci S3...",
    }));
    setTableSearch("");
    setCurrentPage(1);

    const params = new URLSearchParams();
    if (activeFilters.gene.trim()) params.set("gene", activeFilters.gene.trim());
    if (activeFilters.chromosome.trim()) params.set("chromosome", activeFilters.chromosome.trim());
    if (activeFilters.mutation.trim()) params.set("mutation", activeFilters.mutation.trim());
    if (activeFilters.min_expression.trim()) {
      params.set("min_expression", activeFilters.min_expression.trim());
    }

    try {
      const qs = params.toString();
      const url = `${API_BASE_URL}/api/query${qs ? `?${qs}` : ""}`;
      const response = await fetch(url);
      const data = await response.json();

      if (!response.ok || !data.success) {
        setQueryState({
          status: "error",
          errorType: data.status || "query_error",
          message: data.error || data.message || "Query execution failed.",
          records: [],
          recordCount: 0,
          executionTimeMs: data.execution_time_ms ?? null,
          s3FetchTimeMs: null,
          filterTimeMs: null,
          totalRecords: data.total_records ?? health.totalRecords,
          executionLabel: data.execution_label || "Local Serverless Simulation (On-Demand Python Function)",
        });
        if (data.status === "s3_error") {
          setHealth((prev) => ({ ...prev, s3Connected: false, error: data.error }));
        }
        return;
      }

      const nextStatus = data.record_count === 0 ? "no_results" : "success";
      setQueryState({
        status: nextStatus,
        errorType: null,
        message: data.message,
        records: Array.isArray(data.records) ? data.records : [],
        recordCount: data.record_count,
        executionTimeMs: data.execution_time_ms,
        s3FetchTimeMs: data.s3_fetch_time_ms,
        filterTimeMs: data.filter_time_ms,
        totalRecords: data.total_records,
        executionLabel: data.execution_label || "Local Serverless Simulation (On-Demand Python Function)",
      });

      setHealth((prev) => ({
        ...prev,
        s3Connected: true,
        totalRecords: data.total_records ?? prev.totalRecords,
        error: null,
      }));
    } catch (err) {
      setQueryState({
        status: "error",
        errorType: "network_error",
        message: `Could not connect to Flask backend at ${API_BASE_URL}. Ensure backend/app.py is running on port 5001.`,
        records: [],
        recordCount: null,
        executionTimeMs: null,
        s3FetchTimeMs: null,
        filterTimeMs: null,
        totalRecords: health.totalRecords,
        executionLabel: "Local Serverless Simulation (On-Demand Python Function)",
      });
    }
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    executeQuery();
  };

  const handleReset = () => {
    setFilters(INITIAL_FILTERS);
    setTableSearch("");
    setCurrentPage(1);
    setQueryState({
      status: "idle",
      errorType: null,
      message: "",
      records: [],
      recordCount: null,
      executionTimeMs: null,
      s3FetchTimeMs: null,
      filterTimeMs: null,
      totalRecords: health.totalRecords,
      executionLabel: "Local Serverless Simulation (On-Demand Python Function)",
    });
    checkHealth();
  };

  const applyPreset = (presetFilters) => {
    setFilters(presetFilters);
    executeQuery(presetFilters);
  };

  const searchedRecords = useMemo(() => {
    const term = tableSearch.trim().toLowerCase();
    if (!term) return queryState.records;
    return queryState.records.filter((row) =>
      [row.gene_id, row.gene, row.chromosome, row.position, row.mutation, row.expression]
        .map((v) => String(v ?? "").toLowerCase())
        .some((val) => val.includes(term))
    );
  }, [queryState.records, tableSearch]);

  const totalPages = Math.max(1, Math.ceil(searchedRecords.length / pageSize));
  const safePage = Math.min(currentPage, totalPages);
  const paginatedRecords = useMemo(() => {
    const start = (safePage - 1) * pageSize;
    return searchedRecords.slice(start, start + pageSize);
  }, [searchedRecords, safePage, pageSize]);

  const mutationClass = (mutation) => {
    const m = String(mutation || "").toLowerCase();
    if (m === "snp") return "mut-badge mut-snp";
    if (m === "insertion") return "mut-badge mut-insertion";
    return "mut-badge mut-deletion";
  };

  const displayedTotalRecords = queryState.totalRecords ?? health.totalRecords;

  return (
    <div className="app-shell">
      {/* Top Bar */}
      <header className="topbar">
        <div className="brand-wrap">
          <div className="brand-icon">
            <Dna size={24} />
          </div>
          <div>
            <h1 className="brand-title">GenomeQuery</h1>
            <p className="brand-subtitle">
              Serverless Genomic Data Query Platform &bull; Synthetic Variant Explorer
            </p>
          </div>
        </div>

        <div className="header-badges">
          <span className="sim-badge">
            <Cpu size={15} />
            Local Serverless Simulation
          </span>
          <button
            type="button"
            className="refresh-btn"
            onClick={checkHealth}
            disabled={health.loading}
          >
            <RefreshCw size={14} className={health.loading ? "spin" : ""} />
            Check S3 Health
          </button>
        </div>
      </header>

      {/* Summary Metric Cards */}
      <section className="metrics-grid" aria-label="Platform Metrics">
        <div className="metric-card">
          <div className="metric-header">
            <span>Total Records</span>
            <span className="metric-icon icon-blue">
              <Database size={16} />
            </span>
          </div>
          <div className="metric-value">
            {displayedTotalRecords !== null ? displayedTotalRecords : "—"}
          </div>
          <div className="metric-footnote">
            Dataset rows in s3://{health.bucket}/{health.key}
          </div>
        </div>

        <div className="metric-card">
          <div className="metric-header">
            <span>Matching Records</span>
            <span className="metric-icon icon-teal">
              <Filter size={16} />
            </span>
          </div>
          <div className="metric-value">
            {queryState.recordCount !== null ? queryState.recordCount : "—"}
          </div>
          <div className="metric-footnote">
            {queryState.status === "idle"
              ? "Run a query to inspect matching variants"
              : queryState.status === "no_results"
              ? "Valid query returned 0 matches"
              : "Filtered results returned by backend"}
          </div>
        </div>

        <div className="metric-card">
          <div className="metric-header">
            <span>Execution Time</span>
            <span className="metric-icon icon-amber">
              <Clock size={16} />
            </span>
          </div>
          <div className="metric-value">
            {queryState.executionTimeMs !== null ? `${queryState.executionTimeMs} ms` : "—"}
          </div>
          <div className="metric-footnote">
            {queryState.s3FetchTimeMs !== null
              ? `S3 fetch: ${queryState.s3FetchTimeMs} ms | Filter: ${queryState.filterTimeMs} ms`
              : "Measured on-demand Python function duration"}
          </div>
        </div>

        <div className="metric-card">
          <div className="metric-header">
            <span>S3 Connection Status</span>
            <span
              className={`metric-icon ${health.s3Connected ? "icon-emerald" : "icon-rose"}`}
            >
              <Activity size={16} />
            </span>
          </div>
          <div
            className={`metric-value ${health.s3Connected ? "status-ok" : "status-err"}`}
          >
            {health.loading
              ? "Checking..."
              : health.s3Connected
              ? "Connected"
              : "Disconnected"}
          </div>
          <div className="metric-footnote">
            Floci S3 ({health.endpoint}, path-style)
          </div>
        </div>
      </section>

      {/* Query Controls */}
      <section className="panel" aria-label="Genomic Query Filters">
        <div className="panel-header">
          <div>
            <h2 className="panel-title">Query Genomic Dataset</h2>
            <p className="panel-subtitle">
              Filters are validated by Flask and executed on-demand by the local serverless Python function against Floci S3.
            </p>
          </div>
        </div>

        <form onSubmit={handleSubmit}>
          <div className="form-grid">
            <div className="field">
              <label htmlFor="gene-input">Gene Name</label>
              <input
                id="gene-input"
                type="text"
                placeholder="e.g., BRCA1, TP53, EGFR"
                value={filters.gene}
                onChange={(e) => setFilters({ ...filters, gene: e.target.value })}
              />
              <span className="field-hint">Optional (case-insensitive)</span>
            </div>

            <div className="field">
              <label htmlFor="chromosome-input">Chromosome</label>
              <input
                id="chromosome-input"
                type="text"
                placeholder="e.g., 17 (valid: 1-22, X, Y)"
                value={filters.chromosome}
                onChange={(e) => setFilters({ ...filters, chromosome: e.target.value })}
              />
              <span className="field-hint">Valid human chromosomes: 1-22, X, Y</span>
            </div>

            <div className="field">
              <label htmlFor="mutation-select">Mutation Type</label>
              <select
                id="mutation-select"
                value={filters.mutation}
                onChange={(e) => setFilters({ ...filters, mutation: e.target.value })}
              >
                <option value="">All Mutation Types</option>
                <option value="SNP">SNP</option>
                <option value="Insertion">Insertion</option>
                <option value="Deletion">Deletion</option>
              </select>
              <span className="field-hint">Filter by variant classification</span>
            </div>

            <div className="field">
              <label htmlFor="expression-input">Minimum Expression</label>
              <input
                id="expression-input"
                type="text"
                placeholder="e.g., 5.0"
                value={filters.min_expression}
                onChange={(e) =>
                  setFilters({ ...filters, min_expression: e.target.value })
                }
              />
              <span className="field-hint">Non-negative numeric threshold (0-10)</span>
            </div>
          </div>

          <div className="form-actions-row">
            <div className="preset-group">
              <span>Quick Test Cases:</span>
              <button
                type="button"
                className="preset-btn"
                onClick={() =>
                  applyPreset({ gene: "BRCA1", chromosome: "", mutation: "", min_expression: "" })
                }
              >
                BRCA1
              </button>
              <button
                type="button"
                className="preset-btn"
                onClick={() =>
                  applyPreset({ gene: "", chromosome: "17", mutation: "SNP", min_expression: "5" })
                }
              >
                Chr 17 + SNP + Expr &ge; 5
              </button>
              <button
                type="button"
                className="preset-btn"
                onClick={() =>
                  applyPreset({ gene: "XYZ999", chromosome: "", mutation: "", min_expression: "" })
                }
              >
                XYZ999 (Zero Matches)
              </button>
              <button
                type="button"
                className="preset-btn"
                onClick={() =>
                  applyPreset({ gene: "", chromosome: "99", mutation: "", min_expression: "" })
                }
              >
                Chr 99 (Invalid)
              </button>
            </div>

            <div className="btn-group">
              <button
                type="button"
                className="btn-secondary"
                onClick={handleReset}
                disabled={queryState.status === "loading"}
              >
                <RotateCcw size={15} />
                Reset
              </button>
              <button
                type="submit"
                className="btn-primary"
                disabled={queryState.status === "loading"}
              >
                {queryState.status === "loading" ? (
                  <>
                    <Loader2 size={16} className="spin" />
                    Executing...
                  </>
                ) : (
                  <>
                    <Search size={16} />
                    Execute Query
                  </>
                )}
              </button>
            </div>
          </div>
        </form>
      </section>

      {/* Status Feedback Banners */}
      {queryState.status === "loading" && (
        <div className="state-banner banner-loading" role="status">
          <Loader2 size={20} className="spin" style={{ flexShrink: 0, marginTop: 2 }} />
          <div>
            <strong>Executing Serverless Query Simulation...</strong>
            <span>{queryState.message}</span>
          </div>
        </div>
      )}

      {queryState.status === "success" && (
        <div className="state-banner banner-success" role="status">
          <CheckCircle2 size={20} style={{ flexShrink: 0, marginTop: 2 }} />
          <div>
            <strong>Query Completed Successfully</strong>
            <span>
              {queryState.message} Retrieved from <code>s3://{health.bucket}/{health.key}</code> in{" "}
              <strong>{queryState.executionTimeMs} ms</strong> ({queryState.executionLabel}).
            </span>
          </div>
        </div>
      )}

      {queryState.status === "no_results" && (
        <div className="state-banner banner-no-results" role="status">
          <SearchX size={20} style={{ flexShrink: 0, marginTop: 2 }} />
          <div>
            <strong>No Matching Records Found (Valid Query)</strong>
            <span>
              {queryState.message} Execution time: <strong>{queryState.executionTimeMs} ms</strong>.
            </span>
          </div>
        </div>
      )}

      {queryState.status === "error" && (
        <div className="state-banner banner-error" role="alert">
          <AlertCircle size={20} style={{ flexShrink: 0, marginTop: 2 }} />
          <div>
            <strong>
              {queryState.errorType === "validation_error"
                ? "Input Validation Error"
                : queryState.errorType === "s3_error"
                ? "Floci S3 Connection Error"
                : "Query Execution Error"}
            </strong>
            <span>{queryState.message}</span>
          </div>
        </div>
      )}

      {/* Results Table */}
      <section className="panel" aria-label="Genomic Query Results">
        <div className="table-toolbar">
          <div>
            <h2 className="panel-title">Query Results</h2>
            <p className="panel-subtitle">
              {queryState.status === "success"
                ? `Showing ${searchedRecords.length} of ${queryState.recordCount} returned record(s)`
                : "Submit a query above to retrieve live records from Floci S3."}
            </p>
          </div>

          {queryState.records.length > 0 && (
            <div className="search-box">
              <Search size={15} />
              <input
                type="text"
                placeholder="Search within results..."
                value={tableSearch}
                onChange={(e) => {
                  setTableSearch(e.target.value);
                  setCurrentPage(1);
                }}
              />
            </div>
          )}
        </div>

        {queryState.status === "idle" && (
          <div className="empty-state">
            Click <strong>Execute Query</strong> (leave fields blank for all 500 records, or enter filters like{" "}
            <code>BRCA1</code>) to run the simulated serverless function against Floci S3.
          </div>
        )}

        {queryState.status === "no_results" && (
          <div className="empty-state">
            No genomic records matched your filter criteria. Try clearing filters or lowering the minimum expression threshold.
          </div>
        )}

        {queryState.status === "error" && (
          <div className="empty-state">
            No records displayed due to the error above. Please adjust your query or verify Floci S3 and Flask backend status.
          </div>
        )}

        {queryState.records.length > 0 && (
          <>
            <div className="table-scroll">
              <table>
                <thead>
                  <tr>
                    <th>Gene ID</th>
                    <th>Gene</th>
                    <th>Chromosome</th>
                    <th>Position</th>
                    <th>Mutation</th>
                    <th>Expression</th>
                  </tr>
                </thead>
                <tbody>
                  {paginatedRecords.length === 0 ? (
                    <tr>
                      <td colSpan={6} style={{ textAlign: "center", color: "#64748b", padding: 24 }}>
                        No rows match your table search filter "{tableSearch}".
                      </td>
                    </tr>
                  ) : (
                    paginatedRecords.map((row) => {
                      const exprVal = Number(row.expression) || 0;
                      const exprWidth = Math.min(100, Math.max(0, (exprVal / 10) * 100));
                      return (
                        <tr key={row.gene_id}>
                          <td className="mono">{row.gene_id}</td>
                          <td className="gene-pill">{row.gene}</td>
                          <td>Chr {row.chromosome}</td>
                          <td className="mono">{Number(row.position).toLocaleString()}</td>
                          <td>
                            <span className={mutationClass(row.mutation)}>{row.mutation}</span>
                          </td>
                          <td>
                            <div className="expr-cell">
                              <span className="mono">{exprVal.toFixed(2)}</span>
                              <div className="expr-bar-bg" title={`Expression: ${exprVal}`}>
                                <div
                                  className="expr-bar-fill"
                                  style={{ width: `${exprWidth}%` }}
                                />
                              </div>
                            </div>
                          </td>
                        </tr>
                      );
                    })
                  )}
                </tbody>
              </table>
            </div>

            <div className="pagination-bar">
              <div>
                Page <strong>{safePage}</strong> of <strong>{totalPages}</strong> &bull; Rows per page:{" "}
                <select
                  aria-label="Rows per page"
                  value={pageSize}
                  onChange={(e) => {
                    setPageSize(Number(e.target.value));
                    setCurrentPage(1);
                  }}
                  style={{
                    padding: "4px 8px",
                    borderRadius: 6,
                    border: "1px solid #cbd5e1",
                    marginLeft: 4,
                  }}
                >
                  <option value={10}>10</option>
                  <option value={25}>25</option>
                  <option value={50}>50</option>
                </select>
              </div>

              <div className="page-controls">
                <button
                  type="button"
                  className="page-btn"
                  onClick={() => setCurrentPage((p) => Math.max(1, p - 1))}
                  disabled={safePage <= 1}
                >
                  Previous
                </button>
                <button
                  type="button"
                  className="page-btn"
                  onClick={() => setCurrentPage((p) => Math.min(totalPages, p + 1))}
                  disabled={safePage >= totalPages}
                >
                  Next
                </button>
              </div>
            </div>
          </>
        )}
      </section>

      {/* Architecture Visualization */}
      <ArchitectureDiagram s3Connected={health.s3Connected} />
    </div>
  );
}
