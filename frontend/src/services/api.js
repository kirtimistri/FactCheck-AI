import axios from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

const api = axios.create({
  baseURL: API_BASE_URL,
});

export const factCheckURL = async (url, onProgress) => {
  if (onProgress) {
    return factCheckURLStream(url, onProgress);
  }

  try {
    const response = await api.post('/api/v1/fact-check/', { url });
    return response.data;
  } catch (error) {
    const detail = error.response?.data?.detail;
    throw new Error(detail || error.message || 'Failed to fact-check the URL');
  }
};

export const factCheckURLStream = (url, onProgress) => {
  return new Promise((resolve, reject) => {
    fetch(`${API_BASE_URL}/api/v1/fact-check/stream`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ url, language: 'en' }),
    })
      .then(async (response) => {
        if (!response.ok) {
          const err = await response.json().catch(() => ({}));
          throw new Error(err.detail || `Server error: ${response.status}`);
        }

        const reader = response.body.getReader();
        const decoder = new TextDecoder();
        let buffer = '';

        while (true) {
          const { done, value } = await reader.read();
          if (done) break;

          buffer += decoder.decode(value, { stream: true });
          const lines = buffer.split('\n');
          buffer = lines.pop() || '';

          for (const line of lines) {
            if (!line.trim()) continue;
            const dataStr = line.startsWith('data: ') ? line.slice(6) : line;
            const event = JSON.parse(dataStr);

            if (event.type === 'progress') {
              onProgress({
                step: event.step,
                message: event.message,
                percentage: event.percentage,
                status: event.status,
              });
            } else if (event.type === 'complete') {
              resolve(event.result);
            } else if (event.type === 'error') {
              reject(new Error(event.message || 'Fact checking failed'));
            }
          }
        }

        reject(new Error('Stream ended without a result'));
      })
      .catch(reject);
  });
};
