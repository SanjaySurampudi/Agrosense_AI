import { useEffect, useState } from 'react';
import { BookOpenCheck } from 'lucide-react';
import { cropService } from '../services/cropService';
import { useLanguage } from '../context/LanguageContext';

export default function TypicalValuesCard({ crop, soilType, currentValues = {}, onApplyTypical = null }) {
  const { t, tCrop, tSoil, tStatus } = useLanguage();
  const [spec, setSpec] = useState(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    let active = true;
    setLoading(true);
    cropService
      .getTypicalValues(crop || 'Maize', soilType || 'Sandy')
      .then((res) => {
        if (active) setSpec(res);
      })
      .catch(() => {})
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [crop, soilType]);

  if (!spec && loading) return null;
  if (!spec) return null;

  const noDataStr = t('noDataShort');

  return (
    <div className="bg-white rounded-2xl border border-slate-200/80 p-5 shadow-xs space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2.5">
          <div className="w-9 h-9 rounded-xl bg-sky-50 border border-sky-200 flex items-center justify-center text-sky-700 shrink-0">
            <BookOpenCheck className="w-4.5 h-4.5" />
          </div>
          <div>
            <h3 className="font-display font-bold text-sm sm:text-base text-slate-900">
              {t('typicalValuesTitle')}: {tCrop(spec.crop)} &middot; {tSoil(spec.soil_type)}
            </h3>
            <p className="text-xs text-slate-500">
              {spec.soil_retention_note} &middot; Source: <code className="font-mono text-sky-700">{spec.dataset_source}</code>
            </p>
          </div>
        </div>

        {onApplyTypical && (
          <button
            type="button"
            onClick={() => onApplyTypical(spec.parameters)}
            className="px-3 py-1.5 rounded-xl bg-sky-50 hover:bg-sky-100 border border-sky-200 text-xs font-semibold text-sky-800 transition-colors"
          >
            Fill Typical Values
          </button>
        )}
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
        {spec.parameters.map((param) => {
          const curRaw = currentValues[param.key];
          const hasCur = curRaw !== null && curRaw !== undefined && curRaw !== '' && !Number.isNaN(Number(curRaw));
          const cur = hasCur ? Number(curRaw) : null;
          const inRange = cur !== null ? cur >= param.min && cur <= param.max : null;

          return (
            <div
              key={param.key}
              className={`p-3.5 rounded-xl border text-xs space-y-1.5 ${
                inRange === false
                  ? 'bg-rose-50/70 border-rose-200'
                  : inRange === true
                  ? 'bg-emerald-50/60 border-emerald-200'
                  : 'bg-slate-50/80 border-slate-200/80'
              }`}
            >
              <div className="flex items-center justify-between gap-2">
                <span className="font-bold text-slate-800">{param.label}</span>
                <span
                  className={`px-2 py-0.5 rounded-full text-[10px] font-bold border ${
                    inRange === false
                      ? 'bg-rose-100 border-rose-300 text-rose-800'
                      : inRange === true
                      ? 'bg-emerald-100 border-emerald-300 text-emerald-800'
                      : 'bg-slate-100 border-slate-200 text-slate-600'
                  }`}
                >
                  {inRange === null ? noDataStr : inRange ? tStatus('Optimal') : cur < param.min ? tStatus('Low') : tStatus('High')}
                </span>
              </div>

              <div className="flex items-baseline justify-between gap-2 pt-0.5">
                <div>
                  <span className="text-[10px] uppercase font-semibold text-slate-500 block">Typical Range</span>
                  <span className="font-mono font-bold text-sm text-slate-900">
                    {param.min}–{param.max} <span className="text-[11px] font-normal text-slate-500">{param.unit}</span>
                  </span>
                  <span className="text-[10px] text-slate-500 block">Avg: {param.typical}</span>
                </div>
                <div className="text-right">
                  <span className="text-[10px] uppercase font-semibold text-slate-500 block">Current</span>
                  <span
                    className={`font-mono font-bold text-sm ${
                      inRange === false ? 'text-rose-700' : inRange === true ? 'text-emerald-700' : 'text-slate-400'
                    }`}
                  >
                    {cur !== null ? cur : noDataStr}
                  </span>
                </div>
              </div>

              <p className="text-[11px] text-slate-600 leading-snug">{param.note}</p>
            </div>
          );
        })}
      </div>
    </div>
  );
}
