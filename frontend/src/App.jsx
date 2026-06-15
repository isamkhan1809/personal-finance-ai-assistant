import { useState, useCallback, useRef } from 'react'
import axios from 'axios'
import {
  Chart as ChartJS,
  ArcElement,
  Tooltip,
  Legend,
} from 'chart.js'
import { Doughnut } from 'react-chartjs-2'

ChartJS.register(ArcElement, Tooltip, Legend)

// ── Colour palette ─────────────────────────────────────────────────────────
const CATEGORY_COLORS = {
  'Housing':          '#7C3AED',
  'Food & Groceries': '#A855F7',
  'Transport':        '#6366F1',
  'Entertainment':    '#EC4899',
  'Utilities':        '#F59E0B',
  'Healthcare':       '#10B981',
  'Shopping':         '#3B82F6',
  'Income':           '#22C55E',
  'Savings':          '#14B8A6',
  'Other':            '#64748B',
}

const CATEGORY_ICONS = {
  'Housing':          '🏠',
  'Food & Groceries': '🛒',
  'Transport':        '🚌',
  'Entertainment':    '🎬',
  'Utilities':        '⚡',
  'Healthcare':       '🏥',
  'Shopping':         '🛍️',
  'Income':           '💰',
  'Savings':          '🏦',
  'Other':            '📦',
}

// ── Helpers ────────────────────────────────────────────────────────────────
const fmt = (n) =>
  new Intl.NumberFormat('en-GB', { style: 'currency', currency: 'GBP' }).format(n)

function SimpleMarkdown({ text }) {
  if (!text) return null
  const lines = text.split('\n')
  return (
    <div className="markdown">
      {lines.map((line, i) => {
        if (line.startsWith('## ')) return <h3 key={i}>{line.slice(3)}</h3>
        if (line.startsWith('# '))  return <h2 key={i}>{line.slice(2)}</h2>
        if (line.startsWith('**') && line.endsWith('**'))
          return <strong key={i}>{line.slice(2, -2)}</strong>
        if (line.startsWith('- ') || line.startsWith('* '))
          return <li key={i}>{line.slice(2)}</li>
        if (line.trim() === '') return <br key={i} />
        // inline bold
        const parts = line.split(/(\*\*[^*]+\*\*)/g)
        return (
          <p key={i}>
            {parts.map((part, j) =>
              part.startsWith('**') && part.endsWith('**')
                ? <strong key={j}>{part.slice(2, -2)}</strong>
                : part
            )}
          </p>
        )
      })}
    </div>
  )
}

// ── Savings gauge ──────────────────────────────────────────────────────────
function SavingsGauge({ rate }) {
  const clamp = Math.min(Math.max(rate, 0), 100)
  const angle = (clamp / 100) * 180 - 90  // -90 → 90 deg arc
  const color = clamp >= 20 ? '#22C55E' : clamp >= 10 ? '#F59E0B' : '#EF4444'
  return (
    <div className="gauge-wrap">
      <svg viewBox="0 0 200 110" className="gauge-svg">
        {/* background arc */}
        <path d="M 10 100 A 90 90 0 0 1 190 100" fill="none" stroke="#2D1B69" strokeWidth="18" strokeLinecap="round" />
        {/* coloured arc */}
        <path
          d="M 10 100 A 90 90 0 0 1 190 100"
          fill="none"
          stroke={color}
          strokeWidth="18"
          strokeLinecap="round"
          strokeDasharray={`${clamp * 2.83} 283`}
          style={{ transition: 'stroke-dasharray 1s ease' }}
        />
        {/* needle */}
        <g transform={`rotate(${angle}, 100, 100)`}>
          <line x1="100" y1="100" x2="100" y2="20" stroke="white" strokeWidth="3" strokeLinecap="round" />
          <circle cx="100" cy="100" r="6" fill="white" />
        </g>
        <text x="100" y="95" textAnchor="middle" fill="white" fontSize="22" fontWeight="bold">
          {clamp.toFixed(1)}%
        </text>
        <text x="100" y="112" textAnchor="middle" fill="#A78BFA" fontSize="11">
          Savings Rate
        </text>
        <text x="12" y="115" fill="#64748B" fontSize="10">0%</text>
        <text x="175" y="115" fill="#64748B" fontSize="10">100%</text>
      </svg>
    </div>
  )
}

// ── Upload zone ────────────────────────────────────────────────────────────
function UploadZone({ onFile, loading }) {
  const [dragging, setDragging] = useState(false)
  const inputRef = useRef()

  const handleDrop = useCallback((e) => {
    e.preventDefault()
    setDragging(false)
    const f = e.dataTransfer.files[0]
    if (f) onFile(f)
  }, [onFile])

  return (
    <div
      className={`upload-zone ${dragging ? 'dragging' : ''} ${loading ? 'loading' : ''}`}
      onDragOver={(e) => { e.preventDefault(); setDragging(true) }}
      onDragLeave={() => setDragging(false)}
      onDrop={handleDrop}
      onClick={() => !loading && inputRef.current?.click()}
    >
      <input
        ref={inputRef}
        type="file"
        accept=".csv,.pdf"
        style={{ display: 'none' }}
        onChange={(e) => e.target.files[0] && onFile(e.target.files[0])}
      />
      {loading ? (
        <>
          <div className="spinner" />
          <p className="upload-title">Analysing your statement…</p>
          <p className="upload-sub">Claude AI is categorising your transactions</p>
        </>
      ) : (
        <>
          <div className="upload-icon">📂</div>
          <p className="upload-title">Drop your bank statement here</p>
          <p className="upload-sub">Supports CSV and PDF · Click or drag to upload</p>
          <span className="upload-btn">Choose File</span>
        </>
      )}
    </div>
  )
}

// ── Summary cards ─────────────────────────────────────────────────────────
function SummaryCards({ summary, savingsRate }) {
  const topCat = summary?.category_breakdown
    ? Object.entries(summary.category_breakdown)
        .filter(([k]) => k !== 'Income')
        .sort((a, b) => b[1] - a[1])[0]
    : null

  const cards = [
    { label: 'Total Income',    value: fmt(summary?.total_income ?? 0),    icon: '💰', color: '#22C55E' },
    { label: 'Total Spending',  value: fmt(summary?.total_spending ?? 0),   icon: '💸', color: '#EF4444' },
    { label: 'Savings Rate',    value: `${(savingsRate ?? 0).toFixed(1)}%`, icon: '🏦', color: '#A855F7' },
    { label: 'Top Category',    value: topCat ? `${CATEGORY_ICONS[topCat[0]] ?? '📦'} ${topCat[0]}` : '—', icon: '📊', color: '#6366F1' },
  ]

  return (
    <div className="cards-grid">
      {cards.map((c) => (
        <div className="card" key={c.label}>
          <div className="card-icon" style={{ background: c.color + '22', color: c.color }}>{c.icon}</div>
          <div>
            <div className="card-value" style={{ color: c.color }}>{c.value}</div>
            <div className="card-label">{c.label}</div>
          </div>
        </div>
      ))}
    </div>
  )
}

// ── Doughnut chart ─────────────────────────────────────────────────────────
function SpendingChart({ breakdown }) {
  const entries = Object.entries(breakdown ?? {}).filter(([k]) => k !== 'Income')
  if (!entries.length) return null

  const data = {
    labels: entries.map(([k]) => k),
    datasets: [{
      data: entries.map(([, v]) => v),
      backgroundColor: entries.map(([k]) => CATEGORY_COLORS[k] ?? '#64748B'),
      borderColor: '#0F0A1E',
      borderWidth: 3,
      hoverOffset: 8,
    }],
  }

  const options = {
    responsive: true,
    maintainAspectRatio: false,
    cutout: '65%',
    plugins: {
      legend: {
        position: 'right',
        labels: {
          color: '#C4B5FD',
          font: { size: 13 },
          padding: 14,
          usePointStyle: true,
          pointStyleWidth: 10,
        },
      },
      tooltip: {
        callbacks: {
          label: (ctx) => ` ${ctx.label}: ${fmt(ctx.raw)}`,
        },
      },
    },
  }

  return (
    <div className="chart-wrap">
      <h2 className="section-title">Spending Breakdown</h2>
      <div className="chart-container">
        <Doughnut data={data} options={options} />
      </div>
    </div>
  )
}

// ── Transactions table ─────────────────────────────────────────────────────
function TransactionsTable({ transactions }) {
  const [page, setPage] = useState(0)
  const PER_PAGE = 10
  const total = transactions.length
  const slice = transactions.slice(page * PER_PAGE, (page + 1) * PER_PAGE)
  const pages = Math.ceil(total / PER_PAGE)

  return (
    <div className="table-wrap">
      <h2 className="section-title">Transactions <span className="badge-count">{total}</span></h2>
      <div className="table-scroll">
        <table>
          <thead>
            <tr>
              <th>Date</th>
              <th>Description</th>
              <th>Category</th>
              <th style={{ textAlign: 'right' }}>Amount</th>
            </tr>
          </thead>
          <tbody>
            {slice.map((tx, i) => (
              <tr key={i}>
                <td className="date-cell">{tx.date}</td>
                <td>{tx.description}</td>
                <td>
                  <span
                    className="category-badge"
                    style={{
                      background: (CATEGORY_COLORS[tx.category] ?? '#64748B') + '33',
                      color: CATEGORY_COLORS[tx.category] ?? '#94A3B8',
                      borderColor: (CATEGORY_COLORS[tx.category] ?? '#64748B') + '88',
                    }}
                  >
                    {CATEGORY_ICONS[tx.category] ?? '📦'} {tx.category ?? 'Other'}
                  </span>
                </td>
                <td
                  className="amount-cell"
                  style={{ color: tx.amount >= 0 ? '#22C55E' : '#F87171' }}
                >
                  {fmt(tx.amount)}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {pages > 1 && (
        <div className="pagination">
          <button onClick={() => setPage(p => Math.max(0, p - 1))} disabled={page === 0}>‹ Prev</button>
          <span>{page + 1} / {pages}</span>
          <button onClick={() => setPage(p => Math.min(pages - 1, p + 1))} disabled={page === pages - 1}>Next ›</button>
        </div>
      )}
    </div>
  )
}

// ── 50/30/20 bar ─────────────────────────────────────────────────────────
function Analysis503020({ analysis }) {
  if (!analysis) return null
  const sections = [
    { key: 'needs',   label: 'Needs',   icon: '🏠', color: '#6366F1' },
    { key: 'wants',   label: 'Wants',   icon: '🎬', color: '#EC4899' },
    { key: 'savings', label: 'Savings', icon: '🏦', color: '#22C55E' },
  ]
  return (
    <div className="analysis-wrap">
      <h2 className="section-title">50/30/20 Rule Analysis</h2>
      {sections.map(({ key, label, icon, color }) => {
        const data = analysis[key] ?? {}
        const actualPct = data.actual_pct ?? 0
        const idealPct  = data.ideal_pct  ?? 0
        const overBudget = actualPct > idealPct
        return (
          <div className="budget-row" key={key}>
            <div className="budget-row-header">
              <span>{icon} {label}</span>
              <span style={{ color: overBudget && key !== 'savings' ? '#EF4444' : '#22C55E' }}>
                {actualPct.toFixed(1)}% <span className="ideal-label">/ ideal {idealPct}%</span>
              </span>
            </div>
            <div className="bar-track">
              <div
                className="bar-fill"
                style={{
                  width: `${Math.min(actualPct, 100)}%`,
                  background: color,
                  transition: 'width 1s ease',
                }}
              />
              <div
                className="bar-ideal"
                style={{ left: `${idealPct}%` }}
              />
            </div>
            <div className="budget-amounts">
              <span>Actual: {fmt(data.actual ?? 0)}</span>
              <span>Ideal: {fmt(data.ideal ?? 0)}</span>
            </div>
          </div>
        )
      })}
    </div>
  )
}

// ── AI Advice section ─────────────────────────────────────────────────────
function AdviceSection({ advice, loading }) {
  if (loading) {
    return (
      <div className="advice-wrap">
        <h2 className="section-title">🤖 AI Advice</h2>
        <div className="advice-loading">
          <div className="spinner" />
          <p>Claude is generating personalised advice…</p>
        </div>
      </div>
    )
  }
  if (!advice) return null
  return (
    <div className="advice-wrap">
      <h2 className="section-title">🤖 AI Budget Advice</h2>
      <div className="advice-body">
        <SimpleMarkdown text={advice.advice} />
      </div>
      {advice.top_3_actions?.length > 0 && (
        <div className="actions-wrap">
          <h3 className="actions-title">⚡ Top 3 Actions This Month</h3>
          {advice.top_3_actions.map((action, i) => (
            <div className="action-item" key={i}>
              <span className="action-num">{i + 1}</span>
              <span>{action}</span>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}

// ── Main App ──────────────────────────────────────────────────────────────
export default function App() {
  const [uploadData, setUploadData]     = useState(null)
  const [advice, setAdvice]             = useState(null)
  const [uploadLoading, setUploadLoading] = useState(false)
  const [adviceLoading, setAdviceLoading] = useState(false)
  const [error, setError]               = useState(null)

  const handleFile = async (file) => {
    setError(null)
    setUploadData(null)
    setAdvice(null)
    setUploadLoading(true)

    try {
      const form = new FormData()
      form.append('file', file)
      const { data } = await axios.post('/upload', form, {
        headers: { 'Content-Type': 'multipart/form-data' },
      })
      setUploadData(data)

      // Immediately fetch advice
      setAdviceLoading(true)
      const advRes = await axios.post('/analyse', { transactions: data.transactions })
      setAdvice(advRes.data)
    } catch (err) {
      const msg = err.response?.data?.detail ?? err.message ?? 'An unexpected error occurred'
      setError(msg)
    } finally {
      setUploadLoading(false)
      setAdviceLoading(false)
    }
  }

  const hasData = !!uploadData

  return (
    <div className="app">
      {/* Header */}
      <header className="header">
        <div className="header-inner">
          <div className="logo">
            <span className="logo-icon">💎</span>
            <div>
              <h1 className="logo-title">Finance AI</h1>
              <p className="logo-sub">Powered by Claude</p>
            </div>
          </div>
          <div className="header-badges">
            <span className="hbadge">📊 Smart Analysis</span>
            <span className="hbadge">🤖 AI Categorisation</span>
            <span className="hbadge">💡 Budget Advice</span>
          </div>
        </div>
      </header>

      <main className="main">
        {/* Hero */}
        {!hasData && !uploadLoading && (
          <div className="hero">
            <h2 className="hero-title">Your Personal Finance AI</h2>
            <p className="hero-sub">
              Upload your bank statement and get instant AI-powered spending insights,
              savings analysis, and personalised budgeting advice.
            </p>
          </div>
        )}

        {/* Upload zone */}
        <UploadZone onFile={handleFile} loading={uploadLoading} />

        {/* Error */}
        {error && (
          <div className="error-banner">
            <span>⚠️</span> {error}
          </div>
        )}

        {/* Results */}
        {hasData && (
          <div className="results">
            <SummaryCards summary={uploadData.summary} savingsRate={advice?.savings_rate} />

            <div className="two-col">
              <SpendingChart breakdown={uploadData.summary.category_breakdown} />
              <div className="gauge-col">
                <h2 className="section-title">Savings Rate</h2>
                <SavingsGauge rate={advice?.savings_rate ?? 0} />
                <Analysis503020 analysis={advice?.['50_30_20_analysis']} />
              </div>
            </div>

            <TransactionsTable transactions={uploadData.transactions} />

            <AdviceSection advice={advice} loading={adviceLoading} />
          </div>
        )}
      </main>

      <footer className="footer">
        <p>Personal Finance AI Assistant · Built with FastAPI + React + Claude</p>
      </footer>
    </div>
  )
}
