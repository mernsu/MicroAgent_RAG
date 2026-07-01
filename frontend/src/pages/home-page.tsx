import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { fetchAgents } from "@/services/agent-api";
import { zhCN } from "@/i18n/zh-CN";
import CommandBar from "@/components/common/command-bar";
import AgentCard from "@/components/common/agent-card";
import ActivityItem from "@/components/common/activity-item";

const activities = [
  { timestamp: "14:32", type: "done" as const, title: "Code Reviewer 完成了 PR #128 分析", detail: "3 条建议 · 0 严重问题 · 2.1s" },
  { timestamp: "14:18", type: "running" as const, title: "Data Analyzer 正在执行销售报表查询", detail: "连接至 analytics-db · 进行中" },
  { timestamp: "13:55", type: "done" as const, title: "Docs Writer 重新生成了 API 参考文档", detail: "已记录 42 个接口 · 5.8s" },
  { timestamp: "13:41", type: "error" as const, title: "Deploy Guardian 健康检查失败", detail: "连接超时 · 60s 后重试" },
];

export default function HomePage() {
  const { data } = useQuery({
    queryKey: ["agents", "active"],
    queryFn: () => fetchAgents(1, 4),
  });

  const agents = data?.data ?? [];

  return (
    <div className="home-page">
      {/* Hero */}
      <section className="hero">
        <span className="hero-tag">{zhCN.home.heroTag}</span>
        <h1>
          {zhCN.home.heroTitle}
          <em>{zhCN.home.heroTitleEm}</em>
          {zhCN.home.heroTitleAfter}
        </h1>
        <p className="hero-description">{zhCN.home.heroDesc}</p>
        <CommandBar />
      </section>

      {/* Active Agents */}
      <section className="section">
        <div className="section-header">
          <span className="section-label">{zhCN.home.activeAgents}</span>
          <Link to="/agents" className="section-link">
            {zhCN.home.viewAll} &rarr;
          </Link>
        </div>
        <div className="agent-grid">
          {agents.length > 0
            ? agents.map((agent) => <AgentCard key={agent.id} agent={agent} />)
            : placeholderAgents.map((agent) => (
                <AgentCard key={agent.id} agent={agent} />
              ))}
        </div>
      </section>

      {/* Pulse Line */}
      <div className="pulse-line" />

      {/* Recent Activity */}
      <section className="activity-feed">
        <div className="section-header">
          <span className="section-label">{zhCN.home.recentActivity}</span>
          <Link to="/conversations" className="section-link">
            {zhCN.home.fullLog} &rarr;
          </Link>
        </div>
        {activities.map((a, i) => (
          <ActivityItem key={i} {...a} />
        ))}
      </section>

      {/* Footer */}
      <footer className="footer">
        <span>MicroAgent &copy; 2026</span>
        <div className="footer-stats">
          <div className="footer-stat">Agents: <span className="value">4</span></div>
          <div className="footer-stat">今日任务: <span className="value">22</span></div>
          <div className="footer-stat">成功率: <span className="value">96.8%</span></div>
        </div>
      </footer>
    </div>
  );
}

const placeholderAgents = [
  { id: "1", name: "Code Reviewer", description: "分析 PR 中的错误、风格问题和安全漏洞。", status: "active" as const, agent_type: "reviewer", task_count: 12, created_at: "", updated_at: "" },
  { id: "2", name: "Docs Writer", description: "生成和维护 API 文档、更新日志和 README。", status: "idle" as const, agent_type: "writer", task_count: 7, created_at: "", updated_at: "" },
  { id: "3", name: "Data Analyzer", description: "连接数据库、执行查询并生成可视化报告。", status: "active" as const, agent_type: "analyzer", task_count: 3, created_at: "", updated_at: "" },
  { id: "4", name: "Deploy Guardian", description: "监控 CI/CD 流水线，可回滚有问题的发布。", status: "offline" as const, agent_type: "guardian", task_count: 0, created_at: "", updated_at: "" },
];
