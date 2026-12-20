import { useLanguage } from '../context/LanguageContext';

const styles = {
  Low: 'bg-amber-50 text-amber-800 border-amber-200',
  Medium: 'bg-sky-50 text-sky-800 border-sky-200',
  High: 'bg-emerald-50 text-emerald-800 border-emerald-200',
  Excess: 'bg-rose-50 text-rose-800 border-rose-200',
  Optimal: 'bg-emerald-50 text-emerald-800 border-emerald-200',
  Online: 'bg-emerald-50 text-emerald-800 border-emerald-200',
  Acidic: 'bg-rose-50 text-rose-800 border-rose-200',
  Alkaline: 'bg-amber-50 text-amber-800 border-amber-200',
  Warning: 'bg-amber-50 text-amber-800 border-amber-200',
  Critical: 'bg-rose-50 text-rose-800 border-rose-200',
  'No Data': 'bg-rose-50 text-rose-800 border-rose-200',
  usb_serial: 'bg-emerald-50 text-emerald-800 border-emerald-200',
  usb_serial_sim_npk: 'bg-emerald-50 text-emerald-800 border-emerald-200',
  esp32: 'bg-emerald-50 text-emerald-800 border-emerald-200',
  esp32_sim_npk: 'bg-emerald-50 text-emerald-800 border-emerald-200',
  sim_npk: 'bg-emerald-50 text-emerald-800 border-emerald-200',
  manual: 'bg-slate-100 text-slate-700 border-slate-200',
};

const displayLabels = {
  usb_serial_sim_npk: 'usb_serial',
  esp32_sim_npk: 'esp32',
  sim_npk: 'usb_serial',
};

export default function StatusBadge({ status, label }) {
  const { tStatus } = useLanguage();
  const cls = styles[status] || 'bg-slate-100 text-slate-700 border-slate-200';
  const raw = label || displayLabels[status] || status;
  const text = label ? label : tStatus(raw);
  return (
    <span
      className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-[11px] font-semibold border ${cls}`}
    >
      {text}
    </span>
  );
}
