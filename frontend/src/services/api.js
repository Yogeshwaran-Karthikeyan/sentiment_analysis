/**
 * API service — Axios instance with endpoint functions.
 */

import axios from 'axios';

const API_BASE = import.meta.env.VITE_API_BASE_URL || '';

const api = axios.create({
  baseURL: API_BASE,
  timeout: 10000,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Global error handler
api.interceptors.response.use(
  (response) => response,
  (error) => {
    console.error('API Error:', error.message);
    if (error.response) {
      console.error('Status:', error.response.status);
      console.error('Data:', error.response.data);
    }
    return Promise.reject(error);
  }
);

/**
 * Fetch dashboard KPI metrics.
 * @param {number} minutes — time window (default 5)
 */
export async function fetchKPIs(minutes = 5) {
  const { data } = await api.get('/api/sentiment/kpis', {
    params: { minutes },
  });
  return data;
}

/**
 * Fetch time-bucketed sentiment trend data.
 * @param {number} minutes — time window (default 30)
 * @param {string} interval — bucket size: 1min/5min/15min
 */
export async function fetchTrend(minutes = 30, interval = '1min') {
  const { data } = await api.get('/api/sentiment/trend', {
    params: { minutes, interval },
  });
  return data;
}

/**
 * Fetch recent sentiment records.
 * @param {number} n — number of records
 * @param {string} platform — filter: all/twitter/reddit
 * @param {string} label — filter: all/POSITIVE/NEGATIVE/NEUTRAL
 */
export async function fetchRecent(n = 20, platform = 'all', label = 'all') {
  const { data } = await api.get('/api/sentiment/recent', {
    params: { n, platform, label },
  });
  return data;
}

/**
 * Fetch aggregate statistics.
 * @param {number} minutes — time window (default 5)
 */
export async function fetchStats(minutes = 5) {
  const { data } = await api.get('/api/sentiment/stats', {
    params: { minutes },
  });
  return data;
}

/**
 * Fetch emotion distribution counts.
 * @param {number} minutes — time window (default 5)
 */
export async function fetchEmotions(minutes = 5) {
  const { data } = await api.get('/api/sentiment/emotions', {
    params: { minutes },
  });
  return data;
}

export default api;
