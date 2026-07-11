import { useEffect, useState } from "react";
import { api, formatBytes, formatDate, StatsResponse } from "../api/client";

export default function Dashboard() {
  const [stats, setStats] = useState<StatsResponse | null>(null);
  const [health, setHealth] = useState<string>("checking...");
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([api.getStats(), api.health()])
      .then(([statsData, healthData]) => {
        setStats(statsData);
        setHealth(`${healthData.status} (v${healthData.version})`);
      })
      .catch((err: Error) => setError(err.message));
  }, []);

  if (error) {
    return (
      <div className="page">
        <div className="alert error">Failed to load dashboard: {error}</div>
      </div>
    );
  }

  return (
    <div className="page">
      <header className="page-header">
        <div>
          <h2>Dashboard</h2>
          <p>System overview and retrieval statistics</p>
        </div>
        <span className="badge">{health}</span>
      </header>

      {!stats ? (
        <div className="loading">Loading stats...</div>
      ) : (
        <>
          <div className="stat-grid">
            <div className="stat-card">
              <span className="stat-label">Documents</span>
              <span className="stat-value">{stats.document_count}</span>
            </div>
            <div className="stat-card">
              <span className="stat-label">Total Size</span>
              <span className="stat-value">{formatBytes(stats.total_size_bytes)}</span>
            </div>
            <div className="stat-card">
              <span className="stat-label">Indexed Chunks</span>
              <span className="stat-value">{stats.chunk_count}</span>
            </div>
            <div className="stat-card">
              <span className="stat-label">Total Queries</span>
              <span className="stat-value">{stats.total_queries}</span>
            </div>
          </div>

          <div className="panel-grid">
            <section className="panel">
              <h3>Index Status</h3>
              <dl className="detail-list">
                <div>
                  <dt>Built</dt>
                  <dd>{stats.index_built ? "Yes" : "No"}</dd>
                </div>
                <div>
                  <dt>Last Query</dt>
                  <dd>{formatDate(stats.last_query_at)}</dd>
                </div>
              </dl>
            </section>

            <section className="panel">
              <h3>Top Tags</h3>
              {stats.top_tags.length === 0 ? (
                <p className="muted">No tags yet. Upload documents to see tag distribution.</p>
              ) : (
                <ul className="tag-list">
                  {stats.top_tags.map((item) => (
                    <li key={item.tag}>
                      <span>{item.tag}</span>
                      <span className="tag-count">{item.count}</span>
                    </li>
                  ))}
                </ul>
              )}
            </section>
          </div>
        </>
      )}
    </div>
  );
}
