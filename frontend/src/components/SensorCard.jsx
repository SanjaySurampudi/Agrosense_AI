import StatusBadge from './StatusBadge';

export default function SensorCard({
  title,
  value,
  unit,
  icon: Icon,
  status,
  subtitle,
  accent = 'emerald',
  noDataLabel = 'No data',
}) {
  const accentMap = {
    emerald: 'bg-emerald-50 text-emerald-700 border-emerald-100',
    amber: 'bg-amber-50 text-amber-700 border-amber-100',
    sky: 'bg-sky-50 text-sky-700 border-sky-100',
    violet: 'bg-violet-50 text-violet-700 border-violet-100',
    rose: 'bg-rose-50 text-rose-700 border-rose-100',
    teal: 'bg-teal-50 text-teal-700 border-teal-100',
  };

  const isMissing = value === null || value === undefined || value === noDataLabel;

  return (
    <div
      className={`bg-white rounded-2xl border p-4.5 shadow-xs hover:shadow-md transition-shadow ${
        isMissing ? 'border-rose-200/80' : 'border-slate-200/80'
      }`}
    >
      <div className="flex items-start justify-between gap-2 mb-3">
        <div
          className={`w-10 h-10 rounded-xl border flex items-center justify-center ${
            isMissing ? 'bg-rose-50 text-rose-600 border-rose-100' : accentMap[accent] || accentMap.emerald
          }`}
        >
          {Icon && <Icon className="w-5 h-5" />}
        </div>
        {status && <StatusBadge status={status} />}
      </div>
      <p className="text-xs font-medium text-slate-500 uppercase tracking-wider">{title}</p>
      <div className="mt-1 flex items-baseline gap-1.5">
        <span
          className={`text-2xl font-display font-bold ${
            isMissing ? 'text-rose-600' : 'text-slate-900'
          }`}
        >
          {isMissing ? noDataLabel : value}
        </span>
        {!isMissing && unit && <span className="text-xs font-medium text-slate-500">{unit}</span>}
      </div>
      {subtitle && <p className="mt-1.5 text-xs text-slate-500 truncate">{subtitle}</p>}
    </div>
  );
}
