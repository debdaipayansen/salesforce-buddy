// Small helpers for browser storage. Storage can be unavailable (private windows,
// blocked site data), so every read and write is wrapped and falls back quietly.

export function load<T>(key: string, fallback: T): T {
  try {
    const raw = window.localStorage.getItem(key);
    return raw ? (JSON.parse(raw) as T) : fallback;
  } catch {
    return fallback;
  }
}

export function save(key: string, value: unknown): void {
  try {
    window.localStorage.setItem(key, JSON.stringify(value));
  } catch {
    // ignore: the app still works, it just won't remember this
  }
}

export const KEYS = {
  chat: "sb.chat.v1",
  feedback: "sb.feedback.v1",
  savedTips: "sb.tips.saved.v1",
  recentStories: "sb.stories.recent.v1",
  theme: "sb.theme.v1",
};
