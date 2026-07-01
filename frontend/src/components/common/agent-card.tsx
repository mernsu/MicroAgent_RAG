import type { Agent } from "@/types";
import StatusDot from "./status-dot";

interface AgentCardProps {
  agent: Agent;
  onClick?: () => void;
}

export default function AgentCard({ agent, onClick }: AgentCardProps) {
  return (
    <article className="agent-card" onClick={onClick}>
      <StatusDot status={agent.status} />
      <h3>{agent.name}</h3>
      <p>{agent.description}</p>
      <div className="card-meta">
        <span>
          任务: <b>{agent.task_count}</b>
        </span>
      </div>
    </article>
  );
}
