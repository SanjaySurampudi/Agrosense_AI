import { useLocation, useNavigate } from 'react-router-dom';
import { HelpCircle, Languages, LogOut, Menu, Radio, UserCircle2 } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { useLanguage } from '../context/LanguageContext';

export default function Header({ onOpenMenu, onReplayTour }) {
  const { pathname } = useLocation();
  const navigate = useNavigate();
  const { user, logout } = useAuth();
  const { lang, setLang, t, languages } = useLanguage();

  const routeKeys = {
    '/dashboard': ['nav_dashboard', 'sub_dashboard'],
    '/live-monitoring': ['nav_live', 'sub_live'],
    '/ai-analysis': ['nav_ai', 'sub_ai'],
    '/recommendations': ['nav_rec', 'sub_rec'],
    '/crops': ['nav_crops', 'sub_crops'],
    '/manual-analysis': ['nav_manual', 'sub_manual'],
    '/history': ['nav_history', 'sub_history'],
    '/schemes': ['nav_schemes', 'sub_schemes'],
    '/audit-security': ['nav_security', 'sub_security'],
    '/settings': ['nav_settings', 'sub_settings'],
  };

  const [titleKey, subKey] = routeKeys[pathname] || ['brandName', 'brandTag'];

  const roleLabel =
    user?.role === 'admin'
      ? t('roleAdmin')
      : user?.role === 'agri_officer'
      ? t('roleOfficer')
      : t('roleFarmer');

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  return (
    <header className="sticky top-0 z-30 h-16 bg-white/95 backdrop-blur-md border-b border-slate-200/80 px-3 sm:px-6 lg:px-8 flex items-center justify-between gap-2 min-w-0">
      <div className="flex items-center gap-2 sm:gap-3 min-w-0 flex-1">
        <button
          type="button"
          onClick={onOpenMenu}
          className="lg:hidden p-2 rounded-xl border border-slate-200 text-slate-700 hover:bg-slate-100 shrink-0"
          aria-label={t('openMenu')}
        >
          <Menu className="w-5 h-5" />
        </button>
        <div className="min-w-0">
          <h1 className="font-display font-bold text-sm sm:text-lg text-slate-900 truncate">
            {t(titleKey)}
          </h1>
          <p className="text-xs text-slate-600 truncate hidden sm:block">{t(subKey)}</p>
        </div>
      </div>

      <div className="flex items-center gap-1.5 sm:gap-2.5 shrink-0">
        {onReplayTour && (
          <button
            type="button"
            onClick={onReplayTour}
            aria-label={t('replayTourLabel')}
            title={t('replayTourLabel')}
            className="inline-flex items-center gap-1 px-2 sm:px-2.5 py-1.5 rounded-xl bg-emerald-50 hover:bg-emerald-100 border border-emerald-200 text-emerald-800 text-xs font-semibold"
          >
            <HelpCircle className="w-3.5 h-3.5 shrink-0" />
            <span className="hidden xs:inline sm:inline">{t('replayTourBtn')}</span>
          </button>
        )}

        {/* Language Selector Pill */}
        <div className="flex items-center gap-1 px-2 sm:px-2.5 py-1.5 rounded-xl bg-slate-100 border border-slate-200">
          <Languages className="w-3.5 h-3.5 text-emerald-700 shrink-0" aria-hidden="true" />
          <select
            aria-label={t('languageLabel')}
            value={lang}
            onChange={(e) => setLang(e.target.value)}
            className="bg-transparent text-xs font-semibold text-slate-800 focus:outline-none cursor-pointer"
          >
            {languages.map((l) => (
              <option key={l.code} value={l.code}>
                {l.native}
              </option>
            ))}
          </select>
        </div>

        <div className="hidden md:flex items-center gap-2 px-3 py-1.5 rounded-full bg-emerald-50 border border-emerald-200 text-emerald-800 text-xs font-medium">
          <span className="relative w-2 h-2 rounded-full bg-emerald-500 live-dot" aria-hidden="true" />
          <Radio className="w-3.5 h-3.5" aria-hidden="true" />
          <span>{user?.esp32_device_id || 'ESP32-FIELD-01'}</span>
        </div>

        <div className="flex items-center gap-1.5 sm:gap-2 pl-1.5 sm:pl-2 border-l border-slate-200">
          <div className="hidden sm:block text-right">
            <div className="flex items-center justify-end gap-1.5">
              <span
                className={`px-1.5 py-0.5 rounded text-[10px] font-bold uppercase ${
                  user?.role === 'admin'
                    ? 'bg-amber-100 text-amber-900'
                    : user?.role === 'agri_officer'
                    ? 'bg-sky-100 text-sky-900'
                    : 'bg-emerald-100 text-emerald-900'
                }`}
              >
                {roleLabel}
              </span>
              <p className="text-xs font-semibold text-slate-800 leading-tight">
                {user?.full_name || 'Rakesh Kumar'}
              </p>
            </div>
            <p className="text-[11px] text-slate-600 leading-tight">
              {user?.farm_name || 'Precision Farm'}
            </p>
          </div>
          <UserCircle2 className="w-7 h-7 text-emerald-700 hidden sm:block" aria-hidden="true" />
          <button
            type="button"
            onClick={handleLogout}
            aria-label={t('signOut')}
            title={t('signOut')}
            className="p-2 rounded-xl text-slate-600 hover:text-rose-700 hover:bg-rose-50 transition-colors"
          >
            <LogOut className="w-4.5 h-4.5" />
          </button>
        </div>
      </div>
    </header>
  );
}
