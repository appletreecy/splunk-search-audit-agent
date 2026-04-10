import { useState } from "react";

const API_BASE_URL = "http://localhost:9000";

export default function AuditRunner() {
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");

  const runAudit = async () => {
    setLoading(true);
    setResult(null);
    setError("");

    try {
      const response = await fetch(`${API_BASE_URL}/api/agent/run`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
      });

      const data = await response.json();

      if (!response.ok || !data.success) {
        throw new Error(data.error || data.message || "Failed to run audit");
      }

      setResult(data.data);
    } catch (err) {
      setError(err.message || "Failed to run audit");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="card">
      <div className="actions">
        <button
          className="primary-button"
          onClick={runAudit}
          disabled={loading}
        >
          {loading ? "Running Audit..." : "Run Saved Search Audit"}
        </button>
      </div>

      {loading && (
        <div className="status-box info">
          <p>The backend is running the audit now. This can take a bit longer if LLM analysis and safe rebuild are enabled.</p>
        </div>
      )}

      {error && (
        <div className="status-box error">
          <h3>Error</h3>
          <pre>{error}</pre>
        </div>
      )}

      {result && (
        <div className="results">
          <div className="status-box success">
            <h3>Audit Completed</h3>
            <p>{result.message || "Audit completed successfully."}</p>
          </div>

          <div className="grid">
            <div className="stat-card">
              <span className="stat-label">Snapshot Date</span>
              <span className="stat-value">{result.snapshot_date || "-"}</span>
            </div>

            <div className="stat-card">
              <span className="stat-label">Previous Snapshot</span>
              <span className="stat-value">
                {result.previous_snapshot_date || "-"}
              </span>
            </div>

            <div className="stat-card">
              <span className="stat-label">Total Saved Searches</span>
              <span className="stat-value">
                {result.total_saved_searches ?? 0}
              </span>
            </div>

            <div className="stat-card">
              <span className="stat-label">Added</span>
              <span className="stat-value">{result.added_count ?? 0}</span>
            </div>

            <div className="stat-card">
              <span className="stat-label">Removed</span>
              <span className="stat-value">{result.removed_count ?? 0}</span>
            </div>

            <div className="stat-card">
              <span className="stat-label">Modified</span>
              <span className="stat-value">{result.modified_count ?? 0}</span>
            </div>

            <div className="stat-card">
              <span className="stat-label">LLM Analysis Rows</span>
              <span className="stat-value">
                {result.llm_analysis_rows_inserted ?? 0}
              </span>
            </div>

            <div className="stat-card">
              <span className="stat-label">High Risk Searches</span>
              <span className="stat-value">{result.high_risk_count ?? 0}</span>
            </div>
          </div>

          <div className="details-card">
            <h3>Rebuilt Searches</h3>

            {!result.rebuilt_searches || result.rebuilt_searches.length === 0 ? (
              <p>No rebuilt searches were returned.</p>
            ) : (
              <div className="rebuilt-list">
                {result.rebuilt_searches.map((item, index) => (
                  <div className="rebuilt-item" key={index}>
                    <p>
                      <strong>Original:</strong> {item.original_name}
                    </p>
                    <p>
                      <strong>New:</strong> {item.new_name}
                    </p>
                    <p>
                      <strong>Status:</strong> {item.status}
                    </p>
                    {item.error && (
                      <pre className="inline-error">{item.error}</pre>
                    )}
                  </div>
                ))}
              </div>
            )}
          </div>

          <div className="details-card">
            <h3>Raw Result</h3>
            <pre>{JSON.stringify(result, null, 2)}</pre>
          </div>
        </div>
      )}
    </div>
  );
}