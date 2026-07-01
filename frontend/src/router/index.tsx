import { createBrowserRouter } from "react-router-dom";
import AppLayout from "@/components/layout/app-layout";
import HomePage from "@/pages/home-page";
import AgentsPage from "@/pages/agents-page";
import KnowledgePage from "@/pages/knowledge-page";
import ConversationPage from "@/pages/conversation-page";
import SettingsPage from "@/pages/settings-page";

export const router = createBrowserRouter([
  {
    path: "/",
    element: <AppLayout />,
    children: [
      { index: true, element: <HomePage /> },
      { path: "agents", element: <AgentsPage /> },
      { path: "agents/:agentId", element: <ConversationPage /> },
      { path: "knowledge", element: <KnowledgePage /> },
      { path: "conversations", element: <ConversationPage /> },
      { path: "settings", element: <SettingsPage /> },
    ],
  },
]);
