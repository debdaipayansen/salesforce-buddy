import React, { useState } from "react";
import { Clock, ExternalLink, Info, MessageCircle, Search, Sparkles } from "lucide-react";
import { explainStory, fetchStory, JIRA_AVAILABLE, Story } from "../api";
import { KEYS, load, save } from "../storage";
import RichText from "./RichText";

interface Props {
  onAsk: (question: string, send?: boolean) => void;
}

type Mode = "jira" | "paste";

interface Result {
  key: string;
  summary: string;
  description: string;
  explanation: string | null;
  status?: string;
  issue_type?: string;
  priority?: string;
  assignee?: string;
  url?: string;
}

// A made-up example so people can try the "paste" mode quickly.
const EXAMPLE = {
  summary: "Require an email address on Lead",
  description:
    "As a sales representative, I want every Lead to have an email address so that I can follow up.\n\n" +
    "Acceptance criteria:\n- Saving a Lead without an email shows the message: \"Please enter an email address.\"\n" +
    "- Leads with a valid email save normally.\n- The rule also applies to Leads created by data import.",
};

const UserStory = ({ onAsk }: Props) => {
  const [mode, setMode] = useState<Mode>(JIRA_AVAILABLE ? "jira" : "paste");
  const [storyKey, setStoryKey] = useState("");
  const [summary, setSummary] = useState("");
  const [description, setDescription] = useState("");
  const [result, setResult] = useState<Result | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [recent, setRecent] = useState<string[]>(() => load<string[]>(KEYS.recentStories, []));

  const lookUp = async (key = storyKey) => {
    const k = key.trim().toUpperCase();
    if (!k || loading) return;
    setStoryKey(k);
    setLoading(true);
    setError("");
    setResult(null);
    try {
      const s: Story = await fetchStory(k);
      setResult(s);
      const next = [s.key, ...recent.filter((r) => r !== s.key)].slice(0, 6);
      setRecent(next);
      save(KEYS.recentStories, next);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not fetch the story.");
    } finally {
      setLoading(false);
    }
  };

  const explainPasted = async () => {
    if (!description.trim() || loading) return;
    setLoading(true);
    setError("");
    setResult(null);
    try {
      const explanation = await explainStory(summary.trim(), description.trim());
      setResult({ key: "", summary: summary.trim() || "Pasted story", description: description.trim(), explanation });
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not explain the story.");
    } finally {
      setLoading(false);
    }
  };

  const title = result ? (result.key ? `${result.key}: ${result.summary}` : result.summary) : "";

  return (
    <div className="sb-stack">
      <section className="sb-card" aria-label="Find a user story">
        <div className="sb-segment" role="tablist" aria-label="How to find the story">
          <button type="button" role="tab" aria-selected={mode === "jira"} className={mode === "jira" ? "is-active" : ""} onClick={() => setMode("jira")}>
            <Search size={16} aria-hidden="true" /> Find in Jira
          </button>
          <button type="button" role="tab" aria-selected={mode === "paste"} className={mode === "paste" ? "is-active" : ""} onClick={() => setMode("paste")}>
            <Sparkles size={16} aria-hidden="true" /> Paste a story
          </button>
        </div>

        {mode === "jira" ? (
          <>
            {!JIRA_AVAILABLE && (
              <div className="sb-note">
                <Info size={16} aria-hidden="true" />
                <span>Jira lookup needs the full app, which runs with its own server. Use “Paste a story” to try the explanation here.</span>
              </div>
            )}
            <form
              className="sb-inline-form"
              onSubmit={(e) => {
                e.preventDefault();
                lookUp();
              }}
            >
              <input
                className="form-control"
                placeholder="Story key, for example ABC-123"
                aria-label="Jira story key"
                value={storyKey}
                onChange={(e) => setStoryKey(e.target.value)}
                disabled={loading}
              />
              <button type="submit" className="btn sb-btn-primary" disabled={loading || !storyKey.trim()}>
                {loading ? "Fetching…" : "Fetch Story"}
              </button>
            </form>
            {recent.length > 0 && (
              <div className="sb-recent">
                <Clock size={15} aria-hidden="true" />
                <span className="sb-muted small">Recent:</span>
                {recent.map((r) => (
                  <button key={r} type="button" className="sb-chip sb-chip-btn" onClick={() => lookUp(r)} disabled={loading}>
                    {r}
                  </button>
                ))}
              </div>
            )}
          </>
        ) : (
          <form
            className="sb-paste-form"
            onSubmit={(e) => {
              e.preventDefault();
              explainPasted();
            }}
          >
            <input
              className="form-control"
              placeholder="Story title (optional)"
              aria-label="Story title"
              value={summary}
              maxLength={500}
              onChange={(e) => setSummary(e.target.value)}
            />
            <textarea
              className="form-control"
              rows={6}
              placeholder="Paste the story description and acceptance criteria here"
              aria-label="Story description"
              value={description}
              maxLength={20000}
              onChange={(e) => setDescription(e.target.value)}
            />
            <div className="d-flex flex-wrap gap-2">
              <button type="submit" className="btn sb-btn-primary d-inline-flex align-items-center gap-1" disabled={loading || !description.trim()}>
                <Sparkles size={16} aria-hidden="true" /> {loading ? "Explaining…" : "Explain it"}
              </button>
              <button
                type="button"
                className="btn btn-link"
                onClick={() => {
                  setSummary(EXAMPLE.summary);
                  setDescription(EXAMPLE.description);
                }}
                disabled={loading}
              >
                Fill in an example
              </button>
            </div>
          </form>
        )}

        {error && (
          <div className="sb-error mt-3" role="alert">
            <span>{error}</span>
          </div>
        )}
      </section>

      {loading && (
        <section className="sb-card placeholder-glow" aria-label="Loading story">
          <span className="placeholder col-6 mb-3" />
          <span className="placeholder col-12" />
          <span className="placeholder col-10" />
          <span className="placeholder col-7" />
        </section>
      )}

      {result && !loading && (
        <section className="sb-card sb-story" aria-label="Story">
          <h2 className="sb-story-title">{title}</h2>
          <div className="sb-badges">
            {result.issue_type && <span className="sb-chip">{result.issue_type}</span>}
            {result.status && <span className="sb-chip is-info">{result.status}</span>}
            {result.priority && <span className="sb-chip">Priority: {result.priority}</span>}
            {result.assignee && <span className="sb-chip">Assignee: {result.assignee}</span>}
          </div>

          {result.explanation && (
            <div className="sb-explain">
              <h3 className="sb-section-title">
                <Sparkles size={16} aria-hidden="true" /> In simple terms
              </h3>
              <RichText text={result.explanation} />
            </div>
          )}

          <details className="sb-details">
            <summary>Original description</summary>
            <p className="sb-pre">{result.description || "No description provided."}</p>
          </details>

          <div className="d-flex flex-wrap gap-2 mt-3">
            <button
              type="button"
              className="btn sb-btn-primary d-inline-flex align-items-center gap-1"
              onClick={() => onAsk(`About the user story "${result.summary}": `, false)}
            >
              <MessageCircle size={16} aria-hidden="true" /> Ask Buddy a follow-up
            </button>
            {result.url && (
              <a className="btn btn-outline-secondary d-inline-flex align-items-center gap-1" href={result.url} target="_blank" rel="noopener noreferrer">
                <ExternalLink size={16} aria-hidden="true" /> Open in Jira
              </a>
            )}
          </div>
        </section>
      )}
    </div>
  );
};

export default UserStory;
