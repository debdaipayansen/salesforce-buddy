import React, { useCallback, useEffect, useRef, useState } from "react";
import {
  Bot,
  Boxes,
  Check,
  Cloud,
  Copy,
  MessageSquarePlus,
  RefreshCw,
  SendHorizontal,
  ShieldCheck,
  Square,
  SquareCheck,
  ThumbsDown,
  ThumbsUp,
} from "lucide-react";
import { ChatMessage, sendChat } from "../api";
import type { ChatRequest } from "../App";
import { KEYS, load, save } from "../storage";
import RichText from "./RichText";

interface Message extends ChatMessage {
  id: string;
  at: number;
  rating?: "up" | "down";
}

interface FeedbackEntry {
  question: string;
  answer: string;
  rating: "up" | "down";
  at: string;
}

const SUGGESTIONS = [
  { Icon: Cloud, text: "What is Salesforce, in simple terms?" },
  { Icon: ShieldCheck, text: "What is the difference between a profile and a permission set?" },
  { Icon: SquareCheck, text: "How do I test a validation rule?" },
  { Icon: Boxes, text: "Which sandbox should I use for testing?" },
];

const newId = () => `${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 8)}`;
const timeOf = (at: number) => new Date(at).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });

interface Props {
  request: ChatRequest | null;
}

const Chat = ({ request }: Props) => {
  const [messages, setMessages] = useState<Message[]>(() => load<Message[]>(KEYS.chat, []));
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [streamed, setStreamed] = useState("");
  const [error, setError] = useState("");
  const [copiedId, setCopiedId] = useState<string | null>(null);
  const bottomRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLTextAreaElement>(null);
  const abortRef = useRef<AbortController | null>(null);
  const handledRequest = useRef<number | null>(null);

  // Remember the conversation in this browser.
  useEffect(() => save(KEYS.chat, messages.slice(-50)), [messages]);

  // Keep the newest message in view (but leave the welcome screen at the top).
  useEffect(() => {
    if (messages.length === 0 && !loading && !error) return;
    bottomRef.current?.scrollIntoView?.({ behavior: "smooth", block: "end" });
  }, [messages, loading, streamed, error]);

  // Grow the input box with its text, up to a limit.
  useEffect(() => {
    const el = inputRef.current;
    if (!el) return;
    el.style.height = "auto";
    el.style.height = `${Math.min(el.scrollHeight, 160)}px`;
  }, [input]);

  const ask = useCallback(
    async (previous: Message[], text: string) => {
      const question = text.trim();
      if (!question || loading) return;

      const history: Message[] = [...previous, { role: "user", text: question, id: newId(), at: Date.now() }];
      setMessages(history);
      setInput("");
      setError("");
      setStreamed("");
      setLoading(true);
      const controller = new AbortController();
      abortRef.current = controller;
      try {
        const reply = await sendChat(
          history.map(({ role, text: t }) => ({ role, text: t })),
          (partial) => setStreamed(partial),
          controller.signal
        );
        setMessages([...history, { role: "assistant", text: reply, id: newId(), at: Date.now() }]);
      } catch (e) {
        if (controller.signal.aborted) setError("Stopped. You can ask again.");
        else setError(e instanceof Error ? e.message : "Something went wrong.");
      } finally {
        abortRef.current = null;
        setStreamed("");
        setLoading(false);
      }
    },
    [loading]
  );

  const send = (text: string) => ask(messages, text);

  // A question handed over from another tab.
  useEffect(() => {
    if (!request || handledRequest.current === request.nonce) return;
    handledRequest.current = request.nonce;
    if (request.send && !loading) {
      ask(messages, request.text);
    } else {
      setInput(request.text);
      setTimeout(() => inputRef.current?.focus(), 50);
    }
  }, [request, ask, loading, messages]);

  // After an error the unanswered question is still the last message: ask it again.
  const retry = () => {
    const last = messages[messages.length - 1];
    if (last && last.role === "user") ask(messages.slice(0, -1), last.text);
  };

  const regenerate = () => {
    const lastUser = messages.map((m) => m.role).lastIndexOf("user");
    if (lastUser >= 0) ask(messages.slice(0, lastUser), messages[lastUser].text);
  };

  const copy = async (m: Message) => {
    try {
      await navigator.clipboard.writeText(m.text);
      setCopiedId(m.id);
      setTimeout(() => setCopiedId(null), 1500);
    } catch {
      // clipboard not available
    }
  };

  const rate = (index: number, rating: "up" | "down") => {
    const m = messages[index];
    const newRating = m.rating === rating ? undefined : rating;
    setMessages(messages.map((x, i) => (i === index ? { ...x, rating: newRating } : x)));
    if (newRating) {
      // Kept for the Step 5 evaluation; a later version sends this to the backend.
      const question = [...messages.slice(0, index)].reverse().find((x) => x.role === "user")?.text ?? "";
      const log = load<FeedbackEntry[]>(KEYS.feedback, []);
      save(KEYS.feedback, [...log, { question, answer: m.text, rating: newRating, at: new Date().toISOString() }].slice(-200));
    }
  };

  const newChat = () => {
    abortRef.current?.abort();
    setMessages([]);
    setError("");
    setInput("");
  };

  const lastAssistant = messages.map((m) => m.role).lastIndexOf("assistant");

  return (
    <section className="sb-card sb-chat" aria-label="Chat with Buddy">
      <div className="sb-chat-toolbar">
        <div className="sb-chat-title">
          <Bot size={18} aria-hidden="true" /> Buddy
        </div>
        <button
          type="button"
          className="btn btn-sm btn-outline-secondary d-inline-flex align-items-center gap-1"
          onClick={newChat}
          disabled={messages.length === 0 && !loading}
        >
          <MessageSquarePlus size={16} aria-hidden="true" /> New chat
        </button>
      </div>

      <div className="sb-chat-scroll" aria-live="polite">
        {messages.length === 0 && !loading && (
          <div className="sb-welcome">
            <div className="sb-avatar sb-avatar-lg" aria-hidden="true">
              <Bot size={30} />
            </div>
            <h2>Hi, I’m Buddy</h2>
            <p>Ask me anything about Salesforce, testing or getting started on the project. Try one of these:</p>
            <div className="sb-suggestions">
              {SUGGESTIONS.map(({ Icon, text }) => (
                <button key={text} type="button" className="sb-suggestion" onClick={() => send(text)}>
                  <Icon size={18} aria-hidden="true" />
                  <span>{text}</span>
                </button>
              ))}
            </div>
          </div>
        )}

        {messages.map((m, i) =>
          m.role === "user" ? (
            <div key={m.id} className="sb-row sb-row-user">
              <div className="sb-bubble sb-bubble-user">{m.text}</div>
              <div className="sb-meta">{timeOf(m.at)}</div>
            </div>
          ) : (
            <div key={m.id} className="sb-row sb-row-buddy">
              <div className="sb-avatar" aria-hidden="true">
                <Bot size={18} />
              </div>
              <div className="sb-row-body">
                <div className="sb-bubble sb-bubble-buddy">
                  <RichText text={m.text} />
                </div>
                <div className="sb-actions">
                  <span className="sb-meta">{timeOf(m.at)}</span>
                  <button type="button" className="sb-icon-btn" onClick={() => copy(m)} aria-label="Copy answer" title="Copy">
                    {copiedId === m.id ? <Check size={15} /> : <Copy size={15} />}
                  </button>
                  <button
                    type="button"
                    className={`sb-icon-btn ${m.rating === "up" ? "is-active" : ""}`}
                    onClick={() => rate(i, "up")}
                    aria-label="Helpful"
                    aria-pressed={m.rating === "up"}
                    title="Helpful"
                  >
                    <ThumbsUp size={15} />
                  </button>
                  <button
                    type="button"
                    className={`sb-icon-btn ${m.rating === "down" ? "is-active is-down" : ""}`}
                    onClick={() => rate(i, "down")}
                    aria-label="Not helpful"
                    aria-pressed={m.rating === "down"}
                    title="Not helpful"
                  >
                    <ThumbsDown size={15} />
                  </button>
                  {i === lastAssistant && !loading && (
                    <button type="button" className="sb-icon-btn" onClick={regenerate} aria-label="Regenerate answer" title="Try a different answer">
                      <RefreshCw size={15} />
                    </button>
                  )}
                </div>
              </div>
            </div>
          )
        )}

        {loading && (
          <div className="sb-row sb-row-buddy">
            <div className="sb-avatar" aria-hidden="true">
              <Bot size={18} />
            </div>
            <div className="sb-row-body">
              <div className="sb-bubble sb-bubble-buddy">
                {streamed ? (
                  <RichText text={streamed} />
                ) : (
                  <span className="sb-typing" aria-label="Buddy is typing">
                    <span />
                    <span />
                    <span />
                  </span>
                )}
              </div>
            </div>
          </div>
        )}

        {error && (
          <div className="sb-error" role="alert">
            <span>{error}</span>
            {messages[messages.length - 1]?.role === "user" && (
              <button type="button" className="btn btn-sm btn-outline-secondary" onClick={retry}>
                Try again
              </button>
            )}
          </div>
        )}
        <div ref={bottomRef} />
      </div>

      <form
        className="sb-composer"
        onSubmit={(e) => {
          e.preventDefault();
          send(input);
        }}
      >
        <textarea
          ref={inputRef}
          rows={1}
          className="form-control"
          placeholder="Ask Buddy a question…"
          aria-label="Your question"
          value={input}
          maxLength={4000}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) {
              e.preventDefault();
              send(input);
            }
          }}
        />
        {loading ? (
          <button type="button" className="sb-send is-stop" onClick={() => abortRef.current?.abort()} aria-label="Stop" title="Stop">
            <Square size={16} fill="currentColor" />
          </button>
        ) : (
          <button type="submit" className="sb-send" disabled={!input.trim()} aria-label="Send" title="Send">
            <SendHorizontal size={18} />
          </button>
        )}
      </form>
      <div className="sb-hint">
        Enter to send · Shift+Enter for a new line · Buddy can make mistakes, so check important answers with your team.
      </div>
    </section>
  );
};

export default Chat;
