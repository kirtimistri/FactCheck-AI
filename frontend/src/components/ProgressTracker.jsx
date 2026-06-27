const STEPS = [
  { id: 'video_info', label: 'Video Info', description: 'Fetching video details' },
  { id: 'audio_download', label: 'Audio Download', description: 'Downloading audio from video' },
  { id: 'transcription', label: 'Transcription', description: 'Converting speech to text' },
  { id: 'claims', label: 'Claims', description: 'Extracting factual claims' },
  { id: 'verification', label: 'Fact Check', description: 'Researching & verifying facts' },
  { id: 'complete', label: 'Complete', description: 'Building final report' },
];

const ProgressTracker = ({ currentStep, message, percentage, status }) => {
  const currentIndex = STEPS.findIndex((s) => s.id === currentStep);

  const getStepState = (step, index) => {
    if (status === 'error' && index === currentIndex) return 'error';
    if (index < currentIndex) return 'completed';
    if (step.id === currentStep && status !== 'completed') return 'active';
    if (step.id === currentStep && status === 'completed') return 'completed';
    if (index === currentIndex) return 'active';
    return 'pending';
  };

  return (
    <div className="progress-container">
      <div className="progress-overall">
        <div className="progress-overall-header">
          <span className="progress-status-label">
            {message || 'Starting analysis...'}
          </span>
          <span className="progress-percentage">{percentage ?? 0}%</span>
        </div>
        <div className="progress-bar-track">
          <div
            className="progress-bar-fill"
            style={{ width: `${percentage ?? 0}%` }}
          />
        </div>
      </div>

      <div className="progress-steps-list">
        {STEPS.map((step, index) => {
          const state = getStepState(step, index);
          return (
            <div key={step.id} className={`progress-step-row ${state}`}>
              <div className="step-indicator">
                {state === 'completed' ? (
                  <span className="step-check">✓</span>
                ) : state === 'active' ? (
                  <span className="step-spinner" />
                ) : state === 'error' ? (
                  <span className="step-error">!</span>
                ) : (
                  <span className="step-number">{index + 1}</span>
                )}
              </div>
              <div className="step-info">
                <div className="step-title">{step.label}</div>
                <div className="step-desc">
                  {state === 'active' && message ? message : step.description}
                </div>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
};

export default ProgressTracker;
