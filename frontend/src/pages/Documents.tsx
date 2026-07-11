import { FormEvent, useEffect, useRef, useState } from "react";
import { api, Document, formatBytes, formatDate } from "../api/client";

export default function Documents() {
  const [documents, setDocuments] = useState<Document[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [filename, setFilename] = useState("notes.txt");
  const [content, setContent] = useState("");
  const [tags, setTags] = useState("");
  const fileInputRef = useRef<HTMLInputElement>(null);

  const loadDocuments = () => {
    setLoading(true);
    api
      .listDocuments()
      .then((res) => setDocuments(res.documents))
      .catch((err: Error) => setError(err.message))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadDocuments();
  }, []);

  const handleCreate = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    setMessage(null);
    try {
      const tagList = tags.split(",").map((t) => t.trim()).filter(Boolean);
      await api.createDocument(filename, content, tagList);
      setContent("");
      setMessage("Document created and index rebuilt.");
      loadDocuments();
    } catch (err) {
      setError((err as Error).message);
    }
  };

  const handleUpload = async (e: FormEvent) => {
    e.preventDefault();
    const file = fileInputRef.current?.files?.[0];
    if (!file) {
      setError("Select a file to upload.");
      return;
    }
    setError(null);
    setMessage(null);
    try {
      await api.uploadDocument(file, tags);
      if (fileInputRef.current) fileInputRef.current.value = "";
      setMessage(`Uploaded ${file.name} and rebuilt index.`);
      loadDocuments();
    } catch (err) {
      setError((err as Error).message);
    }
  };

  const handleImportSamples = async () => {
    setError(null);
    setMessage(null);
    try {
      const res = await api.importSamples();
      setMessage(`Imported ${res.total} sample document(s).`);
      loadDocuments();
    } catch (err) {
      setError((err as Error).message);
    }
  };

  const handleDelete = async (id: string, name: string) => {
    if (!confirm(`Delete "${name}"?`)) return;
    setError(null);
    try {
      await api.deleteDocument(id);
      setMessage(`Deleted ${name}.`);
      loadDocuments();
    } catch (err) {
      setError((err as Error).message);
    }
  };

  return (
    <div className="page">
      <header className="page-header">
        <div>
          <h2>Documents</h2>
          <p>Upload, list, and manage knowledge base files</p>
        </div>
        <button className="btn secondary" onClick={handleImportSamples}>
          Import Samples
        </button>
      </header>

      {error && <div className="alert error">{error}</div>}
      {message && <div className="alert success">{message}</div>}

      <div className="panel-grid">
        <section className="panel">
          <h3>Create Document</h3>
          <form onSubmit={handleCreate} className="form">
            <label>
              Filename
              <input value={filename} onChange={(e) => setFilename(e.target.value)} required />
            </label>
            <label>
              Tags (comma-separated)
              <input value={tags} onChange={(e) => setTags(e.target.value)} placeholder="rag, tutorial" />
            </label>
            <label>
              Content
              <textarea
                value={content}
                onChange={(e) => setContent(e.target.value)}
                rows={6}
                required
                placeholder="Paste document text here..."
              />
            </label>
            <button type="submit" className="btn primary">
              Create & Index
            </button>
          </form>
        </section>

        <section className="panel">
          <h3>Upload File</h3>
          <form onSubmit={handleUpload} className="form">
            <label>
              File (.txt, .md, .csv)
              <input ref={fileInputRef} type="file" accept=".txt,.md,.csv" required />
            </label>
            <label>
              Tags (comma-separated)
              <input value={tags} onChange={(e) => setTags(e.target.value)} placeholder="optional" />
            </label>
            <button type="submit" className="btn primary">
              Upload & Index
            </button>
          </form>
        </section>
      </div>

      <section className="panel">
        <h3>Document Library ({documents.length})</h3>
        {loading ? (
          <div className="loading">Loading documents...</div>
        ) : documents.length === 0 ? (
          <p className="muted">No documents yet. Create one or import samples to get started.</p>
        ) : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Filename</th>
                  <th>Size</th>
                  <th>Chunks</th>
                  <th>Tags</th>
                  <th>Created</th>
                  <th></th>
                </tr>
              </thead>
              <tbody>
                {documents.map((doc) => (
                  <tr key={doc.id}>
                    <td>{doc.filename}</td>
                    <td>{formatBytes(doc.size_bytes)}</td>
                    <td>{doc.chunk_count}</td>
                    <td>
                      <div className="chip-row">
                        {doc.tags.map((tag) => (
                          <span key={tag} className="chip">
                            {tag}
                          </span>
                        ))}
                      </div>
                    </td>
                    <td>{formatDate(doc.created_at)}</td>
                    <td>
                      <button
                        className="btn danger small"
                        onClick={() => handleDelete(doc.id, doc.filename)}
                      >
                        Delete
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  );
}
