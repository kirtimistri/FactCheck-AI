import { useState } from 'react';

const URLInput = ({ onSubmit }) => {
  const [url, setUrl] = useState('');
  const [error, setError] = useState('');

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    if (!url.trim()) {
      setError('Please enter a URL');
      return;
    }
    try {
      await onSubmit(url);
    } catch (err) {
      setError(err.message || 'An error occurred');
    }
  };

  return (
    <form onSubmit={handleSubmit} className="url-input-form">
      <input
        type="url"
        placeholder="https://example.com/article-to-check"
        value={url}
        onChange={(e) => setUrl(e.target.value)}
        required
        className="input"
      />
      <button type="submit" className="btn btn-primary">
        Check Fact
      </button>
      {error && (
        <div className="alert alert-error">
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
            <path d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
          </svg>
          {error}
        </div>
      )}
    </form>
  );
};

export default URLInput;