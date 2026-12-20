import { NavLink } from 'react-router-dom';
import {
  Activity,
  BrainCircuit,
  ClipboardCheck,
  FlaskConical,
  HelpCircle,
  History,
  Landmark,
  LayoutDashboard,
  Settings,
  ShieldCheck,
  Sprout,
  X,
} from 'lucide-react';
import { useLanguage } from '../context/LanguageContext';

const navItems = [
  { to: '/dashboard', key: 'nav_dashboard', icon: LayoutDashboard },
  { to: '/live-monitoring', key: 'nav_live', icon: Activity },
  { to: '/ai-analysis', key: 'nav_ai', icon: BrainCircuit },
  { to: '/recommendations', key: 'nav_rec', icon: ClipboardCheck },
  { to: '/crops', key: 'nav_crops', icon: Sprout },
  { to: '/manual-analysis', key: 'nav_manual', icon: FlaskConical },
  { to: '/history', key: 'nav_history', icon: History },
  { to: '/schemes', key: 'nav_schemes', icon: Landmark },
  { to: '/audit-security', key: 'nav_security', icon: ShieldCheck },
  { to: '/settings', key: 'nav_settings', icon: Settings },
];

export default function Sidebar({ mobileOpen, onClose, onReplayTour }) {
  const { t } = useLanguage();

  return (
    <>
      {mobileOpen && (
        <div
          className="fixed inset-0 z-40 bg-slate-950/50 backdrop-blur-xs lg:hidden"
          onClick={onClose}
        />
      )}

      <aside
        aria-label="Sidebar navigation"
        className={`fixed inset-y-0 left-0 z-50 w-68 bg-emerald-950 text-emerald-50 flex flex-col border-r border-emerald-900/70 transition-transform duration-200 lg:translate-x-0 ${
          mobileOpen ? 'translate-x-0' : '-translate-x-full'
        }`}
      >
        <div className="flex items-center justify-between px-5 h-16 border-b border-emerald-900/70">
          <div className="flex items-center gap-3">
            <img
              src="/logo.png"
              alt="AgroSense AI"
              className="w-9 h-9 rounded-xl object-cover bg-emerald-900/60 ring-1 ring-emerald-400/30"
            />
            <div>
              <span className="font-display font-bold text-base tracking-tight text-white block leading-none">
                {t('brandName')}
              </span>
              <span className="text-[11px] text-emerald-300/80 font-medium">
                {t('brandTag')}
              </span>
            </div>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="lg:hidden p-1.5 rounded-lg text-emerald-200 hover:bg-emerald-900"
            aria-label={t('closeMenu')}
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        <nav aria-label="Main navigation" className="flex-1 px-3 py-4 space-y-1 overflow-y-auto">
          {navItems.map(({ to, key, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              onClick={onClose}
              className={({ isActive }) =>
                `flex items-center gap-3 px-3.5 py-2.5 rounded-xl text-sm font-medium transition-all ${
                  isActive
                    ? 'bg-emerald-500 text-emerald-950 shadow-sm font-semibold'
                    : 'text-emerald-100/80 hover:bg-emerald-900/60 hover:text-white'
                }`
              }
            >
              <Icon className="w-4.5 h-4.5 shrink-0" />
              <span>{t(key)}</span>
            </NavLink>
          ))}
        </nav>

        <div className="p-4 m-3 rounded-2xl bg-emerald-900/50 border border-emerald-800/70 space-y-2.5">
          <div className="flex items-center gap-2 text-emerald-300 text-xs font-semibold">
            <ShieldCheck className="w-4 h-4 text-emerald-400" />
            <span>{t('foodSafetyMission')}</span>
          </div>
          <p className="text-[11px] leading-relaxed text-emerald-100/80">
            {t('foodSafetyDesc')}
          </p>
          {onReplayTour && (
            <button
              type="button"
              onClick={onReplayTour}
              className="w-full px-3 py-1.5 rounded-xl bg-emerald-800/80 hover:bg-emerald-700 text-emerald-100 text-xs font-semibold inline-flex items-center justify-center gap-1.5 transition-colors"
            >
              <HelpCircle className="w-3.5 h-3.5" />
              <span>{t('replayTourLabel')}</span>
            </button>
          )}
        </div>
      </aside>
    </>
  );
}
