import { useEffect, useState } from 'react';
import { Activity, RefreshCw, ShieldAlert, ShieldCheck } from 'lucide-react';
import { useLanguage } from '../context/LanguageContext';
import TypicalValuesCard from './TypicalValuesCard';

const CROP_PH_MAP = {
  Maize: [5.8, 7.0],
  Paddy: [5.5, 6.8],
  Wheat: [6.0, 7.5],
  Barley: [6.0, 7.8],
  Millets: [5.5, 7.5],
  Sugarcane: [6.0, 7.5],
  Cotton: [6.0, 8.0],
  Jute: [6.0, 7.5],
  Tobacco: [5.5, 6.5],
  'Oil seeds': [6.0, 7.5],
  Pulses: [6.0, 7.5],
  'Ground Nuts': [6.0, 6.8],
  Chickpea: [6.0, 7.8],
  Kidneybeans: [6.0, 7.0],
  Pigeonpeas: [5.5, 7.2],
  Mothbeans: [6.0, 7.8],
  Mungbean: [6.2, 7.2],
  Blackgram: [6.0, 7.5],
  Lentil: [6.0, 7.5],
  Pomegranate: [5.5, 7.2],
  Banana: [5.5, 7.0],
  Mango: [5.5, 7.5],
  Grapes: [5.5, 7.0],
  Watermelon: [6.0, 7.0],
  Muskmelon: [6.0, 7.0],
  Apple: [5.5, 6.8],
  Orange: [5.5, 6.8],
  Papaya: [6.0, 7.0],
  Coconut: [5.5, 7.5],
  Coffee: [5.0, 6.5],
};

const SOIL_PH_MAP = {
  Sandy: [5.5, 7.2],
  Loamy: [6.0, 7.5],
  Black: [6.5, 8.2],
  Red: [5.5, 7.2],
  Clayey: [6.0, 7.8],
};

function getRequiredPh(crop, soilType) {
  const [cMin, cMax] = CROP_PH_MAP[crop] || [5.8, 7.5];
  const [sMin, sMax] = SOIL_PH_MAP[soilType] || [5.8, 7.5];
  const min = Math.max(cMin, sMin);
  const max = Math.min(cMax, sMax);
  if (min > max || max - min < 0.2) {
    return [cMin, cMax];
  }
  return [Number(min.toFixed(1)), Number(max.toFixed(1))];
}

function evaluateCropHealth({ crop, soilType, ph, moisture, n, p, k, rainfall }) {
  const [reqPhMin, reqPhMax] = getRequiredPh(crop, soilType);
  let harmful = 0;
  const factors = [];

  // 1. Soil pH vs crop + soil window (up to 35%)
  if (ph < reqPhMin) {
    const diff = reqPhMin - ph;
    const pen = Math.min(35, Math.round(diff * 15 + 8));
    harmful += pen;
    factors.push({
      ok: false,
      text: `Acidic pH ${ph.toFixed(1)} (< ${reqPhMin}) locks out nutrients (-${pen}%)`,
    });
  } else if (ph > reqPhMax) {
    const diff = ph - reqPhMax;
    const pen = Math.min(35, Math.round(diff * 15 + 8));
    harmful += pen;
    factors.push({
      ok: false,
      text: `Alkaline pH ${ph.toFixed(1)} (> ${reqPhMax}) risks P/Fe lockup (-${pen}%)`,
    });
  } else {
    factors.push({ ok: true, text: `pH ${ph.toFixed(1)} within ${reqPhMin}–${reqPhMax} optimal window` });
  }

  // 2. Soil Moisture (up to 20%)
  if (moisture < 25) {
    const pen = Math.min(20, Math.round((25 - moisture) * 0.65 + 4));
    harmful += pen;
    factors.push({ ok: false, text: `Low moisture ${moisture}% stresses roots & volatilizes N (-${pen}%)` });
  } else if (moisture > 75) {
    const pen = Math.min(20, Math.round((moisture - 75) * 0.8 + 4));
    harmful += pen;
    factors.push({ ok: false, text: `High moisture ${moisture}% (> 75%) risks root rot (-${pen}%)` });
  } else {
    factors.push({ ok: true, text: `Soil moisture ${moisture}% supports healthy uptake` });
  }

  // 3. Nutrient Balance & Excess Chemical Residue Risk (continuous NPK scoring)
  const highRisks = [];
  let npkPenalty = 0;
  if (n > 90) {
    npkPenalty += Math.min(16, Math.round((n - 90) * 0.25 + 4));
    highRisks.push(`Excess N (${n})`);
  } else if (n < 25) {
    npkPenalty += Math.min(12, Math.round((25 - n) * 0.3 + 2));
    highRisks.push(`Low N (${n})`);
  } else {
    npkPenalty += Math.round((Math.abs(n - 60) / 30) * 2.5);
  }
  if (p > 60) {
    npkPenalty += Math.min(14, Math.round((p - 60) * 0.25 + 4));
    highRisks.push(`Excess P (${p})`);
  } else if (p < 20) {
    npkPenalty += Math.min(10, Math.round((20 - p) * 0.3 + 2));
    highRisks.push(`Low P (${p})`);
  } else {
    npkPenalty += Math.round((Math.abs(p - 40) / 20) * 2.5);
  }
  if (k > 65) {
    npkPenalty += Math.min(10, Math.round((k - 65) * 0.2 + 3));
    highRisks.push(`Excess K (${k})`);
  } else if (k < 15) {
    npkPenalty += Math.min(8, Math.round((15 - k) * 0.3 + 2));
    highRisks.push(`Low K (${k})`);
  } else {
    npkPenalty += Math.round((Math.abs(k - 35) / 25) * 2.0);
  }
  npkPenalty = Math.min(35, npkPenalty);
  if (highRisks.length > 0) {
    harmful += npkPenalty;
    factors.push({
      ok: false,
      text: `${highRisks.join(', ')} increases residue/deficiency stress (-${npkPenalty}%)`,
    });
  } else {
    harmful += npkPenalty;
    factors.push({ ok: true, text: `NPK (${n}/${p}/${k}) balanced for residue-minimized growth` });
  }

  // 4. Heavy Rain Leaching Risk (up to 15%)
  if (rainfall >= 50) {
    const pen = Math.min(15, Math.round((rainfall - 50) * 0.08 + 7));
    harmful += pen;
    factors.push({ ok: false, text: `Heavy rainfall ${rainfall} mm increases nitrate runoff (-${pen}%)` });
  } else {
    factors.push({ ok: true, text: `Rainfall ${rainfall} mm keeps leaching risk low` });
  }

  harmful = Math.max(2, Math.min(95, harmful));
  const healthy = 100 - harmful;
  return { healthy, harmful, reqPhMin, reqPhMax, factors };
}

export default function CropHealthPieCard({ liveLatest, liveAnalysis, onHealthChange }) {
  const { t, tCrop, tSoil } = useLanguage();
  const [manualOverride, setManualOverride] = useState(false);

  const buildFromLive = () => ({
    crop: liveAnalysis?.crop_name || liveLatest?.crop_name || 'Maize',
    soilType: liveAnalysis?.soil_type || liveLatest?.soil_type || 'Sandy',
    ph: liveLatest?.ph ?? 6.5,
    moisture: Math.round(liveLatest?.moisture ?? 45),
    n: Math.round(liveLatest?.soil_n ?? 45),
    p: Math.round(liveLatest?.soil_p ?? 40),
    k: Math.round(liveLatest?.soil_k ?? 40),
    rainfall: Math.round(liveLatest?.rainfall ?? 20),
  });

  const [params, setParams] = useState(buildFromLive);

  useEffect(() => {
    if (!manualOverride && liveLatest) {
      setParams(buildFromLive());
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [
    manualOverride,
    liveLatest?.id,
    liveLatest?.ph,
    liveLatest?.moisture,
    liveLatest?.soil_n,
    liveLatest?.soil_p,
    liveLatest?.soil_k,
    liveAnalysis?.crop_name,
    liveAnalysis?.soil_type,
  ]);

  const updateParam = (key, val) => {
    setManualOverride(true);
    setParams((prev) => ({ ...prev, [key]: val }));
  };

  const resetToLive = () => {
    setManualOverride(false);
    setParams(buildFromLive());
  };

  const { healthy, harmful, reqPhMin, reqPhMax, factors } = evaluateCropHealth(params);

  useEffect(() => {
    if (onHealthChange) {
      onHealthChange({ healthy, harmful, manualOverride, params });
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [healthy, harmful, manualOverride, params.crop, params.soilType]);

  // SVG Donut Pie Geometry
  const radius = 64;
  const circumference = 2 * Math.PI * radius;
  const healthyArc = (healthy / 100) * circumference;
  const harmfulArc = (harmful / 100) * circumference;

  return (
    <div className="bg-white rounded-2xl border border-slate-200/80 p-5 shadow-xs space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2.5">
          <div className="w-10 h-10 rounded-xl bg-emerald-50 border border-emerald-200 flex items-center justify-center text-emerald-700">
            <Activity className="w-5 h-5" />
          </div>
          <div>
            <h3 className="font-display font-bold text-sm sm:text-base text-slate-900">
              {t('cropHealthPieTitle')}
            </h3>
            <p className="text-xs text-slate-500">
              {t('healthSimSub')} &middot; <strong className="text-emerald-700">{t('foodSafetyScore')}: {healthy}%</strong>
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2">
          <span
            className={`px-2.5 py-1 rounded-full text-[11px] font-semibold border ${
              manualOverride
                ? 'bg-sky-50 border-sky-200 text-sky-700'
                : liveLatest
                ? 'bg-emerald-50 border-emerald-200 text-emerald-700'
                : 'bg-slate-100 border-slate-200 text-slate-600'
            }`}
          >
            {manualOverride ? 'Parameter Simulator' : liveLatest ? 'Live Sensor Synced' : 'Simulator Mode'}
          </span>
          {liveLatest && (
            <button
              type="button"
              onClick={resetToLive}
              className="px-3 py-1.5 rounded-xl border border-slate-200 text-xs font-semibold text-slate-700 hover:bg-slate-50 inline-flex items-center gap-1.5"
            >
              <RefreshCw className="w-3.5 h-3.5" />
              <span>{t('syncLiveSensor')}</span>
            </button>
          )}
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-center">
        {/* Two-Slice Pie Chart (Healthy vs Harmful) */}
        <div className="lg:col-span-5 flex flex-col items-center justify-center bg-slate-50/70 rounded-2xl border border-slate-200/70 p-5">
          <div className="relative w-48 h-48 flex items-center justify-center">
            <svg viewBox="0 0 180 180" className="w-full h-full -rotate-90" role="img" aria-label="Healthy vs Harmful Pie Chart">
              <circle cx="90" cy="90" r={radius} fill="none" stroke="#ef4444" strokeWidth="30" />
              <circle
                cx="90"
                cy="90"
                r={radius}
                fill="none"
                stroke="#10b981"
                strokeWidth="30"
                strokeDasharray={`${healthyArc} ${circumference}`}
                className="transition-all duration-300"
              />
            </svg>
            <div className="absolute inset-0 flex flex-col items-center justify-center text-center pointer-events-none">
              <span className="text-[11px] font-semibold uppercase text-slate-500">
                {healthy >= 70 ? t('healthyLabel') : t('harmfulLabel')}
              </span>
              <span className={`text-2xl font-display font-extrabold ${healthy >= 70 ? 'text-emerald-700' : 'text-rose-600'}`}>
                {healthy}%
              </span>
              <span className="text-[10px] text-slate-400">
                Req pH {reqPhMin}–{reqPhMax}
              </span>
            </div>
          </div>

          <div className="grid grid-cols-2 gap-3 w-full mt-4">
            <div className="p-3 rounded-xl bg-emerald-50 border border-emerald-200 text-center">
              <div className="flex items-center justify-center gap-1.5 text-xs font-semibold text-emerald-800">
                <span className="w-2.5 h-2.5 rounded-full bg-emerald-500" />
                <span>{t('healthyLabel')}</span>
              </div>
              <p className="text-xl font-display font-bold text-emerald-700 mt-0.5">{healthy}%</p>
            </div>
            <div className="p-3 rounded-xl bg-rose-50 border border-rose-200 text-center">
              <div className="flex items-center justify-center gap-1.5 text-xs font-semibold text-rose-800">
                <span className="w-2.5 h-2.5 rounded-full bg-rose-500" />
                <span>{t('harmfulLabel')}</span>
              </div>
              <p className="text-xl font-display font-bold text-rose-700 mt-0.5">{harmful}%</p>
            </div>
          </div>

          <span className="sr-only">Harmful arc length: {harmfulArc.toFixed(1)}</span>
        </div>

        {/* Interactive Parameter Sliders + Live Reasons */}
        <div className="lg:col-span-7 space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label className="block text-[11px] font-semibold text-slate-700 mb-1">{t('cropType')}</label>
              <select
                aria-label={t('cropType')}
                value={params.crop}
                onChange={(e) => updateParam('crop', e.target.value)}
                className="w-full px-3 py-2 rounded-xl border border-slate-200 text-xs font-semibold bg-slate-50"
              >
                {Object.keys(CROP_PH_MAP).map((c) => (
                  <option key={c} value={c}>{tCrop(c)}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-[11px] font-semibold text-slate-700 mb-1">{t('soilType')}</label>
              <select
                aria-label={t('soilType')}
                value={params.soilType}
                onChange={(e) => updateParam('soilType', e.target.value)}
                className="w-full px-3 py-2 rounded-xl border border-slate-200 text-xs font-semibold bg-slate-50"
              >
                {Object.keys(SOIL_PH_MAP).map((s) => (
                  <option key={s} value={s}>{tSoil(s)}</option>
                ))}
              </select>
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
            <label className="block p-2.5 rounded-xl bg-slate-50 border border-slate-200/80">
              <div className="flex justify-between font-semibold text-slate-700 mb-1">
                <span>{t('soilPh')} (Req {reqPhMin}–{reqPhMax})</span>
                <span className="font-mono text-emerald-700">{params.ph.toFixed(1)}</span>
              </div>
              <input
                type="range"
                min="3.5"
                max="9.5"
                step="0.1"
                value={params.ph}
                onChange={(e) => updateParam('ph', Number(e.target.value))}
                className="w-full accent-emerald-600"
              />
            </label>

            <label className="block p-2.5 rounded-xl bg-slate-50 border border-slate-200/80">
              <div className="flex justify-between font-semibold text-slate-700 mb-1">
                <span>{t('soilMoisture')}</span>
                <span className="font-mono text-sky-700">{params.moisture}%</span>
              </div>
              <input
                type="range"
                min="0"
                max="100"
                step="1"
                value={params.moisture}
                onChange={(e) => updateParam('moisture', Number(e.target.value))}
                className="w-full accent-sky-600"
              />
            </label>

            <label className="block p-2.5 rounded-xl bg-slate-50 border border-slate-200/80">
              <div className="flex justify-between font-semibold text-slate-700 mb-1">
                <span>{t('nitrogen')}</span>
                <span className="font-mono text-emerald-700">{params.n}</span>
              </div>
              <input
                type="range"
                min="0"
                max="160"
                step="1"
                value={params.n}
                onChange={(e) => updateParam('n', Number(e.target.value))}
                className="w-full accent-emerald-600"
              />
            </label>

            <label className="block p-2.5 rounded-xl bg-slate-50 border border-slate-200/80">
              <div className="flex justify-between font-semibold text-slate-700 mb-1">
                <span>{t('phosphorous')}</span>
                <span className="font-mono text-amber-700">{params.p}</span>
              </div>
              <input
                type="range"
                min="0"
                max="140"
                step="1"
                value={params.p}
                onChange={(e) => updateParam('p', Number(e.target.value))}
                className="w-full accent-amber-500"
              />
            </label>

            <label className="block p-2.5 rounded-xl bg-slate-50 border border-slate-200/80">
              <div className="flex justify-between font-semibold text-slate-700 mb-1">
                <span>{t('potassium')}</span>
                <span className="font-mono text-sky-700">{params.k}</span>
              </div>
              <input
                type="range"
                min="0"
                max="200"
                step="1"
                value={params.k}
                onChange={(e) => updateParam('k', Number(e.target.value))}
                className="w-full accent-sky-600"
              />
            </label>

            <label className="block p-2.5 rounded-xl bg-slate-50 border border-slate-200/80">
              <div className="flex justify-between font-semibold text-slate-700 mb-1">
                <span>{t('rainfall')}</span>
                <span className="font-mono text-indigo-700">{params.rainfall} mm</span>
              </div>
              <input
                type="range"
                min="0"
                max="250"
                step="5"
                value={params.rainfall}
                onChange={(e) => updateParam('rainfall', Number(e.target.value))}
                className="w-full accent-indigo-600"
              />
            </label>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
            {factors.map((f, idx) => (
              <div
                key={idx}
                className={`px-3 py-2 rounded-xl border text-[11px] font-medium flex items-start gap-2 ${
                  f.ok
                    ? 'bg-emerald-50/70 border-emerald-200 text-emerald-900'
                    : 'bg-rose-50/70 border-rose-200 text-rose-900'
                }`}
              >
                {f.ok ? (
                  <ShieldCheck className="w-3.5 h-3.5 text-emerald-600 shrink-0 mt-0.5" />
                ) : (
                  <ShieldAlert className="w-3.5 h-3.5 text-rose-600 shrink-0 mt-0.5" />
                )}
                <span>{f.text}</span>
              </div>
            ))}
          </div>
        </div>
      </div>

      <div className="pt-2 border-t border-slate-100">
        <TypicalValuesCard
          crop={params.crop}
          soilType={params.soilType}
          currentValues={{
            N: params.n,
            P: params.p,
            K: params.k,
            ph: params.ph,
            moisture: params.moisture,
            soil_temp: liveLatest?.soil_temp,
            temp: liveLatest?.air_temp,
            humidity: liveLatest?.humidity,
            rainfall: params.rainfall,
          }}
        />
      </div>
    </div>
  );
}
