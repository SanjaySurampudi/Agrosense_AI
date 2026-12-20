import { useEffect, useState } from 'react';
import { Calendar, CheckCircle2, Clock, DatabaseZap, Download, MapPin, MessageSquarePlus, Trash2 } from 'lucide-react';
import { aiService } from '../services/aiService';
import { useLanguage } from '../context/LanguageContext';
import StatusBadge from '../components/StatusBadge';
import Loading from '../components/Loading';

const CROP_FILTERS = [
  'Maize', 'Sugarcane', 'Cotton', 'Tobacco', 'Paddy', 'Barley',
  'Wheat', 'Millets', 'Oil seeds', 'Pulses', 'Ground Nuts',
];

const FERTILIZER_OPTIONS = ['Urea', 'DAP', '14-35-14', '28-28', '17-17-17', '20-20', '10-26-26'];

export default function History() {
  const { t } = useLanguage();
  const [records, setRecords] = useState([]);
  const [fieldSummaries, setFieldSummaries] = useState([]);
  const [loading, setLoading] = useState(true);
  const [cropFilter, setCropFilter] = useState('all');
  const [fieldFilter, setFieldFilter] = useState('all');
  const [confirmClear, setConfirmClear] = useState(false);
  const [clearing, setClearing] = useState(false);
  const [actionError, setActionError] = useState('');
  const [selectedRecord, setSelectedRecord] = useState(null);
  const [feedback, setFeedback] = useState({
    actual_yield_kg_ha: '',
    lab_n: '',
    lab_p: '',
    lab_k: '',
    verified_fertilizer: '',
    feedback_notes: '',
  });

  const loadHistory = async () => {
    setLoading(true);
    try {
      const [data, fields] = await Promise.all([
        aiService.getHistory({ crop: cropFilter, field: fieldFilter, limit: 80 }),
        aiService.getFieldHistory(),
      ]);
      setRecords(data);
      setFieldSummaries(fields);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadHistory();
  }, [cropFilter, fieldFilter]);

  const openFeedback = (rec) => {
    setSelectedRecord(rec);
    setFeedback({
      actual_yield_kg_ha: rec.actual_yield_kg_ha ?? '',
      lab_n: rec.lab_n ?? rec.soil_n,
      lab_p: rec.lab_p ?? rec.soil_p,
      lab_k: rec.lab_k ?? rec.soil_k,
      verified_fertilizer: rec.verified_fertilizer ?? rec.predicted_fertilizer ?? 'Urea',
      feedback_notes: rec.feedback_notes ?? '',
    });
  };

  const submitFeedback = async (e) => {
    e.preventDefault();
    if (!selectedRecord) return;
    setActionError('');
    try {
      await aiService.submitFeedback(selectedRecord.id, {
        actual_yield_kg_ha: feedback.actual_yield_kg_ha ? Number(feedback.actual_yield_kg_ha) : null,
        lab_n: feedback.lab_n ? Number(feedback.lab_n) : null,
        lab_p: feedback.lab_p ? Number(feedback.lab_p) : null,
        lab_k: feedback.lab_k ? Number(feedback.lab_k) : null,
        verified_fertilizer: feedback.verified_fertilizer || null,
        feedback_notes: feedback.feedback_notes,
      });
      setSelectedRecord(null);
      loadHistory();
    } catch (err) {
      setSelectedRecord(null);
      setActionError(err.response?.data?.detail || 'Permission denied or validation error.');
    }
  };

  const handleClearHistory = async () => {
    setClearing(true);
    setActionError('');
    try {
      await aiService.clearHistory();
      setConfirmClear(false);
      setSelectedRecord(null);
      await loadHistory();
    } catch (err) {
      setConfirmClear(false);
      setActionError(err.response?.data?.detail || 'Only Admin role can clear farm history.');
    } finally {
      setClearing(false);
    }
  };

  const formatTimestamp = (iso) => {
    if (!iso) return '—';
    const d = new Date(iso);
    if (Number.isNaN(d.getTime())) return iso;
    return {
      date: d.toLocaleDateString(undefined, { year: 'numeric', month: 'short', day: '2-digit' }),
      time: d.toLocaleTimeString(undefined, { hour: '2-digit', minute: '2-digit', second: '2-digit' }),
    };
  };

  if (loading) return <Loading />;

  return (
    <div className="space-y-6">
      {actionError && (
        <div className="p-3.5 rounded-xl bg-rose-50 border border-rose-200 text-xs font-semibold text-rose-700">
          {actionError}
        </div>
      )}

      <div className="bg-white rounded-2xl border border-slate-200/80 p-5 flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="font-display font-bold text-lg text-slate-900">
            {t('historyTitle')}
          </h2>
          <p className="text-xs text-slate-500">{t('sub_history')}</p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <select
            aria-label={t('allFields')}
            value={fieldFilter}
            onChange={(e) => setFieldFilter(e.target.value)}
            className="px-3 py-2 rounded-xl border border-slate-200 text-xs font-semibold text-slate-700"
          >
            <option value="all">{t('allFields')} ({fieldSummaries.length})</option>
            {fieldSummaries.map((f) => (
              <option key={f.field_id} value={f.field_id}>
                {f.field_id} ({f.sampling_dates_count})
              </option>
            ))}
          </select>

          <select
            aria-label={t('allCrops')}
            value={cropFilter}
            onChange={(e) => setCropFilter(e.target.value)}
            className="px-3 py-2 rounded-xl border border-slate-200 text-xs font-semibold text-slate-700"
          >
            <option value="all">{t('allCrops')}</option>
            {CROP_FILTERS.map((c) => (
              <option key={c} value={c}>{c}</option>
            ))}
          </select>

          <a
            href={aiService.getExportCsvUrl()}
            className="px-3.5 py-2 rounded-xl bg-slate-900 hover:bg-slate-800 text-white text-xs font-semibold inline-flex items-center gap-1.5"
          >
            <Download className="w-3.5 h-3.5" />
            <span>{t('exportCsv')}</span>
          </a>

          {records.length > 0 && (
            confirmClear ? (
              <div className="inline-flex items-center gap-1.5 bg-rose-50 border border-rose-200 px-2.5 py-1 rounded-xl">
                <button
                  type="button"
                  disabled={clearing}
                  onClick={handleClearHistory}
                  className="px-2.5 py-1 rounded-lg bg-rose-600 hover:bg-rose-700 text-white text-xs font-semibold disabled:opacity-50"
                >
                  {clearing ? '...' : t('confirmClearHistory')}
                </button>
                <button
                  type="button"
                  onClick={() => setConfirmClear(false)}
                  className="px-2 py-1 rounded-lg text-xs font-semibold text-slate-600 hover:bg-slate-200"
                >
                  {t('cancel')}
                </button>
              </div>
            ) : (
              <button
                type="button"
                onClick={() => setConfirmClear(true)}
                className="px-3.5 py-2 rounded-xl bg-rose-50 hover:bg-rose-100 border border-rose-200 text-rose-700 text-xs font-semibold inline-flex items-center gap-1.5"
              >
                <Trash2 className="w-3.5 h-3.5" />
                <span>{t('clearHistory')}</span>
              </button>
            )
          )}
        </div>
      </div>

      {fieldSummaries.length > 0 && (
        <div className="bg-white rounded-2xl border border-slate-200/80 p-5 space-y-3 shadow-xs">
          <div className="flex items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              <MapPin className="w-4.5 h-4.5 text-emerald-600" />
              <h3 className="font-display font-bold text-sm text-slate-900">
                Per-Field Sampling Dates &amp; Recommendation History
              </h3>
            </div>
            <span className="text-[11px] font-semibold text-slate-500">
              {fieldSummaries.length} field(s) tracked
            </span>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
            {fieldSummaries.map((fs) => (
              <div key={fs.field_id} className="p-3.5 rounded-xl bg-slate-50 border border-slate-200 space-y-2 text-xs">
                <div className="flex items-center justify-between gap-2">
                  <span className="font-bold text-slate-900 truncate">{fs.field_id}</span>
                  <span
                    className={`px-2 py-0.5 rounded-full text-[10px] font-bold border ${
                      fs.sampling_dates_count >= 3
                        ? 'bg-emerald-50 border-emerald-200 text-emerald-700'
                        : 'bg-sky-50 border-sky-200 text-sky-700'
                    }`}
                  >
                    {fs.sampling_dates_count} sampling date(s)
                  </span>
                </div>
                <div className="space-y-1 max-h-28 overflow-y-auto">
                  {fs.sampling_dates.map((d) => (
                    <div key={d.date} className="flex items-center justify-between bg-white px-2.5 py-1.5 rounded-lg border border-slate-200/80 text-[11px]">
                      <span className="inline-flex items-center gap-1 font-semibold text-slate-700">
                        <Calendar className="w-3 h-3 text-emerald-600" />
                        {d.date}
                      </span>
                      <span className="font-mono text-slate-600">
                        {d.crop_name} · {d.predicted_fertilizer} ({d.food_safety_score}%)
                      </span>
                    </div>
                  ))}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {selectedRecord && (
        <form
          onSubmit={submitFeedback}
          className="bg-emerald-50/70 rounded-2xl border border-emerald-200 p-5 space-y-4"
        >
          <div className="flex items-center justify-between">
            <h3 className="font-display font-bold text-sm text-emerald-950">
              Record #{selectedRecord.id} ({selectedRecord.crop_name})
            </h3>
            <button
              type="button"
              onClick={() => setSelectedRecord(null)}
              className="text-xs font-semibold text-slate-500 hover:text-slate-800"
            >
              {t('cancel')}
            </button>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-5 gap-3">
            <div>
              <label className="block text-[11px] font-semibold text-slate-700 mb-1">Actual Yield (kg/ha)</label>
              <input
                type="number"
                value={feedback.actual_yield_kg_ha}
                onChange={(e) => setFeedback({ ...feedback, actual_yield_kg_ha: e.target.value })}
                placeholder="e.g. 4600"
                className="w-full px-3 py-2 rounded-xl border border-emerald-200 bg-white text-xs"
              />
            </div>
            <div>
              <label className="block text-[11px] font-semibold text-slate-700 mb-1">Lab Soil N</label>
              <input
                type="number"
                value={feedback.lab_n}
                onChange={(e) => setFeedback({ ...feedback, lab_n: e.target.value })}
                className="w-full px-3 py-2 rounded-xl border border-emerald-200 bg-white text-xs"
              />
            </div>
            <div>
              <label className="block text-[11px] font-semibold text-slate-700 mb-1">Lab Soil P</label>
              <input
                type="number"
                step="any"
                value={feedback.lab_p}
                onChange={(e) => setFeedback({ ...feedback, lab_p: e.target.value })}
                className="w-full px-3 py-2 rounded-xl border border-emerald-200 bg-white text-xs"
              />
            </div>
            <div>
              <label className="block text-[11px] font-semibold text-slate-700 mb-1">Lab Soil K</label>
              <input
                type="number"
                value={feedback.lab_k}
                onChange={(e) => setFeedback({ ...feedback, lab_k: e.target.value })}
                className="w-full px-3 py-2 rounded-xl border border-emerald-200 bg-white text-xs"
              />
            </div>
            <div>
              <label className="block text-[11px] font-semibold text-slate-700 mb-1">Verified Fertilizer</label>
              <select
                value={feedback.verified_fertilizer}
                onChange={(e) => setFeedback({ ...feedback, verified_fertilizer: e.target.value })}
                className="w-full px-3 py-2 rounded-xl border border-emerald-200 bg-white text-xs font-semibold"
              >
                {FERTILIZER_OPTIONS.map((f) => (
                  <option key={f} value={f}>{f}</option>
                ))}
              </select>
            </div>
          </div>
          <div className="flex flex-wrap gap-3">
            <input
              type="text"
              value={feedback.feedback_notes}
              onChange={(e) => setFeedback({ ...feedback, feedback_notes: e.target.value })}
              placeholder="Observations"
              className="flex-1 min-w-[240px] px-3 py-2 rounded-xl border border-emerald-200 bg-white text-xs"
            />
            <button
              type="submit"
              className="px-4 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-semibold"
            >
              {t('savePrefs')}
            </button>
          </div>
        </form>
      )}

      {records.length === 0 ? (
        <div className="bg-white rounded-3xl border border-dashed border-slate-300 p-12 text-center space-y-2">
          <DatabaseZap className="w-8 h-8 text-slate-400 mx-auto" />
          <h3 className="font-display font-bold text-base text-slate-800">{t('noHistoryFound')}</h3>
          <p className="text-xs text-slate-500">{t('noRecDesc')}</p>
        </div>
      ) : (
        <div className="bg-white rounded-2xl border border-slate-200/80 overflow-hidden shadow-xs">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-50 border-b border-slate-200 text-slate-500 uppercase tracking-wider text-[11px]">
                <tr>
                  <th className="py-3 px-4">{t('timestampCol')}</th>
                  <th className="py-3 px-4">Crop &amp; Soil</th>
                  <th className="py-3 px-4">Source</th>
                  <th className="py-3 px-4">Soil N-P-K / Moist</th>
                  <th className="py-3 px-4">{t('predictedFertilizer')}</th>
                  <th className="py-3 px-4">{t('plotQuantity')}</th>
                  <th className="py-3 px-4">{t('foodSafetyScore')}</th>
                  <th className="py-3 px-4 text-right">Feedback</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {records.map((r) => {
                  const ts = formatTimestamp(r.created_at);
                  return (
                  <tr key={r.id} className="hover:bg-slate-50/70">
                    <td className="py-3 px-4 whitespace-nowrap text-slate-600">
                      {typeof ts === 'string' ? (
                        <span>{ts}</span>
                      ) : (
                        <div className="flex items-start gap-1.5">
                          <Clock className="w-3.5 h-3.5 text-slate-400 mt-0.5 shrink-0" />
                          <div>
                            <p className="font-semibold text-slate-800 leading-tight">{ts.time}</p>
                            <p className="text-[11px] text-slate-500 leading-tight">{ts.date}</p>
                          </div>
                        </div>
                      )}
                    </td>
                    <td className="py-3 px-4">
                      <p className="font-semibold text-slate-900">{r.crop_name}</p>
                      <p className="text-[11px] text-slate-500">{r.soil_type} &middot; {r.area_ha} ha</p>
                    </td>
                    <td className="py-3 px-4">
                      <StatusBadge status={r.source} />
                    </td>
                    <td className="py-3 px-4 font-mono text-slate-700">
                      N:{r.soil_n ?? t('noDataShort')} P:{r.soil_p ?? t('noDataShort')} K:{r.soil_k ?? t('noDataShort')} · pH:{r.ph != null ? r.ph.toFixed(1) : t('noDataShort')} · {r.moisture ?? t('noDataShort')}%
                    </td>
                    <td className="py-3 px-4 font-semibold text-emerald-700">
                      {r.predicted_fertilizer} ({r.confidence_pct}%)
                    </td>
                    <td className="py-3 px-4 font-mono text-slate-800">
                      {r.recommended_product_kg} kg
                    </td>
                    <td className="py-3 px-4 font-semibold">
                      <span
                        className={`inline-flex px-2.5 py-0.5 rounded-full text-[11px] font-bold border ${
                          r.food_safety_score >= 75
                            ? 'bg-emerald-50 text-emerald-700 border-emerald-200'
                            : r.food_safety_score >= 55
                            ? 'bg-amber-50 text-amber-700 border-amber-200'
                            : 'bg-rose-50 text-rose-700 border-rose-200'
                        }`}
                      >
                        {r.food_safety_score}%
                      </span>
                    </td>
                    <td className="py-3 px-4 text-right">
                      {r.feedback_submitted ? (
                        <button
                          type="button"
                          onClick={() => openFeedback(r)}
                          className="inline-flex items-center gap-1 text-emerald-700 font-semibold hover:underline"
                        >
                          <CheckCircle2 className="w-3.5 h-3.5" />
                          <span>{r.verified_fertilizer || 'Logged'}</span>
                        </button>
                      ) : (
                        <button
                          type="button"
                          onClick={() => openFeedback(r)}
                          className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-slate-100 hover:bg-emerald-50 hover:text-emerald-700 text-slate-700 font-semibold"
                        >
                          <MessageSquarePlus className="w-3.5 h-3.5" />
                          <span>{t('addLabYield')}</span>
                        </button>
                      )}
                    </td>
                  </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
