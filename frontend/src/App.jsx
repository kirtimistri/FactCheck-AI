import { useState } from 'react'
import ProgressTracker from './components/ProgressTracker'
import ResultDisplay from './components/ResultDisplay'
import { factCheckURL } from './services/api'
import './App.css'

function App() {
  const [url, setUrl] = useState('')
  const [loading, setLoading] = useState(false)
  const [result, setResult] = useState(null)
  const [error, setError] = useState('')
  const [progress, setProgress] = useState({
    step: 'video_info',
    message: 'Starting analysis...',
    percentage: 0,
    status: 'in_progress',
  })

  const handleCheckFact = async (inputUrl) => {
    setLoading(true)
    setError('')
    setProgress({
      step: 'video_info',
      message: 'Starting analysis...',
      percentage: 0,
      status: 'in_progress',
    })

    try {
      const response = await factCheckURL(inputUrl, (update) => {
        setProgress({
          step: update.step,
          message: update.message,
          percentage: update.percentage,
          status: update.status,
        })
      })
      setResult(response)
    } catch (err) {
      setError(err.message || 'An error occurred while fact-checking')
      setProgress((prev) => ({ ...prev, status: 'error' }))
    } finally {
      setLoading(false)
    }
  }

  const handleReset = () => {
    setUrl('')
    setLoading(false)
    setResult(null)
    setError('')
    setProgress({ step: '', message: '', percentage: 0, status: '' })
  }

  return (
    <div className="app-container">
      <header className="app-header">
        <div className="container">
          <span className="cyber-tag">SYS.ONLINE // v2.0</span>
          <h1>Fact Checker AI</h1>
          <p>Neural transcript scan · Research intel · Truth verification protocol</p>
        </div>
      </header>

      <main className="app-main">
        <div className="container content-wrapper">
          {loading && (
            <div className="loading-container">
              <ProgressTracker
                currentStep={progress.step}
                message={progress.message}
                percentage={progress.percentage}
                status={progress.status}
              />
            </div>
          )}

          {!loading && result && (
            <ResultDisplay result={result} onReset={handleReset} />
          )}

          {!loading && error && !result && (
            <div className="error-container">
              <div className="error-icon">!</div>
              <h2>Something went wrong</h2>
              <p className="error-message">{error}</p>
              <button onClick={handleReset} className="btn btn-outline btn-primary">
                Try Again
              </button>
            </div>
          )}

          {!loading && !result && !error && (
            <>
              <section className="input-section cyber-panel">
                <h2>Input Target URL</h2>
                <form
                  className="url-input-form"
                  onSubmit={(e) => {
                    e.preventDefault()
                    if (url.trim()) handleCheckFact(url)
                  }}
                >
                  <input
                    type="url"
                    placeholder="https://www.youtube.com/watch?v=..."
                    value={url}
                    onChange={(e) => setUrl(e.target.value)}
                    required
                  />
                  <button type="submit" className="btn btn-primary">
                    Init Scan
                  </button>
                </form>
              </section>

              <div className="empty-state cyber-panel">
                <h2>System Standby</h2>
                <p>
                  Awaiting target URL. Pipeline: audio extract → neural transcript →
                  intel gather → verdict synthesis.
                </p>
              </div>
            </>
          )}
        </div>
      </main>
    </div>
  )
}

export default App
