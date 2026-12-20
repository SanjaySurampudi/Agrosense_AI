const LANG_TO_LOCALE = {
  en: 'en-IN',
  te: 'te-IN',
  hi: 'hi-IN',
  ta: 'ta-IN',
  kn: 'kn-IN',
  ml: 'ml-IN',
  mr: 'mr-IN',
  bn: 'bn-IN',
  gu: 'gu-IN',
  pa: 'pa-IN',
};

let activeAudio = null;
let activeObjectUrl = null;

export function stopSpeaking() {
  if (activeAudio) {
    try {
      activeAudio.pause();
    } catch {
      // ignore
    }
    activeAudio = null;
  }
  if (activeObjectUrl) {
    URL.revokeObjectURL(activeObjectUrl);
    activeObjectUrl = null;
  }
  if (typeof window !== 'undefined' && 'speechSynthesis' in window) {
    try {
      window.speechSynthesis.cancel();
    } catch {
      // ignore
    }
  }
}

function speakViaWebSpeech(text, locale, onEnd) {
  if (typeof window === 'undefined' || !('speechSynthesis' in window) || !text) {
    onEnd?.();
    return false;
  }
  try {
    window.speechSynthesis.cancel();
    const utter = new SpeechSynthesisUtterance(text);
    utter.lang = locale;
    utter.rate = 0.96;
    const voices = window.speechSynthesis.getVoices();
    const short = locale.slice(0, 2).toLowerCase();
    const exact =
      voices.find((v) => v.lang.toLowerCase() === locale.toLowerCase()) ||
      voices.find((v) => v.lang.toLowerCase().startsWith(short));
    if (exact) utter.voice = exact;
    utter.onend = () => onEnd?.();
    utter.onerror = () => onEnd?.();
    window.speechSynthesis.speak(utter);
    return true;
  } catch {
    onEnd?.();
    return false;
  }
}

/**
 * Normalize numbers, colons, currency (₹), and decimals so TTS engines never
 * misread quantities like "6.34 bags" as a clock time ("udhayam 6:34").
 */
export function prepareTextForSpeech(text, lang = 'en') {
  if (!text) return '';
  const short = (lang || 'en').split('-')[0].toLowerCase();
  let out = String(text);

  if (short === 'te') {
    out = out.replace(/₹\s*([\d,]+(?:\.\d+)?)/g, '$1 రూపాయలు');
    out = out.replace(/₹/g, ' రూపాయలు ');
    out = out.replace(/(\d+)\.(\d+)/g, '$1 పాయింట్ $2');
    out = out.replace(/%/g, ' శాతం');
    out = out.replace(/డి\.ఏ\.పి/g, 'డి ఏ పి').replace(/ఎం\.ఓ\.పి/g, 'ఎం ఓ పి');
  } else if (short === 'hi') {
    out = out.replace(/₹\s*([\d,]+(?:\.\d+)?)/g, '$1 रुपये');
    out = out.replace(/₹/g, ' रुपये ');
    out = out.replace(/(\d+)\.(\d+)/g, '$1 दशमलव $2');
    out = out.replace(/%/g, ' प्रतिशत');
  } else {
    out = out.replace(/₹\s*([\d,]+(?:\.\d+)?)/g, '$1 rupees');
    out = out.replace(/₹/g, ' rupees ');
    out = out.replace(/(\d+)\.(\d+)/g, '$1 point $2');
    out = out.replace(/%/g, ' percent');
  }

  out = out.replace(/:\s*(?=\d)/g, ', ');
  return out.replace(/\s+/g, ' ').trim();
}

/**
 * Speak `text` in `lang` (`te`, `hi`, `en`, etc.).
 * Prefers backend MP3 synthesis for reliable Indian-language pronunciation (te-IN, hi-IN)
 * and automatically falls back to browser Web Speech API when offline.
 */
export async function speakMultilingual(text, lang = 'en', { onStart, onEnd } = {}) {
  stopSpeaking();
  if (!text || !text.trim()) {
    onEnd?.();
    return;
  }
  const shortLang = (lang || 'en').split('-')[0].toLowerCase();
  const locale = LANG_TO_LOCALE[shortLang] || (lang.includes('-') ? lang : 'en-IN');
  const spokenText = prepareTextForSpeech(text, shortLang);

  onStart?.();

  const base = import.meta.env.VITE_API_URL || '';
  try {
    const resp = await fetch(`${base}/api/recommendations/tts`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ text: spokenText.slice(0, 1100), lang: shortLang }),
    });
    if (resp.ok) {
      const blob = await resp.blob();
      const url = URL.createObjectURL(blob);
      activeObjectUrl = url;
      const audio = new Audio(url);
      activeAudio = audio;
      audio.onended = () => {
        stopSpeaking();
        onEnd?.();
      };
      audio.onerror = () => {
        stopSpeaking();
        speakViaWebSpeech(spokenText, locale, onEnd);
      };
      await audio.play();
      return;
    }
  } catch {
    // Fallback to browser Web Speech API
  }

  speakViaWebSpeech(spokenText, locale, onEnd);
}

/**
 * Build a natural, low-literacy-friendly spoken summary of an AI analysis result + alerts
 * in Telugu (`te`), Hindi (`hi`), or English (`en`).
 */
export function buildAnalysisSpeechSummary(rec, lang = 'en', { tCrop, tSoil } = {}) {
  if (!rec) return '';
  const short = (lang || 'en').split('-')[0].toLowerCase();
  const cropName = tCrop ? tCrop(rec.crop_name) : rec.crop_name;
  const soilName = tSoil ? tSoil(rec.soil_type) : rec.soil_type;
  const fert = rec.predicted_fertilizer || 'Urea';
  const ureaBags = Number(((rec.urea_kg || 0) / 45).toFixed(1));
  const dapBags = Number(((rec.dap_kg || 0) / 50).toFixed(1));
  const mopBags = Number(((rec.mop_kg || 0) / 50).toFixed(1));
  const safety = rec.food_safety_score ?? 0;

  const alerts = (rec.safety_alerts || []).filter(
    (a) => a.severity === 'critical' || a.severity === 'warning'
  );
  const phAlert = alerts.find((a) => (a.title || '').toLowerCase().includes('ph'));
  const rainAlert = alerts.find((a) => (a.title || '').toLowerCase().includes('rain'));

  if (short === 'te') {
    let text = `${cropName} పంట (${soilName}) కోసం సూచించిన ఎరువు ${fert}. మొత్తం మోతాదు ${rec.recommended_product_kg} కిలోలు. యూరియా ${ureaBags} బస్తాలు, డి.ఏ.పి ${dapBags} బస్తాలు, ఎం.ఓ.పి ${mopBags} బస్తాలు వేయండి. ఆహార భద్రతా స్కోరు ${safety} శాతం.`;
    if (phAlert) {
      text += ` హెచ్చరిక: మట్టి pH ${rec.ph} సరైన పరిధి ${rec.required_ph_min} నుండి ${rec.required_ph_max} బయట ఉంది.`;
    }
    if (rainAlert) {
      text += ` హెచ్చరిక: భారీ వర్షం వల్ల నత్రజని మోతాదు తగ్గించబడింది.`;
    }
    return text;
  }

  if (short === 'hi') {
    let text = `${cropName} फसल (${soilName}) के लिए अनुशंसित उर्वरक ${fert} है। कुल मात्रा ${rec.recommended_product_kg} किलोग्राम है। यूरिया ${ureaBags} बोरी, डी.ए.पी ${dapBags} बोरी और एम.ओ.पी ${mopBags} बोरी डालें। खाद्य सुरक्षा स्कोर ${safety} प्रतिशत है।`;
    if (phAlert) {
      text += ` चेतावनी: मिट्टी का pH ${rec.ph}, आवश्यक सीमा ${rec.required_ph_min} से ${rec.required_ph_max} से बाहर है।`;
    }
    if (rainAlert) {
      text += ` चेतावनी: भारी वर्षा के कारण नाइट्रोजन खुराक कम की गई है।`;
    }
    return text;
  }

  let text = `For ${cropName} in ${soilName} soil, recommended fertilizer is ${fert}, total ${rec.recommended_product_kg} kg. Apply ${ureaBags} bags of Urea, ${dapBags} bags of DAP, and ${mopBags} bags of MOP. Food safety score is ${safety} percent.`;
  if (phAlert) {
    text += ` Alert: soil pH ${rec.ph} is outside the required ${rec.required_ph_min} to ${rec.required_ph_max} range.`;
  }
  if (rainAlert) {
    text += ` Alert: nitrogen dose was reduced due to heavy rainfall.`;
  }
  return text;
}

