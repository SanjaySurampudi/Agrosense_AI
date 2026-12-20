import api from './api';

export const aiService = {
  async predict(payload) {
    const { data } = await api.post('/api/analysis/predict', payload);
    return data;
  },

  async getModelInfo() {
    const { data } = await api.get('/api/analysis/model-info');
    return data;
  },

  async retrainModel() {
    const { data } = await api.post('/api/analysis/retrain');
    return data;
  },

  async getLatestRecommendation() {
    const { data } = await api.get('/api/recommendations/latest');
    return data;
  },

  async getWorkedExample() {
    const { data } = await api.get('/api/recommendations/worked-example');
    return data;
  },

  async getFoodSafetyMatrix() {
    const { data } = await api.get('/api/recommendations/food-safety-matrix');
    return data;
  },

  async getHistory({ crop = 'all', source = 'all', field = 'all', limit = 60 } = {}) {
    const { data } = await api.get('/api/history/', { params: { crop, source, field, limit } });
    return data;
  },

  async getFieldHistory() {
    const { data } = await api.get('/api/history/fields');
    return data.fields || [];
  },

  async submitFeedback(recordId, payload) {
    const { data } = await api.post(`/api/history/${recordId}/feedback`, payload);
    return data;
  },

  async askAssistant(payload) {
    const { data } = await api.post('/api/assistant/ask', payload);
    return data;
  },

  async clearHistory() {
    const { data } = await api.delete('/api/history/clear');
    return data;
  },

  async getStcrVerification() {
    const { data } = await api.get('/api/recommendations/stcr-verification');
    return data;
  },

  getTeluguReportPdfUrl({ ureaPrice = 266.5, dapPrice = 1350, mopPrice = 1650 } = {}) {
    const base = import.meta.env.VITE_API_URL || '';
    return `${base}/api/recommendations/latest/report-pdf?urea_price=${ureaPrice}&dap_price=${dapPrice}&mop_price=${mopPrice}`;
  },

  getTeluguAudioUrl({ ureaPrice = 266.5, dapPrice = 1350, mopPrice = 1650 } = {}) {
    const base = import.meta.env.VITE_API_URL || '';
    return `${base}/api/recommendations/latest/telugu-audio?urea_price=${ureaPrice}&dap_price=${dapPrice}&mop_price=${mopPrice}`;
  },

  getExportCsvUrl() {
    const base = import.meta.env.VITE_API_URL || '';
    return `${base}/api/history/export`;
  },

  async getAuditLogs({ action = 'all', role = 'all', limit = 100 } = {}) {
    const { data } = await api.get('/api/audit/', { params: { action, role, limit } });
    return data;
  },

  async getPermissionsMatrix() {
    const { data } = await api.get('/api/audit/permissions-matrix');
    return data;
  },

  async listUsers() {
    const { data } = await api.get('/api/auth/users');
    return data;
  },

  async updateUserRole(userId, role) {
    const { data } = await api.put(`/api/auth/users/${userId}/role`, { role });
    return data;
  },

  async probeRateLimit() {
    return api.get('/api/auth/rate-limit-probe');
  },
};
