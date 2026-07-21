import { useState, useEffect } from "react";

const SAMPLE_MESSAGES = [
  "Hi, I just set up Stripe on my WooCommerce store and customers keep getting an error when they try to pay. I've tried everything and I'm losing sales every day. Please help!",
  "My shop page is completely empty. I added 15 products yesterday and they all show up in the WordPress admin, but the shop page shows nothing.",
  "None of my customers are receiving order confirmation emails. Three people messaged me today asking if their order went through.",
  "After updating my theme yesterday, my entire site is showing a white screen. I can't even get into the admin dashboard.",
  "Customers in the UK can't see any shipping options at checkout. It works fine for US customers but UK says 'no shipping options available.'",
];

const SEVERITY_CONFIG = {
  critical: { color: "#dc2626", bg: "#fef2f2", label: "Critical" },
  high: { color: "#ea580c", bg: "#fff7ed", label: "High" },
  medium: { color: "#ca8a04", bg: "#fefce8", label: "Medium" },
  low: { color: "#16a34a", bg: "#f0fdf4", label: "Low" },
};

export default function App() {
  const [message, setMessage] = useState("");
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [health, setHealth] = useState(null);
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    fetch("/health")
      .then((r) => r.json())
      .then(setHealth)
      .catch(() => setHealth(null));
  }, []);

  async function handleAnalyze() {
    if (!message.trim()) return;
    setLoading(true);
    setError(null);
    setResult(null);
    setCopied(false);

    try {
      const resp = await fetch("/api/analyze", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message }),
      });

      if (!resp.ok) {
        const err = await resp.json();
        throw new Error(err.detail || "Server error");
      }

      const data = await resp.json();
      setResult(data);
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }

  function handleCopy() {
    if (result?.draft_response) {
      navigator.clipboard.writeText(result.draft_response);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    }
  }

  function loadSample(msg) {
    setMessage(msg);
    setResult(null);
    setError(null);
  }

  const sev = result?.classification?.severity
    ? SEVERITY_CONFIG[result.classification.severity] || SEVERITY_CONFIG.medium
    : null;

  return (
    <div className="app">
      {/* Header */}
      <header className="header">
        <div className="header-inner">
          <div className="logo">
            <span className="logo-icon">⚡</span>
            <div>
              <h1>WooSupport Copilot</h1>
              <p className="subtitle">
                AI triage for WooCommerce Happiness Engineers
              </p>
            </div>
          </div>
          {health && (
            <div className="status-badge">
              <span className="status-dot" />
              {health.provider === "anthropic" ? "Claude" : "Ollama"} ·{" "}
              {health.model}
            </div>
          )}
        </div>
      </header>

      <main className="main">
        {/* Input section */}
        <section className="input-section">
          <label htmlFor="message-input" className="input-label">
            Paste a customer support message
          </label>
          <textarea
            id="message-input"
            className="message-input"
            rows={6}
            value={message}
            onChange={(e) => setMessage(e.target.value)}
            placeholder="e.g. 'I just set up Stripe on my store and customers keep getting an error at checkout...'"
          />

          <div className="input-actions">
            <button
              className="analyze-btn"
              onClick={handleAnalyze}
              disabled={loading || !message.trim()}
            >
              {loading ? (
                <>
                  <span className="spinner" /> Analyzing…
                </>
              ) : (
                "Analyze Message"
              )}
            </button>
          </div>

          {/* Sample messages */}
          <div className="samples">
            <span className="samples-label">Try a sample:</span>
            <div className="sample-chips">
              {SAMPLE_MESSAGES.map((msg, i) => (
                <button
                  key={i}
                  className="sample-chip"
                  onClick={() => loadSample(msg)}
                >
                  {msg.slice(0, 50)}…
                </button>
              ))}
            </div>
          </div>
        </section>

        {/* Error */}
        {error && (
          <div className="error-box">
            <strong>Error:</strong> {error}
          </div>
        )}

        {/* Results */}
        {result && (
          <div className="results">
            {/* Classification card */}
            <section className="card classification-card">
              <h2 className="card-title">Classification</h2>
              <div className="classification-grid">
                <div className="class-item">
                  <span className="class-label">Category</span>
                  <span className="class-value">
                    {result.classification.category}
                  </span>
                </div>
                <div className="class-item">
                  <span className="class-label">Subcategory</span>
                  <span className="class-value">
                    {result.classification.subcategory}
                  </span>
                </div>
                <div className="class-item">
                  <span className="class-label">Severity</span>
                  <span
                    className="severity-tag"
                    style={{ color: sev.color, backgroundColor: sev.bg }}
                  >
                    {sev.label}
                  </span>
                </div>
                <div className="class-item">
                  <span className="class-label">Confidence</span>
                  <span className="class-value">
                    {Math.round((result.classification.confidence || 0) * 100)}%
                  </span>
                </div>
              </div>
              {result.classification.reasoning && (
                <p className="reasoning">{result.classification.reasoning}</p>
              )}
            </section>

            {/* Diagnostics card */}
            <section className="card">
              <h2 className="card-title">Diagnostic Path</h2>
              <ol className="diagnostics-list">
                {result.diagnostics.map((step, i) => (
                  <li key={i} className="diagnostic-step">
                    {step.replace(/^\d+\.\s*/, "").replace(/^Step\s*\d+:\s*/i, "")}
                  </li>
                ))}
              </ol>
            </section>

            {/* Draft response card */}
            <section className="card draft-card">
              <div className="draft-header">
                <h2 className="card-title">Draft Response</h2>
                <button className="copy-btn" onClick={handleCopy}>
                  {copied ? "✓ Copied" : "Copy"}
                </button>
              </div>
              <div className="draft-body">{result.draft_response}</div>
            </section>

            {/* Sources */}
            {result.sources && result.sources.length > 0 && (
              <section className="card sources-card">
                <h2 className="card-title">Knowledge Base Sources</h2>
                <div className="sources-list">
                  {result.sources.map((src, i) => (
                    <div key={i} className="source-item">
                      <span className="source-title">{src.title}</span>
                      <span className="source-category">{src.category}</span>
                      <div className="source-links">
                        {src.doc_links.map((link, j) => (
                          <a
                            key={j}
                            href={link}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="source-link"
                          >
                            Docs ↗
                          </a>
                        ))}
                      </div>
                    </div>
                  ))}
                </div>
              </section>
            )}
          </div>
        )}
      </main>

      <footer className="footer">
        Built to learn WooCommerce support inside out — not just the code, but
        the actual problems people write in about every day.
      </footer>
    </div>
  );
}
