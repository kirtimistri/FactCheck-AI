import { useState } from 'react';

const SUPPORTING_KEYWORDS = [
  'support', 'confirmed', 'true', 'accurate', 'verified', 'proven',
  'evidence supports', 'study shows', 'research shows',
];
const CONTRADICTING_KEYWORDS = [
  'false', 'debunked', 'misleading', 'hoax', 'myth', 'incorrect',
  'no evidence', 'disproven', 'refuted', 'not true', 'contradict',
  'misinformation', 'may be false',
];

const getArticleSentiment = (article) => {
  const text = `${article.title || ''} ${article.snippet || ''} ${article.conclusion || ''}`.toLowerCase();
  const supportHits = SUPPORTING_KEYWORDS.filter((k) => text.includes(k)).length;
  const contradictHits = CONTRADICTING_KEYWORDS.filter((k) => text.includes(k)).length;

  if (contradictHits > supportHits) return 'negative';
  if (supportHits > contradictHits) return 'positive';
  return 'neutral';
};

const getVerdictStyle = (v) => {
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

const ResearchCard = ({ article, sentiment }) => (
  <article className={`research-card research-card--${sentiment}`}>
    <div className="research-card-header">
      <span className={`sentiment-badge sentiment-badge--${sentiment}`}>
        {sentiment === 'positive' ? '[+] SUPPORT' : sentiment === 'negative' ? '[-] CONFLICT' : '[~] DATA'}
      </span>
      {article.source && <span className="research-source">{article.source}</span>}
    </div>
    <h4 className="research-card-title">{article.title}</h4>
    {article.snippet && <p className="research-card-snippet">{article.snippet}</p>}
    {article.conclusion && (
      <div className="research-card-conclusion">
        <span className="conclusion-label">Analysis</span>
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

const ResultDisplay = ({ result, onReset }) => {
  const [showTranscript, setShowTranscript] = useState(false);

  if (!result) {
    return (
      <div className="empty-state">
        <h2>No results yet</h2>
        <p>Enter a URL to see the fact-check analysis.</p>
      </div>
    );
  }

  const {
    verdict, explanation, confidence, conclusion,
    transcript, video_title, claims, research_articles, sources,
  } = result;

  const confidencePercent = confidence <= 1
    ? Math.round(confidence * 100)
    : Math.round(confidence);

  const articles = research_articles?.length ? research_articles : (sources || []);
  const verdictStyle = getVerdictStyle(verdict);

  const positiveArticles = articles.filter((a) => getArticleSentiment(a) === 'positive');
  const negativeArticles = articles.filter((a) => getArticleSentiment(a) === 'negative');
  const neutralArticles = articles.filter((a) => getArticleSentiment(a) === 'neutral');

  return (
    <div className="results-container">
      {/* Verdict hero */}
      <div className={`verdict-hero verdict-hero--${verdictStyle}`}>
        <div className="verdict-hero-icon">
          {verdictStyle === 'success' ? '✓' : verdictStyle === 'error' ? '✗' : '?'}
        </div>
        <div className="verdict-hero-content">
          <span className="verdict-hero-label">{video_title || 'Video Analysis'}</span>
          <h2 className="verdict-hero-title">{verdict}</h2>
          <p className="verdict-hero-desc">{explanation}</p>
          <div className="verdict-hero-confidence">
            <span>Confidence</span>
            <div className="confidence-bar-track">
              <div className="confidence-bar-fill" style={{ width: `${confidencePercent}%` }} />
            </div>
            <strong>{confidencePercent}%</strong>
          </div>
        </div>
      </div>

      <div className="results-body">
        {/* Conclusion card */}
        {conclusion && (
          <section className="ui-card ui-card--highlight">
            <div className="ui-card-header">
              <span className="ui-card-icon">OUT</span>
              <h3>Final Conclusion</h3>
            </div>
            <p className="conclusion-text">{conclusion}</p>
          </section>
        )}

        {/* Transcript card */}
        {transcript && (
          <section className="ui-card">
            <div className="ui-card-header">
              <span className="ui-card-icon">🎙️</span>
              <h3>Video Transcript</h3>
              <button
                type="button"
                className="btn-toggle"
                onClick={() => setShowTranscript(!showTranscript)}
              >
                {showTranscript ? 'Collapse' : 'Expand'}
              </button>
            </div>
            <p className="transcript-text">
              {showTranscript ? transcript : `${transcript.slice(0, 280)}${transcript.length > 280 ? '...' : ''}`}
            </p>
          </section>
        )}

        {/* Claims cards */}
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
                      {Math.round(claim.confidence <= 1 ? claim.confidence * 100 : claim.confidence)}%
                    </span>
                  </div>
                  <blockquote className="claim-quote">"{claim.text}"</blockquote>
                  <p className="claim-analysis">{claim.explanation}</p>
                </div>
              ))}
            </div>
          </section>
        )}

        {/* Research analysis — color-coded cards */}
        {articles.length > 0 && (
          <section className="ui-card ui-card--research">
            <div className="ui-card-header">
              <span className="ui-card-icon">INTEL</span>
              <h3>Research Analysis ({articles.length} articles)</h3>
            </div>

            <div className="research-legend">
              <span className="legend-item legend-item--positive">[+] SUPPORT SIGNAL</span>
              <span className="legend-item legend-item--negative">[-] CONFLICT SIGNAL</span>
              <span className="legend-item legend-item--neutral">[~] NEUTRAL DATA</span>
            </div>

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

        <button onClick={onReset} className="btn btn-primary btn-reset">
          New Scan
        </button>
      </div>
    </div>
  );
};

export default ResultDisplay;
