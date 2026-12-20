import { Link } from 'react-router-dom';
import {
  Activity,
  ArrowUpRight,
  CloudRain,
  DatabaseZap,
  Droplets,
  FlaskConical,
  History,
  Leaf,
  Radio,
  RefreshCw,
  ShieldCheck,
  Thermometer,
  Volume2,
  VolumeX,
  Zap,
} from 'lucide-react';
import { useEffect, useState } from 'react';
import { sensorService } from '../services/sensorService';
import { useSensorData } from '../hooks/useSensorData';
import { useLanguage } from '../context/LanguageContext';
import { buildAnalysisSpeechSummary, speakMultilingual, stopSpeaking } from '../utils/speech';
import SensorCard from '../components/SensorCard';
import ChartCard from '../components/ChartCard';
import CropHealthPieCard from '../components/CropHealthPieCard';
import SoilCardComparisonPanel from '../components/SoilCardComparisonPanel';
import AlertCard from '../components/AlertCard';
import StatusBadge from '../components/StatusBadge';
import Loading from '../components/Loading';

export default function Dashboard() {
  const { lang, t, tCrop, tSoil } = useLanguage();
  const [loadingHealth, setLoadingHealth] = useState(null);
  const [speakingSummary, setSpeakingSummary] = useState(false);
  const {
    latest,
    stream,
    latestAnalysis,
    hasPastData,
    isLiveActive,
    streamStatus,
    dataMode,
    setDataMode,
    loading,
    refresh,
  } = useSensorData({
    autoRefresh: true,
    intervalMs: 4000,
    limit: 14,
  });

  const handleReloadSensorData = async () => {
    try {
      await sensorService.reloadNpkIfMissing();
    } catch {
      // ignore if empty DB
    }
    await refresh();
  };

  useEffect(() => () => stopSpeaking(), []);

  const handleToggleSpeak = () => {
    if (speakingSummary) {
      stopSpeaking();
      setSpeakingSummary(false);
      return;
    }
    if (!latestAnalysis) return;
    const text = buildAnalysisSpeechSummary(latestAnalysis, lang, { tCrop, tSoil });
    speakMultilingual(text, lang, {
      onStart: () => setSpeakingSummary(true),
      onEnd: () => setSpeakingSummary(false),
    });
  };

  if (loading) return <Loading />;

  const hasData = Boolean(latest && latestAnalysis);
  const noDataStr = t('noDataShort');
  const displayFoodSafetyScore = loadingHealth?.healthy ?? latestAnalysis?.food_safety_score ?? 0;
  const reqPhMin = latestAnalysis?.required_ph_min ?? 5.8;
  const reqPhMax = latestAnalysis?.required_ph_max ?? 7.5;

  const phStatus =
    !hasData
      ? null
      : latest.ph === null || latest.ph === undefined
      ? 'No Data'
      : latest.ph < reqPhMin
      ? 'Acidic'
      : latest.ph > reqPhMax
      ? 'Alkaline'
      : 'Optimal';

  const moistureStatus =
    !hasData
      ? null
      : latest.moisture === null || latest.moisture === undefined
      ? 'No Data'
      : latest.moisture < 25
      ? 'Warning'
      : 'Optimal';

  const tempHumValue =
    !hasData
      ? null
      : latest.air_temp !== null && latest.air_temp !== undefined
      ? `${latest.air_temp.toFixed(1)}°C`
      : null;

  const humUnit =
    hasData && latest.humidity !== null && latest.humidity !== undefined
      ? `/ ${latest.humidity.toFixed(0)}%`
      : '';

  const chartData = stream.map((item, idx) => ({
    label: `#${idx + 1} ${item.crop_name?.slice(0, 3) || ''}`,
    N: item.soil_n !== null && item.soil_n !== undefined ? Math.round(item.soil_n) : 0,
    P: item.soil_p !== null && item.soil_p !== undefined ? Math.round(item.soil_p) : 0,
    K: item.soil_k !== null && item.soil_k !== undefined ? Math.round(item.soil_k) : 0,
  }));

  const doseCompareData = latestAnalysis
    ? [
        {
          label: latestAnalysis.predicted_fertilizer || 'Primary',
          kg: latestAnalysis.recommended_product_kg,
          perAcre: Number((latestAnalysis.recommended_product_kg * 0.405).toFixed(2)),
        },
        { label: 'Urea Eq.', kg: latestAnalysis.urea_kg, perAcre: latestAnalysis.urea_per_acre },
        { label: 'DAP Eq.', kg: latestAnalysis.dap_kg, perAcre: latestAnalysis.dap_per_acre },
        { label: 'MOP Eq.', kg: latestAnalysis.mop_kg, perAcre: latestAnalysis.mop_per_acre },
      ]
    : [];

  return (
    <div className="space-y-6">
      <div className="rounded-3xl bg-gradient-to-br from-emerald-950 via-emerald-900 to-teal-900 text-white p-6 shadow-sm relative overflow-hidden">
        <div
          className="absolute right-0 top-0 bottom-0 w-1/2 opacity-15 bg-cover bg-center pointer-events-none"
          style={{ backgroundImage: "url('/images/hero-farm.png')" }}
        />
        <div className="relative z-10 flex flex-col lg:flex-row lg:items-center lg:justify-between gap-5">
          <div className="space-y-2 max-w-2xl">
            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-white/10 border border-white/15 text-xs font-medium text-emerald-200">
              <ShieldCheck className="w-3.5 h-3.5 text-emerald-300" />
              {hasData ? (
                <span>
                  {dataMode === 'past' && !isLiveActive ? `${t('viewingPastData')} · ` : ''}
                  {t('predictedFertilizer')}: {latestAnalysis.predicted_fertilizer} ({latestAnalysis.confidence_pct}%) · {t('foodSafetyScore')} {displayFoodSafetyScore}%
                </span>
              ) : (
                <span>
                  {t('realTimeActive')} · {t('foodSafetyScore')} {displayFoodSafetyScore}%
                </span>
              )}
            </div>
            <h2 className="font-display font-bold text-xl sm:text-3xl">
              {hasData
                ? `${tCrop(latestAnalysis.crop_name)} · ${tSoil(latestAnalysis.soil_type)} (${latestAnalysis.area_ha} ha)`
                : hasPastData && dataMode === 'live'
                ? t('noLiveIncomingTitle')
                : t('noLiveSensorData')}
            </h2>
            <p className="text-xs sm:text-sm text-emerald-100/85">
              {hasData
                ? `${latest.device_id}: ${latestAnalysis.predicted_fertilizer} (${latestAnalysis.recommended_product_kg} kg)${
                    streamStatus?.last_reading_age_seconds != null && dataMode === 'past'
                      ? ` · ${t('recordedAgo', { s: Math.round(streamStatus.last_reading_age_seconds) })}`
                      : ''
                  }`
                : hasPastData && dataMode === 'live'
                ? t('noLiveIncomingDesc')
                : t('noLiveDesc')}
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            {hasData && (
              <button
                type="button"
                onClick={handleToggleSpeak}
                aria-pressed={speakingSummary}
                className={`px-3.5 py-2.5 rounded-xl font-semibold text-xs sm:text-sm inline-flex items-center gap-2 transition-colors ${
                  speakingSummary
                    ? 'bg-rose-500 hover:bg-rose-600 text-white'
                    : 'bg-white text-emerald-950 hover:bg-emerald-50'
                }`}
              >
                {speakingSummary ? <VolumeX className="w-4 h-4" /> : <Volume2 className="w-4 h-4" />}
                <span>{speakingSummary ? t('stopSpeaking') : t('speakResultAlerts')}</span>
              </button>
            )}
            {/* Live Data vs Last Past Data Toggle */}
            <div className="inline-flex rounded-xl bg-white/10 border border-white/20 p-1">
              <button
                type="button"
                onClick={() => setDataMode('live')}
                className={`px-3 py-1.5 rounded-lg text-xs font-semibold inline-flex items-center gap-1.5 transition-colors ${
                  dataMode === 'live'
                    ? 'bg-emerald-400 text-emerald-950 shadow-xs'
                    : 'text-emerald-100 hover:bg-white/10'
                }`}
              >
                <span className={`w-2 h-2 rounded-full ${isLiveActive ? 'bg-emerald-700 animate-pulse' : 'bg-slate-400'}`} />
                <span>{t('liveDataMode')}</span>
              </button>
              <button
                type="button"
                onClick={() => setDataMode('past')}
                className={`px-3 py-1.5 rounded-lg text-xs font-semibold inline-flex items-center gap-1.5 transition-colors ${
                  dataMode === 'past'
                    ? 'bg-amber-300 text-slate-950 shadow-xs'
                    : 'text-emerald-100 hover:bg-white/10'
                }`}
              >
                <History className="w-3.5 h-3.5" />
                <span>{t('lastPastDataMode')}</span>
              </button>
            </div>
            <button
              type="button"
              onClick={handleReloadSensorData}
              className="px-4 py-2.5 rounded-xl bg-emerald-400 hover:bg-emerald-300 text-emerald-950 font-semibold text-xs sm:text-sm flex items-center gap-2 transition-colors"
            >
              <RefreshCw className="w-4 h-4" />
              <span>{t('refreshLiveData')}</span>
            </button>

            <Link
              to="/live-monitoring"
              className="px-4 py-2.5 rounded-xl bg-white/10 hover:bg-white/20 border border-white/20 text-white font-semibold text-xs sm:text-sm flex items-center gap-1.5 transition-colors"
            >
              <Radio className="w-4 h-4" />
              <span>{t('esp32Setup')}</span>
            </Link>

            <Link
              to="/manual-analysis"
              className="px-4 py-2.5 rounded-xl bg-white/10 hover:bg-white/20 border border-white/20 text-white font-semibold text-xs sm:text-sm flex items-center gap-1.5 transition-colors"
            >
              <FlaskConical className="w-4 h-4" />
              <span>{t('manualAnalysisBtn')}</span>
            </Link>
          </div>
        </div>
      </div>

      {/* Individual Sensor Cards — any disconnected/null sensor displays "No data" */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6 gap-4">
        <SensorCard
          title={t('nitrogen')}
          value={hasData ? latest.soil_n : null}
          unit={t('soilUnitLabel')}
          icon={Leaf}
          status={latestAnalysis?.n_class}
          subtitle={
            hasData && latest.soil_n !== null ? `${tSoil(latest.soil_type)}` : t('waitingSensor')
          }
          accent="emerald"
          noDataLabel={noDataStr}
        />
        <SensorCard
          title={t('phosphorous')}
          value={hasData ? latest.soil_p : null}
          unit={t('soilUnitLabel')}
          icon={Zap}
          status={latestAnalysis?.p_class}
          subtitle={
            hasData && latest.soil_p !== null ? 'RS485 NPK' : t('waitingSensor')
          }
          accent="amber"
          noDataLabel={noDataStr}
        />
        <SensorCard
          title={t('potassium')}
          value={hasData ? latest.soil_k : null}
          unit={t('soilUnitLabel')}
          icon={Activity}
          status={latestAnalysis?.k_class}
          subtitle={
            hasData && latest.soil_k !== null ? 'RS485 NPK' : t('waitingSensor')
          }
          accent="sky"
          noDataLabel={noDataStr}
        />
        <SensorCard
          title={t('soilPh')}
          value={hasData && latest.ph !== null ? latest.ph.toFixed(2) : null}
          unit="pH"
          icon={FlaskConical}
          status={phStatus}
          subtitle={
            hasData && latest.ph !== null
              ? `${t('reqPrefix')} ${reqPhMin.toFixed(1)}–${reqPhMax.toFixed(1)}`
              : t('waitingSensor')
          }
          accent="violet"
          noDataLabel={noDataStr}
        />
        <SensorCard
          title={t('soilMoisture')}
          value={hasData && latest.moisture !== null ? latest.moisture.toFixed(1) : null}
          unit="%"
          icon={Droplets}
          status={moistureStatus}
          subtitle={
            hasData && latest.moisture !== null
              ? `${t('rainPrefix')} ${latest.rainfall ?? 0} mm`
              : t('waitingSensor')
          }
          accent="teal"
          noDataLabel={noDataStr}
        />
        <SensorCard
          title={t('tempHum')}
          value={tempHumValue}
          unit={humUnit}
          icon={Thermometer}
          status={
            !hasData
              ? null
              : tempHumValue === null && latest.humidity === null
              ? 'No Data'
              : 'Online'
          }
          subtitle={
            hasData && latest.soil_temp !== null
              ? `${t('soilTempShort')} ${latest.soil_temp.toFixed(1)}°C`
              : hasData
              ? `${t('soilTempShort')} ${noDataStr}`
              : t('waitingSensor')
          }
          accent="rose"
          noDataLabel={noDataStr}
        />
      </div>

      {/* Crop Healthiness Interactive Pie Chart (Healthy vs Harmful) */}
      <CropHealthPieCard
        liveLatest={latest}
        liveAnalysis={latestAnalysis}
        onHealthChange={setLoadingHealth}
      />

      {!hasData ? (
        <div className="bg-white rounded-3xl border border-dashed border-slate-300 p-12 text-center space-y-3">
          <div className="w-14 h-14 rounded-2xl bg-slate-100 text-slate-500 flex items-center justify-center mx-auto">
            <DatabaseZap className="w-7 h-7" />
          </div>
          <h3 className="font-display font-bold text-lg text-slate-900">
            {hasPastData && dataMode === 'live' ? t('noLiveIncomingTitle') : t('noDataFoundTitle')}
          </h3>
          <p className="text-xs sm:text-sm text-slate-500 max-w-lg mx-auto">
            {hasPastData && dataMode === 'live' ? t('noLiveIncomingDesc') : t('noDataFoundDesc')}
          </p>
          <div className="flex flex-wrap justify-center gap-3 pt-2">
            {hasPastData && dataMode === 'live' && (
              <button
                type="button"
                onClick={() => setDataMode('past')}
                className="px-4 py-2.5 rounded-xl bg-amber-500 hover:bg-amber-600 text-white text-xs font-semibold inline-flex items-center gap-1.5"
              >
                <History className="w-4 h-4" />
                <span>{t('lastPastDataMode')}</span>
              </button>
            )}
            <Link
              to="/live-monitoring"
              className="px-4 py-2.5 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-semibold"
            >
              {t('viewEsp32Wiring')}
            </Link>
            <Link
              to="/manual-analysis"
              className="px-4 py-2.5 rounded-xl bg-slate-100 hover:bg-slate-200 text-slate-800 text-xs font-semibold"
            >
              {t('runManualNow')}
            </Link>
          </div>
        </div>
      ) : (
        <div className="grid grid-cols-1 xl:grid-cols-3 gap-6">
          <div className="xl:col-span-2 space-y-6">
            <ChartCard
              title={t('liveNpkChart')}
              subtitle={t('telemetrySub')}
              data={chartData}
              series={[
                { key: 'N', label: t('nitrogen'), color: '#10b981' },
                { key: 'P', label: t('phosphorous'), color: '#f59e0b' },
                { key: 'K', label: t('potassium'), color: '#0ea5e9' },
              ]}
            />

            <ChartCard
              title={t('recQtyChart')}
              subtitle={`${latestAnalysis.predicted_fertilizer} (${latestAnalysis.area_ha} ha)`}
              type="bar"
              data={doseCompareData}
              series={[
                { key: 'kg', label: t('totalKgLabel'), color: '#059669' },
                { key: 'perAcre', label: t('perAcreLabel'), color: '#6366f1' },
              ]}
            />
          </div>

          <div className="space-y-6">
            <div className="bg-white rounded-2xl border border-slate-200/80 p-5 shadow-xs">
              <div className="flex items-center justify-between mb-4">
                <div>
                  <h3 className="font-display font-bold text-base text-slate-900">
                    {t('activeAiRec')}
                  </h3>
                  <p className="text-xs text-slate-600">{t('aiSizingSub')}</p>
                </div>
                <Link
                  to="/recommendations"
                  className="text-xs font-semibold text-emerald-600 hover:text-emerald-700 inline-flex items-center gap-1"
                >
                  {t('fullPlan')} <ArrowUpRight className="w-3.5 h-3.5" />
                </Link>
              </div>

              <div className="p-4 rounded-2xl bg-emerald-950 text-white mb-3 flex items-center justify-between">
                <div>
                  <span className="text-[11px] text-emerald-300 font-semibold uppercase">{t('predictedFertilizer')}</span>
                  <p className="text-2xl font-display font-bold mt-0.5">{latestAnalysis.predicted_fertilizer}</p>
                  <span className="text-xs text-emerald-200/80">{t('confidence')}: {latestAnalysis.confidence_pct}%</span>
                </div>
                <div className="text-right">
                  <span className="text-[11px] text-emerald-300 font-semibold uppercase">{t('plotQuantity')}</span>
                  <p className="text-2xl font-display font-bold text-emerald-300 mt-0.5">
                    {latestAnalysis.recommended_product_kg} kg
                  </p>
                  <span className="text-[11px] text-emerald-200/80">{latestAnalysis.area_ha} ha</span>
                </div>
              </div>

              {latestAnalysis.recommended_crop && (
                <div className="p-3 rounded-xl bg-sky-50 border border-sky-200 text-xs text-sky-950 mb-3 flex items-center justify-between">
                  <span className="font-semibold">{t('bestFitCrop')}:</span>
                  <span className="font-bold text-sky-800">
                    {tCrop(latestAnalysis.recommended_crop)} ({latestAnalysis.crop_confidence_pct}%)
                  </span>
                </div>
              )}

              <div className="grid grid-cols-3 gap-2 mb-3">
                <div className="p-2.5 sm:p-3 rounded-xl bg-emerald-50 border border-emerald-100 text-center">
                  <p className="text-[11px] font-semibold text-emerald-800">{t('ureaEq')}</p>
                  <p className="text-base sm:text-lg font-display font-bold text-emerald-950">{latestAnalysis.urea_kg} kg</p>
                </div>
                <div className="p-2.5 sm:p-3 rounded-xl bg-amber-50 border border-amber-100 text-center">
                  <p className="text-[11px] font-semibold text-amber-800">{t('dapEq')}</p>
                  <p className="text-base sm:text-lg font-display font-bold text-amber-950">{latestAnalysis.dap_kg} kg</p>
                </div>
                <div className="p-2.5 sm:p-3 rounded-xl bg-sky-50 border border-sky-100 text-center">
                  <p className="text-[11px] font-semibold text-sky-800">{t('mopEq')}</p>
                  <p className="text-base sm:text-lg font-display font-bold text-sky-950">{latestAnalysis.mop_kg} kg</p>
                </div>
              </div>

              <div className="flex items-center justify-between text-xs text-slate-500 pt-1">
                <span className="inline-flex items-center gap-1">
                  <CloudRain className="w-3.5 h-3.5 text-sky-500" />
                  {t('rainfall')}: {latestAnalysis.rainfall ?? noDataStr} {latestAnalysis.rainfall !== null ? 'mm' : ''}
                </span>
                <StatusBadge status={latestAnalysis.source} />
              </div>
            </div>

            <div className="space-y-3">
              <h3 className="font-display font-bold text-sm text-slate-900 px-1">
                {t('safetyRulesTriggered')}
              </h3>
              {(latestAnalysis.safety_alerts || []).map((alert, idx) => (
                <AlertCard key={idx} {...alert} />
              ))}
            </div>
          </div>
        </div>
      )}

      {/* 5-Reading Sample Averaging & 3 Soil-Card Comparison Table */}
      <SoilCardComparisonPanel liveLatest={latest} />
    </div>
  );
}
