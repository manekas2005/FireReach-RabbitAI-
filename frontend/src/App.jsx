import { useState } from 'react'
import './App.css'

const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000'

// ── Sub-components ─────────────────────────────────────────────────────────

function Spinner() {
  return (
    <span className="spinner" aria-label="Loading">
      <span /><span /><span />
    </span>
  )
}

function Badge({ status }) {
  const isOk = status === 'sent' || status === true
  return (
    <span className={`badge ${isOk ? 'badge-success' : 'badge-danger'}`}>
      {isOk ? '✓ Email Sent' : '✗ Not Sent'}
    </span>
  )
}

function SignalGrid({ signals }) {
  const labels = {
    funding_rounds:       '💰 Funding Rounds',
    leadership_changes:   '👔 Leadership Changes',
    hiring_trends:        '📈 Hiring Trends',
    website_activity:     '🌐 Website Activity',
    g2_category_trends:   '⭐ G2 Category Trends',
    competitor_tool_churn:'🔄 Competitor Churn',
    keyword_search_intent:'🔍 Search Intent',
    social_mentions:      '📣 Social Mentions',
    tech_stack_changes:   '🛠 Tech Stack Changes',
    product_usage_signals:'📊 Product Usage',
  }
  return (
    <div className="signal-grid">
      {Object.entries(signals).map(([key, value]) => (
        <div className="signal-card" key={key}>
          <div className="signal-label">{labels[key] || key}</div>
          <div className="signal-value">{value}</div>
        </div>
      ))}
    </div>
  )
}

function CollapsibleSection({ title, icon, children, defaultOpen = false }) {
  const [open, setOpen] = useState(defaultOpen)
  return (
    <div className="section">
      <button className="section-header" onClick={() => setOpen(o => !o)}>
        <span>{icon} {title}</span>
        <span className={`chevron ${open ? 'open' : ''}`}>›</span>
      </button>
      {open && <div className="section-body">{children}</div>}
    </div>
  )
}

// ── Main App ───────────────────────────────────────────────────────────────

export default function App() {
  const [icp, setIcp]         = useState('')
  const [company, setCompany] = useState('')
  const [email, setEmail]     = useState('')
  const [loading, setLoading] = useState(false)
  const [result, setResult]   = useState(null)
  const [error, setError]     = useState(null)
  const [step, setStep]       = useState('')

  const STEPS = [
    { key: 'harvest',  label: '🔍 Harvesting company signals…' },
    { key: 'research', label: '🧠 Generating account brief…' },
    { key: 'send',     label: '📨 Writing & sending outreach email…' },
  ]

  async function handleRun(e) {
    e.preventDefault()
    if (!icp.trim() || !company.trim() || !email.trim()) return

    setLoading(true)
    setResult(null)
    setError(null)

    // Animate steps while awaiting (purely cosmetic)
    let stepIdx = 0
    setStep(STEPS[0].label)
    const stepTimer = setInterval(() => {
      stepIdx = Math.min(stepIdx + 1, STEPS.length - 1)
      setStep(STEPS[stepIdx].label)
    }, 8000)

    try {
      const resp = await fetch(`${API_BASE}/run-fire-reach`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ icp, company, email }),
      })
      if (!resp.ok) {
        const err = await resp.json().catch(() => ({ detail: resp.statusText }))
        throw new Error(err.detail || 'Request failed')
      }
      const data = await resp.json()
      setResult(data)
    } catch (err) {
      setError(err.message)
    } finally {
      clearInterval(stepTimer)
      setLoading(false)
      setStep('')
    }
  }

  return (
    <div className="layout">
      {/* ── Header ── */}
      <header className="header">
        <div className="logo">
          <span className="logo-icon">🔥</span>
          <div>
            <div className="logo-title">FireReach</div>
            <div className="logo-sub">Autonomous Outreach Engine</div>
          </div>
        </div>
        <div className="header-tags">
          <span className="tag">Agentic AI</span>
          <span className="tag">Function Calling</span>
          <span className="tag">LLaMA 3</span>
        </div>
      </header>

      <main className="main">
        {/* ── Left panel: Input form ── */}
        <section className="panel panel-left">
          <h2 className="panel-title">
            <span>🎯</span> Configure Outreach
          </h2>

          <form className="form" onSubmit={handleRun}>
            <div className="field">
              <label htmlFor="icp">Ideal Customer Profile (ICP)</label>
              <textarea
                id="icp"
                rows={4}
                placeholder="e.g. We sell high-end cybersecurity training to Series B startups scaling their engineering teams."
                value={icp}
                onChange={e => setIcp(e.target.value)}
                required
                disabled={loading}
              />
            </div>

            <div className="field">
              <label htmlFor="company">Target Company</label>
              <input
                id="company"
                type="text"
                placeholder="e.g. Stripe"
                value={company}
                onChange={e => setCompany(e.target.value)}
                required
                disabled={loading}
              />
            </div>

            <div className="field">
              <label htmlFor="email">Target Email Address</label>
              <input
                id="email"
                type="email"
                placeholder="e.g. cto@stripe.com"
                value={email}
                onChange={e => setEmail(e.target.value)}
                required
                disabled={loading}
              />
            </div>

            <button
              className={`btn-run ${loading ? 'btn-run--loading' : ''}`}
              type="submit"
              disabled={loading}
              id="run-btn"
            >
              {loading ? (
                <><Spinner /> Running Agent…</>
              ) : (
                <><span>⚡</span> Run FireReach Agent</>
              )}
            </button>
          </form>

          {/* Step indicator */}
          {loading && step && (
            <div className="step-indicator">
              <div className="step-dot pulse" />
              <span>{step}</span>
            </div>
          )}

          {/* Agent pipeline visual */}
          <div className="pipeline">
            <div className="pipeline-title">Agent Tool Chain</div>
            <div className="pipeline-steps">
              {[
                { n: '1', name: 'tool_signal_harvester', icon: '🔍' },
                { n: '2', name: 'tool_research_analyst', icon: '🧠' },
                { n: '3', name: 'tool_outreach_automated_sender', icon: '📨' },
              ].map((t, i) => (
                <div className="pipeline-step" key={t.n}>
                  <div className="ps-icon">{t.icon}</div>
                  <div className="ps-info">
                    <div className="ps-num">Tool {t.n}</div>
                    <div className="ps-name">{t.name}</div>
                  </div>
                  {i < 2 && <div className="ps-arrow">→</div>}
                </div>
              ))}
            </div>
          </div>
        </section>

        {/* ── Right panel: Results ── */}
        <section className="panel panel-right">
          <h2 className="panel-title">
            <span>📊</span> Agent Output
          </h2>

          {!result && !error && !loading && (
            <div className="empty-state">
              <div className="empty-icon">🤖</div>
              <p>Fill in the form and click <strong>Run FireReach Agent</strong> to start the pipeline.</p>
            </div>
          )}

          {loading && (
            <div className="loading-state">
              <div className="loading-ring" />
              <p className="loading-text">{step || 'Starting agent…'}</p>
              <p className="loading-sub">This may take 20–60 seconds while the agent harvests signals and crafts your email.</p>
            </div>
          )}

          {error && (
            <div className="error-box">
              <div className="error-title">⚠ Pipeline Error</div>
              <div className="error-body">{error}</div>
            </div>
          )}

          {result && (
            <div className="results fade-in">
              {/* Status banner */}
              <div className="status-banner">
                <Badge status={result.email_sent ? 'sent' : 'failed'} />
                <span className="status-company">✦ {company}</span>
              </div>

              {/* Signals */}
              <CollapsibleSection
                title="Captured Signals"
                icon="📡"
                defaultOpen={true}
              >
                <SignalGrid signals={result.signals} />
              </CollapsibleSection>

              {/* Account Brief */}
              <CollapsibleSection
                title="Account Brief"
                icon="📋"
                defaultOpen={true}
              >
                <div className="brief-text">{result.account_brief}</div>
              </CollapsibleSection>

              {/* Email */}
              <CollapsibleSection
                title="Generated Outreach Email"
                icon="✉️"
                defaultOpen={true}
              >
                <div className="email-block">
                  <div className="email-row">
                    <span className="email-meta-label">Subject</span>
                    <span className="email-subject">{result.email_subject}</span>
                  </div>
                  <div className="email-divider" />
                  <div className="email-body">{result.email_body}</div>
                </div>
              </CollapsibleSection>
            </div>
          )}
        </section>
      </main>
    </div>
  )
}
