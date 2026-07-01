/** Agent + Conversation API */

import apiClient from "./api-client";
import type {
  Agent,
  AgentDetail,
  AgentCreateRequest,
  AgentUpdateRequest,
  Conversation,
  Message,
  PaginatedResponse,
} from "@/types";

// ── Agent CRUD ──

export async function fetchAgents(
  page = 1,
  size = 20,
  agentType?: string
): Promise<PaginatedResponse<Agent>> {
  const params: Record<string, unknown> = { page, size };
  if (agentType) params.agent_type = agentType;
  const { data } = await apiClient.get("/agents", { params });
  return data;
}

export async function fetchAgent(id: string): Promise<AgentDetail> {
  const { data } = await apiClient.get<AgentDetail>(`/agents/${id}`);
  return data;
}

export async function createAgent(payload: AgentCreateRequest): Promise<AgentDetail> {
  const { data } = await apiClient.post<AgentDetail>("/agents", payload);
  return data;
}

export async function updateAgent(
  id: string,
  payload: AgentUpdateRequest
): Promise<AgentDetail> {
  const { data } = await apiClient.put<AgentDetail>(`/agents/${id}`, payload);
  return data;
}

export async function deleteAgent(id: string): Promise<void> {
  await apiClient.delete(`/agents/${id}`);
}

// ── Conversation ──

export async function fetchConversations(
  agentId?: string,
  page = 1,
  size = 20
): Promise<PaginatedResponse<Conversation>> {
  const params: Record<string, unknown> = { page, size };
  if (agentId) params.agent_id = agentId;
  const { data } = await apiClient.get("/conversations", { params });
  return data;
}

export async function createConversation(
  title: string,
  agentId?: string
): Promise<Conversation> {
  const { data } = await apiClient.post<Conversation>("/conversations", {
    title,
    agent_id: agentId,
  });
  return data;
}

export async function fetchMessages(
  conversationId: string,
  page = 1,
  size = 50
): Promise<PaginatedResponse<Message>> {
  const { data } = await apiClient.get(
    `/conversations/${conversationId}/messages`,
    { params: { page, size } }
  );
  return data;
}

export async function deleteConversation(conversationId: string): Promise<void> {
  await apiClient.delete(`/conversations/${conversationId}`);
}
