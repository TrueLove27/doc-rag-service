const API_BASE = import.meta.env.VITE_API_BASE_URL || "/api/v1";

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    headers: {
      "Content-Type": "application/json",
      ...options?.headers,
    },
    ...options,
  });

  if (!response.ok) {
    const errorBody = await response.json().catch(() => ({ detail: response.statusText }));
    throw new Error(errorBody.detail || `Request failed: ${response.status}`);
  }

  if (response.status === 204) {
    return undefined as T;
  }

  return response.json();
}

export interface Document {
  id: string;
  filename: string;
  size_bytes: number;
  content_type: string;
  tags: string[];
  chunk_count: number;
  created_at: string;
  updated_at: string;
}

export interface DocumentListResponse {
  total: number;
  documents: Document[];
}

export interface ChunkResult {
  chunk_id: string;
  document_id: string;
  document_name: string;
  text: string;
  score: number;
  chunk_index: number;
}

export interface QueryResponse {
  question: string;
  answer: string;
  sources: ChunkResult[];
  retrieval_time_ms: number;
  total_time_ms: number;
}

export interface IndexStatus {
  is_built: boolean;
  document_count: number;
  chunk_count: number;
  vocabulary_size: number;
  last_built_at: string | null;
  index_size_bytes: number;
}

export interface IndexBuildResponse {
  success: boolean;
  message: string;
  document_count: number;
  chunk_count: number;
  build_time_ms: number;
}

export interface StatsResponse {
  document_count: number;
  total_size_bytes: number;
  chunk_count: number;
  index_built: boolean;
  last_query_at: string | null;
  total_queries: number;
  top_tags: { tag: string; count: number }[];
}

export interface HealthResponse {
  status: string;
  version: string;
  timestamp: string;
}

export const api = {
  health: () => request<HealthResponse>("/health"),

  getStats: () => request<StatsResponse>("/stats"),

  listDocuments: () => request<DocumentListResponse>("/documents"),

  createDocument: (filename: string, content: string, tags: string[] = []) =>
    request<Document>("/documents", {
      method: "POST",
      body: JSON.stringify({ filename, content, tags }),
    }),

  uploadDocument: async (file: File, tags: string = "") => {
    const formData = new FormData();
    formData.append("file", file);
    formData.append("tags", tags);

    const response = await fetch(`${API_BASE}/documents/upload`, {
      method: "POST",
      body: formData,
    });

    if (!response.ok) {
      const errorBody = await response.json().catch(() => ({ detail: response.statusText }));
      throw new Error(errorBody.detail || "Upload failed");
    }

    return response.json() as Promise<Document>;
  },

  deleteDocument: (id: string) =>
    request<void>(`/documents/${id}`, { method: "DELETE" }),

  importSamples: () =>
    request<DocumentListResponse>("/documents/import-samples", { method: "POST" }),

  query: (question: string, top_k?: number) =>
    request<QueryResponse>("/query", {
      method: "POST",
      body: JSON.stringify({ question, top_k }),
    }),

  getIndexStatus: () => request<IndexStatus>("/index/status"),

  buildIndex: () =>
    request<IndexBuildResponse>("/index/build", { method: "POST" }),

  clearIndex: () => request<void>("/index", { method: "DELETE" }),
};

export function formatBytes(bytes: number): string {
  if (bytes === 0) return "0 B";
  const units = ["B", "KB", "MB", "GB"];
  const i = Math.floor(Math.log(bytes) / Math.log(1024));
  return `${(bytes / Math.pow(1024, i)).toFixed(1)} ${units[i]}`;
}

export function formatDate(iso: string | null): string {
  if (!iso) return "—";
  return new Date(iso).toLocaleString();
}
