/** 知识库管理页 —— 列表 + 创建 + 删除 + 文档管理 + 搜索 */

import { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import {
  fetchKnowledgeBases,
  createKnowledgeBase,
  deleteKnowledgeBase,
  fetchDocuments,
  uploadDocument,
  deleteDocument,
  searchKnowledgeBase,
} from "@/services/knowledge-api";
import type { KnowledgeBase, SearchResult } from "@/types";

export default function KnowledgePage() {
  const queryClient = useQueryClient();
  const [selectedKb, setSelectedKb] = useState<KnowledgeBase | null>(null);
  const [showCreate, setShowCreate] = useState(false);
  const [newName, setNewName] = useState("");
  const [newDesc, setNewDesc] = useState("");
  const [searchQuery, setSearchQuery] = useState("");
  const [searchResults, setSearchResults] = useState<SearchResult[]>([]);
  const [searchTime, setSearchTime] = useState(0);

  // KB list query
  const { data: kbList, isLoading } = useQuery({
    queryKey: ["knowledgeBases"],
    queryFn: () => fetchKnowledgeBases(1, 50),
  });

  // Documents query (when KB selected)
  const { data: docList } = useQuery({
    queryKey: ["documents", selectedKb?.id],
    queryFn: () => fetchDocuments(selectedKb!.id, 1, 50),
    enabled: !!selectedKb,
  });

  const createKb = useMutation({
    mutationFn: () => createKnowledgeBase({ name: newName, description: newDesc }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["knowledgeBases"] });
      setShowCreate(false);
      setNewName("");
      setNewDesc("");
    },
  });

  const deleteKb = useMutation({
    mutationFn: (id: string) => deleteKnowledgeBase(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["knowledgeBases"] });
      if (selectedKb) setSelectedKb(null);
    },
  });

  const handleUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file || !selectedKb) return;
    await uploadDocument(selectedKb.id, file);
    queryClient.invalidateQueries({ queryKey: ["documents", selectedKb.id] });
    queryClient.invalidateQueries({ queryKey: ["knowledgeBases"] });
  };

  const handleDeleteDoc = async (docId: string) => {
    await deleteDocument(docId);
    queryClient.invalidateQueries({ queryKey: ["documents", selectedKb?.id] });
    queryClient.invalidateQueries({ queryKey: ["knowledgeBases"] });
  };

  const handleSearch = async () => {
    if (!searchQuery.trim() || !selectedKb) return;
    const result = await searchKnowledgeBase(selectedKb.id, {
      query: searchQuery,
      top_k: 5,
      score_threshold: 0.3,
    });
    setSearchResults(result.data);
    setSearchTime(result.took_ms);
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
      {/* Header */}
      <div className="section-header" style={{ marginBottom: 24 }}>
        <div>
          <span className="section-label">知识库管理</span>
          <h2 style={{ fontFamily: "var(--serif)", fontSize: 28, marginTop: 4 }}>
            Knowledge Bases
          </h2>
        </div>
        <button className="command-submit" onClick={() => setShowCreate(true)}>
          + 新建知识库
        </button>
      </div>

      {/* Create KB inline form */}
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
            maxWidth: 500,
          }}
        >
          <input
            className="command-input"
            placeholder="知识库名称"
            value={newName}
            onChange={(e) => setNewName(e.target.value)}
            style={{ padding: "8px 12px", borderRadius: "var(--radius-sm)", background: "var(--deep)", border: "1px solid var(--border)" }}
          />
          <input
            className="command-input"
            placeholder="描述（可选）"
            value={newDesc}
            onChange={(e) => setNewDesc(e.target.value)}
            style={{ padding: "8px 12px", borderRadius: "var(--radius-sm)", background: "var(--deep)", border: "1px solid var(--border)" }}
          />
          <div style={{ display: "flex", gap: 8 }}>
            <button
              className="command-submit"
              onClick={() => createKb.mutate()}
              disabled={!newName.trim() || createKb.isPending}
            >
              {createKb.isPending ? "创建中..." : "创建"}
            </button>
            <button
              className="suggestion-chip"
              onClick={() => setShowCreate(false)}
              style={{ fontSize: 12 }}
            >
              取消
            </button>
          </div>
          {createKb.isError && (
            <p style={{ color: "var(--rose)", fontSize: 12 }}>
              {(createKb.error as Error)?.message || "创建失败"}
            </p>
          )}
        </div>
      )}

      {/* KB Grid */}
      <div className="agent-grid">
        {(kbList?.data ?? []).map((kb) => (
          <div
            key={kb.id}
            className={`agent-card ${selectedKb?.id === kb.id ? "agent-card--selected" : ""}`}
            onClick={() => setSelectedKb(kb)}
            style={
              selectedKb?.id === kb.id
                ? { borderColor: "var(--accent)", boxShadow: "0 0 24px rgba(124,111,240,0.15)" }
                : undefined
            }
          >
            <h3>{kb.name}</h3>
            <p style={{ fontSize: 12, minHeight: 36 }}>
              {kb.description || "暂无描述"}
            </p>
            <div className="card-meta">
              <span>
                文档 <b>{kb.doc_count}</b>
              </span>
              <span>
                分块 <b>{kb.chunk_count}</b>
              </span>
              <span>
                模型 <b>{kb.embedding_model}</b>
              </span>
            </div>
            <div style={{ marginTop: 16, display: "flex", gap: 8 }}>
              <button
                className="suggestion-chip"
                onClick={(e) => {
                  e.stopPropagation();
                  if (confirm(`确定删除知识库 "${kb.name}"？`)) deleteKb.mutate(kb.id);
                }}
              >
                删除
              </button>
            </div>
          </div>
        ))}
        {kbList?.data.length === 0 && (
          <div className="page-placeholder" style={{ minHeight: 120 }}>
            <p>暂无知识库，点击上方按钮创建</p>
          </div>
        )}
      </div>

      {/* KB Detail panel */}
      {selectedKb && (
        <div
          style={{
            background: "var(--surface)",
            border: "1px solid var(--border)",
            borderRadius: "var(--radius)",
            padding: 24,
            marginTop: 24,
          }}
        >
          <h3 style={{ fontFamily: "var(--serif)", fontSize: 20, marginBottom: 20 }}>
            {selectedKb.name} — 文档管理
          </h3>

          {/* Upload */}
          <div style={{ marginBottom: 24 }}>
            <label
              className="suggestion-chip"
              style={{ cursor: "pointer", display: "inline-block", padding: "8px 16px" }}
            >
              + 上传文档
              <input
                type="file"
                accept=".txt,.md,.pdf,.py,.json,.yaml,.csv,.html"
                onChange={handleUpload}
                style={{ display: "none" }}
              />
            </label>
            <span style={{ fontSize: 11, color: "var(--text-dim)", marginLeft: 12 }}>
              支持 .txt .md .pdf .py .json .yaml 等格式
            </span>
          </div>

          {/* Search */}
          <div className="command-bar" style={{ margin: "0 0 20px 0", maxWidth: "100%" }}>
            <input
              className="command-input"
              placeholder="搜索文档内容..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && handleSearch()}
            />
            <button className="command-submit" onClick={handleSearch}>
              搜索
            </button>
          </div>

          {/* Search Results */}
          {searchResults.length > 0 && (
            <div style={{ marginBottom: 24 }}>
              <div className="section-label" style={{ marginBottom: 12 }}>
                搜索结果 ({searchResults.length} 条，{searchTime}ms)
              </div>
              {searchResults.map((r, i) => (
                <div
                  key={i}
                  style={{
                    background: "var(--deep)",
                    border: "1px solid var(--border)",
                    borderRadius: "var(--radius-sm)",
                    padding: "12px 16px",
                    marginBottom: 8,
                    fontSize: 13,
                  }}
                >
                  <div style={{ color: "var(--text-muted)", fontSize: 11, marginBottom: 4 }}>
                    相关度: {(r.score * 100).toFixed(0)}% | 文件: {String(r.metadata?.filename || "—")}
                  </div>
                  <div style={{ lineHeight: 1.6, color: "var(--text-primary)" }}>
                    {r.content.slice(0, 300)}
                    {r.content.length > 300 ? "..." : ""}
                  </div>
                </div>
              ))}
            </div>
          )}

          {/* Document list */}
          <div>
            <span className="section-label">已上传文档</span>
            {(docList?.data ?? []).length === 0 ? (
              <p style={{ color: "var(--text-dim)", fontSize: 13, marginTop: 8 }}>
                暂无文档
              </p>
            ) : (
              (docList?.data ?? []).map((doc) => (
                <div
                  key={doc.id}
                  className="activity-item"
                  style={{ alignItems: "center" }}
                >
                  <div className={`activity-icon ${doc.status === "ready" ? "done" : doc.status === "failed" ? "error" : "running"}`}>
                    {doc.status === "ready" ? "✓" : doc.status === "failed" ? "✗" : "○"}
                  </div>
                  <div className="activity-content" style={{ flex: 1 }}>
                    <div className="activity-title">{doc.filename}</div>
                    <div className="activity-detail">
                      {doc.chunk_count} 个分块 · {(doc.size_bytes / 1024).toFixed(1)} KB · {doc.status}
                    </div>
                  </div>
                  <button
                    className="suggestion-chip"
                    onClick={() => handleDeleteDoc(doc.id)}
                    style={{ fontSize: 10 }}
                  >
                    删除
                  </button>
                </div>
              ))
            )}
          </div>
        </div>
      )}
    </div>
  );
}
