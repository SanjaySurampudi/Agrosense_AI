import { useEffect, useState } from 'react';
import {
  Cpu,
  DatabaseZap,
  History,
  Monitor,
  PlugZap,
  Radio,
  RefreshCw,
  Usb,
  Wifi,
} from 'lucide-react';
import { useSensorData } from '../hooks/useSensorData';
import { useLanguage } from '../context/LanguageContext';
import { sensorService } from '../services/sensorService';
import StatusBadge from '../components/StatusBadge';
import ChartCard from '../components/ChartCard';
import AlertCard from '../components/AlertCard';
import TypicalValuesCard from '../components/TypicalValuesCard';
import SoilCardComparisonPanel from '../components/SoilCardComparisonPanel';
import Loading from '../components/Loading';

const CROP_OPTIONS = [
  'Maize', 'Paddy', 'Wheat', 'Cotton', 'Sugarcane', 'Tobacco',
  'Barley', 'Millets', 'Oil seeds', 'Pulses', 'Ground Nuts',
];
const SOIL_TYPES = ['Sandy', 'Loamy', 'Black', 'Red', 'Clayey'];

export default function LiveMonitoring() {
  const { t } = useLanguage();
  const [autoRefresh, setAutoRefresh] = useState(true);
  const [hwSpec, setHwSpec] = useState(null);

  // Arduino Uno USB Serial State
  const [ports, setPorts] = useState([]);
  const [selectedPort, setSelectedPort] = useState('');
  const [baudrate, setBaudrate] = useState(9600);
  const [usbCrop, setUsbCrop] = useState('Maize');
  const [usbSoil, setUsbSoil] = useState('Sandy');
  const [usbArea, setUsbArea] = useState(1.0);
  const [serialStatus, setSerialStatus] = useState({ connected: false, packets_received: 0 });
  const [serialBusy, setSerialBusy] = useState(false);
  const [serialErr, setSerialErr] = useState('');

  const {
    latest,
    stream,
    latestAnalysis,
    hasPastData,
    isLiveActive,
    dataMode,
    setDataMode,
    loading,
    refresh,
  } = useSensorData({
    autoRefresh,
    intervalMs: 4000,
    limit: 20,
  });

  const scanPorts = async () => {
    try {
      const [foundPorts, st] = await Promise.all([
        sensorService.listSerialPorts(),
        sensorService.getSerialStatus(),
      ]);
      setPorts(foundPorts);
      setSerialStatus(st);
      if (!selectedPort && foundPorts.length > 0) {
        setSelectedPort(foundPorts[0].device);
      }
    } catch {
      // ignore if polling
    }
  };

  useEffect(() => {
    sensorService.getHardwareSpec().then(setHwSpec).catch(() => {});
    scanPorts();
  }, []);

  useEffect(() => {
    if (!autoRefresh) return undefined;
    const id = setInterval(() => {
      sensorService.getSerialStatus().then(setSerialStatus).catch(() => {});
    }, 4000);
    return () => clearInterval(id);
  }, [autoRefresh]);

  const handleConnectUsb = async () => {
    if (!selectedPort) {
      setSerialErr('No USB COM port selected. Plug in Arduino Uno and click Scan USB Ports.');
      return;
    }
    setSerialBusy(true);
    setSerialErr('');
    try {
      const st = await sensorService.connectSerial({
        port: selectedPort,
        baudrate: Number(baudrate),
        crop: usbCrop,
        soil_type: usbSoil,
        area_ha: Number(usbArea) || 1.0,
      });
      setSerialStatus(st);
      await refresh();
    } catch (err) {
      setSerialErr(err.response?.data?.detail || 'Failed to open USB Serial port.');
    } finally {
      setSerialBusy(false);
    }
  };

  const handleDisconnectUsb = async () => {
    setSerialBusy(true);
    try {
      const st = await sensorService.disconnectSerial();
      setSerialStatus(st);
      if (hasPastData) setDataMode('past');
      await refresh();
    } finally {
      setSerialBusy(false);
    }
  };

  const handleReloadSensorData = async () => {
    try {
      await sensorService.reloadNpkIfMissing();
    } catch {
      // ignore if empty
    }
    await refresh();
  };

  if (loading) return <Loading />;

  const moistureTempChart = stream.map((item, idx) => ({
    label: `#${idx + 1}`,
    moisture: item.moisture ?? 0,
    airTemp: item.air_temp ?? 0,
    humidity: item.humidity ?? 0,
  }));

  const lcdLine1 = latestAnalysis
    ? `${latestAnalysis.crop_name.slice(0, 6)} ${latestAnalysis.predicted_fertilizer.slice(0, 9)}`
    : 'NO SENSOR DATA  ';
  const lcdLine2 = latestAnalysis
    ? `Qty:${Math.round(latestAnalysis.recommended_product_kg)}kg (${Math.round(latestAnalysis.confidence_pct)}%)`
    : 'WAITING ARDUINO ';

  const noDataStr = t('noDataShort');

  return (
    <div className="space-y-6">
      {/* Arduino Uno USB Serial Connection Panel */}
      <div className="bg-white rounded-2xl border border-emerald-200/80 p-5 space-y-4 shadow-xs">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <div className="w-11 h-11 rounded-2xl bg-emerald-50 border border-emerald-200 flex items-center justify-center text-emerald-700">
              <Usb className="w-5 h-5" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h2 className="font-display font-bold text-base text-slate-900">
                  {t('usbReaderTitle')}
                </h2>
                {serialStatus.connected ? (
                  <StatusBadge status="Online" label={`${t('usbConnected')}: ${serialStatus.port} (${serialStatus.packets_received})`} />
                ) : (
                  <StatusBadge status="Warning" label={t('usbDisconnected')} />
                )}
              </div>
              <p className="text-xs text-slate-600 mt-0.5">
                {t('usbReaderSub')}
              </p>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            {/* Live Data vs Last Past Data Toggle */}
            <div className="inline-flex rounded-xl bg-slate-100 border border-slate-200 p-0.5">
              <button
                type="button"
                onClick={() => setDataMode('live')}
                className={`px-3 py-1.5 rounded-lg text-xs font-semibold inline-flex items-center gap-1.5 transition-colors ${
                  dataMode === 'live'
                    ? 'bg-emerald-600 text-white shadow-xs'
                    : 'text-slate-600 hover:bg-slate-200/70'
                }`}
              >
                <span className={`w-2 h-2 rounded-full ${isLiveActive ? 'bg-emerald-200 animate-pulse' : 'bg-slate-400'}`} />
                <span>{t('liveDataMode')}</span>
              </button>
              <button
                type="button"
                onClick={() => setDataMode('past')}
                className={`px-3 py-1.5 rounded-lg text-xs font-semibold inline-flex items-center gap-1.5 transition-colors ${
                  dataMode === 'past'
                    ? 'bg-amber-500 text-white shadow-xs'
                    : 'text-slate-600 hover:bg-slate-200/70'
                }`}
              >
                <History className="w-3.5 h-3.5" />
                <span>{t('lastPastDataMode')}</span>
              </button>
            </div>

            <button
              type="button"
              onClick={scanPorts}
              className="px-3 py-2 rounded-xl border border-slate-200 text-xs font-semibold text-slate-700 hover:bg-slate-50 inline-flex items-center gap-1.5"
            >
              <RefreshCw className="w-3.5 h-3.5" />
              <span>{t('scanUsbPorts')}</span>
            </button>

            <button
              type="button"
              onClick={() => setAutoRefresh((v) => !v)}
              className={`px-3 py-2 rounded-xl border text-xs font-semibold inline-flex items-center gap-1.5 ${
                autoRefresh
                  ? 'bg-emerald-50 border-emerald-200 text-emerald-700'
                  : 'bg-slate-50 border-slate-200 text-slate-600'
              }`}
            >
              <Wifi className="w-3.5 h-3.5" />
              <span>{autoRefresh ? t('livePollOn') : t('livePollOff')}</span>
            </button>
          </div>
        </div>

        {(serialErr || serialStatus.last_error) && (
          <div className="p-3 rounded-xl bg-rose-50 border border-rose-200 text-xs text-rose-700 font-medium">
            {serialErr || serialStatus.last_error}
          </div>
        )}

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-6 gap-3 items-end">
          <div className="lg:col-span-2">
            <label className="block text-[11px] font-semibold text-slate-700 mb-1">{t('usbPortLabel')}</label>
            <select
              value={selectedPort}
              onChange={(e) => setSelectedPort(e.target.value)}
              disabled={serialStatus.connected}
              aria-label={t('usbPortLabel')}
              className="w-full px-3 py-2 rounded-xl border border-slate-200 text-xs font-semibold bg-slate-50"
            >
              {ports.length === 0 ? (
                <option value="">{t('noDataShort')}</option>
              ) : (
                ports.map((p) => (
                  <option key={p.device} value={p.device}>
                    {p.device} — {p.description}
                  </option>
                ))
              )}
            </select>
          </div>

          <div>
            <label className="block text-[11px] font-semibold text-slate-700 mb-1">{t('baudRateLabel')}</label>
            <select
              value={baudrate}
              onChange={(e) => setBaudrate(Number(e.target.value))}
              disabled={serialStatus.connected}
              aria-label={t('baudRateLabel')}
              className="w-full px-3 py-2 rounded-xl border border-slate-200 text-xs font-semibold bg-slate-50"
            >
              {[9600, 19200, 38400, 57600, 115200].map((b) => (
                <option key={b} value={b}>{b}</option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-[11px] font-semibold text-slate-600 mb-1">{t('cropType')}</label>
            <select
              value={usbCrop}
              onChange={(e) => setUsbCrop(e.target.value)}
              disabled={serialStatus.connected}
              className="w-full px-3 py-2 rounded-xl border border-slate-200 text-xs font-semibold"
            >
              {CROP_OPTIONS.map((c) => <option key={c} value={c}>{c}</option>)}
            </select>
          </div>

          <div>
            <label className="block text-[11px] font-semibold text-slate-600 mb-1">{t('soilType')}</label>
            <select
              value={usbSoil}
              onChange={(e) => setUsbSoil(e.target.value)}
              disabled={serialStatus.connected}
              className="w-full px-3 py-2 rounded-xl border border-slate-200 text-xs font-semibold"
            >
              {SOIL_TYPES.map((s) => <option key={s} value={s}>{s}</option>)}
            </select>
          </div>

          <div>
            {serialStatus.connected ? (
              <button
                type="button"
                disabled={serialBusy}
                onClick={handleDisconnectUsb}
                className="w-full px-4 py-2 rounded-xl bg-rose-600 hover:bg-rose-700 text-white text-xs font-semibold inline-flex items-center justify-center gap-1.5"
              >
                <PlugZap className="w-3.5 h-3.5" />
                <span>Disconnect USB</span>
              </button>
            ) : (
              <button
                type="button"
                disabled={serialBusy}
                onClick={handleConnectUsb}
                className="w-full px-4 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-semibold inline-flex items-center justify-center gap-1.5"
              >
                <Radio className="w-3.5 h-3.5" />
                <span>Connect Arduino USB</span>
              </button>
            )}
          </div>
        </div>

      </div>

      {/* Latest Live Sensor Snapshot + Missing-Sensor Indicators */}
      {!latest && hasPastData && dataMode === 'live' && (
        <div className="bg-amber-50/70 rounded-2xl border border-amber-200 p-4 flex flex-wrap items-center justify-between gap-3 text-xs">
          <div>
            <p className="font-bold text-amber-950">{t('noLiveIncomingTitle')}</p>
            <p className="text-amber-800">{t('noLiveIncomingDesc')}</p>
          </div>
          <button
            type="button"
            onClick={() => setDataMode('past')}
            className="px-3.5 py-2 rounded-xl bg-amber-500 hover:bg-amber-600 text-white font-semibold inline-flex items-center gap-1.5"
          >
            <History className="w-3.5 h-3.5" />
            <span>{t('lastPastDataMode')}</span>
          </button>
        </div>
      )}

      {latest && (
        <div className="bg-white rounded-2xl border border-slate-200/80 p-5">
          <div className="flex items-center justify-between mb-3">
            <h3 className="font-display font-bold text-sm text-slate-900">
              Latest Packet Breakdown ({latest.device_id})
            </h3>
            <button
              type="button"
              onClick={handleReloadSensorData}
              className="text-xs font-semibold text-emerald-600 hover:underline inline-flex items-center gap-1"
            >
              <RefreshCw className="w-3.5 h-3.5" /> {t('refreshNow')}
            </button>
          </div>
          <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-8 gap-2.5 text-xs">
            {[
              ['N', latest.soil_n, false],
              ['P', latest.soil_p, false],
              ['K', latest.soil_k, false],
              [
                'pH',
                latest.ph,
                latest.ph !== null &&
                  latest.ph !== undefined &&
                  latestAnalysis?.required_ph_min != null &&
                  (latest.ph < latestAnalysis.required_ph_min || latest.ph > latestAnalysis.required_ph_max),
              ],
              ['Moisture %', latest.moisture, false],
              ['Soil Temp °C', latest.soil_temp, false],
              ['Air Temp °C', latest.air_temp, false],
              ['Humidity %', latest.humidity, false],
            ].map(([label, val, outOfRange]) => {
              const missing = val === null || val === undefined;
              const isPh = label === 'pH' && latestAnalysis?.required_ph_min != null;
              return (
                <div
                  key={label}
                  className={`p-3 rounded-xl border text-center ${
                    missing || outOfRange
                      ? 'bg-rose-50 border-rose-200 text-rose-700'
                      : 'bg-slate-50 border-slate-200 text-slate-900'
                  }`}
                >
                  <span className="text-[10px] font-semibold uppercase block opacity-75">{label}</span>
                  <span className="font-mono font-bold text-sm mt-0.5 block">
                    {missing ? noDataStr : val}
                  </span>
                  {isPh && (
                    <span className="text-[10px] font-medium block mt-0.5 opacity-80">
                      Req: {latestAnalysis.required_ph_min.toFixed(1)}–{latestAnalysis.required_ph_max.toFixed(1)}
                    </span>
                  )}
                </div>
              );
            })}
          </div>

          {latestAnalysis?.safety_alerts?.length > 0 && (
            <div className="mt-4 pt-4 border-t border-slate-100 grid grid-cols-1 md:grid-cols-2 gap-3">
              {latestAnalysis.safety_alerts.map((alert, idx) => (
                <AlertCard key={idx} {...alert} />
              ))}
            </div>
          )}
        </div>
      )}

      {/* 5-Reading Sample Averaging & 3 Soil-Card Comparison Table */}
      <SoilCardComparisonPanel liveLatest={latest} />

      {/* Typical Parameter Values for Selected Crop & Soil */}
      <TypicalValuesCard
        crop={latestAnalysis?.crop_name || usbCrop}
        soilType={latestAnalysis?.soil_type || usbSoil}
        currentValues={{
          N: latest?.soil_n,
          P: latest?.soil_p,
          K: latest?.soil_k,
          ph: latest?.ph,
          moisture: latest?.moisture,
          soil_temp: latest?.soil_temp,
          temp: latest?.air_temp,
          humidity: latest?.humidity,
          rainfall: latest?.rainfall,
        }}
      />

      {/* Virtual 16x2 I2C LCD & Environmental Chart */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="bg-slate-900 rounded-2xl border border-slate-800 p-5 text-white flex flex-col justify-between">
          <div>
            <div className="flex items-center justify-between text-xs text-slate-400 mb-3">
              <span className="inline-flex items-center gap-1.5 font-semibold text-slate-200">
                <Monitor className="w-4 h-4 text-emerald-400" />
                16×2 I2C LCD Preview (0x27)
              </span>
              <span>A4 (SDA) / A5 (SCL)</span>
            </div>
            <div className="rounded-xl bg-[#1e3f20] border-4 border-slate-700 p-4 font-mono text-lg tracking-widest text-[#a3ff7a] shadow-inner">
              <div className="truncate">{lcdLine1.padEnd(16, ' ')}</div>
              <div className="truncate mt-1">{lcdLine2.padEnd(16, ' ')}</div>
            </div>
          </div>

          <div className="mt-5 pt-4 border-t border-slate-800 space-y-2 text-xs">
            <p className="text-slate-400 font-semibold uppercase tracking-wider text-[10px]">
              Arduino Uno USB JSON Format (send `null` if any sensor is disconnected)
            </p>
            <code className="block p-2.5 rounded-xl bg-slate-950 text-sky-300 font-mono text-[11px] break-all">
              {JSON.stringify(hwSpec?.sample_payload || { nitrogen: 37, phosphorus: 0, potassium: 0, ph: 6.5, moisture: 38, airTemp: 26.0, humidity: 52.0, soilTemp: 24.5 })}
            </code>
          </div>
        </div>

        <div className="lg:col-span-2">
          {stream.length === 0 ? (
            <div className="bg-white rounded-2xl border border-dashed border-slate-300 p-12 text-center h-full flex flex-col items-center justify-center">
              <DatabaseZap className="w-8 h-8 text-slate-400 mb-2" />
              <h3 className="font-display font-bold text-base text-slate-800">
                {t('noLiveTelemetryFound')}
              </h3>
              <p className="text-xs text-slate-500 mt-1 max-w-md">{t('noLiveDesc')}</p>
            </div>
          ) : (
            <ChartCard
              title="Moisture, Air Temperature & Humidity Stream"
              subtitle="Live readings from Arduino Uno USB"
              data={moistureTempChart}
              series={[
                { key: 'moisture', label: t('moisture'), color: '#0ea5e9' },
                { key: 'humidity', label: t('humidity'), color: '#8b5cf6' },
                { key: 'airTemp', label: t('temperature'), color: '#f97316' },
              ]}
            />
          )}
        </div>
      </div>

      {/* Hardware Pin Mapping Table for Arduino Uno */}
      <div className="bg-white rounded-2xl border border-slate-200/80 p-5 shadow-xs">
        <div className="flex items-center gap-2 mb-4">
          <Cpu className="w-5 h-5 text-emerald-600" />
          <div>
            <h3 className="font-display font-bold text-base text-slate-900">
              {hwSpec?.microcontroller || 'Arduino Uno R3'} Pin Mapping &amp; USB Wiring
            </h3>
            <p className="text-xs text-slate-500">
              Upload <code className="font-mono text-emerald-700">tESTING.ino</code> (Arduino Uno USB) or ESP32 Wi-Fi sketch to stream JSON telemetry.
            </p>
          </div>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-slate-200 text-slate-500 uppercase tracking-wider text-[11px]">
                <th className="py-2.5 pr-4">Arduino Uno Pin</th>
                <th className="py-2.5 pr-4">Connects To</th>
                <th className="py-2.5">Engineering Note</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {(hwSpec?.pin_mapping || []).map((row) => (
                <tr key={row.pin} className="hover:bg-slate-50/70">
                  <td className="py-2.5 pr-4 font-mono font-semibold text-emerald-700">{row.pin}</td>
                  <td className="py-2.5 pr-4 font-medium text-slate-800">{row.connects_to}</td>
                  <td className="py-2.5 text-slate-500">{row.note}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
