import { useState } from "react";
import { zhCN } from "@/i18n/zh-CN";

export default function CommandBar() {
  const [value, setValue] = useState("");

  const handleSubmit = () => {
    if (!value.trim()) return;
    console.log("调度任务:", value);
    setValue("");
  };

  return (
    <div>
      <div className="command-bar">
        <span className="command-prompt">&gt;</span>
        <input
          className="command-input"
          type="text"
          placeholder={zhCN.home.commandPlaceholder}
          value={value}
          onChange={(e) => setValue(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && handleSubmit()}
        />
        <button className="command-submit" onClick={handleSubmit}>
          {zhCN.home.dispatch}
        </button>
      </div>
      <div className="suggestions">
        <span>{zhCN.home.tryIt}</span>
        {zhCN.home.suggestions.map((s) => (
          <span
            key={s}
            className="suggestion-chip"
            onClick={() => setValue(s)}
          >
            {s}
          </span>
        ))}
      </div>
    </div>
  );
}
