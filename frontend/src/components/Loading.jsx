import { useLanguage } from '../context/LanguageContext';

export default function Loading({ message }) {
  const { t } = useLanguage();
  return (
    <div className="flex flex-col items-center justify-center py-16 gap-3" role="status" aria-live="polite">
      <div className="w-10 h-10 rounded-full border-3 border-emerald-200 border-t-emerald-600 animate-spin" />
      <p className="text-sm font-medium text-slate-600">{message || t('loadingText')}</p>
    </div>
  );
}
