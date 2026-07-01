/** 对话页面 —— 对话列表 + RAG 流式聊天（SSE over POST）。

路由：
  /agents/:agentId         选择 Agent 后开启对话
  /conversations            查看历史对话列表
  /conversations?agentId=X  筛选特定 Agent 的对话
*/

import { useState, useEffect, useRef, useCallback } from "react";
import { useParams, useSearchParams } from "react-router-dom";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import {
  fetchConversations,
  fetchMessages,
  deleteConversation,
} from "@/services/agent-api";
import { fetchAgent } from "@/services/agent-api";
import type { Message, Conversation } from "@/types";

interface RAGContextItem {
  content: string;
  filename: string;
  score: number;
}

export default function ConversationPage() {
  const { agentId } = useParams<{ agentId: string }>();
  const [searchParams] = useSearchParams();
  const queryClient = useQueryClient();

  const [activeConvId, setActiveConvId] = useState<string | null>(null);
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState("");
  const [streaming, setStreaming] = useState(false);
  const [streamingText, setStreamingText] = useState("");
  const [ragContext, setRagContext] = useState<{
    items: RAGContextItem[];
    took_ms: number;
  } | null>(null);
  const [error, setError] = useState<string | null>(null);

  const messagesEndRef = useRef<HTMLDivElement>(null);
  const abortRef = useRef<AbortController | null>(null);

  // Queries
  const { data: agent } = useQuery({
    queryKey: ["agent", agentId],
    queryFn: () => fetchAgent(agentId!),
    enabled: !!agentId,
  });

  const filterAgentId = agentId || searchParams.get("agentId") || undefined;

  const { data: convList } = useQuery({
    queryKey: ["conversations", filterAgentId],
    queryFn: () => fetchConversations(filterAgentId, 1, 50),
  });

  // Load messages when conversation switches
  useEffect(() => {
    if (!activeConvId) {
      setMessages([]);
      return;
    }
    fetchMessages(activeConvId, 1, 100).then((res) => setMessages(res.data));
  }, [activeConvId]);

  // Auto-scroll to bottom
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, streamingText]);

  // SSE chat —— 使用 Fetch API ReadableStream 解析 text/event-stream
  const sendMessage = useCallback(async () => {
    if (!input.trim() || !agentId || streaming) return;

    const userMessage = input.trim();
    setInput("");
    setStreaming(true);
    setStreamingText("");
    setRagContext(null);
    setError(null);

    // 乐观更新：先展示用户消息
    const optimisticUser: Message = {
      id: `temp-${Date.now()}`,
      conversation_id: activeConvId || "new",
      role: "user",
      content: userMessage,
      tokens_used: 0,
      created_at: new Date().toISOString(),
    };
    setMessages((prev) => [...prev, optimisticUser]);

    const controller = new AbortController();
    abortRef.current = controller;

    try {
      const response = await fetch(`/api/v1/agents/${agentId}/chat`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          content: userMessage,
          conversation_id: activeConvId,
        }),
        signal: controller.signal,
      });

      if (!response.ok) throw new Error(`HTTP ${response.status}`);

      const reader = response.body?.getReader();
      if (!reader) throw new Error("响应体不可读");

      const decoder = new TextDecoder();
      let buffer = "";
      let fullResponse = "";

      // SSE 协议解析：event: <type>\ndata: <payload>\n\n
      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split("\n");
        buffer = lines.pop() || "";

        let eventType = "";
        for (const line of lines) {
          if (line.startsWith("event: ")) {
            eventType = line.slice(7).trim();
          } else if (line.startsWith("data: ")) {
            const raw = line.slice(6);
            try {
              const parsed = JSON.parse(raw);

              switch (eventType) {
                case "context":
                  setRagContext(parsed);
                  break;
                case "done": {
                  if (parsed.conversation_id && !activeConvId) {
                    setActiveConvId(parsed.conversation_id);
                  }
                  const assistantMsg: Message = {
                    id: parsed.message_id || `msg-${Date.now()}`,
                    conversation_id: parsed.conversation_id || activeConvId || "new",
                    role: "assistant",
                    content: fullResponse,
                    tokens_used: 0,
                    created_at: new Date().toISOString(),
                  };
                  setMessages((prev) => [...prev, assistantMsg]);
                  queryClient.invalidateQueries({ queryKey: ["conversations"] });
                  break;
                }
                case "error":
                  setError(parsed.message || "对话出错，请重试");
                  break;
              }
            } catch {
              // 非 JSON data 视为 token 块的原始文本
              if (eventType === "token") {
                fullResponse += raw;
                setStreamingText(fullResponse);
              }
            }
          }
        }
      }
    } catch (err: unknown) {
      if (err instanceof DOMException && err.name === "AbortError") return;
      setError(err instanceof Error ? err.message : "网络错误，请检查后端是否启动");
    } finally {
      setStreaming(false);
      setStreamingText("");
      abortRef.current = null;
    }
  }, [input, agentId, activeConvId, streaming, queryClient]);

  const handleStop = () => abortRef.current?.abort();

  const conversations = (convList?.data ?? []) as Conversation[];

  // ── Render ──

  return (
    <div style={{ display: "flex", height: "calc(100vh - var(--topbar-height))" }}>
      {/* ── 左侧对话列表 ── */}
      <aside
        style={{
          width: 260,
          borderRight: "1px solid var(--border)",
          overflowY: "auto",
          padding: "16px 12px",
          background: "var(--deep)",
        }}
      >
        <div className="section-label" style={{ marginBottom: 12 }}>
          {agent ? agent.name : "对话列表"}
        </div>

        {agentId && (
          <button
            className="command-submit"
            style={{ width: "100%", marginBottom: 12, fontSize: 12 }}
            onClick={() => {
              setActiveConvId(null);
              setMessages([]);
              setRagContext(null);
            }}
          >
            + 新对话
          </button>
        )}

        {conversations.map((conv) => (
          <div
            key={conv.id}
            onClick={() => setActiveConvId(conv.id)}
            style={{
              padding: "10px 12px",
              borderRadius: "var(--radius-sm)",
              cursor: "pointer",
              fontSize: 13,
              color:
                activeConvId === conv.id ? "var(--accent-glow)" : "var(--text-muted)",
              background:
                activeConvId === conv.id ? "rgba(124,111,240,0.08)" : "transparent",
              marginBottom: 4,
              display: "flex",
              justifyContent: "space-between",
              alignItems: "center",
            }}
          >
            <div
              style={{
                overflow: "hidden",
                textOverflow: "ellipsis",
                whiteSpace: "nowrap",
                flex: 1,
              }}
            >
              {conv.title}
            </div>
            <button
              onClick={(e) => {
                e.stopPropagation();
                if (confirm("删除此对话？")) {
                  deleteConversation(conv.id).then(() => {
                    queryClient.invalidateQueries({ queryKey: ["conversations"] });
                    if (activeConvId === conv.id) {
                      setActiveConvId(null);
                      setMessages([]);
                    }
                  });
                }
              }}
              style={{
                background: "none",
                border: "none",
                color: "var(--text-dim)",
                cursor: "pointer",
                fontSize: 14,
                padding: "2px 4px",
                lineHeight: 1,
              }}
            >
              &#x2715;
            </button>
          </div>
        ))}

        {!agentId && conversations.length === 0 && (
          <p style={{ fontSize: 12, color: "var(--text-dim)", padding: 12 }}>
            请先选择 Agent 开始对话
          </p>
        )}
      </aside>

      {/* ── 右侧聊天区域 ── */}
      <main style={{ flex: 1, display: "flex", flexDirection: "column" }}>
        {/* 消息列表 */}
        <div style={{ flex: 1, overflowY: "auto", padding: "24px 32px" }}>
          {!agentId ? (
            <div className="page-placeholder">
              <h2 style={{ fontFamily: "var(--serif)", fontSize: 24 }}>
                选择 Agent 开始对话
              </h2>
              <p style={{ color: "var(--text-dim)" }}>
                前往 Agent 管理页面创建或选择一个 Agent
              </p>
            </div>
          ) : messages.length === 0 && !streaming ? (
            <div className="page-placeholder">
              <h2 style={{ fontFamily: "var(--serif)", fontSize: 24 }}>
                {agent?.name || "Agent"}
              </h2>
              <p style={{ color: "var(--text-dim)", maxWidth: 400, textAlign: "center" }}>
                {agent?.description || "输入消息开始与 Agent 对话"}
              </p>
              {agent?.knowledge_bases && agent.knowledge_bases.length > 0 && (
                <div style={{ marginTop: 12, fontSize: 12, color: "var(--text-muted)" }}>
                  已绑定知识库：{agent.knowledge_bases.map((k) => k.name).join("、")}
                </div>
              )}
            </div>
          ) : (
            <div>
              {messages.map((msg) => (
                <div
                  key={msg.id}
                  style={{
                    marginBottom: 20,
                    display: "flex",
                    flexDirection: "column",
                    alignItems: msg.role === "user" ? "flex-end" : "flex-start",
                  }}
                >
                  <div
                    style={{
                      maxWidth: "75%",
                      padding: "12px 18px",
                      borderRadius: "var(--radius)",
                      background:
                        msg.role === "user"
                          ? "rgba(124,111,240,0.12)"
                          : "var(--surface)",
                      border: "1px solid var(--border)",
                      fontSize: 14,
                      lineHeight: 1.7,
                      color: "var(--text-primary)",
                      whiteSpace: "pre-wrap",
                    }}
                  >
                    {msg.content}
                  </div>
                  <div style={{ fontSize: 10, color: "var(--text-dim)", marginTop: 4 }}>
                    {msg.role === "user" ? "你" : agent?.name || "Agent"}
                  </div>
                </div>
              ))}

              {/* 流式输出指示器 */}
              {streaming && streamingText && (
                <div style={{ marginBottom: 20 }}>
                  <div
                    style={{
                      maxWidth: "75%",
                      padding: "12px 18px",
                      borderRadius: "var(--radius)",
                      background: "var(--surface)",
                      border: "1px solid var(--accent)",
                      fontSize: 14,
                      lineHeight: 1.7,
                      color: "var(--text-primary)",
                      whiteSpace: "pre-wrap",
                    }}
                  >
                    {streamingText}
                    <span
                      style={{
                        display: "inline-block",
                        width: 8,
                        height: 14,
                        background: "var(--accent)",
                        marginLeft: 2,
                        animation: "pulseGlow 0.6s ease-in-out infinite",
                      }}
                    />
                  </div>
                </div>
              )}

              {streaming && !streamingText && (
                <div style={{ fontSize: 13, color: "var(--text-dim)", marginBottom: 20 }}>
                  检索知识库并生成回复...
                </div>
              )}

              <div ref={messagesEndRef} />
            </div>
          )}
        </div>

        {/* RAG 上下文引用条 */}
        {ragContext && ragContext.items.length > 0 && (
          <div
            style={{
              margin: "0 32px",
              padding: "10px 16px",
              background: "rgba(0,200,170,0.05)",
              border: "1px solid var(--border)",
              borderRadius: "var(--radius-sm)",
              fontSize: 11,
              color: "var(--text-muted)",
            }}
          >
            <div style={{ color: "var(--cyan)", marginBottom: 4, fontSize: 10 }}>
              检索到 {ragContext.items.length} 条参考文档
              （{ragContext.took_ms}ms）
            </div>
            {ragContext.items.slice(0, 3).map((item, i) => (
              <div key={i} style={{ marginBottom: 2, display: "flex", gap: 8 }}>
                <span style={{ color: "var(--cyan)", flexShrink: 0 }}>
                  [{(item.score * 100).toFixed(0)}%]
                </span>
                <span style={{ overflow: "hidden", textOverflow: "ellipsis" }}>
                  {item.filename}: {item.content.slice(0, 80)}...
                </span>
              </div>
            ))}
          </div>
        )}

        {/* 错误提示 */}
        {error && (
          <div
            style={{
              margin: "8px 32px",
              padding: "8px 16px",
              background: "rgba(232,72,120,0.1)",
              borderRadius: "var(--radius-sm)",
              fontSize: 12,
              color: "var(--rose)",
              display: "flex",
              alignItems: "center",
              justifyContent: "space-between",
            }}
          >
            <span>{error}</span>
            <button
              onClick={() => setError(null)}
              style={{
                background: "none",
                border: "none",
                color: "var(--rose)",
                cursor: "pointer",
              }}
            >
              关闭
            </button>
          </div>
        )}

        {/* 输入框 */}
        {agentId && (
          <div
            style={{
              padding: "16px 32px",
              borderTop: "1px solid var(--border)",
              background: "rgba(5,5,12,0.9)",
              backdropFilter: "blur(12px)",
            }}
          >
            <div className="command-bar" style={{ maxWidth: "100%", margin: 0 }}>
              <span className="command-prompt">&gt;</span>
              <input
                className="command-input"
                placeholder="输入消息，Enter 发送，Shift+Enter 换行"
                value={input}
                onChange={(e) => setInput(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === "Enter" && !e.shiftKey) {
                    e.preventDefault();
                    sendMessage();
                  }
                }}
                disabled={streaming}
              />
              {streaming ? (
                <button className="command-submit" onClick={handleStop}>
                  停止
                </button>
              ) : (
                <button
                  className="command-submit"
                  onClick={sendMessage}
                  disabled={!input.trim()}
                >
                  发送
                </button>
              )}
            </div>
          </div>
        )}
      </main>
    </div>
  );
}
