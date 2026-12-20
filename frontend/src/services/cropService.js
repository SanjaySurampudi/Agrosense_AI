import api from './api';

export const cropService = {
  async list() {
    const { data } = await api.get('/api/crops/');
    return data;
  },

  async create(payload) {
    const { data } = await api.post('/api/crops/', payload);
    return data;
  },

  async update(id, payload) {
    const { data } = await api.put(`/api/crops/${id}`, payload);
    return data;
  },

  async remove(id) {
    await api.delete(`/api/crops/${id}`);
  },

  async getTypicalValues(crop, soilType) {
    const { data } = await api.get('/api/crops/typical-values', {
      params: { crop, soil_type: soilType },
    });
    return data;
  },
};
