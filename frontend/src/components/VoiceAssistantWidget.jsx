import { useEffect, useRef, useState } from 'react';
import {
  Bot,
  Languages,
  Mic,
  MicOff,
  Send,
  Sparkles,
  Volume2,
  VolumeX,
  X,
} from 'lucide-react';
import { aiService } from '../services/aiService';
import { useLanguage } from '../context/LanguageContext';
import { speakMultilingual, stopSpeaking } from '../utils/speech';

const VOICE_LANGUAGES = [
  { code: 'en', locale: 'en-IN', label: 'English' },
  { code: 'te', locale: 'te-IN', label: 'తెలుగు (Telugu)' },
  { code: 'hi', locale: 'hi-IN', label: 'हिन्दी (Hindi)' },
  { code: 'ta', locale: 'ta-IN', label: 'தமிழ் (Tamil)' },
  { code: 'kn', locale: 'kn-IN', label: 'ಕನ್ನಡ (Kannada)' },
  { code: 'ml', locale: 'ml-IN', label: 'മലയാളം (Malayalam)' },
  { code: 'mr', locale: 'mr-IN', label: 'मराठी (Marathi)' },
  { code: 'bn', locale: 'bn-IN', label: 'বাংলা (Bengali)' },
  { code: 'gu', locale: 'gu-IN', label: 'ગુજરાતી (Gujarati)' },
  { code: 'pa', locale: 'pa-IN', label: 'ਪੰਜਾਬੀ (Punjabi)' },
  { code: 'es', locale: 'es-ES', label: 'Español' },
  { code: 'fr', locale: 'fr-FR', label: 'Français' },
  { code: 'ar', locale: 'ar-SA', label: 'العربية' },
];

const QUICK_CROPS = [
  '', 'Maize', 'Paddy', 'Wheat', 'Cotton', 'Apple', 'Sugarcane', 'Ground Nuts', 'Mango', 'Banana', 'Coffee',
];

export default function VoiceAssistantWidget() {
  const { lang, t } = useLanguage();
  const [open, setOpen] = useState(false);
  const [voiceLang, setVoiceLang] = useState(lang || 'en');
  const [selectedCrop, setSelectedCrop] = useState('');
  const [autoSpeak, setAutoSpeak] = useState(true);
  const [listening, setListening] = useState(false);
  const [busy, setBusy] = useState(false);
  const [input, setInput] = useState('');
  const [speechError, setSpeechError] = useState('');
  const [messages, setMessages] = useState([]);

  const recognitionRef = useRef(null);
  const listEndRef = useRef(null);

  // Sync voice language when global header/settings language changes
  useEffect(() => {
    setVoiceLang(lang || 'en');
  }, [lang]);

  useEffect(() => {
    listEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, open]);

  useEffect(() => {
    return () => {
      if (recognitionRef.current) {
        try {
          recognitionRef.current.abort();
        } catch {
          // ignore
        }
      }
      if ('speechSynthesis' in window) {
        window.speechSynthesis.cancel();
      }
    };
  }, []);

  const speakText = (text, locale) => {
    const code = locale ? locale.split('-')[0].toLowerCase() : voiceLang;
    speakMultilingual(text, code);
  };

  const sendQuestion = async (rawText) => {
    const q = (rawText ?? input).trim();
    if (!q || busy) return;

    setSpeechError('');
    setInput('');
    setMessages((prev) => [...prev, { role: 'user', text: q }]);
    setBusy(true);

    try {
      const res = await aiService.askAssistant({
        question: q,
        language: voiceLang,
        crop: selectedCrop || undefined,
      });
      setMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          text: res.answer,
          crop: res.crop,
          locale: res.speech_locale,
        },
      ]);
      if (autoSpeak) {
        speakText(res.answer, res.speech_locale);
      }
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          text: err.response?.data?.detail || 'Assistant service could not respond. Check that localhost server is running.',
        },
      ]);
    } finally {
      setBusy(false);
    }
  };

  const toggleListening = () => {
    setSpeechError('');
    const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRec) {
      setSpeechError('Browser speech recognition is unavailable here (use Chrome/Edge or type below in any language).');
      return;
    }

    if (listening && recognitionRef.current) {
      recognitionRef.current.stop();
      setListening(false);
      return;
    }

    stopSpeaking();
    const rec = new SpeechRec();
    const loc = VOICE_LANGUAGES.find((l) => l.code === voiceLang)?.locale || 'en-IN';
    rec.lang = loc;
    rec.interimResults = true;
    rec.maxAlternatives = 1;
    rec.continuous = false;

    let finalTranscript = '';

    rec.onstart = () => setListening(true);
    rec.onresult = (event) => {
      let interim = '';
      for (let i = event.resultIndex; i < event.results.length; i += 1) {
        const piece = event.results[i][0].transcript;
        if (event.results[i].isFinal) {
          finalTranscript += piece;
        } else {
          interim += piece;
        }
      }
      setInput((finalTranscript || interim).trim());
    };
    rec.onerror = (e) => {
      setListening(false);
      if (e.error !== 'aborted') {
        setSpeechError(`Microphone error (${e.error}). Allow mic permission or type your question.`);
      }
    };
    rec.onend = () => {
      setListening(false);
      if (finalTranscript.trim()) {
        sendQuestion(finalTranscript.trim());
      }
    };

    recognitionRef.current = rec;
    try {
      rec.start();
    } catch {
      setListening(false);
    }
  };

  const quickPrompts =
    voiceLang === 'te'
      ? [
          selectedCrop ? `${selectedCrop} పంట స్థితి ఎలా ఉంది?` : 'నా పంట స్థితి ఎలా ఉంది?',
          'pH మరియు హెచ్చరికలు చెప్పండి',
          'ఎకరానికి యూరియా DAP MOP మోతాదు',
        ]
      : voiceLang === 'hi'
      ? [
          selectedCrop ? `${selectedCrop} फसल की स्थिति क्या है?` : 'मेरी फसल की स्थिति कैसी है?',
          'pH और चेतावनी जांचें',
          'प्रति एकड़ यूरिया DAP MOP मात्रा',
        ]
      : [
          selectedCrop ? `What is the status of ${selectedCrop}?` : 'What is my crop status?',
          'Check pH and alerts',
          'Recommended Urea DAP MOP dose per acre',
          'Which crop is best for my soil?',
        ];

  return (
    <>
      {/* Floating Launcher */}
      {!open && (
        <button
          type="button"
          onClick={() => setOpen(true)}
          className="fixed bottom-4 right-4 sm:bottom-5 sm:right-5 z-40 px-4 py-3 rounded-full bg-emerald-700 hover:bg-emerald-800 text-white shadow-lg shadow-emerald-900/25 flex items-center gap-2.5 transition-transform hover:scale-105"
          aria-label={t('voiceOpenLabel')}
        >
          <span className="relative flex h-2.5 w-2.5">
            <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-emerald-200 opacity-75" />
            <span className="relative inline-flex rounded-full h-2.5 w-2.5 bg-white" />
          </span>
          <Mic className="w-4.5 h-4.5" />
          <span className="text-xs font-bold tracking-wide">{t('voiceAssistantTitle')}</span>
        </button>
      )}

      {/* Expandable Voice & Multilingual Chat Drawer */}
      {open && (
        <div className="fixed bottom-4 right-4 z-50 w-[calc(100vw-2rem)] sm:w-[410px] h-[560px] max-h-[82vh] bg-white rounded-3xl border border-emerald-200 shadow-2xl flex flex-col overflow-hidden">
          {/* Header */}
          <div className="bg-emerald-950 text-white px-4 py-3.5 flex items-center justify-between gap-2">
            <div className="flex items-center gap-2.5 min-w-0">
              <div className="w-9 h-9 rounded-2xl bg-emerald-500/20 border border-emerald-400/30 flex items-center justify-center text-emerald-300 shrink-0">
                <Bot className="w-5 h-5" />
              </div>
              <div className="min-w-0">
                <h3 className="font-display font-bold text-sm leading-tight truncate">
                  {t('voiceAssistantTitle')}
                </h3>
                <p className="text-[11px] text-emerald-200/80 truncate">{t('voiceAssistantSub')}</p>
              </div>
            </div>

            <div className="flex items-center gap-1 shrink-0">
              <button
                type="button"
                onClick={() => {
                  if (autoSpeak) stopSpeaking();
                  setAutoSpeak((v) => !v);
                }}
                title={autoSpeak ? 'Mute voice replies' : 'Enable voice replies'}
                className="p-2 rounded-xl hover:bg-emerald-900 text-emerald-200"
              >
                {autoSpeak ? <Volume2 className="w-4 h-4" /> : <VolumeX className="w-4 h-4" />}
              </button>
              <button
                type="button"
                onClick={() => setOpen(false)}
                className="p-2 rounded-xl hover:bg-emerald-900 text-emerald-200"
                aria-label={t('closeMenu')}
              >
                <X className="w-4 h-4" />
              </button>
            </div>
          </div>

          {/* Language & Target Crop Controls */}
          <div className="px-3.5 py-2.5 bg-slate-50 border-b border-slate-200 grid grid-cols-2 gap-2 text-xs">
            <div className="flex items-center gap-1.5 bg-white px-2.5 py-1.5 rounded-xl border border-slate-200">
              <Languages className="w-3.5 h-3.5 text-emerald-700 shrink-0" />
              <select
                aria-label="Voice Assistant Language"
                value={voiceLang}
                onChange={(e) => setVoiceLang(e.target.value)}
                className="w-full bg-transparent font-semibold text-slate-700 focus:outline-none text-[11px]"
              >
                {VOICE_LANGUAGES.map((l) => (
                  <option key={l.code} value={l.code}>{l.label}</option>
                ))}
              </select>
            </div>

            <select
              aria-label="Focus Crop"
              value={selectedCrop}
              onChange={(e) => setSelectedCrop(e.target.value)}
              className="px-2.5 py-1.5 rounded-xl border border-slate-200 bg-white font-semibold text-slate-700 text-[11px] focus:outline-none"
            >
              <option value="">Crop: Auto (Latest)</option>
              {QUICK_CROPS.filter(Boolean).map((c) => (
                <option key={c} value={c}>Crop: {c}</option>
              ))}
            </select>
          </div>

          {/* Quick Prompt Pills */}
          <div className="px-3.5 py-2 border-b border-slate-100 flex gap-1.5 overflow-x-auto bg-white">
            {quickPrompts.map((qp) => (
              <button
                key={qp}
                type="button"
                onClick={() => sendQuestion(qp)}
                className="shrink-0 px-2.5 py-1 rounded-full bg-emerald-50 hover:bg-emerald-100 border border-emerald-200 text-[11px] font-semibold text-emerald-800 transition-colors"
              >
                {qp}
              </button>
            ))}
          </div>

          {/* Messages */}
          <div className="flex-1 overflow-y-auto p-3.5 space-y-3 bg-[#f7faf8]">
              {messages.length === 0 && (
              <div className="p-4 rounded-2xl bg-white border border-slate-200 text-xs text-slate-600 space-y-2">
                <div className="flex items-center gap-1.5 font-bold text-emerald-800">
                  <Sparkles className="w-4 h-4 text-emerald-600" />
                  <span>{VOICE_LANGUAGES.find((l) => l.code === voiceLang)?.label || voiceLang}</span>
                </div>
                <p>{t('voiceWelcome')}</p>
              </div>
            )}

            {messages.map((m, idx) => (
              <div
                key={idx}
                className={`flex flex-col ${m.role === 'user' ? 'items-end' : 'items-start'}`}
              >
                <div
                  className={`max-w-[88%] rounded-2xl px-3.5 py-2.5 text-xs leading-relaxed ${
                    m.role === 'user'
                      ? 'bg-emerald-600 text-white rounded-br-xs'
                      : 'bg-white border border-slate-200 text-slate-800 rounded-bl-xs shadow-2xs'
                  }`}
                >
                  <p>{m.text}</p>
                  {m.role === 'assistant' && (
                    <div className="mt-2 pt-1.5 border-t border-slate-100 flex items-center justify-between gap-2 text-[10px] text-slate-500">
                      <span>{m.crop ? `${m.crop} (${m.locale || voiceLang})` : (m.locale || voiceLang)}</span>
                      <button
                        type="button"
                        onClick={() => speakText(m.text, m.locale)}
                        className="inline-flex items-center gap-1 font-semibold text-emerald-700 hover:underline"
                      >
                        <Volume2 className="w-3 h-3" /> {t('speakReply')}
                      </button>
                    </div>
                  )}
                </div>
              </div>
            ))}

            {busy && (
              <div className="inline-flex items-center gap-2 px-3 py-2 rounded-2xl bg-white border border-slate-200 text-xs text-slate-500">
                <span className="w-2 h-2 rounded-full bg-emerald-500 animate-pulse" />
                <span>Analyzing crop &amp; sensor data...</span>
              </div>
            )}
            <div ref={listEndRef} />
          </div>

          {speechError && (
            <div className="px-3.5 py-1.5 bg-amber-50 border-t border-amber-200 text-[11px] text-amber-800">
              {speechError}
            </div>
          )}

          {/* Voice + Text Input Bar */}
          <form
            onSubmit={(e) => {
              e.preventDefault();
              sendQuestion();
            }}
            className="p-3 bg-white border-t border-slate-200 flex items-center gap-2"
          >
            <button
              type="button"
              onClick={toggleListening}
              className={`p-2.5 rounded-2xl transition-colors shrink-0 ${
                listening
                  ? 'bg-rose-600 text-white animate-pulse'
                  : 'bg-emerald-50 hover:bg-emerald-100 text-emerald-700 border border-emerald-200'
              }`}
              title={listening ? t('listeningLabel') : t('voiceMicBtn')}
              aria-label={t('voiceMicBtn')}
            >
              {listening ? <MicOff className="w-4.5 h-4.5" /> : <Mic className="w-4.5 h-4.5" />}
            </button>

            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder={listening ? t('listeningLabel') : t('askAnythingPlaceholder')}
              aria-label={t('askAnythingPlaceholder')}
              className="flex-1 min-w-0 px-3 py-2 rounded-xl border border-slate-200 text-xs focus:outline-none focus:ring-2 focus:ring-emerald-500/30 focus:border-emerald-500"
            />

            <button
              type="submit"
              disabled={busy || !input.trim()}
              className="p-2.5 rounded-2xl bg-emerald-700 hover:bg-emerald-800 text-white disabled:opacity-50 shrink-0"
              aria-label={t('voiceSendBtn')}
            >
              <Send className="w-4 h-4" />
            </button>
          </form>
        </div>
      )}
    </>
  );
}
