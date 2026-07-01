/** 对话相关类型 */

export type MessageRole = "user" | "assistant" | "system" | "tool";

export interface Message {
  id: string;
  conversation_id: string;
  role: MessageRole;
  content: string;
  tokens_used: number;
  created_at: string;
}

export interface Conversation {
  id: string;
  title: string;
  agent_id: string | null;
  message_count: number;
  created_at: string;
  updated_at: string;
}
