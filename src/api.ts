// All calls to the Salesforce Buddy backend go through this file.
// During `npm start` the website calls the backend directly on http://localhost:8000.
// For a deployed build, set REACT_APP_API_BASE to the backend URL (empty = same host as the website).
const API_BASE =
  process.env.REACT_APP_API_BASE ??
  (process.env.NODE_ENV === "development" ? "http://localhost:8000" : "");

/** False in the hosted demo, which has no server to reach Jira. */
export const JIRA_AVAILABLE = true;

export interface ChatMessage {
  role: "user" | "assistant";
  text: string;
}

export interface Tip {
  date: string;
  topic: string;
  tip: string;
}

export interface Story {
  key: string;
  summary: string;
  description: string;
  status: string;
  issue_type: string;
  priority: string;
  assignee: string;
  url: string;
  explanation: string | null;
}

export interface Status {
  ok: boolean;
  label: string;
  detail: string;
}

const OFFLINE = "Cannot reach the Buddy server. Check that the backend is running on port 8000.";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let resp: Response;
  try {
    resp = await fetch(`${API_BASE}${path}`, init);
  } catch (e) {
    if (e instanceof DOMException && e.name === "AbortError") throw e;
    throw new Error(OFFLINE);
  }
  if (!resp.ok) {
    let detail = "";
    try {
      const body = await resp.json();
      detail = typeof body.detail === "string" ? body.detail : "";
    } catch {
      // response was not JSON
    }
    if (!detail && resp.status >= 500) detail = OFFLINE;
    throw new Error(detail || `Request failed (${resp.status}).`);
  }
  return resp.json() as Promise<T>;
}

export async function getStatus(): Promise<Status> {
  try {
    const h = await request<{ llm_configured: boolean; model: string; jira_configured: boolean }>("/api/health");
    if (!h.llm_configured) {
      return { ok: false, label: "Key missing", detail: "Add ANTHROPIC_API_KEY to backend/.env" };
    }
    return {
      ok: true,
      label: "Online",
      detail: `Model: ${h.model} · Jira ${h.jira_configured ? "connected" : "not connected"}`,
    };
  } catch {
    return { ok: false, label: "Offline", detail: OFFLINE };
  }
}

/**
 * Sends the whole conversation so Buddy remembers earlier messages.
 * `onText` receives the answer as it is written where streaming is available
 * (the hosted demo); the backend version returns the whole answer at once.
 */
export async function sendChat(
  messages: ChatMessage[],
  _onText?: (text: string) => void,
  signal?: AbortSignal
): Promise<string> {
  const data = await request<{ reply: string }>("/api/chat", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ messages }),
    signal,
  });
  return data.reply;
}

export function fetchTip(offset = 0): Promise<Tip> {
  return request<Tip>(`/api/tip?offset=${offset}`);
}

export function fetchStory(key: string): Promise<Story> {
  return request<Story>(`/api/stories/${encodeURIComponent(key.trim())}`);
}

export async function explainStory(summary: string, description: string): Promise<string> {
  const data = await request<{ explanation: string }>("/api/stories/explain", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ summary, description }),
  });
  return data.explanation;
}
