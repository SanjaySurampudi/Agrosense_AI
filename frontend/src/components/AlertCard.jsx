import { AlertTriangle, CheckCircle2, Info, ShieldAlert } from 'lucide-react';

const styles = {
  critical: {
    wrap: 'bg-rose-50 border-rose-200 text-rose-900',
    icon: ShieldAlert,
    iconColor: 'text-rose-600',
  },
  warning: {
    wrap: 'bg-amber-50 border-amber-200 text-amber-900',
    icon: AlertTriangle,
    iconColor: 'text-amber-600',
  },
  info: {
    wrap: 'bg-sky-50 border-sky-200 text-sky-900',
    icon: Info,
    iconColor: 'text-sky-600',
  },
  success: {
    wrap: 'bg-emerald-50 border-emerald-200 text-emerald-900',
    icon: CheckCircle2,
    iconColor: 'text-emerald-600',
  },
};

export default function AlertCard({ severity = 'info', category, title, message }) {
  const cfg = styles[severity] || styles.info;
  const Icon = cfg.icon;

  return (
    <div className={`rounded-2xl border p-4 flex items-start gap-3 ${cfg.wrap}`}>
      <Icon className={`w-5 h-5 shrink-0 mt-0.5 ${cfg.iconColor}`} />
      <div className="min-w-0">
        {category && (
          <span className="text-[10px] font-bold uppercase tracking-wider opacity-75 block">
            {category}
          </span>
        )}
        <h4 className="text-sm font-semibold leading-snug">{title}</h4>
        <p className="text-xs opacity-90 mt-1 leading-relaxed">{message}</p>
      </div>
    </div>
  );
}
