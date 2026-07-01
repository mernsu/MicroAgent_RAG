/** 知识库相关类型 */

export type DocumentStatus = "pending" | "indexing" | "ready" | "failed";

export interface KnowledgeBase {
  id: string;
  name: string;
  description: string;
  embedding_model: string;
  doc_count: number;
  chunk_count: number;
  total_size_bytes: number;
  status: string;
  created_at: string;
  updated_at: string;
}

export interface KnowledgeBaseCreateRequest {
  name: string;
  description?: string;
  embedding_model?: string;
}

export interface DocumentItem {
  id: string;
  filename: string;
  knowledge_base_id: string;
  chunk_count: number;
  size_bytes: number;
  status: DocumentStatus;
  mime_type: string;
  created_at: string;
}

export interface SearchResult {
  content: string;
  metadata: Record<string, unknown>;
  score: number;
  document_id: string | null;
  knowledge_base_id: string | null;
}

export interface SearchRequest {
  query: string;
  top_k?: number;
  knowledge_base_ids?: string[];
  score_threshold?: number;
}

export interface SearchResponse {
  data: SearchResult[];
  query: string;
  took_ms: number;
}
