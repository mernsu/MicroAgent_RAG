interface ActivityItemProps {
  timestamp: string;
  type: "done" | "running" | "error";
  title: string;
  detail: string;
}

const icons: Record<string, string> = {
  done: "✓",
  running: "→",
  error: "✗",
};

export default function ActivityItem({ timestamp, type, title, detail }: ActivityItemProps) {
  return (
    <div className="activity-item">
      <span className="activity-timestamp">{timestamp}</span>
      <div className={`activity-icon ${type}`}>{icons[type]}</div>
      <div className="activity-content">
        <div className="activity-title">{title}</div>
        <div className="activity-detail">{detail}</div>
      </div>
    </div>
  );
}
