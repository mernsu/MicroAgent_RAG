import { Outlet } from "react-router-dom";
import Sidebar from "./sidebar";
import TopBar from "./top-bar";

export default function AppLayout() {
  return (
    <div className="app-shell">
      <Sidebar />
      <div className="app-main">
        <TopBar />
        <main className="app-content">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
