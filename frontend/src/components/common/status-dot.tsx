interface StatusDotProps {
  status: "active" | "idle" | "offline";
}

const labels: Record<string, string> = {
  active: "运行中",
  idle: "空闲",
  offline: "离线",
};

export default function StatusDot({ status }: StatusDotProps) {
  return (
    <div className="card-status">
      <span className={`status-dot ${status}`} />
      <span className="status-label">{labels[status]}</span>
    </div>
  );
}
