import { FormEvent, useState } from "react";
import { api, QueryResponse } from "../api/client";

export default function Query() {
  const [question, setQuestion] = useState("What is retrieval-augmented generation?");
  const [topK, setTopK] = useState(5);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<QueryResponse | null>(null);

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError(null);
    try {
      const response = await api.query(question, topK);
      setResult(response);
    } catch (err) {
      setError((err as Error).message);
      setResult(null);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="page">
      <header className="page-header">
        <div>
          <h2>Query</h2>
          <p>Ask questions against the indexed document corpus</p>
        </div>
      </header>

      <section className="panel">
        <form onSubmit={handleSubmit} className="form">
          <label>
            Question
            <textarea
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              rows={3}
              required
              minLength={3}
              placeholder="What would you like to know?"
            />
          </label>
          <label className="inline-label">
            Top-K results
            <input
              type="number"
              min={1}
              max={20}
              value={topK}
              onChange={(e) => setTopK(Number(e.target.value))}
            />
          </label>
          <button type="submit" className="btn primary" disabled={loading}>
            {loading ? "Searching..." : "Ask Question"}
          </button>
        </form>
      </section>

      {error && <div className="alert error">{error}</div>}

      {result && (
        <div className="query-results">
          <section className="panel answer-panel">
            <div className="panel-meta">
              <h3>Answer</h3>
              <span className="muted">
                Retrieval: {result.retrieval_time_ms}ms · Total: {result.total_time_ms}ms
              </span>
            </div>
            <p className="answer-text">{result.answer}</p>
          </section>

          <section className="panel">
            <h3>Sources ({result.sources.length})</h3>
            {result.sources.length === 0 ? (
              <p className="muted">No matching chunks found.</p>
            ) : (
              <div className="source-list">
                {result.sources.map((source, idx) => (
                  <article key={source.chunk_id} className="source-card">
                    <header>
                      <span className="source-rank">#{idx + 1}</span>
                      <strong>{source.document_name}</strong>
                      <span className="score">score: {source.score.toFixed(4)}</span>
                    </header>
                    <p className="chunk-index">Chunk {source.chunk_index}</p>
                    <p className="source-text">{source.text}</p>
                  </article>
                ))}
              </div>
            )}
          </section>
        </div>
      )}
    </div>
  );
}
