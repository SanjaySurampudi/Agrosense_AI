import api from './api';

export const sensorService = {
  async getLatest(deviceId) {
    const params = deviceId ? { device_id: deviceId } : {};
    const { data } = await api.get('/api/sensors/latest', { params });
    return data;
  },

  async getStream(limit = 24, deviceId) {
    const params = { limit };
    if (deviceId) params.device_id = deviceId;
    const { data } = await api.get('/api/sensors/stream', { params });
    return data;
  },

  async ingestReading(payload) {
    const { data } = await api.post('/api/sensors/ingest', payload);
    return data;
  },

  async getHardwareSpec() {
    const { data } = await api.get('/api/sensors/hardware-spec');
    return data;
  },

  async listSerialPorts() {
    const { data } = await api.get('/api/sensors/serial/ports');
    return data.ports || [];
  },

  async getSerialStatus() {
    const { data } = await api.get('/api/sensors/serial/status');
    return data;
  },

  async connectSerial(payload) {
    const { data } = await api.post('/api/sensors/serial/connect', payload);
    return data;
  },

  async disconnectSerial() {
    const { data } = await api.post('/api/sensors/serial/disconnect');
    return data;
  },

  async getAveragedSample(window = 5) {
    const { data } = await api.get('/api/sensors/averaged-sample', { params: { window } });
    return data;
  },

  async getSoilCards() {
    const { data } = await api.get('/api/sensors/soil-cards');
    return data.samples || [];
  },

  async updateSoilCard(slot, payload) {
    const { data } = await api.put(`/api/sensors/soil-cards/${slot}`, payload);
    return data;
  },

  async captureSoilCard(slot, window = 5) {
    const { data } = await api.post(`/api/sensors/soil-cards/${slot}/capture`, null, {
      params: { window },
    });
    return data;
  },

  async reloadNpkIfMissing() {
    const { data } = await api.post('/api/sensors/reload-npk');
    return data;
  },

  async setSoilCardsSoilType(soilType) {
    const { data } = await api.post('/api/sensors/soil-cards/soil-type', null, {
      params: { soil_type: soilType },
    });
    return data.samples || [];
  },

  async updateAllSoilCards(window = 5) {
    const { data } = await api.post('/api/sensors/soil-cards/update-all', null, {
      params: { window },
    });
    return data.samples || [];
  },
};
