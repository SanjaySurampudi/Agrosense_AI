import { useEffect, useState } from 'react';
import { Outlet } from 'react-router-dom';
import Sidebar from '../components/Sidebar';
import Header from '../components/Header';
import VoiceAssistantWidget from '../components/VoiceAssistantWidget';
import OnboardingModal from '../components/OnboardingModal';
import { useLanguage } from '../context/LanguageContext';

const ONBOARDING_STORAGE_KEY = 'agrosense_onboarding_done';

export default function DashboardLayout() {
  const { t } = useLanguage();
  const [mobileOpen, setMobileOpen] = useState(false);
  const [onboardingOpen, setOnboardingOpen] = useState(
    () => localStorage.getItem(ONBOARDING_STORAGE_KEY) !== 'true'
  );

  useEffect(() => {
    const handler = () => setOnboardingOpen(true);
    window.addEventListener('agrosense-replay-onboarding', handler);
    return () => window.removeEventListener('agrosense-replay-onboarding', handler);
  }, []);

  const handleCloseOnboarding = () => {
    localStorage.setItem(ONBOARDING_STORAGE_KEY, 'true');
    setOnboardingOpen(false);
  };

  return (
    <div className="min-h-screen bg-[#f4f7f5] text-slate-900 flex w-full overflow-x-clip">
      <a
        href="#main-content"
        className="sr-only focus:not-sr-only focus:fixed focus:top-3 focus:left-3 focus:z-50 focus:px-4 focus:py-2 focus:rounded-xl focus:bg-emerald-800 focus:text-white focus:text-xs focus:font-semibold focus:shadow-lg"
      >
        {t('skipToContent')}
      </a>

      <Sidebar
        mobileOpen={mobileOpen}
        onClose={() => setMobileOpen(false)}
        onReplayTour={() => {
          setMobileOpen(false);
          setOnboardingOpen(true);
        }}
      />

      <div className="flex-1 flex flex-col min-w-0 lg:pl-68">
        <Header
          onOpenMenu={() => setMobileOpen(true)}
          onReplayTour={() => setOnboardingOpen(true)}
        />
        <main
          id="main-content"
          tabIndex={-1}
          className="flex-1 min-w-0 px-3.5 sm:px-6 lg:px-8 py-5 sm:py-6 max-w-[1440px] w-full mx-auto focus:outline-none"
        >
          <Outlet />
        </main>
      </div>

      <VoiceAssistantWidget />
      <OnboardingModal open={onboardingOpen} onClose={handleCloseOnboarding} />
    </div>
  );
}
