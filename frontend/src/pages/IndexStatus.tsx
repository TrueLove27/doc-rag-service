import { useEffect, useState } from "react";
import { api, formatBytes, formatDate, IndexBuildResponse, IndexStatus } from "../api/client";

export default function IndexStatusPage() {
  const [status, setStatus] = useState<IndexStatus | null>(null);
  const [buildResult, setBuildResult] = useState<IndexBuildResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [building, setBuilding] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);

  const loadStatus = () => {
    setLoading(true);
    api
      .getIndexStatus()
      .then(setStatus)
      .catch((err: Error) => setError(err.message))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadStatus();
  }, []);

  const handleBuild = async () => {
    setBuilding(true);
    setError(null);
    setMessage(null);
    try {
      const result = await api.buildIndex();
      setBuildResult(result);
      setMessage(result.message);
      loadStatus();
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setBuilding(false);
    }
  };

  const handleClear = async () => {
    if (!confirm("Clear the search index? Documents will remain but queries will fail until rebuild.")) {
      return;
    }
    setError(null);
    setMessage(null);
    try {
      await api.clearIndex();
      setBuildResult(null);
      setMessage("Index cleared.");
      loadStatus();
    } catch (err) {
      setError((err as Error).message);
    }
  };

  return (
    <div className="page">
      <header className="page-header">
        <div>
          <h2>Index Status</h2>
          <p>TF-IDF index health and rebuild controls</p>
        </div>
        <div className="btn-row">
          <button className="btn primary" onClick={handleBuild} disabled={building}>
            {building ? "Building..." : "Rebuild Index"}
          </button>
          <button className="btn danger" onClick={handleClear}>
            Clear Index
          </button>
        </div>
      </header>

      {error && <div className="alert error">{error}</div>}
      {message && <div className="alert success">{message}</div>}

      {loading ? (
        <div className="loading">Loading index status...</div>
      ) : status ? (
        <>
          <div className="stat-grid">
            <div className="stat-card">
              <span className="stat-label">Index Built</span>
              <span className={`stat-value ${status.is_built ? "positive" : "negative"}`}>
                {status.is_built ? "Ready" : "Not Built"}
              </span>
            </div>
            <div className="stat-card">
              <span className="stat-label">Documents</span>
              <span className="stat-value">{status.document_count}</span>
            </div>
            <div className="stat-card">
              <span className="stat-label">Chunks</span>
              <span className="stat-value">{status.chunk_count}</span>
            </div>
            <div className="stat-card">
              <span className="stat-label">Vocabulary</span>
              <span className="stat-value">{status.vocabulary_size.toLocaleString()}</span>
            </div>
          </div>

          <section className="panel">
            <h3>Index Details</h3>
            <dl className="detail-list">
              <div>
                <dt>Last Built</dt>
                <dd>{formatDate(status.last_built_at)}</dd>
              </div>
              <div>
                <dt>Index File Size</dt>
                <dd>{formatBytes(status.index_size_bytes)}</dd>
              </div>
              <div>
                <dt>Algorithm</dt>
                <dd>TF-IDF + Cosine Similarity (scikit-learn)</dd>
              </div>
            </dl>
          </section>

          {buildResult && (
            <section className="panel">
              <h3>Last Build Result</h3>
              <dl className="detail-list">
                <div>
                  <dt>Status</dt>
                  <dd>{buildResult.success ? "Success" : "Failed"}</dd>
                </div>
                <div>
                  <dt>Documents Indexed</dt>
                  <dd>{buildResult.document_count}</dd>
                </div>
                <div>
                  <dt>Chunks Created</dt>
                  <dd>{buildResult.chunk_count}</dd>
                </div>
                <div>
                  <dt>Build Time</dt>
                  <dd>{buildResult.build_time_ms} ms</dd>
                </div>
              </dl>
            </section>
          )}
        </>
      ) : null}
    </div>
  );
}
