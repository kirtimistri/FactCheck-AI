import { useState, useEffect } from 'react';

/* ------------------------------------------------------------------
   Keyword lists used to derive sentiment and a simple true/false hint
   ------------------------------------------------------------------ */
const SUPPORTING_KEYWORDS = [
  'support', 'confirmed', 'true', 'accurate', 'verified', 'proven',
  'evidence supports', 'study shows', 'research shows',
];
const CONTRADICTING_KEYWORDS = [
  'false', 'debunked', 'misleading', 'hoax', 'myth', 'incorrect',
  'no evidence', 'disproven', 'refuted', 'not true', 'contradict',
  'misinformation', 'may be false',
];

/* ------------------------------------------------------------------
   Helper: determine sentiment (positive/negative/neutral) from an article
   ------------------------------------------------------------------ */
const getArticleSentiment = article => {
  const text = `${article.title || ''} ${article.snippet || ''} ${article.conclusion || ''}`.toLowerCase();
  const supportHits = SUPPORTING_KEYWORDS.filter(k => text.includes(k)).length;
  const contradictHits = CONTRADICTING_KEYWORDS.filter(k => text.includes(k)).length;

  if (contradictHits > supportHits) return 'negative';
  if (supportHits > contradictHits) return 'positive';
  return 'neutral';
};

/* ------------------------------------------------------------------
   Helper: map verdict string to Bootstrap‑style class
   ------------------------------------------------------------------ */
const getVerdictStyle = v => {
  switch ((v || '').toLowerCase()) {
    case 'true':
    case 'mostly true':
      return 'success';
    case 'false':
    case 'mostly false':
      return 'error';
    case 'partially true':
    case 'misleading':
    case 'unproven':
      return 'warning';
    default:
      return 'info';
  }
};

/* ------------------------------------------------------------------
   ResearchCard – shows sentiment badge + Fact: True/False/Unclear badge
   ------------------------------------------------------------------ */
const ResearchCard = ({ article, sentiment }) => {
  // Determine a simple True/False/Unclear hint from the conclusion
  const concl = (article.conclusion || '').toLowerCase();
  let factLabel = 'Unclear';
  if (
    concl.includes('support') ||
    concl.includes('true') ||
    concl.includes('accurate') ||
    concl.includes('verified') ||
    concl.includes('proven')
  ) {
    factLabel = 'True';
  } else if (
    concl.includes('false') ||
    concl.includes('misleading') ||
    concl.includes('hoax') ||
    concl.includes('myth') ||
    concl.includes('incorrect') ||
    concl.includes('no evidence') ||
    concl.includes('debunked') ||
    concl.includes('refuted')
  ) {
    factLabel = 'False';
  }

  return (
    <article className={`research-card research-card--${sentiment}`}>
      <div className="research-card-header">
        {/* Sentiment badge – the three signals you asked for */}
        <span className={`sentiment-badge sentiment-badge--${sentiment}`}>
          {sentiment === 'positive'
            ? '[+] SUPPORT'
            : sentiment === 'negative'
            ? '[-] CONFLICT'
            : '[~] DATA'}
        </span>

        {/* Source label (if present) */}
        {article.source && <span className="research-source">{article.source}</span>}

        {/* Relevance badge */}
        {article.relevance_score !== undefined && (
          <span className="relevance-badge">
            Relevance: {Math.round(article.relevance_score * 100)}%
          </span>
        )}

        {/* Published date */}
        {article.published && (
          <span className="published-date">
            {new Date(article.published).toLocaleDateString()}
          </span>
        )}

        {/* NEW: Fact badge – tells the user whether the article leans True or False */}
        <span className="fact-badge">
          Fact: {factLabel}
        </span>
      </div>

      <h4 className="research-card-title">{article.title}</h4>

      {article.snippet && (
        <p className="research-card-snippet">{article.snippet}</p>
      )}

      {article.conclusion && (
        <div className="research-card-conclusion">
          <span className="convention-label">Analysis</span>
          <p>{article.conclusion}</p>
        </div>
      )}

      {article.url && (
        <a
          href={article.url}
          target="_blank"
          rel="noopener noreferrer"
          className="research-card-link"
        >
          {'>'}{'>'} ACCESS SOURCE
        </a>
      )}
    </article>
  );
};

/* ------------------------------------------------------------------
   Helper: extract YouTube video ID from video_title (if set by backend)
   ------------------------------------------------------------------ */
const getYouTubeIdFromTitle = title => {
  if (!title) return null;
  // Backend sets video_title to "YouTube Video: <video_id>" when a YouTube transcript is found
  const match = title.match(/^YouTube Video:\s*(.+)$/);
  return match ? match[1].trim() : null;
};

/* ------------------------------------------------------------------
   Main ResultDisplay component
   ------------------------------------------------------------------ */
const ResultDisplay = ({ result, onReset }) => {
  const [showTranscript, setShowTranscript] = useState(false);
  const [articles, setArticles] = useState([]);

  // Debug: log articles count whenever result changes
  useEffect(() => {
    if (result) {
      const art = result.research_articles?.length ? result.research_articles : (result.sources || []);
      console.log('[ResultDisplay] articles count:', art.length);
      setArticles(art);
    }
  }, [result]);

  if (!result) {
    return (
      <div className="empty-state">
        <h2>No results yet</h2>
        <p>Enter a URL to see the fact‑check analysis.</p>
      </div>
    );
  }

  const {
    verdict,
    explanation,
    confidence,
    conclusion,
    transcript,
    video_title,
    claims,
  } = result;

  // Confidence as a percentage (accepts 0‑1 or 0‑100)
  const confidencePercent = confidence <= 1 ? Math.round(confidence * 100) : Math.round(confidence);

  // Split articles by sentiment for the three‑card layout
  const positiveArticles = articles.filter(a => getArticleSentiment(a) === 'positive');
  const negativeArticles = articles.filter(a => getArticleSentiment(a) === 'negative');
  const neutralArticles = articles.filter(a => getArticleSentiment(a) === 'neutral');

  // YouTube thumbnail URL (if applicable)
  const ytId = getYouTubeIdFromTitle(video_title);
  const ytThumbnail = ytId ? `https://img.youtube.com/vi/${ytId}/0.jpg` : null;

  // Download transcript as .txt
  const handleDownloadTranscript = () => {
    if (!transcript) return;
    const blob = new Blob([transcript], { type: 'text/plain' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'transcript.txt';
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
  };

  return (
    <div className="results-container">
      {/* ========== Verdict hero ========== */}
      <div className={`verdict-hero verdict-hero--${getVerdictStyle(verdict)}`}>
        <div className="verdict-hero-icon">
          {getVerdictStyle(verdict) === 'success'
            ? '✓'
            : getVerdictStyle(verdict) === 'error'
            ? '✗'
            : '?'}
        </div>
        <div className="verdict-hero-content">
          <div className="video-info">
            {ytThumbnail && (
              <img
                src={ytThumbnail}
                alt="Video thumbnail"
                className="video-thumbnail"
              />
            )}
            <div className="video-details">
              <span className="verdict-hero-label">{video_title || 'Video Analysis'}</span>
            </div>
          </div>
          <h2 className="verdict-hero-title">{verdict}</h2>
          <p className="verdict-hero-desc">{explanation}</p>
          <div className="verdict-hero-confidence">
            <span>Confidence</span>
            <div className="confidence-bar-track">
              <div
                className="confidence-bar-fill"
                style={{ width: `${confidencePercent}%` }}
              />
            </div>
            <strong>{confidencePercent}%</strong>
          </div>
        </div>
      </div>

      {/* ========== Final conclusion ========== */}
      {conclusion && (
        <section className="ui-card ui-card--highlight">
          <div className="ui-card-header">
            <span className="ui-card-icon">OUT</span>
            <h3>Final Conclusion</h3>
          </div>
          <p className="conclusion-text">{conclusion}</p>
        </section>
      )}

      {/* ========== Transcript / Content Analyzed ========== */}
      {transcript && (
        <section className="ui-card">
          <div className="ui-card-header">
            <span className="ui-card-icon">🎙️</span>
            <h3>Content Analyzed</h3>
            <div className="header-actions">
              <button
                type="button"
                className="btn-toggle"
                onClick={() => setShowTranscript(!showTranscript)}
              >
                {showTranscript ? 'Collapse' : 'Expand'}
              </button>
              <button
                type="button"
                className="btn-download"
                onClick={handleDownloadTranscript}
                title="Download transcript"
              >
                ↓
              </button>
            </div>
          </div>
          <p className="transcript-text">
            {showTranscript
              ? transcript
              : `${transcript.slice(0, 280)}${transcript.length > 280 ? '...' : ''}`}
          </p>
        </section>
      )}

      {/* ========== Claims analyzed ========== */}
      {claims?.length > 0 && (
        <section className="ui-card">
          <div className="ui-card-header">
            <span className="ui-card-icon">CLM</span>
            <h3>Claims Analyzed ({claims.length})</h3>
          </div>
          <div className="claims-grid">
            {claims.map((claim, idx) => (
              <div key={idx} className={`claim-card claim-card--${getVerdictStyle(claim.verdict)}`}>
                <div className="claim-card-top">
                  <span className={`verdict-badge verdict-badge--${getVerdictStyle(claim.verdict)}`}>
                    {claim.verdict}
                  </span>
                  <span className="claim-confidence">
                    {Math.round(
                      claim.confidence <= 1 ? claim.confidence * 100 : claim.confidence
                    )}%
                  </span>
                </div>
                <blockquote className="claim-quote">"{claim.text}"</blockquote>
                <p className="claim-analysis">{claim.explanation}</p>
              </div>
            ))}
          </div>
        </section>
      )}

      {/* ========== Research analysis – colour‑coded cards ========== */}
      {articles.length > 0 && (
        <section className="ui-card ui-card--research">
          <div className="ui-card-header">
            <span className="ui-card-icon">INTEL</span>
            <h3>Research Analysis ({articles.length} articles)</h3>
          </div>

          {/* Legend */}
          <div className="research-legend">
            <span className="legend-item legend-item--positive">[+] SUPPORT SIGNAL</span>
            <span className="legend-item legend-item--negative">[-] CONFLICT SIGNAL</span>
            <span className="legend-item legend-item--neutral">[~] NEUTRAL DATA</span>
          </div>

          {/* Support‑signal group */}
          {positiveArticles.length > 0 && (
            <div className="research-group">
              <h4 className="research-group-title research-group-title--positive">
                // SUPPORT INTEL ({positiveArticles.length})
              </h4>
              <div className="research-grid">
                {positiveArticles.map((article, i) => (
                  <ResearchCard key={`pos-${i}`} article={article} sentiment="positive" />
                ))}
              </div>
            </div>
          )}

          {/* Conflict‑signal group */}
          {negativeArticles.length > 0 && (
            <div className="research-group">
              <h4 className="research-group-title research-group-title--negative">
                // CONFLICT INTEL ({negativeArticles.length})
              </h4>
              <div className="research-grid">
                {negativeArticles.map((article, i) => (
                  <ResearchCard key={`neg-${i}`} article={article} sentiment="negative" />
                ))}
              </div>
            </div>
          )}

          {/* Neutral‑signal group */}
          {neutralArticles.length > 0 && (
            <div className="research-group">
              <h4 className="research-group-title research-group-title--neutral">
                // NEUTRAL DATA ({neutralArticles.length})
              </h4>
              <div className="research-grid">
                {neutralArticles.map((article, i) => (
                  <ResearchCard key={`neu-${i}`} article={article} sentiment="neutral" />
                ))}
              </div>
            </div>
          )}
        </section>
      )}
      {/* If no research articles were found, show a helpful message */}
      {!articles.length && (
        <section className="ui-card ui-card--research">
          <div className="ui-card-header">
            <span className="ui-card-icon">INTEL</span>
            <h3>Research Analysis (0 articles)</h3>
          </div>
          <p className="research-card-snippet">
            No research articles were found for the extracted claims. Try a different URL or
            check your internet/API keys.
          </p>
        </section>
      )}

      {/* ========== Reset button ========== */}
      <button onClick={onReset} className="btn btn-primary btn-reset">
        New Scan
      </button>
    </div>
  );
};

export default ResultDisplay;