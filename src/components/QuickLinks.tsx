import React, { useMemo, useState } from "react";
import { FileText, Info, Search } from "lucide-react";

interface Doc {
  name: string;
  file: string;
  type: "docx" | "pdf" | "pptx" | "md";
  category: string;
  description: string;
}

// Placeholder list. In Step 2 this comes from the backend's document folder.
const DOCUMENTS: Doc[] = [
  {
    name: "Project Overview",
    file: "Project Overview.docx",
    type: "docx",
    category: "Getting started",
    description: "What the project is about and how the team works.",
  },
  {
    name: "Onboarding Guide",
    file: "Onboarding Guide.pptx",
    type: "pptx",
    category: "Getting started",
    description: "First steps for new joiners.",
  },
  {
    name: "System Architecture",
    file: "System Architecture.pdf",
    type: "pdf",
    category: "Technical",
    description: "How the main systems fit together.",
  },
  {
    name: "Coding Standards",
    file: "Coding Standards.md",
    type: "md",
    category: "Technical",
    description: "Conventions the team follows.",
  },
];

const TYPE_LABEL: Record<Doc["type"], string> = { docx: "Word", pdf: "PDF", pptx: "PowerPoint", md: "Markdown" };

const QuickLinks = () => {
  const [query, setQuery] = useState("");
  const [category, setCategory] = useState("All");
  const categories = ["All", ...Array.from(new Set(DOCUMENTS.map((d) => d.category)))];

  const shown = useMemo(() => {
    const q = query.trim().toLowerCase();
    return DOCUMENTS.filter(
      (d) =>
        (category === "All" || d.category === category) &&
        (!q || `${d.name} ${d.description} ${d.file}`.toLowerCase().includes(q))
    );
  }, [query, category]);

  return (
    <section className="sb-card" aria-label="Project documents">
      <div className="sb-docs-head">
        <div className="sb-search">
          <Search size={16} aria-hidden="true" />
          <input
            type="search"
            className="form-control"
            placeholder="Search documents…"
            aria-label="Search documents"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
          />
        </div>
        <div className="sb-filter" role="group" aria-label="Filter by category">
          {categories.map((c) => (
            <button
              key={c}
              type="button"
              className={`sb-filter-btn ${category === c ? "is-active" : ""}`}
              aria-pressed={category === c}
              onClick={() => setCategory(c)}
            >
              {c}
            </button>
          ))}
        </div>
      </div>

      <div className="sb-note">
        <Info size={16} aria-hidden="true" />
        <span>This is a sample list. The real project documents will be linked here once they are added to the app.</span>
      </div>

      {shown.length === 0 ? (
        <p className="sb-muted text-center py-4 mb-0">No documents match “{query}”.</p>
      ) : (
        <div className="sb-doc-grid">
          {shown.map((d) => (
            <article key={d.file} className="sb-doc">
              <span className={`sb-doc-icon is-${d.type}`} aria-hidden="true">
                <FileText size={22} />
              </span>
              <div className="sb-doc-body">
                <h3>{d.name}</h3>
                <p>{d.description}</p>
                <div className="sb-doc-meta">
                  <span className="sb-chip">{d.category}</span>
                  <span className="sb-muted small">{TYPE_LABEL[d.type]}</span>
                </div>
              </div>
            </article>
          ))}
        </div>
      )}
    </section>
  );
};

export default QuickLinks;
