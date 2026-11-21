import "bootstrap/dist/css/bootstrap.min.css";
import "./custom.css";
import React, { useCallback, useEffect, useState } from "react";
import { Nav, Tab } from "react-bootstrap";
import { FolderOpen, Lightbulb, ListChecks, MessageCircle } from "lucide-react";
import Header from "./components/Header";
import Chat from "./components/Chat";
import Tips from "./components/Tips";
import QuickLinks from "./components/QuickLinks";
import UserStory from "./components/UserStory";
import { KEYS, load, save } from "./storage";

export type Theme = "light" | "dark";

/** A question another tab hands to the chat. `send: false` only fills the box. */
export interface ChatRequest {
  text: string;
  send: boolean;
  nonce: number;
}

function initialTheme(): Theme {
  const saved = load<Theme | null>(KEYS.theme, null);
  if (saved === "light" || saved === "dark") return saved;
  try {
    return window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
  } catch {
    return "light";
  }
}

const TABS = [
  { key: "chat", label: "Chat", Icon: MessageCircle },
  { key: "tips", label: "Daily Tips", Icon: Lightbulb },
  { key: "docs", label: "Documents", Icon: FolderOpen },
  { key: "stories", label: "User Stories", Icon: ListChecks },
];

function App() {
  const [tab, setTab] = useState("chat");
  const [theme, setTheme] = useState<Theme>(initialTheme);
  const [chatRequest, setChatRequest] = useState<ChatRequest | null>(null);

  useEffect(() => {
    document.documentElement.setAttribute("data-bs-theme", theme);
    save(KEYS.theme, theme);
  }, [theme]);

  // Lets the Tips and User Stories tabs open the chat with a question.
  const askBuddy = useCallback((text: string, send = true) => {
    setChatRequest({ text, send, nonce: Date.now() });
    setTab("chat");
  }, []);

  return (
    <div className="sb-app">
      <Header theme={theme} onToggleTheme={() => setTheme(theme === "dark" ? "light" : "dark")} />
      <main className="sb-main">
        <Tab.Container activeKey={tab} onSelect={(k) => k && setTab(k)}>
          <Nav variant="pills" className="sb-nav" role="tablist">
            {TABS.map(({ key, label, Icon }) => (
              <Nav.Item key={key}>
                <Nav.Link eventKey={key} role="tab" title={label}>
                  <Icon size={18} aria-hidden="true" />
                  <span>{label}</span>
                </Nav.Link>
              </Nav.Item>
            ))}
          </Nav>
          <Tab.Content>
            <Tab.Pane eventKey="chat">
              <Chat request={chatRequest} />
            </Tab.Pane>
            <Tab.Pane eventKey="tips" mountOnEnter>
              <Tips onAsk={askBuddy} />
            </Tab.Pane>
            <Tab.Pane eventKey="docs" mountOnEnter>
              <QuickLinks />
            </Tab.Pane>
            <Tab.Pane eventKey="stories" mountOnEnter>
              <UserStory onAsk={askBuddy} />
            </Tab.Pane>
          </Tab.Content>
        </Tab.Container>
      </main>
    </div>
  );
}

export default App;
