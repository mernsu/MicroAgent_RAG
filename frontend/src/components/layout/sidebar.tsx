import { NavLink } from "react-router-dom";
import { zhCN } from "@/i18n/zh-CN";

const navItems = [
  { to: "/", label: zhCN.nav.home, icon: "⌂" },
  { to: "/agents", label: zhCN.nav.agents, icon: "◇" },
  { to: "/knowledge", label: zhCN.nav.knowledge, icon: "▣" },
  { to: "/conversations", label: zhCN.nav.conversations, icon: "◎" },
  { to: "/settings", label: zhCN.nav.settings, icon: "⚙" },
];

export default function Sidebar() {
  return (
    <aside className="sidebar">
      <a href="/" className="sidebar-brand">
        <span className="sidebar-logo" />
        <span className="sidebar-title">{zhCN.common.appName}</span>
        <span className="sidebar-subtitle">{zhCN.common.appSubtitle}</span>
      </a>

      <nav className="sidebar-nav">
        {navItems.map((item) => (
          <NavLink
            key={item.to}
            to={item.to}
            end={item.to === "/"}
            className={({ isActive }) =>
              `sidebar-link${isActive ? " sidebar-link--active" : ""}`
            }
          >
            <span className="sidebar-link-icon">{item.icon}</span>
            {item.label}
          </NavLink>
        ))}
      </nav>

      <div className="sidebar-footer">
        <div className="sidebar-status">
          <span className="status-dot active" />
          <span>系统运行中</span>
        </div>
      </div>
    </aside>
  );
}
