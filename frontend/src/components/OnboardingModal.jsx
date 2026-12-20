import { useEffect, useState } from 'react';
import {
  ChevronLeft,
  ChevronRight,
  Languages,
  Radio,
  ShieldCheck,
  Sparkles,
  Volume2,
  VolumeX,
  Wheat,
  X,
} from 'lucide-react';
import { useLanguage } from '../context/LanguageContext';
import { speakMultilingual, stopSpeaking } from '../utils/speech';

const STEP_META = [
  { icon: Languages, titleKey: 'onbStep1Title', descKey: 'onbStep1Desc', color: 'bg-emerald-100 text-emerald-700' },
  { icon: Radio, titleKey: 'onbStep2Title', descKey: 'onbStep2Desc', color: 'bg-sky-100 text-sky-700' },
  { icon: Sparkles, titleKey: 'onbStep3Title', descKey: 'onbStep3Desc', color: 'bg-amber-100 text-amber-700' },
  { icon: Wheat, titleKey: 'onbStep4Title', descKey: 'onbStep4Desc', color: 'bg-teal-100 text-teal-700' },
  { icon: ShieldCheck, titleKey: 'onbStep5Title', descKey: 'onbStep5Desc', color: 'bg-violet-100 text-violet-700' },
];

export default function OnboardingModal({ open, onClose }) {
  const { lang, setLang, t, languages } = useLanguage();
  const [step, setStep] = useState(0);
  const [speaking, setSpeaking] = useState(false);

  useEffect(() => {
    if (open) {
      setStep(0);
    } else {
      stopSpeaking();
      setSpeaking(false);
    }
  }, [open]);

  useEffect(() => {
    if (!open) return undefined;
    const onKeyDown = (e) => {
      if (e.key === 'Escape') {
        stopSpeaking();
        onClose();
      }
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [open, onClose]);

  if (!open) return null;

  const current = STEP_META[step];
  const Icon = current.icon;
  const titleText = t(current.titleKey);
  const descText = t(current.descKey);

  const handleToggleSpeech = () => {
    if (speaking) {
      stopSpeaking();
      setSpeaking(false);
      return;
    }
    speakMultilingual(`${titleText}. ${descText}`, lang, {
      onStart: () => setSpeaking(true),
      onEnd: () => setSpeaking(false),
    });
  };

  const handleNext = () => {
    stopSpeaking();
    setSpeaking(false);
    if (step < STEP_META.length - 1) {
      setStep((s) => s + 1);
    } else {
      onClose();
    }
  };

  const handleBack = () => {
    stopSpeaking();
    setSpeaking(false);
    setStep((s) => Math.max(0, s - 1));
  };

  return (
    <div
      className="fixed inset-0 z-50 bg-slate-950/60 backdrop-blur-xs flex items-center justify-center p-4"
      role="dialog"
      aria-modal="true"
      aria-labelledby="onboarding-title"
    >
      <div className="w-full max-w-lg bg-white rounded-3xl border border-slate-200 shadow-2xl overflow-hidden">
        <div className="px-5 py-4 bg-emerald-950 text-white flex items-center justify-between gap-3">
          <div className="min-w-0">
            <h2 id="onboarding-title" className="font-display font-bold text-base truncate">
              {t('onbHeader')}
            </h2>
            <p className="text-xs text-emerald-200">
              {t('onbStepOf', { cur: step + 1, tot: STEP_META.length })}
            </p>
          </div>
          <button
            type="button"
            onClick={() => {
              stopSpeaking();
              onClose();
            }}
            aria-label={t('onbSkip')}
            className="p-2 rounded-xl bg-white/10 hover:bg-white/20 text-white"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        <div className="p-5 sm:p-6 space-y-5">
          {/* Quick Language Picker inside Step 1 or any step */}
          <div className="flex flex-wrap items-center gap-2">
            {languages.map((item) => (
              <button
                key={item.code}
                type="button"
                onClick={() => {
                  stopSpeaking();
                  setSpeaking(false);
                  setLang(item.code);
                }}
                className={`px-3 py-1.5 rounded-xl text-xs font-semibold border transition-colors ${
                  lang === item.code
                    ? 'bg-emerald-700 text-white border-emerald-700'
                    : 'bg-slate-50 text-slate-700 border-slate-200 hover:bg-slate-100'
                }`}
              >
                {item.native}
              </button>
            ))}
          </div>

          <div className="flex items-start gap-4">
            <div className={`w-12 h-12 rounded-2xl flex items-center justify-center shrink-0 ${current.color}`}>
              <Icon className="w-6 h-6" />
            </div>
            <div className="min-w-0 space-y-2">
              <h3 className="font-display font-bold text-lg text-slate-900 leading-snug">
                {titleText}
              </h3>
              <p className="text-sm text-slate-600 leading-relaxed">{descText}</p>
            </div>
          </div>

          <div>
            <button
              type="button"
              onClick={handleToggleSpeech}
              className={`px-3.5 py-2 rounded-xl text-xs font-semibold inline-flex items-center gap-2 border transition-colors ${
                speaking
                  ? 'bg-rose-600 text-white border-rose-600'
                  : 'bg-emerald-50 text-emerald-800 border-emerald-200 hover:bg-emerald-100'
              }`}
            >
              {speaking ? <VolumeX className="w-4 h-4" /> : <Volume2 className="w-4 h-4" />}
              <span>{speaking ? t('stopSpeaking') : t('onbListen')}</span>
            </button>
          </div>

          {/* Step progress dots */}
          <div className="flex items-center gap-2" aria-hidden="true">
            {STEP_META.map((_, idx) => (
              <div
                key={idx}
                className={`h-1.5 rounded-full flex-1 transition-all ${
                  idx <= step ? 'bg-emerald-600' : 'bg-slate-200'
                }`}
              />
            ))}
          </div>

          <div className="flex items-center justify-between gap-2 pt-2 border-t border-slate-100">
            <button
              type="button"
              onClick={() => {
                stopSpeaking();
                onClose();
              }}
              className="px-3 py-2 rounded-xl text-xs font-semibold text-slate-600 hover:bg-slate-100"
            >
              {t('onbSkip')}
            </button>

            <div className="flex items-center gap-2">
              {step > 0 && (
                <button
                  type="button"
                  onClick={handleBack}
                  className="px-3.5 py-2 rounded-xl border border-slate-200 text-xs font-semibold text-slate-700 hover:bg-slate-50 inline-flex items-center gap-1"
                >
                  <ChevronLeft className="w-4 h-4" />
                  <span>{t('onbBack')}</span>
                </button>
              )}
              <button
                type="button"
                onClick={handleNext}
                className="px-4 py-2 rounded-xl bg-emerald-700 hover:bg-emerald-800 text-white text-xs font-semibold inline-flex items-center gap-1"
              >
                <span>{step === STEP_META.length - 1 ? t('onbFinish') : t('onbNext')}</span>
                {step < STEP_META.length - 1 && <ChevronRight className="w-4 h-4" />}
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
