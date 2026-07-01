/** 知识库 + 文档 + 搜索 API */

import apiClient from "./api-client";
import type {
  KnowledgeBase,
  KnowledgeBaseCreateRequest,
  DocumentItem,
  SearchRequest,
  SearchResponse,
  PaginatedResponse,
} from "@/types";

// ── Knowledge Base CRUD ──

export async function fetchKnowledgeBases(page = 1, size = 20) {
  const { data } = await apiClient.get<PaginatedResponse<KnowledgeBase>>(
    "/knowledge-bases",
    { params: { page, size } }
  );
  return data;
}

export async function fetchKnowledgeBase(id: string) {
  const { data } = await apiClient.get<KnowledgeBase>(`/knowledge-bases/${id}`);
  return data;
}

export async function createKnowledgeBase(payload: KnowledgeBaseCreateRequest) {
  const { data } = await apiClient.post<KnowledgeBase>("/knowledge-bases", payload);
  return data;
}

export async function deleteKnowledgeBase(id: string) {
  await apiClient.delete(`/knowledge-bases/${id}`);
}

// ── Document ──

export async function fetchDocuments(
  kbId: string,
  page = 1,
  size = 20
): Promise<PaginatedResponse<DocumentItem>> {
  const { data } = await apiClient.get(`/knowledge-bases/${kbId}/documents`, {
    params: { page, size },
  });
  return data;
}

export async function uploadDocument(kbId: string, file: File): Promise<DocumentItem> {
  const form = new FormData();
  form.append("file", file);
  const { data } = await apiClient.post<DocumentItem>(
    `/knowledge-bases/${kbId}/documents`,
    form,
    { headers: { "Content-Type": "multipart/form-data" } }
  );
  return data;
}

export async function deleteDocument(documentId: string): Promise<void> {
  await apiClient.delete(`/knowledge-bases/documents/${documentId}`);
}

// ── Search ──

export async function searchKnowledgeBase(
  kbId: string,
  payload: SearchRequest
): Promise<SearchResponse> {
  const { data } = await apiClient.post<SearchResponse>(
    `/knowledge-bases/${kbId}/search`,
    payload
  );
  return data;
}
