import { useEffect, useState } from 'react';
import { CheckCircle2, HelpCircle, Languages, Save, Settings as SettingsIcon } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { useLanguage } from '../context/LanguageContext';

export default function Settings() {
  const { user, updateUserSettings } = useAuth();
  const { lang, setLang, t, languages } = useLanguage();

  const [form, setForm] = useState({
    full_name: '',
    farm_name: '',
    location: '',
    default_area_ha: 1.0,
    unit_preference: 'ha',
    esp32_device_id: 'ESP32-FIELD-01',
    heavy_rain_threshold_mm: 50,
    auto_safety_caps: true,
  });
  const [saved, setSaved] = useState(false);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    if (user) {
      setForm({
        full_name: user.full_name || '',
        farm_name: user.farm_name || '',
        location: user.location || '',
        default_area_ha: user.default_area_ha ?? 1.0,
        unit_preference: user.unit_preference || 'ha',
        esp32_device_id: user.esp32_device_id || 'ESP32-FIELD-01',
        heavy_rain_threshold_mm: user.heavy_rain_threshold_mm ?? 50,
        auto_safety_caps: user.auto_safety_caps ?? true,
      });
    }
  }, [user]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSaving(true);
    setSaved(false);
    try {
      await updateUserSettings({
        ...form,
        default_area_ha: Number(form.default_area_ha),
        heavy_rain_threshold_mm: Number(form.heavy_rain_threshold_mm),
      });
      setSaved(true);
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="max-w-3xl space-y-6">
      <form
        onSubmit={handleSubmit}
        className="bg-white rounded-2xl border border-slate-200/80 p-6 space-y-5 shadow-xs"
      >
        <div className="flex items-center gap-3 pb-4 border-b border-slate-100">
          <div className="w-10 h-10 rounded-xl bg-emerald-50 border border-emerald-200 flex items-center justify-center text-emerald-700">
            <SettingsIcon className="w-5 h-5" />
          </div>
          <div>
            <h2 className="font-display font-bold text-base text-slate-900">
              {t('settingsTitle')}
            </h2>
            <p className="text-xs text-slate-500">{t('settingsSub')}</p>
          </div>
        </div>

        {saved && (
          <div className="p-3 rounded-xl bg-emerald-50 border border-emerald-200 text-xs font-medium text-emerald-800 flex items-center gap-2">
            <CheckCircle2 className="w-4 h-4 text-emerald-600" />
            <span>{t('savedSuccess')}</span>
          </div>
        )}

        {/* Language Preference Selector */}
        <div className="p-4 rounded-2xl bg-emerald-50/60 border border-emerald-200/80 space-y-2.5">
          <div className="flex items-center gap-2 text-xs font-bold text-emerald-900">
            <Languages className="w-4 h-4 text-emerald-700" />
            <span>{t('languageLabel')}</span>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-2.5">
            {languages.map((item) => (
              <button
                key={item.code}
                type="button"
                onClick={() => setLang(item.code)}
                className={`py-2.5 px-3 rounded-xl border text-xs font-semibold transition-all ${
                  lang === item.code
                    ? 'bg-emerald-600 border-emerald-600 text-white shadow-xs'
                    : 'bg-white border-slate-200 text-slate-700 hover:border-emerald-300'
                }`}
              >
                {item.native} ({item.label})
              </button>
            ))}
          </div>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1.5">{t('farmerName')}</label>
            <input
              type="text"
              value={form.full_name}
              onChange={(e) => setForm({ ...form, full_name: e.target.value })}
              className="w-full px-3.5 py-2.5 rounded-xl border border-slate-200 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1.5">{t('farmName')}</label>
            <input
              type="text"
              value={form.farm_name}
              onChange={(e) => setForm({ ...form, farm_name: e.target.value })}
              className="w-full px-3.5 py-2.5 rounded-xl border border-slate-200 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1.5">{t('regionLocation')}</label>
            <input
              type="text"
              value={form.location}
              onChange={(e) => setForm({ ...form, location: e.target.value })}
              className="w-full px-3.5 py-2.5 rounded-xl border border-slate-200 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1.5">{t('esp32DeviceId')}</label>
            <input
              type="text"
              value={form.esp32_device_id}
              onChange={(e) => setForm({ ...form, esp32_device_id: e.target.value })}
              className="w-full px-3.5 py-2.5 rounded-xl border border-slate-200 text-sm font-mono"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1.5">{t('defaultArea')}</label>
            <input
              type="number"
              step="any"
              value={form.default_area_ha}
              onChange={(e) => setForm({ ...form, default_area_ha: e.target.value })}
              className="w-full px-3.5 py-2.5 rounded-xl border border-slate-200 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1.5">{t('rainThreshold')}</label>
            <input
              type="number"
              min="10"
              max="300"
              value={form.heavy_rain_threshold_mm}
              onChange={(e) => setForm({ ...form, heavy_rain_threshold_mm: e.target.value })}
              className="w-full px-3.5 py-2.5 rounded-xl border border-slate-200 text-sm"
            />
          </div>
        </div>

        <label className="flex items-center gap-2.5 text-xs text-slate-700 pt-1">
          <input
            type="checkbox"
            checked={form.auto_safety_caps}
            onChange={(e) => setForm({ ...form, auto_safety_caps: e.target.checked })}
            className="rounded border-slate-300 text-emerald-600"
          />
          <span>{t('autoSafetyCaps')}</span>
        </label>

        <button
          type="submit"
          disabled={saving}
          className="px-5 py-2.5 rounded-xl bg-emerald-700 hover:bg-emerald-800 text-white text-sm font-semibold inline-flex items-center gap-2"
        >
          <Save className="w-4 h-4" />
          <span>{saving ? t('saving') : t('savePrefs')}</span>
        </button>
      </form>

      <div className="bg-white rounded-2xl border border-slate-200/80 p-6 flex flex-wrap items-center justify-between gap-4">
        <div>
          <h3 className="font-display font-bold text-sm text-slate-900">
            {t('onboardingSectionTitle')}
          </h3>
          <p className="text-xs text-slate-600 mt-0.5">{t('onboardingSectionDesc')}</p>
        </div>
        <button
          type="button"
          onClick={() => window.dispatchEvent(new CustomEvent('agrosense-replay-onboarding'))}
          className="px-4 py-2.5 rounded-xl bg-emerald-50 hover:bg-emerald-100 border border-emerald-200 text-emerald-800 text-xs font-semibold inline-flex items-center gap-2"
        >
          <HelpCircle className="w-4 h-4" />
          <span>{t('replayTourLabel')}</span>
        </button>
      </div>
    </div>
  );
}
