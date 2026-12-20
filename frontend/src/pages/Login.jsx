import { useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { ArrowRight, KeyRound, Languages, Leaf, Lock, Mail, ShieldCheck, Sparkles, UserCheck } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { useLanguage } from '../context/LanguageContext';

const PORTALS = {
  farmer: {
    defaultEmail: 'rakesh@agrosense.ai',
    defaultPassword: 'agrosense123',
    expectedRole: null,
    badgeCls: 'bg-emerald-50 border-emerald-200 text-emerald-800',
    icon: Leaf,
  },
  preadmin: {
    defaultEmail: 'officer@agrosense.ai',
    defaultPassword: '',
    expectedRole: 'agri_officer',
    badgeCls: 'bg-sky-50 border-sky-200 text-sky-900',
    icon: UserCheck,
  },
  admin: {
    defaultEmail: 'admin@agrosense.ai',
    defaultPassword: '',
    expectedRole: 'admin',
    badgeCls: 'bg-amber-50 border-amber-200 text-amber-900',
    icon: KeyRound,
  },
};

export default function Login({ portalMode = 'farmer' }) {
  const { login, logout } = useAuth();
  const { lang, setLang, t, languages } = useLanguage();
  const navigate = useNavigate();

  const portal = PORTALS[portalMode] || PORTALS.farmer;
  const PortalIcon = portal.icon;

  const [email, setEmail] = useState(portal.defaultEmail);
  const [password, setPassword] = useState(portal.defaultPassword);
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    setEmail(portal.defaultEmail);
    setPassword(portal.defaultPassword);
    setError('');
  }, [portalMode, portal.defaultEmail, portal.defaultPassword]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setSubmitting(true);
    try {
      const signedUser = await login(email, password);
      if (portal.expectedRole && signedUser?.role !== portal.expectedRole) {
        logout();
        setError(t('portalRoleDenied', { role: portal.expectedRole }));
        return;
      }
      navigate(portalMode === 'admin' ? '/audit-security' : '/dashboard');
    } catch (err) {
      setError(err.response?.data?.detail || 'Unable to sign in. Check credentials.');
    } finally {
      setSubmitting(false);
    }
  };

  const heading =
    portalMode === 'admin'
      ? t('portalAdminTitle')
      : portalMode === 'preadmin'
      ? t('portalPreAdminTitle')
      : t('welcomeBack');

  const subtitle =
    portalMode === 'admin'
      ? t('portalAdminSub')
      : portalMode === 'preadmin'
      ? t('portalPreAdminSub')
      : t('signInPrompt');

  const badgeLabel =
    portalMode === 'admin'
      ? t('roleAdmin')
      : portalMode === 'preadmin'
      ? t('roleOfficer')
      : t('roleFarmer');

  return (
    <div className="min-h-screen grid lg:grid-cols-2 bg-[#f4f7f5]">
      <div className="hidden lg:flex flex-col justify-between p-10 bg-emerald-950 text-white relative overflow-hidden">
        <div
          className="absolute inset-0 opacity-20 bg-cover bg-center"
          style={{ backgroundImage: "url('/images/hero-farm.png')" }}
        />
        <div className="relative z-10 flex items-center gap-3">
          <img src="/logo.png" alt="AgroSense AI" className="w-11 h-11 rounded-2xl bg-emerald-900/80 ring-1 ring-emerald-400/40" />
          <div>
            <span className="font-display font-bold text-xl block leading-none">{t('brandName')}</span>
            <span className="text-xs text-emerald-300">{t('brandTag')}</span>
          </div>
        </div>

        <div className="relative z-10 max-w-lg space-y-5">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-emerald-900/80 border border-emerald-700/80 text-emerald-200 text-xs font-medium">
            <Sparkles className="w-3.5 h-3.5 text-emerald-400" />
            {t('loginIoTBadge')}
          </div>
          <h2 className="font-display font-extrabold text-3xl leading-tight">
            {t('loginHeroTitle')}
          </h2>
          <p className="text-sm text-emerald-100/80 leading-relaxed">
            {t('foodSafetyDesc')}
          </p>
          <div className="grid grid-cols-3 gap-3 pt-2">
            <div className="p-3.5 rounded-2xl bg-emerald-900/60 border border-emerald-800/70">
              <p className="text-xl font-display font-bold text-emerald-300">{t('loginStatCropsTitle')}</p>
              <p className="text-[11px] text-emerald-100/75">{t('loginStatCropsSub')}</p>
            </div>
            <div className="p-3.5 rounded-2xl bg-emerald-900/60 border border-emerald-800/70">
              <p className="text-xl font-display font-bold text-emerald-300">{t('loginStatSaveTitle')}</p>
              <p className="text-[11px] text-emerald-100/75">{t('loginStatSaveSub')}</p>
            </div>
            <div className="p-3.5 rounded-2xl bg-emerald-900/60 border border-emerald-800/70">
              <p className="text-xl font-display font-bold text-emerald-300">{t('loginStatLangTitle')}</p>
              <p className="text-[11px] text-emerald-100/75">{t('loginStatLangSub')}</p>
            </div>
          </div>
        </div>

        <div className="relative z-10 flex items-center gap-2 text-xs text-emerald-200/75">
          <ShieldCheck className="w-4 h-4 text-emerald-400" />
          <span>{t('foodSafetyMission')}</span>
        </div>
      </div>

      <div className="flex items-center justify-center p-6 sm:p-10">
        <div className="w-full max-w-md bg-white rounded-3xl border border-slate-200/80 shadow-sm p-8">
          <div className="flex items-center justify-between gap-3 mb-6">
            <div className="flex items-center gap-2.5 lg:hidden">
              <img src="/logo.png" alt="AgroSense AI" className="w-10 h-10 rounded-xl" />
              <span className="font-display font-bold text-lg text-slate-900">{t('brandName')}</span>
            </div>
            <div className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full border text-xs font-bold ${portal.badgeCls}`}>
              <PortalIcon className="w-3.5 h-3.5" />
              <span>{badgeLabel}</span>
            </div>
            <div className="ml-auto flex items-center gap-1.5 px-2.5 py-1 rounded-xl bg-slate-100 border border-slate-200">
              <Languages className="w-3.5 h-3.5 text-emerald-700" />
              <select
                aria-label={t('languageLabel')}
                value={lang}
                onChange={(e) => setLang(e.target.value)}
                className="bg-transparent text-xs font-semibold text-slate-800 focus:outline-none cursor-pointer"
              >
                {languages.map((l) => (
                  <option key={l.code} value={l.code}>{l.native}</option>
                ))}
              </select>
            </div>
          </div>

          <h1 className="font-display font-bold text-2xl text-slate-900">{heading}</h1>
          <p className="text-sm text-slate-600 mt-1">{subtitle}</p>

          {error && (
            <div className="mt-4 p-3 rounded-xl bg-rose-50 border border-rose-200 text-xs font-medium text-rose-700">
              {error}
            </div>
          )}

          <form onSubmit={handleSubmit} className="mt-6 space-y-4">
            <div>
              <label htmlFor="login-email" className="block text-xs font-semibold text-slate-700 mb-1.5">
                {t('emailLabel')}
              </label>
              <div className="relative">
                <Mail className="w-4 h-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
                <input
                  id="login-email"
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  className="w-full pl-10 pr-4 py-2.5 rounded-xl border border-slate-200 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-500/30 focus:border-emerald-500"
                />
              </div>
            </div>

            <div>
              <label htmlFor="login-password" className="block text-xs font-semibold text-slate-700 mb-1.5">
                {t('passwordLabel')}
              </label>
              <div className="relative">
                <Lock className="w-4 h-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
                <input
                  id="login-password"
                  type="password"
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="••••••••"
                  className="w-full pl-10 pr-4 py-2.5 rounded-xl border border-slate-200 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-500/30 focus:border-emerald-500"
                />
              </div>
            </div>

            <button
              type="submit"
              disabled={submitting}
              className="w-full py-2.5 px-4 rounded-xl bg-emerald-700 hover:bg-emerald-800 text-white font-semibold text-sm flex items-center justify-center gap-2 transition-colors disabled:opacity-60"
            >
              <span>{submitting ? t('signingIn') : t('signInBtn')}</span>
              <ArrowRight className="w-4 h-4" />
            </button>
          </form>

          {portalMode === 'farmer' ? (
            <p className="mt-6 text-center text-xs text-slate-600">
              {t('newHere')}{' '}
              <Link to="/register" className="text-emerald-700 font-semibold hover:underline">
                {t('createAccountLink')}
              </Link>
            </p>
          ) : (
            <p className="mt-6 text-center text-xs text-slate-600">
              <Link to="/login" className="text-emerald-700 font-semibold hover:underline">
                {t('backToFarmerLogin')}
              </Link>
            </p>
          )}
        </div>
      </div>
    </div>
  );
}
