import { useEffect, useMemo, useState } from 'react'
import './App.css'

const PROMPT_SERVICE_URL = import.meta.env.VITE_PROMPT_SERVICE_URL || 'http://localhost:8000'
const REVIEW_SERVICE_URL = import.meta.env.VITE_REVIEW_SERVICE_URL || 'http://localhost:8001'
const ANALYTICS_SERVICE_URL = import.meta.env.VITE_ANALYTICS_SERVICE_URL || 'http://localhost:8002'

const LOGIN_URL = `${PROMPT_SERVICE_URL}/api/auth/login`
const PROMPTS_URL = `${PROMPT_SERVICE_URL}/api/prompts`
const REVIEWS_URL = `${REVIEW_SERVICE_URL}/api/reviews`
const DIGEST_URL = `${REVIEW_SERVICE_URL}/api/reviews/digest/latest`
const ANALYTICS_URL = `${ANALYTICS_SERVICE_URL}/api/analytics`

const TOKEN_STORAGE_KEY = 'promptdesk_token'

const emptyPrompt = { name: '', description: '', content: '', tags: '', modelTarget: '' }
const emptyReview = { reviewerName: '', score: 5, feedback: '' }

const SUPPORTED_ATTACHMENT_TYPES = [
  'image/jpeg', 'image/png', 'image/gif', 'image/webp',
  'application/pdf', 'text/plain', 'application/msword',
  'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
]

// ---- auth-aware fetch helper -------------------------------------------------

let currentToken = sessionStorage.getItem(TOKEN_STORAGE_KEY) || null
let onUnauthorized = () => {}

function setToken(token) {
  currentToken = token
  if (token) sessionStorage.setItem(TOKEN_STORAGE_KEY, token)
  else sessionStorage.removeItem(TOKEN_STORAGE_KEY)
}

async function request(url, options = {}) {
  const isFormData = options.body instanceof FormData
  const headers = { ...(options.headers || {}) }
  if (!isFormData) headers['Content-Type'] = 'application/json'
  if (currentToken) headers['Authorization'] = `Bearer ${currentToken}`

  const response = await fetch(url, { ...options, headers })

  if (response.status === 401) {
    setToken(null)
    onUnauthorized()
    throw new Error('Session expired. Please log in again.')
  }

  if (response.status === 204) return null

  const data = await response.json().catch(() => null)
  if (!response.ok) {
    const validation = data?.validationErrors && Object.values(data.validationErrors).flat().join(' ')
    throw new Error(validation || data?.message || `Request failed (${response.status})`)
  }
  return data
}

function buildQuery(params) {
  const query = Object.entries(params)
    .filter(([, value]) => value !== undefined && value !== null && value !== '')
    .map(([key, value]) => `${encodeURIComponent(key)}=${encodeURIComponent(value)}`)
    .join('&')
  return query ? `?${query}` : ''
}

// ---- small shared components -------------------------------------------------

function Stars({ score }) {
  return <span className="stars" aria-label={`${score} out of 5 stars`}>{'★'.repeat(Math.round(score))}{'☆'.repeat(5 - Math.round(score))}</span>
}

function Pager({ page, totalPages, onChange }) {
  if (totalPages <= 1) return null
  return (
    <div className="pager">
      <button type="button" disabled={page <= 0} onClick={() => onChange(page - 1)}>‹ Prev</button>
      <span>Page {page + 1} of {totalPages}</span>
      <button type="button" disabled={page >= totalPages - 1} onClick={() => onChange(page + 1)}>Next ›</button>
    </div>
  )
}

function LoginScreen({ onLoggedIn }) {
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState(null)
  const [submitting, setSubmitting] = useState(false)

  const submit = async (event) => {
    event.preventDefault()
    setSubmitting(true)
    setError(null)
    try {
      const data = await request(LOGIN_URL, { method: 'POST', body: JSON.stringify({ username, password }) })
      setToken(data.token)
      onLoggedIn()
    } catch (err) {
      setError(err.message)
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <main className="login-shell">
      <form className="login-card" onSubmit={submit}>
        <div className="brand"><span className="brand-mark">✦</span><span>Prompt<span>Desk</span></span></div>
        <p className="login-copy">Sign in to manage your prompt library.</p>
        {error && <div className="notice error"><span>{error}</span></div>}
        <label>Username
          <input required value={username} onChange={(e) => setUsername(e.target.value)} placeholder="admin" autoFocus />
        </label>
        <label>Password
          <input required type="password" value={password} onChange={(e) => setPassword(e.target.value)} placeholder="••••••••" />
        </label>
        <button className="primary-button" disabled={submitting}>{submitting ? 'Signing in…' : 'Sign in'}</button>
      </form>
    </main>
  )
}

function DigestStrip({ digest }) {
  if (!digest) {
    return (
      <section className="digest-strip digest-empty">
        <span>No digest generated yet — the scheduled job hasn't run.</span>
      </section>
    )
  }
  return (
    <section className="digest-strip">
      <div><strong>{digest.totalReviews}</strong><span>Total reviews</span></div>
      <div><strong>{digest.averageScore.toFixed(1)}</strong><span>Average score</span></div>
      <div className="digest-id"><strong title={digest.highestScoringPromptId || ''}>{digest.highestScoringPromptId ? digest.highestScoringPromptId.slice(0, 8) : '—'}</strong><span>Top-rated prompt</span></div>
      <div><strong>{digest.generatedAt ? new Date(digest.generatedAt).toLocaleTimeString() : '—'}</strong><span>Last generated</span></div>
    </section>
  )
}

// ---- analytics components ---------------------------------------------------

function OverviewCards({ data }) {
  if (!data) return <p className="muted">Loading overview…</p>
  return (
    <div className="analytics-cards">
      <div className="analytics-card">
        <strong>{data.totalPrompts}</strong>
        <span>Total Prompts</span>
      </div>
      <div className="analytics-card">
        <strong>{data.totalReviews}</strong>
        <span>Total Reviews</span>
      </div>
      <div className="analytics-card">
        <strong>{data.overallAverageScore?.toFixed(2) ?? '—'}</strong>
        <span>Avg Score</span>
      </div>
      <div className="analytics-card">
        <strong>{data.promptsWithAttachment}</strong>
        <span>With Attachment</span>
      </div>
      <div className="analytics-card">
        <strong>{data.mostUsedTag ?? '—'}</strong>
        <span>Most Used Tag</span>
      </div>
      <div className="analytics-card">
        <strong>{data.lastRefreshedAt ? new Date(data.lastRefreshedAt).toLocaleTimeString() : '—'}</strong>
        <span>Last Refreshed</span>
      </div>
    </div>
  )
}

function TrendsTable({ data, interval, setInterval, days, setDays, onRefresh }) {
  return (
    <div className="analytics-section">
      <div className="analytics-section-header">
        <h3>Submission Trends</h3>
        <div className="trends-controls">
          <select value={interval} onChange={(e) => setInterval(e.target.value)}>
            <option value="day">Daily</option>
            <option value="week">Weekly</option>
          </select>
          <select value={days} onChange={(e) => setDays(Number(e.target.value))}>
            <option value={7}>Last 7 days</option>
            <option value={14}>Last 14 days</option>
            <option value={30}>Last 30 days</option>
            <option value={90}>Last 90 days</option>
          </select>
          <button className="secondary-button" onClick={onRefresh}>↻ Refresh</button>
        </div>
      </div>
      {!data ? <p className="muted">Loading trends…</p> : data.buckets.length === 0 ? (
        <p className="muted">No buckets for this window — try a wider range or switch to daily.</p>
      ) : (
        <table className="analytics-table">
          <thead>
            <tr>
              <th>Date</th>
              <th>Prompts Created</th>
              <th>Reviews Submitted</th>
            </tr>
          </thead>
          <tbody>
            {data.buckets.map((bucket) => (
              <tr key={bucket.date}>
                <td>{bucket.date}</td>
                <td>{bucket.promptsCreated}</td>
                <td>{bucket.reviewsSubmitted}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  )
}

function TagsTable({ data }) {
  if (!data) return <p className="muted">Loading tags…</p>
  return (
    <div className="analytics-section">
      <h3>Tag Performance</h3>
      <table className="analytics-table">
        <thead>
          <tr>
            <th>Tag</th>
            <th>Prompt Count</th>
            <th>Avg Score</th>
          </tr>
        </thead>
        <tbody>
          {data.tags.map((tag) => (
            <tr key={tag.tag}>
              <td>#{tag.tag}</td>
              <td>{tag.promptCount}</td>
              <td>{tag.averageScore != null ? tag.averageScore.toFixed(2) : <span className="muted">No reviews</span>}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

function LeaderboardSection({ data }) {
  if (!data) return <p className="muted">Loading leaderboard…</p>
  return (
    <div className="analytics-section">
      <h3>Leaderboard</h3>
      <p className="analytics-threshold">Prompts require at least <strong>{data.minReviewsThreshold}</strong> reviews to appear in rankings.</p>

      <div className="leaderboard-grid">
        <div>
          <h4>Top Reviewers</h4>
          {data.topReviewers.length === 0 ? <p className="muted">No reviewers yet.</p> : (
            <table className="analytics-table">
              <thead><tr><th>Reviewer</th><th>Reviews</th></tr></thead>
              <tbody>
                {data.topReviewers.map((r) => (
                  <tr key={r.reviewerName}>
                    <td>{r.reviewerName}</td>
                    <td>{r.reviewCount}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>

        <div>
          <h4>Top Prompts</h4>
          {data.topPrompts.length === 0 ? <p className="muted">No prompts with {data.minReviewsThreshold}+ reviews yet.</p> : (
            <table className="analytics-table">
              <thead><tr><th>Prompt</th><th>Avg Score</th><th>Reviews</th></tr></thead>
              <tbody>
                {data.topPrompts.map((p) => (
                  <tr key={p.id}>
                    <td title={p.id}>{p.name}</td>
                    <td>{p.averageScore.toFixed(2)}</td>
                    <td>{p.reviewCount}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>

        <div>
          <h4>Bottom Prompts</h4>
          {data.bottomPrompts.length === 0 ? <p className="muted">No prompts with {data.minReviewsThreshold}+ reviews yet.</p> : (
            <table className="analytics-table">
              <thead><tr><th>Prompt</th><th>Avg Score</th><th>Reviews</th></tr></thead>
              <tbody>
                {data.bottomPrompts.map((p) => (
                  <tr key={p.id}>
                    <td title={p.id}>{p.name}</td>
                    <td>{p.averageScore.toFixed(2)}</td>
                    <td>{p.reviewCount}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      </div>
    </div>
  )
}

function CorrelationCard({ data }) {
  if (!data) return <p className="muted">Loading correlation…</p>
  return (
    <div className="analytics-section">
      <h3>Prompt Length vs. Score Correlation</h3>
      <div className="correlation-card">
        <div className="correlation-value">
          <strong>{data.pearsonCorrelation != null ? data.pearsonCorrelation.toFixed(4) : 'N/A'}</strong>
          <span>Pearson r (sample size: {data.sampleSize})</span>
        </div>
        <p className="correlation-caveat">{data.caveat}</p>
      </div>
    </div>
  )
}

function AnalyticsDashboard() {
  const [overview, setOverview] = useState(null)
  const [trends, setTrends] = useState(null)
  const [tags, setTags] = useState(null)
  const [leaderboard, setLeaderboard] = useState(null)
  const [correlation, setCorrelation] = useState(null)
  const [error, setError] = useState(null)

  const [interval, setInterval] = useState('day')
  const [days, setDays] = useState(30)

  const loadAll = async () => {
    setError(null)
    try {
      const [ov, tg, lb, corr] = await Promise.all([
        request(`${ANALYTICS_URL}/overview`),
        request(`${ANALYTICS_URL}/tags`),
        request(`${ANALYTICS_URL}/leaderboard`),
        request(`${ANALYTICS_URL}/correlation`),
      ])
      setOverview(ov)
      setTags(tg)
      setLeaderboard(lb)
      setCorrelation(corr)
    } catch (err) {
      setError(`Analytics unavailable: ${err.message}. Make sure analytics-service is running on port 8002.`)
    }
  }

  const loadTrends = async () => {
    try {
      const data = await request(`${ANALYTICS_URL}/trends${buildQuery({ interval, days })}`)
      setTrends(data)
    } catch (err) {
      setError(`Trends unavailable: ${err.message}`)
    }
  }

  useEffect(() => { loadAll() }, [])
  useEffect(() => { loadTrends() }, [interval, days])

  return (
    <div className="analytics-dashboard">
      <div className="analytics-header">
        <div>
          <p className="eyebrow">ANALYTICS</p>
          <h2>System Insights</h2>
          <p className="hero-copy">Aggregated data from your prompt library and reviews, refreshed on a schedule by analytics-service.</p>
        </div>
        <button className="primary-button" onClick={() => { loadAll(); loadTrends() }}>↻ Refresh all</button>
      </div>

      {error && <div className="notice error"><span>{error}</span></div>}

      <OverviewCards data={overview} />
      <TrendsTable
        data={trends}
        interval={interval}
        setInterval={setInterval}
        days={days}
        setDays={setDays}
        onRefresh={loadTrends}
      />
      <TagsTable data={tags} />
      <LeaderboardSection data={leaderboard} />
      <CorrelationCard data={correlation} />
    </div>
  )
}

// ---- main app ----------------------------------------------------------------

function App() {
  const [authed, setAuthed] = useState(!!currentToken)
  const [activeTab, setActiveTab] = useState('library')

  const [prompts, setPrompts] = useState([])
  const [promptPage, setPromptPage] = useState(0)
  const [promptTotalPages, setPromptTotalPages] = useState(0)
  const [sortBy, setSortBy] = useState('createdAt')
  const [direction, setDirection] = useState('desc')

  const [reviews, setReviews] = useState([])
  const [digest, setDigest] = useState(null)

  const [activePrompt, setActivePrompt] = useState(null)
  const [isCreating, setIsCreating] = useState(false)
  const [promptForm, setPromptForm] = useState(emptyPrompt)
  const [reviewForm, setReviewForm] = useState(emptyReview)
  const [search, setSearch] = useState('')
  const [tag, setTag] = useState('')
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [uploading, setUploading] = useState(false)
  const [notice, setNotice] = useState(null)
  const [pageSize, setPageSize] = useState(10)

  useEffect(() => { onUnauthorized = () => setAuthed(false) }, [])

  const loadPrompts = async () => {
    setLoading(true)
    try {
      const query = buildQuery({ page: promptPage, size: pageSize, sortBy, direction, tag: tag || undefined })
      const data = await request(`${PROMPTS_URL}${query}`)
      setPrompts(data?.content || [])
      setPromptTotalPages(data?.totalPages ?? 0)
      setNotice(null)
    } catch (error) {
      setNotice({ type: 'error', text: `${error.message}. Make sure both backend services are running.` })
    } finally {
      setLoading(false)
    }
  }

  const loadDigest = async () => {
    try {
      const data = await request(DIGEST_URL)
      setDigest(data)
    } catch {
      setDigest(null)
    }
  }

  const loadReviewsForPrompt = async (promptId) => {
    if (!promptId) { setReviews([]); return }
    try {
      const query = buildQuery({ promptId, size: 50, sortBy: 'reviewedAt', direction: 'desc' })
      const data = await request(`${REVIEWS_URL}${query}`)
      setReviews(data?.content || [])
    } catch (error) {
      setNotice({ type: 'error', text: error.message })
    }
  }

  useEffect(() => { if (authed) { loadPrompts(); loadDigest() } }, [authed, promptPage, pageSize, sortBy, direction, tag])
  useEffect(() => { if (activePrompt) loadReviewsForPrompt(activePrompt.id) }, [activePrompt?.id])

  const filteredPrompts = useMemo(() => prompts.filter((prompt) => {
    const query = search.toLowerCase()
    return !query || [prompt.name, prompt.description, prompt.content, prompt.tags].some((value) => value?.toLowerCase().includes(query))
  }), [prompts, search])

  const average = reviews.length ? reviews.reduce((total, review) => total + review.score, 0) / reviews.length : 0
  const allTags = [...new Set(prompts.flatMap((prompt) => prompt.tags?.split(',') || []).map((item) => item.trim()).filter(Boolean))]

  const selectPrompt = (prompt) => {
    setActivePrompt(prompt)
    setIsCreating(false)
    setPromptForm({ name: prompt.name || '', description: prompt.description || '', content: prompt.content || '', tags: prompt.tags || '', modelTarget: prompt.modelTarget || '' })
    setReviewForm(emptyReview)
  }
  const newPrompt = () => { setActivePrompt(null); setIsCreating(true); setPromptForm(emptyPrompt); setReviewForm(emptyReview); setReviews([]) }
  const updateForm = (setter, field, value) => setter((form) => ({ ...form, [field]: value }))

  const savePrompt = async (event) => {
    event.preventDefault(); setSaving(true)
    try {
      const saved = await request(activePrompt ? `${PROMPTS_URL}/${activePrompt.id}` : PROMPTS_URL, { method: activePrompt ? 'PUT' : 'POST', body: JSON.stringify(promptForm) })
      await loadPrompts()
      selectPrompt(saved)
      setNotice({ type: 'success', text: activePrompt ? 'Prompt updated.' : 'Prompt created. You can now add a review or attach a file.' })
    } catch (error) { setNotice({ type: 'error', text: error.message }) } finally { setSaving(false) }
  }

  const removePrompt = async () => {
    if (!activePrompt || !window.confirm(`Delete "${activePrompt.name}"? This cannot be undone.`)) return
    setSaving(true)
    try {
      await request(`${PROMPTS_URL}/${activePrompt.id}`, { method: 'DELETE' })
      setActivePrompt(null); setIsCreating(false); setPromptForm(emptyPrompt); setReviews([])
      await loadPrompts()
      setNotice({ type: 'success', text: 'Prompt deleted.' })
    } catch (error) { setNotice({ type: 'error', text: error.message }) } finally { setSaving(false) }
  }

  const submitReview = async (event) => {
    event.preventDefault(); if (!activePrompt) return
    setSaving(true)
    try {
      await request(REVIEWS_URL, { method: 'POST', body: JSON.stringify({ ...reviewForm, promptId: activePrompt.id, score: Number(reviewForm.score) }) })
      setReviewForm(emptyReview)
      await loadReviewsForPrompt(activePrompt.id)
      setNotice({ type: 'success', text: 'Review submitted. Notification is processing in the background.' })
    } catch (error) { setNotice({ type: 'error', text: error.message }) } finally { setSaving(false) }
  }

  const uploadAttachment = async (event) => {
    const file = event.target.files?.[0]
    event.target.value = ''
    if (!file || !activePrompt) return
    if (!SUPPORTED_ATTACHMENT_TYPES.includes(file.type)) {
      setNotice({ type: 'error', text: `Unsupported file type: ${file.type || 'unknown'}` })
      return
    }
    setUploading(true)
    try {
      const formData = new FormData()
      formData.append('file', file)
      const updated = await request(`${PROMPTS_URL}/${activePrompt.id}/attachment`, { method: 'POST', body: formData })
      setActivePrompt(updated)
      setNotice({ type: 'success', text: 'Attachment uploaded.' })
    } catch (error) { setNotice({ type: 'error', text: error.message }) } finally { setUploading(false) }
  }

  const removeAttachment = async () => {
    if (!activePrompt) return
    setUploading(true)
    try {
      const updated = await request(`${PROMPTS_URL}/${activePrompt.id}/attachment`, { method: 'DELETE' })
      setActivePrompt(updated)
      setNotice({ type: 'success', text: 'Attachment removed.' })
    } catch (error) { setNotice({ type: 'error', text: error.message }) } finally { setUploading(false) }
  }

  const logout = () => { setToken(null); setAuthed(false) }

  if (!authed) return <LoginScreen onLoggedIn={() => setAuthed(true)} />

  return <main className="app-shell">
    <header className="topbar">
      <div className="brand"><span className="brand-mark">✦</span><span>Prompt<span>Desk</span></span></div>
      <nav className="tab-nav">
        <button className={activeTab === 'library' ? 'active' : ''} onClick={() => setActiveTab('library')}>Library</button>
        <button className={activeTab === 'analytics' ? 'active' : ''} onClick={() => setActiveTab('analytics')}>Analytics</button>
      </nav>
      <div className="topbar-right">
        <div className="service-status"><i></i> Services workspace</div>
        <button className="logout-button" onClick={logout}>Sign out</button>
      </div>
    </header>

    {activeTab === 'library' && <>
      <section className="hero"><div><p className="eyebrow">PROMPT MANAGEMENT</p><h1>Build prompts people<br />want to use.</h1><p className="hero-copy">Create, refine, and review your AI prompts from one focused workspace.</p></div><button className="primary-button" onClick={newPrompt}>+ New prompt</button></section>
      <DigestStrip digest={digest} />
      {notice && <div className={`notice ${notice.type}`}><span>{notice.text}</span><button aria-label="Dismiss notification" onClick={() => setNotice(null)}>×</button></div>}
      <section className="workspace">
        <aside className="sidebar">
          <div className="sidebar-heading"><div><span>YOUR LIBRARY</span><strong>{prompts.length} prompts on this page</strong></div><button title="Refresh data" onClick={loadPrompts}>↻</button></div>
          <div className="search"><span>⌕</span><input value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Search this page" /></div>
          <div className="sort-row">
            <select value={sortBy} onChange={(e) => { setSortBy(e.target.value); setPromptPage(0) }}>
              <option value="createdAt">Newest</option>
              <option value="name">Name</option>
              <option value="modelTarget">Model target</option>
            </select>
            <button type="button" className="direction-toggle" onClick={() => { setDirection(direction === 'asc' ? 'desc' : 'asc'); setPromptPage(0) }}>{direction === 'asc' ? '↑ Asc' : '↓ Desc'}</button>
            <select value={pageSize} onChange={(e) => { setPageSize(Number(e.target.value)); setPromptPage(0) }}>
              <option value={5}>5 / page</option>
              <option value={10}>10 / page</option>
              <option value={25}>25 / page</option>
            </select>
          </div>
          <div className="tag-list"><button className={!tag ? 'selected' : ''} onClick={() => { setTag(''); setPromptPage(0) }}>All prompts</button>{allTags.map((item) => <button className={tag === item ? 'selected' : ''} key={item} onClick={() => { setTag(item); setPromptPage(0) }}># {item}</button>)}</div>
          <div className="prompt-list">{loading ? <p className="muted">Loading library…</p> : filteredPrompts.length ? filteredPrompts.map((prompt) => <button key={prompt.id} className={`prompt-item ${activePrompt?.id === prompt.id ? 'active' : ''}`} onClick={() => selectPrompt(prompt)}><strong>{prompt.name}</strong><small>{prompt.modelTarget || 'No model target'}</small><span>{prompt.tags || 'Untagged'}</span></button>) : <p className="muted">No prompts found.</p>}</div>
          <Pager page={promptPage} totalPages={promptTotalPages} onChange={setPromptPage} />
        </aside>
        <section className="editor">{activePrompt || isCreating ? <><div className="editor-title"><div><p className="eyebrow">{activePrompt ? 'EDIT PROMPT' : 'NEW PROMPT'}</p><h2>{activePrompt ? 'Refine your prompt' : 'Start with an idea'}</h2></div>{activePrompt && <button className="delete-button" disabled={saving} onClick={removePrompt}>Delete</button>}</div><form onSubmit={savePrompt} className="prompt-form"><label>Prompt name<input required value={promptForm.name} onChange={(e) => updateForm(setPromptForm, 'name', e.target.value)} placeholder="e.g. Product description writer" /></label><label>Description <span className="optional">optional</span><input value={promptForm.description} onChange={(e) => updateForm(setPromptForm, 'description', e.target.value)} placeholder="What is this prompt used for?" /></label><label className="full">Prompt content<textarea required value={promptForm.content} onChange={(e) => updateForm(setPromptForm, 'content', e.target.value)} placeholder="Write the instructions for the AI…" rows="9" /></label><div className="form-row"><label>Tags<input value={promptForm.tags} onChange={(e) => updateForm(setPromptForm, 'tags', e.target.value)} placeholder="writing, marketing" /></label><label>Model target<input value={promptForm.modelTarget} onChange={(e) => updateForm(setPromptForm, 'modelTarget', e.target.value)} placeholder="e.g. gpt-4o-mini" /></label></div><div className="form-actions"><span>{activePrompt?.updatedAt ? `Last updated ${new Date(activePrompt.updatedAt).toLocaleDateString()}` : 'Fields marked required are needed to save.'}</span><button className="primary-button" disabled={saving}>{saving ? 'Saving…' : activePrompt ? 'Save changes' : 'Create prompt'}</button></div></form>

          {activePrompt && <div className="attachment-block">
            <h3>Attachment</h3>
            {activePrompt.attachmentUrl ? <div className="attachment-current">
              {/\.(png|jpe?g|gif|webp)(\?|$)/i.test(activePrompt.attachmentUrl)
                ? <img src={activePrompt.attachmentUrl} alt="Prompt attachment" />
                : <a href={activePrompt.attachmentUrl} target="_blank" rel="noreferrer">Open attachment ↗</a>}
              <button className="delete-button" disabled={uploading} onClick={removeAttachment}>{uploading ? 'Removing…' : 'Remove attachment'}</button>
            </div> : <label className="file-upload">
              <input type="file" onChange={uploadAttachment} disabled={uploading} />
              <span>{uploading ? 'Uploading…' : 'Choose a file to attach (image, PDF, doc)'}</span>
            </label>}
          </div>}
        </> : <div className="empty-state"><div>✦</div><h2>Select a prompt or create a new one</h2><p>Your prompt details will appear here.</p><button className="primary-button" onClick={newPrompt}>Create prompt</button></div>}</section>
        <aside className="review-panel">{activePrompt ? <><div className="review-heading"><p className="eyebrow">PROMPT REVIEW</p><h2>Feedback</h2>{reviews.length > 0 ? <div className="score-summary"><strong>{average.toFixed(1)}</strong><div><Stars score={average} /><span>{reviews.length} review{reviews.length !== 1 && 's'}</span></div></div> : <p className="muted">No reviews yet</p>}</div><form className="review-form" onSubmit={submitReview}><h3>Leave a review</h3><label>Your name<input required value={reviewForm.reviewerName} onChange={(e) => updateForm(setReviewForm, 'reviewerName', e.target.value)} placeholder="Your name" /></label><label>Score<div className="score-picker">{[1, 2, 3, 4, 5].map((value) => <button type="button" className={Number(reviewForm.score) >= value ? 'lit' : ''} onClick={() => updateForm(setReviewForm, 'score', value)} key={value}>★</button>)}</div></label><label>Feedback<textarea required rows="3" value={reviewForm.feedback} onChange={(e) => updateForm(setReviewForm, 'feedback', e.target.value)} placeholder="What worked well? What could improve?" /></label><button className="secondary-button" disabled={saving}>Submit review</button></form><div className="review-list">{reviews.map((review) => <article className="review-card" key={review.id}><div><strong>{review.reviewerName}</strong><Stars score={review.score} /></div><p>{review.feedback}</p><small>{new Date(review.reviewedAt).toLocaleDateString()}</small></article>)}</div></> : <div className="review-empty"><span>☆</span><h2>Reviews live here</h2><p>Select a saved prompt to see feedback and submit a review.</p></div>}</aside>
      </section>
    </>}

    {activeTab === 'analytics' && <AnalyticsDashboard />}
  </main>
}

export default App