import { useCallback, useEffect, useRef, useState } from 'react';
import { sensorService } from '../services/sensorService';
import { aiService } from '../services/aiService';

const MODE_KEY = 'agrosense_data_view_mode';

export function useSensorData({ autoRefresh = true, intervalMs = 5000, limit = 20 } = {}) {
  const [rawLatest, setRawLatest] = useState(null);
  const [rawStream, setRawStream] = useState([]);
  const [rawAnalysis, setRawAnalysis] = useState(null);
  const [streamStatus, setStreamStatus] = useState({
    connected: false,
    is_live_streaming: false,
    last_reading_age_seconds: null,
    last_recorded_at: null,
  });
  const [dataMode, setDataModeState] = useState(() => localStorage.getItem(MODE_KEY) || 'past');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const initializedRef = useRef(false);
  const prevLiveRef = useRef(false);
  const fillingMissingPastNpkRef = useRef(false);

  const setDataMode = useCallback((mode) => {
    const next = mode === 'past' ? 'past' : 'live';
    localStorage.setItem(MODE_KEY, next);
    setDataModeState(next);
  }, []);

  const refresh = useCallback(async () => {
    try {
      let [latestRes, streamRes, recRes, stRes] = await Promise.all([
        sensorService.getLatest(),
        sensorService.getStream(limit),
        aiService.getLatestRecommendation(),
        sensorService.getSerialStatus(),
      ]);

      // If a reading exists with missing NPK (no past NPK data), set initial NPK automatically
      if (
        latestRes &&
        latestRes.soil_n === null &&
        latestRes.soil_p === null &&
        latestRes.soil_k === null &&
        !fillingMissingPastNpkRef.current
      ) {
        fillingMissingPastNpkRef.current = true;
        try {
          const gen = await sensorService.reloadNpkIfMissing();
          if (gen?.regenerated) {
            [latestRes, streamRes, recRes] = await Promise.all([
              sensorService.getLatest(),
              sensorService.getStream(limit),
              aiService.getLatestRecommendation(),
            ]);
          }
        } finally {
          fillingMissingPastNpkRef.current = false;
        }
      }

      setRawLatest(latestRes);
      setRawStream(streamRes || []);
      setRawAnalysis(recRes);
      if (stRes) setStreamStatus(stRes);

      const liveNow = Boolean(stRes?.is_live_streaming);
      const hasPast = Boolean(latestRes);

      if (!initializedRef.current) {
        initializedRef.current = true;
        if (liveNow) {
          setDataMode('live');
        } else if (hasPast) {
          setDataMode('past');
        }
      } else if (!prevLiveRef.current && liveNow) {
        setDataMode('live');
      } else if (prevLiveRef.current && !liveNow && hasPast) {
        setDataMode('past');
      }
      prevLiveRef.current = liveNow;

      setError(null);
    } catch (err) {
      setError(err.response?.data?.detail || err.message || 'Failed to fetch sensor telemetry');
    } finally {
      setLoading(false);
    }
  }, [limit, setDataMode]);

  useEffect(() => {
    refresh();
  }, [refresh]);

  useEffect(() => {
    if (!autoRefresh) return undefined;
    const timer = setInterval(refresh, intervalMs);
    return () => clearInterval(timer);
  }, [autoRefresh, intervalMs, refresh]);

  // Automatically update missing NPK every 10s ONLY when live Uno/ESP32 data is actively arriving.
  // Never mutate or reload static past values when Uno is disconnected.
  const isSimulatedOrMissingNpk = Boolean(
    rawLatest &&
      ((rawLatest.soil_n === null && rawLatest.soil_p === null && rawLatest.soil_k === null) ||
        String(rawLatest.source || '').endsWith('_sim_npk'))
  );

  const isLiveActive = Boolean(streamStatus?.is_live_streaming);

  useEffect(() => {
    if (!autoRefresh || !isLiveActive || !isSimulatedOrMissingNpk) return undefined;
    const id = setInterval(async () => {
      // When USB is connected, serial_service._read_loop handles the 10s update directly
      if (streamStatus?.connected) return;
      try {
        await sensorService.reloadNpkIfMissing();
        await refresh();
      } catch {
        // ignore transient error
      }
    }, 10000);
    return () => clearInterval(id);
  }, [autoRefresh, isLiveActive, isSimulatedOrMissingNpk, streamStatus?.connected, refresh]);

  const hasPastData = Boolean(rawLatest);
  const showValues = dataMode === 'past' ? hasPastData : isLiveActive;

  return {
    latest: showValues ? rawLatest : null,
    stream: showValues ? rawStream : [],
    latestAnalysis: showValues ? rawAnalysis : null,
    hasPastData,
    isLiveActive,
    streamStatus,
    dataMode,
    setDataMode,
    loading,
    error,
    refresh,
  };
}
