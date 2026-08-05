import axios from 'axios';

// Detect if running in local Vite development server or production environment.
// In dev the dashboard talks to a local backend; the target is configurable via
// Vite env vars so you can point at the original (8000) or a candidate (8001):
//   VITE_API_BASE_URL  — full base, e.g. http://localhost:8001/v1 (wins if set)
//   VITE_API_PORT      — dev backend port (default 8000)
const isDev = window.location.port === '5173' || window.location.port === '3000';
const DEV_PORT = (import.meta.env && import.meta.env.VITE_API_PORT) || '8000';
const API_BASE_URL =
  (import.meta.env && import.meta.env.VITE_API_BASE_URL) ||
  (isDev
    ? `http://${window.location.hostname}:${DEV_PORT}/v1`
    : `${window.location.protocol}//${window.location.host}/v1`);


const apiClient = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Interceptor to attach JWT token to all requests
apiClient.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('smartheart_token');
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => Promise.reject(error)
);

// On 401 the session is no longer valid (e.g. expired token). Clear stored auth
// and redirect to login instead of letting polling loops spin on failed requests.
// 403 (permission denied on a resource) is left untouched.
apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem('smartheart_token');
      localStorage.removeItem('smartheart_role');
      localStorage.removeItem('smartheart_user_id');
      localStorage.removeItem('smartheart_name');
      if (window.location.pathname !== '/login') {
        window.location.assign('/login');
      }
    }
    return Promise.reject(error);
  }
);

export const getPatients = async () => {
  const response = await apiClient.get('/patients');
  return response.data;
};

export const getStats = async (userId = null) => {
  const url = userId ? `/sessions/stats?user_id=${userId}` : '/sessions/stats';
  const response = await apiClient.get(url);
  return response.data;
};

export const getSessions = async (userId = null) => {
  const url = userId ? `/sessions?user_id=${userId}` : '/sessions';
  const response = await apiClient.get(url);
  return response.data.sessions;
};

export const getSessionAnalysis = async (sessionId) => {
  const response = await apiClient.get(`/analysis/${sessionId}`);
  return response.data;
};

export const getSessionSignal = async (sessionId, startSample = null, endSample = null) => {
  let url = `/sessions/${sessionId}/signal`;
  if (startSample !== null && endSample !== null) {
    url += `?start_sample=${startSample}&end_sample=${endSample}`;
  }
  const response = await apiClient.get(url);
  return response.data;
};


export const getSessionBeats = async (sessionId) => {
  const response = await apiClient.get(`/sessions/${sessionId}/beats`);
  return response.data.beats;
};

export const login = async (email, password) => {
  const response = await apiClient.post('/auth/login', { email, password });
  return response.data;
};

export const register = async ({ email, phone, password, full_name, role_id }) => {
  const response = await apiClient.post('/auth/register', {
    email,
    phone: phone || null,
    password,
    full_name,
    role_id,
  });
  return response.data;
};

export const getProfileMe = async () => {
  const response = await apiClient.get('/auth/me');
  return response.data;
};
