import React, { useCallback, useEffect, useState } from "react";
import { ChevronLeft, ChevronRight, Lightbulb, MessageCircle, Star, X } from "lucide-react";
import { fetchTip, Tip } from "../api";
import { KEYS, load, save } from "../storage";
import RichText from "./RichText";

interface Props {
  onAsk: (question: string, send?: boolean) => void;
}

const sameTip = (a: Tip, b: Tip) => a.date === b.date && a.topic === b.topic;

const Tips = ({ onAsk }: Props) => {
  const [tip, setTip] = useState<Tip | null>(null);
  const [offset, setOffset] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [saved, setSaved] = useState<Tip[]>(() => load<Tip[]>(KEYS.savedTips, []));

  useEffect(() => save(KEYS.savedTips, saved), [saved]);

  // offset 0 is the tip of the day (the same for everyone, all day); higher offsets are extra tips.
  const show = useCallback(async (n: number) => {
    setLoading(true);
    setError("");
    setOffset(n);
    try {
      setTip(await fetchTip(n));
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not load a tip.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    show(0);
  }, [show]);

  const isSaved = tip ? saved.some((s) => sameTip(s, tip)) : false;
  const toggleSave = () => {
    if (!tip) return;
    setSaved(isSaved ? saved.filter((s) => !sameTip(s, tip)) : [tip, ...saved].slice(0, 30));
  };

  const firstLine = (t: Tip) => t.tip.split("\n")[0].replace(/\*+/g, "").trim() || t.topic;

  return (
    <div className="sb-grid-tips">
      <section className="sb-card sb-tip" aria-label="Tip">
        <div className="sb-tip-head">
          <span className="sb-tip-icon" aria-hidden="true">
            <Lightbulb size={22} />
          </span>
          <div>
            <div className="sb-eyebrow">{offset === 0 ? "Tip of the day" : `Extra tip ${offset}`}</div>
            {tip && !loading && (
              <div className="sb-muted">
                {new Date(tip.date + "T00:00:00").toLocaleDateString(undefined, { weekday: "long", day: "numeric", month: "long" })}
              </div>
            )}
          </div>
          {tip && !loading && <span className="sb-chip ms-auto">{tip.topic}</span>}
        </div>

        <div className="sb-tip-body">
          {loading ? (
            <div aria-label="Loading tip" className="placeholder-glow">
              <span className="placeholder col-5 mb-3" />
              <span className="placeholder col-12" />
              <span className="placeholder col-11" />
              <span className="placeholder col-8" />
            </div>
          ) : error ? (
            <div className="sb-error" role="alert">
              <span>{error}</span>
              <button type="button" className="btn btn-sm btn-outline-secondary" onClick={() => show(offset)}>
                Try again
              </button>
            </div>
          ) : (
            tip && <RichText text={tip.tip} />
          )}
        </div>

        <div className="sb-tip-actions">
          <div className="btn-group" role="group" aria-label="Browse tips">
            <button type="button" className="btn btn-outline-secondary d-inline-flex align-items-center" onClick={() => show(offset - 1)} disabled={loading || offset === 0}>
              <ChevronLeft size={18} aria-hidden="true" /> Previous
            </button>
            <button type="button" className="btn btn-outline-secondary d-inline-flex align-items-center" onClick={() => show(offset + 1)} disabled={loading}>
              Next <ChevronRight size={18} aria-hidden="true" />
            </button>
          </div>
          <button
            type="button"
            className={`btn d-inline-flex align-items-center gap-1 ${isSaved ? "btn-warning" : "btn-outline-secondary"}`}
            onClick={toggleSave}
            disabled={!tip || loading}
            aria-pressed={isSaved}
          >
            <Star size={16} fill={isSaved ? "currentColor" : "none"} aria-hidden="true" /> {isSaved ? "Saved" : "Save"}
          </button>
          <button
            type="button"
            className="btn sb-btn-primary d-inline-flex align-items-center gap-1 ms-auto"
            onClick={() => tip && onAsk(`Can you explain more about ${tip.topic}, with a simple example for a tester?`)}
            disabled={!tip || loading}
          >
            <MessageCircle size={16} aria-hidden="true" /> Ask Buddy about this
          </button>
        </div>
      </section>

      <aside className="sb-card sb-saved" aria-label="Saved tips">
        <h3 className="sb-section-title">
          <Star size={16} aria-hidden="true" /> Saved tips
        </h3>
        {saved.length === 0 ? (
          <p className="sb-muted mb-0">Tips you save appear here, so you can come back to them.</p>
        ) : (
          <ul className="sb-saved-list">
            {saved.map((s) => (
              <li key={`${s.date}-${s.topic}`}>
                <button type="button" className="sb-saved-item" onClick={() => setTip(s)}>
                  <span className="sb-saved-title">{firstLine(s)}</span>
                  <span className="sb-muted small">{s.topic}</span>
                </button>
                <button
                  type="button"
                  className="sb-icon-btn"
                  onClick={() => setSaved(saved.filter((x) => !sameTip(x, s)))}
                  aria-label={`Remove saved tip: ${firstLine(s)}`}
                  title="Remove"
                >
                  <X size={15} />
                </button>
              </li>
            ))}
          </ul>
        )}
      </aside>
    </div>
  );
};

export default Tips;
