/** Agent 相关类型 */

export type AgentStatus = "active" | "idle" | "offline";

export interface KnowledgeBaseSummary {
  id: string;
  name: string;
  description: string;
  embedding_model: string;
  doc_count: number;
  status: string;
  created_at: string;
  updated_at: string;
}

export interface Agent {
  id: string;
  name: string;
  description: string;
  agent_type: string;
  status: AgentStatus;
  task_count: number;
  created_at: string;
}

export interface AgentDetail extends Agent {
  config: Record<string, unknown>;
  knowledge_bases: KnowledgeBaseSummary[];
  updated_at: string;
}

export interface AgentCreateRequest {
  name: string;
  description?: string;
  agent_type?: string;
  config?: Record<string, unknown>;
  knowledge_base_ids?: string[];
}

export interface AgentUpdateRequest {
  name?: string;
  description?: string;
  config?: Record<string, unknown>;
  status?: AgentStatus;
  knowledge_base_ids?: string[];
}
