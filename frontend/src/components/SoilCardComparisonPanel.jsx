import { useEffect, useState } from 'react';
import { Camera, Edit3, RefreshCw, Save, X } from 'lucide-react';
import { sensorService } from '../services/sensorService';
import { useLanguage } from '../context/LanguageContext';
import StatusBadge from './StatusBadge';

const SOIL_OPTIONS = ['Sandy', 'Loamy', 'Black', 'Red', 'Clayey'];

const PARAMS = [
  { key: 'N', label: 'N', cardField: 'card_n', unit: '' },
  { key: 'P', label: 'P', cardField: 'card_p', unit: '' },
  { key: 'K', label: 'K', cardField: 'card_k', unit: '' },
  { key: 'ph', label: 'pH', cardField: 'card_ph', unit: '' },
  { key: 'moisture', label: 'Moist', cardField: 'card_moisture', unit: '%' },
  { key: 'temp', label: 'Temp', cardField: 'card_temp', unit: '°C' },
];

export default function SoilCardComparisonPanel({ liveLatest }) {
  const { t, tSoil } = useLanguage();
  const [avgSample, setAvgSample] = useState(null);
  const [cards, setCards] = useState([]);
  const [capturingSlot, setCapturingSlot] = useState(null);
  const [updatingAll, setUpdatingAll] = useState(false);
  const [selectedSoil, setSelectedSoil] = useState(liveLatest?.soil_type || 'Sandy');
  const [errorMsg, setErrorMsg] = useState('');
  const [editingSlot, setEditingSlot] = useState(null);
  const [editForm, setEditForm] = useState({});

  const refreshPanel = async () => {
    try {
      const [avgData, cardList] = await Promise.all([
        sensorService.getAveragedSample(5),
        sensorService.getSoilCards(),
      ]);
      setAvgSample(avgData);
      setCards(cardList);
    } catch {
      // ignore transient polling error
    }
  };

  useEffect(() => {
    refreshPanel();
    const id = setInterval(refreshPanel, 4000);
    return () => clearInterval(id);
  }, [liveLatest?.id]);

  const handleUpdateAll = async () => {
    setUpdatingAll(true);
    setErrorMsg('');
    try {
      await sensorService.updateAllSoilCards(5);
      await refreshPanel();
    } catch (err) {
      setErrorMsg(err.response?.data?.detail || 'Could not update table with latest sensor values.');
    } finally {
      setUpdatingAll(false);
    }
  };

  const handleSoilTypeChange = async (soilType) => {
    setSelectedSoil(soilType);
    setErrorMsg('');
    try {
      await sensorService.setSoilCardsSoilType(soilType);
      await refreshPanel();
    } catch (err) {
      setErrorMsg(err.response?.data?.detail || 'Could not switch soil type for soil-card table.');
    }
  };

  const handleCapture = async (slot) => {
    setCapturingSlot(slot);
    setErrorMsg('');
    try {
      await sensorService.captureSoilCard(slot, 5);
      await refreshPanel();
    } catch (err) {
      setErrorMsg(err.response?.data?.detail || `Could not capture Sample ${slot}.`);
    } finally {
      setCapturingSlot(null);
    }
  };

  const startEdit = (sample) => {
    setEditingSlot(sample.slot);
    setEditForm({
      sample_name: sample.sample_name,
      soil_type: sample.soil_type,
      card_n: sample.card.N,
      card_p: sample.card.P,
      card_k: sample.card.K,
      card_ph: sample.card.ph,
      card_moisture: sample.card.moisture,
      card_temp: sample.card.temp,
    });
  };

  const saveEdit = async (slot) => {
    await sensorService.updateSoilCard(slot, {
      sample_name: editForm.sample_name,
      soil_type: editForm.soil_type,
      card_n: Number(editForm.card_n),
      card_p: Number(editForm.card_p),
      card_k: Number(editForm.card_k),
      card_ph: Number(editForm.card_ph),
      card_moisture: Number(editForm.card_moisture),
      card_temp: Number(editForm.card_temp),
    });
    setEditingSlot(null);
    await refreshPanel();
  };

  const capturedCount = cards.filter((c) => c.readings_averaged > 0).length;
  const avgCount = avgSample?.sample_count || 0;

  return (
    <div className="bg-white rounded-2xl border border-slate-200/80 p-5 shadow-xs space-y-5">
      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="font-display font-bold text-base sm:text-lg text-slate-900">
            {t('soilCardHeading')}
          </h2>
          <p className="text-xs text-slate-600">
            {t('soilCardSub')}
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <div className="flex items-center gap-1.5 px-2.5 py-1.5 rounded-xl bg-slate-50 border border-slate-200 text-xs">
            <span className="font-semibold text-slate-600">{t('soilType')}:</span>
            <select
              aria-label={t('soilType')}
              value={cards[0]?.soil_type || selectedSoil}
              onChange={(e) => handleSoilTypeChange(e.target.value)}
              className="bg-transparent font-bold text-slate-800 focus:outline-none cursor-pointer"
            >
              {SOIL_OPTIONS.map((s) => (
                <option key={s} value={s}>{tSoil(s)}</option>
              ))}
            </select>
          </div>

          <button
            type="button"
            disabled={updatingAll}
            onClick={handleUpdateAll}
            className="px-3 py-1.5 rounded-xl bg-emerald-700 hover:bg-emerald-800 text-white text-xs font-semibold inline-flex items-center gap-1.5 disabled:opacity-50"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${updatingAll ? 'animate-spin' : ''}`} />
            <span>{updatingAll ? t('saving') : t('updateTableBtn')}</span>
          </button>

          <StatusBadge
            status={capturedCount >= 2 && avgCount >= 5 ? 'Optimal' : 'Online'}
            label={`${capturedCount}/3 Samples`}
          />
        </div>
      </div>

      {/* 5-Reading Noise-Reduction Averager */}
      <div className="p-4 rounded-2xl bg-slate-50 border border-slate-200/80 space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h3 className="font-display font-bold text-sm text-slate-900">
              5-Reading Averaged Sample (Noise Reduction)
            </h3>
            <p className="text-[11px] text-slate-500">
              Averages the latest {avgCount}/5 sensor readings to smooth noise fluctuations.
            </p>
          </div>
          <StatusBadge
            status={avgCount >= 5 ? 'Optimal' : 'Warning'}
            label={avgCount >= 5 ? '5/5 Averaged Ready' : `${avgCount}/5 Readings Buffered`}
          />
        </div>

        {avgSample?.averages ? (
          <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-2.5 text-xs">
            {PARAMS.map((p) => {
              const avgVal = avgSample.averages[p.key];
              const rawVal = p.key === 'temp'
                ? (avgSample.raw_latest?.soil_temp ?? avgSample.raw_latest?.air_temp)
                : avgSample.raw_latest?.[p.key];
              const spread = avgSample.noise_spread?.[p.key];
              return (
                <div key={p.key} className="p-3 rounded-xl bg-white border border-slate-200 text-center">
                  <span className="text-[10px] font-bold uppercase text-slate-500 block">{p.label} (5-Avg)</span>
                  <span className="font-mono font-bold text-base text-emerald-700 block mt-0.5">
                    {avgVal !== null && avgVal !== undefined ? `${avgVal}${p.unit}` : 'No data'}
                  </span>
                  <span className="text-[10px] text-slate-500 block mt-0.5">
                    Raw: {rawVal ?? 'No data'} · ±{spread ?? 0}
                  </span>
                </div>
              );
            })}
          </div>
        ) : (
          <div className="text-xs text-slate-500 py-2">
            Waiting for sensor stream to compute the 5-reading average.
          </div>
        )}
      </div>

      {errorMsg && (
        <div className="p-3 rounded-xl bg-rose-50 border border-rose-200 text-xs text-rose-700 font-medium">
          {errorMsg}
        </div>
      )}

      {/* 3 Soil-Card Samples Comparison & Difference Table */}
      <div className="overflow-x-auto">
        <table className="w-full text-left text-xs border-collapse">
          <thead>
            <tr className="border-b border-slate-200 text-[11px] uppercase tracking-wider text-slate-600">
              <th className="py-2.5 pr-3">{t('labCardCol')}</th>
              <th className="py-2.5 pr-3">{t('sensorAvgCol')}</th>
              {PARAMS.map((p) => (
                <th key={p.key} className="py-2.5 px-2 text-center">{p.label}</th>
              ))}
              <th className="py-2.5 pl-3 text-right">{t('captureSampleBtn')}</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {cards.map((sample) => {
              const isEditing = editingSlot === sample.slot;
              const captured = sample.readings_averaged > 0 && sample.sensor_avg;

              return (
                <tr key={sample.slot} className="align-top hover:bg-slate-50/50">
                  <td className="py-3 pr-3 font-semibold text-slate-900 min-w-[190px]">
                    {isEditing ? (
                      <div className="space-y-1.5">
                        <input
                          type="text"
                          value={editForm.sample_name}
                          onChange={(e) => setEditForm({ ...editForm, sample_name: e.target.value })}
                          className="w-full px-2 py-1 rounded-lg border border-slate-300 text-xs"
                        />
                        <select
                          value={editForm.soil_type}
                          onChange={(e) => setEditForm({ ...editForm, soil_type: e.target.value })}
                          className="w-full px-2 py-1 rounded-lg border border-slate-300 text-xs"
                        >
                          {['Sandy', 'Loamy', 'Black', 'Red', 'Clayey'].map((s) => (
                            <option key={s} value={s}>{s}</option>
                          ))}
                        </select>
                      </div>
                    ) : (
                      <>
                        <div>{sample.sample_name}</div>
                        <div className="text-[11px] font-normal text-slate-500">
                          Soil: {sample.soil_type}
                          {captured ? ` · Avg of ${sample.readings_averaged} readings` : ''}
                        </div>
                      </>
                    )}
                  </td>

                  <td className="py-3 pr-3 text-[11px] font-semibold text-slate-600 space-y-1.5 whitespace-nowrap">
                    <div className="text-sky-700">Soil Card (Ref)</div>
                    <div className="text-emerald-700">Sensor (5-Avg)</div>
                    <div className="text-amber-700">Difference (&Delta;)</div>
                  </td>

                  {PARAMS.map((p) => {
                    const cardVal = sample.card?.[p.key];
                    const sensVal = sample.sensor_avg?.[p.key];
                    const diffInfo = sample.differences?.[p.key];

                    return (
                      <td key={p.key} className="py-3 px-2 text-center font-mono space-y-1.5">
                        {isEditing ? (
                          <input
                            type="number"
                            step="any"
                            value={editForm[p.cardField]}
                            onChange={(e) => setEditForm({ ...editForm, [p.cardField]: e.target.value })}
                            className="w-16 px-1.5 py-1 rounded-lg border border-slate-300 text-xs text-center"
                          />
                        ) : (
                          <div className="font-semibold text-sky-900">
                            {cardVal}{p.unit}
                          </div>
                        )}

                        <div className={sensVal !== null && sensVal !== undefined ? 'font-bold text-emerald-700' : 'text-slate-400'}>
                          {captured && sensVal !== null && sensVal !== undefined ? `${sensVal}${p.unit}` : '—'}
                        </div>

                        <div>
                          {diffInfo ? (
                            <span
                              className={`inline-block px-1.5 py-0.5 rounded text-[10px] font-bold ${
                                diffInfo.error_pct <= 15
                                  ? 'bg-emerald-100 text-emerald-800'
                                  : diffInfo.error_pct <= 35
                                  ? 'bg-amber-100 text-amber-800'
                                  : 'bg-rose-100 text-rose-800'
                              }`}
                            >
                              {diffInfo.diff >= 0 ? `+${diffInfo.diff}` : diffInfo.diff} ({diffInfo.error_pct}%)
                            </span>
                          ) : (
                            <span className="text-slate-300">—</span>
                          )}
                        </div>
                      </td>
                    );
                  })}

                  <td className="py-3 pl-3 text-right space-y-1.5 min-w-[165px]">
                    <button
                      type="button"
                      disabled={capturingSlot === sample.slot}
                      onClick={() => handleCapture(sample.slot)}
                      className="w-full px-2.5 py-1.5 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white text-[11px] font-semibold inline-flex items-center justify-center gap-1 disabled:opacity-50"
                    >
                      <Camera className="w-3.5 h-3.5" />
                      <span>{capturingSlot === sample.slot ? 'Capturing...' : `Capture Sample ${sample.slot}`}</span>
                    </button>

                    {isEditing ? (
                      <div className="flex gap-1 justify-end">
                        <button
                          type="button"
                          onClick={() => saveEdit(sample.slot)}
                          className="px-2 py-1 rounded-lg bg-sky-600 text-white text-[11px] font-semibold inline-flex items-center gap-1"
                        >
                          <Save className="w-3 h-3" /> Save
                        </button>
                        <button
                          type="button"
                          onClick={() => setEditingSlot(null)}
                          className="px-2 py-1 rounded-lg bg-slate-200 text-slate-700 text-[11px] font-semibold inline-flex items-center gap-1"
                        >
                          <X className="w-3 h-3" />
                        </button>
                      </div>
                    ) : (
                      <button
                        type="button"
                        onClick={() => startEdit(sample)}
                        className="w-full px-2.5 py-1 rounded-xl border border-slate-200 text-slate-600 hover:bg-slate-100 text-[11px] font-semibold inline-flex items-center justify-center gap-1"
                      >
                        <Edit3 className="w-3 h-3" />
                        <span>Edit Lab Card</span>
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
  );
}
