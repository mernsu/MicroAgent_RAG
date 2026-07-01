/** Agent 管理页 —— 列表 + 创建 + 编辑 + 删除 + 知识库绑定 */

import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import {
  fetchAgents,
  createAgent,
  deleteAgent,
  updateAgent,
} from "@/services/agent-api";
import { fetchKnowledgeBases } from "@/services/knowledge-api";
import type { Agent } from "@/types";

export default function AgentsPage() {
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const [showCreate, setShowCreate] = useState(false);
  const [editingId, setEditingId] = useState<string | null>(null);

  // Form state
  const [formName, setFormName] = useState("");
  const [formDesc, setFormDesc] = useState("");
  const [formType, setFormType] = useState("general");
  const [selectedKbIds, setSelectedKbIds] = useState<string[]>([]);

  const { data: agentList, isLoading } = useQuery({
    queryKey: ["agents"],
    queryFn: () => fetchAgents(1, 50),
  });

  // For edit form, we need full agent detail
  const { data: kbList } = useQuery({
    queryKey: ["knowledgeBases"],
    queryFn: () => fetchKnowledgeBases(1, 50),
  });

  const createAgentMutation = useMutation({
    mutationFn: () =>
      createAgent({
        name: formName,
        description: formDesc,
        agent_type: formType,
        knowledge_base_ids: selectedKbIds,
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["agents"] });
      resetForm();
    },
  });

  const updateAgentMutation = useMutation({
    mutationFn: (id: string) =>
      updateAgent(id, {
        name: formName,
        description: formDesc,
        knowledge_base_ids: selectedKbIds,
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["agents"] });
      resetForm();
    },
  });

  const deleteAgentMutation = useMutation({
    mutationFn: (id: string) => deleteAgent(id),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["agents"] }),
  });

  const resetForm = () => {
    setShowCreate(false);
    setEditingId(null);
    setFormName("");
    setFormDesc("");
    setFormType("general");
    setSelectedKbIds([]);
  };

  const startEdit = (agent: Agent) => {
    setEditingId(agent.id);
    setFormName(agent.name);
    setFormDesc(agent.description);
    setFormType(agent.agent_type);
    setSelectedKbIds([]); // We'd need full detail to pre-fill KbIds
    setShowCreate(true);
  };

  const toggleKb = (id: string) => {
    setSelectedKbIds((prev) =>
      prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id]
    );
  };

  if (isLoading) {
    return (
      <div className="page-placeholder">
        <div className="status-dot idle" />
        <p>加载中...</p>
      </div>
    );
  }

  return (
    <div style={{ paddingTop: 32 }}>
      <div className="section-header" style={{ marginBottom: 24 }}>
        <div>
          <span className="section-label">Agent 管理</span>
          <h2 style={{ fontFamily: "var(--serif)", fontSize: 28, marginTop: 4 }}>
            Agents
          </h2>
        </div>
        <button className="command-submit" onClick={() => setShowCreate(true)}>
          + 新建 Agent
        </button>
      </div>

      {/* Create / Edit form */}
      {showCreate && (
        <div
          style={{
            background: "var(--surface)",
            border: "1px solid var(--border-glow)",
            borderRadius: "var(--radius)",
            padding: 24,
            marginBottom: 24,
            display: "flex",
            flexDirection: "column",
            gap: 12,
            maxWidth: 520,
          }}
        >
          <h4 style={{ fontFamily: "var(--serif)", fontSize: 16, marginBottom: 4 }}>
            {editingId ? "编辑 Agent" : "创建新 Agent"}
          </h4>
          <input
            placeholder="Agent 名称"
            value={formName}
            onChange={(e) => setFormName(e.target.value)}
            style={{
              padding: "8px 12px",
              borderRadius: "var(--radius-sm)",
              background: "var(--deep)",
              border: "1px solid var(--border)",
              color: "var(--text-primary)",
              fontFamily: "var(--mono)",
              fontSize: 13,
            }}
          />
          <input
            placeholder="描述"
            value={formDesc}
            onChange={(e) => setFormDesc(e.target.value)}
            style={{
              padding: "8px 12px",
              borderRadius: "var(--radius-sm)",
              background: "var(--deep)",
              border: "1px solid var(--border)",
              color: "var(--text-primary)",
              fontFamily: "var(--mono)",
              fontSize: 13,
            }}
          />
          <select
            value={formType}
            onChange={(e) => setFormType(e.target.value)}
            style={{
              padding: "8px 12px",
              borderRadius: "var(--radius-sm)",
              background: "var(--deep)",
              border: "1px solid var(--border)",
              color: "var(--text-primary)",
              fontFamily: "var(--mono)",
              fontSize: 13,
            }}
          >
            <option value="general">通用 Agent</option>
            <option value="rag">RAG 知识检索 Agent</option>
            <option value="code_reviewer">代码审查 Agent</option>
          </select>

          {/* KB selector */}
          <div>
            <span className="section-label" style={{ fontSize: 10 }}>
              绑定知识库
            </span>
            <div style={{ display: "flex", flexWrap: "wrap", gap: 6, marginTop: 8 }}>
              {(kbList?.data ?? []).map((kb) => (
                <button
                  key={kb.id}
                  className="suggestion-chip"
                  onClick={() => toggleKb(kb.id)}
                  style={{
                    background: selectedKbIds.includes(kb.id)
                      ? "rgba(124,111,240,0.15)"
                      : undefined,
                    borderColor: selectedKbIds.includes(kb.id)
                      ? "var(--accent)"
                      : undefined,
                    color: selectedKbIds.includes(kb.id)
                      ? "var(--accent-glow)"
                      : undefined,
                  }}
                >
                  {kb.name}
                </button>
              ))}
              {!kbList?.data.length && (
                <span style={{ fontSize: 12, color: "var(--text-dim)" }}>
                  暂无可用知识库
                </span>
              )}
            </div>
          </div>

          <div style={{ display: "flex", gap: 8, marginTop: 8 }}>
            <button
              className="command-submit"
              onClick={() => {
                if (editingId) {
                  updateAgentMutation.mutate(editingId);
                } else {
                  createAgentMutation.mutate();
                }
              }}
              disabled={
                !formName.trim() ||
                createAgentMutation.isPending ||
                updateAgentMutation.isPending
              }
            >
              {createAgentMutation.isPending || updateAgentMutation.isPending
                ? "处理中..."
                : editingId
                  ? "保存修改"
                  : "创建"}
            </button>
            <button
              className="suggestion-chip"
              onClick={resetForm}
              style={{ fontSize: 12 }}
            >
              取消
            </button>
          </div>
        </div>
      )}

      {/* Agent Grid */}
      <div className="agent-grid">
        {(agentList?.data ?? []).map((agent) => (
          <div key={agent.id} className="agent-card">
            <div className="card-status">
              <div className={`status-dot ${agent.status}`} />
              <span className="status-label">
                {agent.status === "active" ? "运行中" : agent.status === "idle" ? "空闲" : "离线"}
              </span>
            </div>
            <h3>{agent.name}</h3>
            <p>{agent.description || "暂无描述"}</p>
            <div className="card-meta" style={{ marginBottom: 16 }}>
              <span>
                类型 <b>{agent.agent_type}</b>
              </span>
              <span>
                任务 <b>{agent.task_count}</b>
              </span>
            </div>
            <div style={{ display: "flex", gap: 8 }}>
              <button
                className="command-submit"
                onClick={() => navigate(`/agents/${agent.id}`)}
                style={{ fontSize: 11, padding: "6px 12px" }}
              >
                开始对话
              </button>
              <button
                className="suggestion-chip"
                onClick={() => startEdit(agent)}
              >
                编辑
              </button>
              <button
                className="suggestion-chip"
                onClick={() => {
                  if (confirm(`确定删除 Agent "${agent.name}"？`))
                    deleteAgentMutation.mutate(agent.id);
                }}
              >
                删除
              </button>
            </div>
          </div>
        ))}
        {agentList?.data.length === 0 && (
          <div className="page-placeholder" style={{ minHeight: 120 }}>
            <p>暂无 Agent，点击上方按钮创建</p>
          </div>
        )}
      </div>
    </div>
  );
}
