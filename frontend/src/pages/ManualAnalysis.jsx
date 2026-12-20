import { useEffect, useState } from 'react';
import { FlaskConical, Play, Sparkles, Sprout, Volume2, VolumeX } from 'lucide-react';
import { aiService } from '../services/aiService';
import { useLanguage } from '../context/LanguageContext';
import { buildAnalysisSpeechSummary, speakMultilingual, stopSpeaking } from '../utils/speech';
import AlertCard from '../components/AlertCard';
import StatusBadge from '../components/StatusBadge';
import TypicalValuesCard from '../components/TypicalValuesCard';

const CROP_OPTIONS = [
  'Maize', 'Paddy', 'Wheat', 'Cotton', 'Sugarcane', 'Tobacco',
  'Barley', 'Millets', 'Oil seeds', 'Pulses', 'Ground Nuts',
  'Chickpea', 'Kidneybeans', 'Pigeonpeas', 'Mothbeans', 'Mungbean',
  'Blackgram', 'Lentil', 'Pomegranate', 'Banana', 'Mango', 'Grapes',
  'Watermelon', 'Muskmelon', 'Apple', 'Orange', 'Papaya', 'Coconut', 'Jute', 'Coffee',
];

const SOIL_TYPES = ['Sandy', 'Loamy', 'Black', 'Red', 'Clayey'];

export default function ManualAnalysis() {
  const { lang, t, tCrop, tSoil } = useLanguage();
  const [speaking, setSpeaking] = useState(false);

  useEffect(() => () => stopSpeaking(), []);
  const [form, setForm] = useState({
    crop: 'Maize',
    soil_type: 'Sandy',
    growth_stage: 'Vegetative',
    area_ha: 1.0,
    N: 37,
    P: 0,
    K: 0,
    ph: 6.5,
    moisture: 38,
    soil_temp: 25,
    temp: 26,
    humidity: 52,
    rainfall: 65,
    target_yield_q_ha: '',
    save_record: true,
  });

  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const handleChange = (k, v) => setForm((p) => ({ ...p, [k]: v }));

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError('');
    try {
      const payload = {
        ...form,
        area_ha: Number(form.area_ha),
        N: Number(form.N),
        P: Number(form.P),
        K: Number(form.K),
        ph: Number(form.ph),
        moisture: Number(form.moisture),
        soil_temp: Number(form.soil_temp),
        temp: Number(form.temp),
        humidity: Number(form.humidity),
        rainfall: Number(form.rainfall),
        target_yield_q_ha: form.target_yield_q_ha ? Number(form.target_yield_q_ha) : null,
      };
      const data = await aiService.predict(payload);
      setResult(data);
    } catch (err) {
      setError(err.response?.data?.detail || 'Prediction failed. Verify parameter ranges.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="grid grid-cols-1 xl:grid-cols-12 gap-6">
      <form
        onSubmit={handleSubmit}
        className="xl:col-span-5 bg-white rounded-2xl border border-slate-200/80 p-6 space-y-4 shadow-xs"
      >
        <div className="flex items-center gap-2.5">
          <FlaskConical className="w-5 h-5 text-emerald-600" />
          <h2 className="font-display font-bold text-base text-slate-900">
            {t('soilCropInputs')}
          </h2>
        </div>

        {error && (
          <div className="p-3 rounded-xl bg-rose-50 border border-rose-200 text-xs text-rose-700">{error}</div>
        )}

        <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
          <div>
            <label className="block text-[11px] font-semibold text-slate-700 mb-1">{t('cropType')}</label>
            <select
              value={form.crop}
              onChange={(e) => handleChange('crop', e.target.value)}
              className="w-full px-3 py-2 rounded-xl border border-slate-200 text-xs font-semibold"
            >
              {CROP_OPTIONS.map((c) => (
                <option key={c} value={c}>{tCrop(c)}</option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-[11px] font-semibold text-slate-700 mb-1">{t('soilType')}</label>
            <select
              value={form.soil_type}
              onChange={(e) => handleChange('soil_type', e.target.value)}
              className="w-full px-3 py-2 rounded-xl border border-slate-200 text-xs font-semibold"
            >
              {SOIL_TYPES.map((s) => (
                <option key={s} value={s}>{tSoil(s)}</option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-[11px] font-semibold text-slate-700 mb-1">{t('fieldArea')}</label>
            <input
              type="number"
              step="any"
              min="0.05"
              value={form.area_ha}
              onChange={(e) => handleChange('area_ha', e.target.value)}
              className="w-full px-3 py-2 rounded-xl border border-slate-200 text-xs"
            />
          </div>
        </div>

        <div className="grid grid-cols-3 gap-3">
          <div>
            <label className="block text-[11px] font-semibold text-slate-600 mb-1">{t('nitrogen')}</label>
            <input type="number" step="any" min="0" value={form.N} onChange={(e) => handleChange('N', e.target.value)} className="w-full px-3 py-2 rounded-xl border border-slate-200 text-xs" />
          </div>
          <div>
            <label className="block text-[11px] font-semibold text-slate-600 mb-1">{t('phosphorous')}</label>
            <input type="number" step="any" min="0" value={form.P} onChange={(e) => handleChange('P', e.target.value)} className="w-full px-3 py-2 rounded-xl border border-slate-200 text-xs" />
          </div>
          <div>
            <label className="block text-[11px] font-semibold text-slate-600 mb-1">{t('potassium')}</label>
            <input type="number" step="any" min="0" value={form.K} onChange={(e) => handleChange('K', e.target.value)} className="w-full px-3 py-2 rounded-xl border border-slate-200 text-xs" />
          </div>
        </div>

        <div className="grid grid-cols-3 gap-3">
          <div>
            <label className="block text-[11px] font-semibold text-slate-600 mb-1">{t('temperature')}</label>
            <input type="number" step="any" value={form.temp} onChange={(e) => handleChange('temp', e.target.value)} className="w-full px-3 py-2 rounded-xl border border-slate-200 text-xs" />
          </div>
          <div>
            <label className="block text-[11px] font-semibold text-slate-600 mb-1">{t('humidity')}</label>
            <input type="number" step="any" min="0" max="100" value={form.humidity} onChange={(e) => handleChange('humidity', e.target.value)} className="w-full px-3 py-2 rounded-xl border border-slate-200 text-xs" />
          </div>
          <div>
            <label className="block text-[11px] font-semibold text-slate-600 mb-1">{t('moisture')}</label>
            <input type="number" step="any" min="0" max="100" value={form.moisture} onChange={(e) => handleChange('moisture', e.target.value)} className="w-full px-3 py-2 rounded-xl border border-slate-200 text-xs" />
          </div>
        </div>

        <div className="grid grid-cols-3 gap-3">
          <div>
            <label className="block text-[11px] font-semibold text-slate-600 mb-1">{t('soilPh')} (3–10)</label>
            <input type="number" step="any" min="3" max="10" value={form.ph} onChange={(e) => handleChange('ph', e.target.value)} className="w-full px-3 py-2 rounded-xl border border-slate-200 text-xs" />
          </div>
          <div>
            <label className="block text-[11px] font-semibold text-slate-600 mb-1">{t('soilTemp')}</label>
            <input type="number" step="any" value={form.soil_temp} onChange={(e) => handleChange('soil_temp', e.target.value)} className="w-full px-3 py-2 rounded-xl border border-slate-200 text-xs" />
          </div>
          <div>
            <label className="block text-[11px] font-semibold text-slate-600 mb-1">{t('rainfall')}</label>
            <input type="number" step="any" min="0" value={form.rainfall} onChange={(e) => handleChange('rainfall', e.target.value)} className="w-full px-3 py-2 rounded-xl border border-slate-200 text-xs" />
          </div>
        </div>

        <div>
          <label className="block text-[11px] font-semibold text-slate-700 mb-1">
            {t('targetYieldOpt')}
          </label>
          <input
            type="number"
            step="any"
            min="2"
            max="2000"
            placeholder="Auto STCR target yield (e.g. 50 q/ha for Maize)"
            value={form.target_yield_q_ha}
            onChange={(e) => handleChange('target_yield_q_ha', e.target.value)}
            className="w-full px-3 py-2 rounded-xl border border-slate-200 text-xs"
          />
        </div>

        <label className="flex items-center gap-2 text-xs text-slate-600 pt-1">
          <input
            type="checkbox"
            checked={form.save_record}
            onChange={(e) => handleChange('save_record', e.target.checked)}
            className="rounded border-slate-300 text-emerald-600"
          />
          <span>{t('saveToHistory')}</span>
        </label>

        <button
          type="submit"
          disabled={loading}
          className="w-full py-2.5 px-4 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white text-sm font-semibold flex items-center justify-center gap-2 transition-colors disabled:opacity-60"
        >
          <Play className="w-4 h-4" />
          <span>{loading ? t('runningModels') : t('predictBtn')}</span>
        </button>
      </form>

      <div className="xl:col-span-7 space-y-4">
        <TypicalValuesCard
          crop={form.crop}
          soilType={form.soil_type}
          currentValues={{
            N: form.N,
            P: form.P,
            K: form.K,
            ph: form.ph,
            moisture: form.moisture,
            soil_temp: form.soil_temp,
            temp: form.temp,
            humidity: form.humidity,
            rainfall: form.rainfall,
          }}
          onApplyTypical={(paramsList) => {
            const next = { ...form };
            paramsList.forEach((p) => {
              if (p.key in next) next[p.key] = p.typical;
            });
            setForm(next);
          }}
        />
        {!result ? (
          <div className="bg-white rounded-2xl border border-dashed border-slate-300 p-12 text-center">
            <Sparkles className="w-8 h-8 text-emerald-500 mx-auto mb-3" />
            <h3 className="font-display font-bold text-base text-slate-800">{t('noPredYet')}</h3>
            <p className="text-xs text-slate-500 mt-1 max-w-md mx-auto">{t('noPredDesc')}</p>
          </div>
        ) : (
          <div className="space-y-4">
            <div className="bg-white rounded-2xl border border-slate-200/80 p-6 shadow-xs space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div>
                  <h3 className="font-display font-bold text-lg text-slate-900">
                    {tCrop(result.crop_name)} · {tSoil(result.soil_type)} ({result.area_ha} ha)
                  </h3>
                  <p className="text-xs text-slate-600">
                    N <StatusBadge status={result.n_class} /> &middot; P{' '}
                    <StatusBadge status={result.p_class} /> &middot; K <StatusBadge status={result.k_class} />
                  </p>
                </div>
                <div className="flex flex-wrap items-center gap-2">
                  <button
                    type="button"
                    onClick={() => {
                      if (speaking) {
                        stopSpeaking();
                        setSpeaking(false);
                      } else {
                        const text = buildAnalysisSpeechSummary(result, lang, { tCrop, tSoil });
                        speakMultilingual(text, lang, {
                          onStart: () => setSpeaking(true),
                          onEnd: () => setSpeaking(false),
                        });
                      }
                    }}
                    className={`px-3 py-1.5 rounded-xl text-xs font-semibold inline-flex items-center gap-1.5 ${
                      speaking
                        ? 'bg-rose-600 text-white'
                        : 'bg-emerald-700 hover:bg-emerald-800 text-white'
                    }`}
                  >
                    {speaking ? <VolumeX className="w-3.5 h-3.5" /> : <Volume2 className="w-3.5 h-3.5" />}
                    <span>{speaking ? t('stopSpeaking') : t('speakResultAlerts')}</span>
                  </button>
                  {result.required_ph_min != null && (
                    <div className="px-3 py-1.5 rounded-xl bg-violet-50 border border-violet-200 text-xs font-bold text-violet-900">
                      {t('reqPrefix')} pH {result.required_ph_min.toFixed(1)}–{result.required_ph_max.toFixed(1)}
                    </div>
                  )}
                  <div className="px-3 py-1.5 rounded-xl bg-emerald-50 border border-emerald-200 text-xs font-bold text-emerald-900">
                    {t('foodSafetyScore')}: {result.food_safety_score}%
                  </div>
                </div>
              </div>

              <div className="p-4 rounded-2xl bg-emerald-950 text-white flex flex-wrap items-center justify-between gap-4">
                <div>
                  <span className="text-[11px] text-emerald-300 font-semibold uppercase">{t('predictedFertilizer')}</span>
                  <p className="text-3xl font-display font-bold mt-0.5">{result.predicted_fertilizer}</p>
                  <p className="text-xs text-emerald-200/80">{t('confidence')}: {result.confidence_pct}%</p>
                </div>
                <div className="text-right">
                  <span className="text-[11px] text-emerald-300 font-semibold uppercase">{t('plotQuantity')}</span>
                  <p className="text-3xl font-display font-bold text-emerald-300 mt-0.5">
                    {result.recommended_product_kg} kg
                  </p>
                  <p className="text-xs text-emerald-200/80">
                    {(result.recommended_product_kg * 0.405).toFixed(2)} kg/acre
                  </p>
                </div>
              </div>

              {result.recommended_crop && (
                <div className="p-4 rounded-2xl bg-sky-50 border border-sky-200 flex flex-wrap items-center justify-between gap-3">
                  <div className="flex items-center gap-2.5">
                    <Sprout className="w-5 h-5 text-sky-700" />
                    <div>
                      <span className="text-[11px] font-bold uppercase text-sky-800 block">
                        {t('bestFitCrop')} (99.55% CV)
                      </span>
                      <p className="text-sm font-bold text-slate-900">
                        {result.recommended_crop} ({result.crop_confidence_pct}%)
                      </p>
                    </div>
                  </div>
                  <div className="flex flex-wrap gap-1.5">
                    {(result.top_crops || []).map((tc) => (
                      <span key={tc.crop} className="px-2.5 py-1 rounded-full bg-white border border-sky-200 text-[11px] font-semibold text-sky-900">
                        {tc.crop}: {tc.probability_pct}%
                      </span>
                    ))}
                  </div>
                </div>
              )}

              <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
                <div className="p-3.5 rounded-xl bg-emerald-50 border border-emerald-100">
                  <span className="text-[11px] font-semibold text-emerald-700">Urea Eq. (46% N)</span>
                  <p className="text-xl font-display font-bold text-emerald-950 mt-0.5">{result.urea_kg} kg</p>
                  <p className="text-[11px] text-emerald-700">{result.urea_per_acre} kg/acre</p>
                  {result.dose_explanations?.N && (
                    <p className="text-[11px] text-emerald-900 mt-2 pt-1.5 border-t border-emerald-200/70">{result.dose_explanations.N}</p>
                  )}
                </div>
                <div className="p-3.5 rounded-xl bg-amber-50 border border-amber-100">
                  <span className="text-[11px] font-semibold text-amber-700">DAP Eq. (18-46-0)</span>
                  <p className="text-xl font-display font-bold text-amber-950 mt-0.5">{result.dap_kg} kg</p>
                  <p className="text-[11px] text-amber-700">{result.dap_per_acre} kg/acre</p>
                  {result.dose_explanations?.P2O5 && (
                    <p className="text-[11px] text-amber-900 mt-2 pt-1.5 border-t border-amber-200/70">{result.dose_explanations.P2O5}</p>
                  )}
                </div>
                <div className="p-3.5 rounded-xl bg-sky-50 border border-sky-100">
                  <span className="text-[11px] font-semibold text-sky-700">MOP Eq. (60% K2O)</span>
                  <p className="text-xl font-display font-bold text-sky-950 mt-0.5">{result.mop_kg} kg</p>
                  <p className="text-[11px] text-sky-700">{result.mop_per_acre} kg/acre</p>
                  {result.dose_explanations?.K2O && (
                    <p className="text-[11px] text-sky-900 mt-2 pt-1.5 border-t border-sky-200/70">{result.dose_explanations.K2O}</p>
                  )}
                </div>
              </div>

              {result.stcr_hand_check && (
                <div className="p-4 rounded-xl bg-slate-50 border border-slate-200 space-y-2 text-xs">
                  <p className="font-bold text-slate-800">
                    STCR Hand-Check ({result.stcr_hand_check.crop} &middot; Target {result.stcr_hand_check.target_yield_q_ha} q/ha):
                  </p>
                  <div className="grid grid-cols-1 sm:grid-cols-3 gap-2 font-mono text-[11px]">
                    <div className="p-2 rounded-lg bg-white border border-slate-200">{result.stcr_hand_check.equations?.N}</div>
                    <div className="p-2 rounded-lg bg-white border border-slate-200">{result.stcr_hand_check.equations?.P2O5}</div>
                    <div className="p-2 rounded-lg bg-white border border-slate-200">{result.stcr_hand_check.equations?.K2O}</div>
                  </div>
                </div>
              )}
            </div>

            {(result.safety_alerts || []).map((a, idx) => (
              <AlertCard key={idx} {...a} />
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
