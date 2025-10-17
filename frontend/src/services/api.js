import axios from 'axios';

const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000';

const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 10000,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Request interceptor
api.interceptors.request.use(
  (config) => {
    console.log(`Making ${config.method?.toUpperCase()} request to ${config.url}`);
    return config;
  },
  (error) => {
    console.error('Request error:', error);
    return Promise.reject(error);
  }
);

// Response interceptor
api.interceptors.response.use(
  (response) => {
    return response.data;
  },
  (error) => {
    console.error('API Error:', error.response?.data || error.message);
    return Promise.reject(error);
  }
);

export const apiService = {
  // Drive operations
  getDrives: () => api.get('/api/drives'),
  getDrive: (driveId) => api.get(`/api/drives/${driveId}`),
  getDriveTelemetry: (driveId, limit = 100, hours = 24) => 
    api.get(`/api/drives/${driveId}/telemetry?limit=${limit}&hours=${hours}`),

  // Health prediction
  predictHealth: (driveId, telemetryData) => 
    api.post('/api/predict', { drive_id: driveId, telemetry_data: telemetryData }),

  // Telemetry
  sendTelemetry: (telemetryData) => api.post('/api/telemetry', telemetryData),

  // Reports
  getBatchReport: () => api.get('/api/reports/batch'),
  triggerBatchTest: () => api.post('/api/reports/batch'),

  // Metrics
  getMetrics: () => api.get('/api/metrics'),

  // Alerts
  getAlerts: () => api.get('/api/alerts'),

  // Health check
  healthCheck: () => api.get('/health'),
};

export { api };
