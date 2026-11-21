import React, { useEffect, useState } from "react";
import { Bot, Moon, Sun } from "lucide-react";
import { getStatus, Status } from "../api";
import type { Theme } from "../App";

interface Props {
  theme: Theme;
  onToggleTheme: () => void;
}

const Header = ({ theme, onToggleTheme }: Props) => {
  const [status, setStatus] = useState<Status | null>(null);

  useEffect(() => {
    let alive = true;
    getStatus().then((s) => alive && setStatus(s));
    return () => {
      alive = false;
    };
  }, []);

  return (
    <header className="sb-header">
      <div className="sb-header-inner">
        <div className="sb-brand">
          <span className="sb-brand-mark" aria-hidden="true">
            <Bot size={24} />
          </span>
          <div>
            <div className="sb-brand-name">Salesforce Buddy</div>
            <div className="sb-brand-sub">Your onboarding guide</div>
          </div>
        </div>
        <div className="sb-header-actions">
          {status && (
            <span className={`sb-status ${status.ok ? "is-ok" : "is-warn"}`} title={status.detail}>
              <span className="sb-status-dot" aria-hidden="true" />
              {status.label}
            </span>
          )}
          <button
            type="button"
            className="sb-icon-btn sb-icon-btn-light"
            onClick={onToggleTheme}
            aria-label={theme === "dark" ? "Switch to light mode" : "Switch to dark mode"}
            title={theme === "dark" ? "Light mode" : "Dark mode"}
          >
            {theme === "dark" ? <Sun size={18} /> : <Moon size={18} />}
          </button>
        </div>
      </div>
    </header>
  );
};

export default Header;
