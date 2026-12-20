import { useEffect, useState } from 'react';
import { BrainCircuit, CheckCircle2, Database, RefreshCw, Sparkles, Sprout } from 'lucide-react';
import { aiService } from '../services/aiService';
import { useLanguage } from '../context/LanguageContext';
import Loading from '../components/Loading';

export default function AIAnalysis() {
  const { t } = useLanguage();
  const [info, setInfo] = useState(null);
  const [loading, setLoading] = useState(true);
  const [retraining, setRetraining] = useState(false);
  const [retrainMessage, setRetrainMessage] = useState('');
  const [retrainError, setRetrainError] = useState('');

  const loadInfo = async () => {
    try {
      const data = await aiService.getModelInfo();
      setInfo(data);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadInfo();
  }, []);

  const handleRetrain = async () => {
    setRetraining(true);
    setRetrainMessage('');
    setRetrainError('');
    try {
      const res = await aiService.retrainModel();
      setInfo(res.metrics);
      setRetrainMessage(
        `Retrained Fertilizer Classifier on ${res.metrics.dataset_rows} rows (including ${res.metrics.feedback_rows_included} farmer feedback records).`
      );
    } catch (err) {
      setRetrainError(err.response?.data?.detail || 'Permission denied: Agri Officer or Admin role required.');
    } finally {
      setRetraining(false);
    }
  };

  if (loading) return <Loading />;

  const rf = info?.rf_metrics || {};
  const lr = info?.baseline_lr_metrics || {};
  const perClass = info?.per_class || [];
  const importances = info?.feature_importances || [];

  const cropModel = info?.crop_model || null;
  const cropRf = cropModel?.rf_metrics || {};
  const cropLr = cropModel?.baseline_lr_metrics || {};

  return (
    <div className="space-y-6">
      <div className="bg-white rounded-2xl border border-slate-200/80 p-6 flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-start gap-3.5">
          <div className="w-12 h-12 rounded-2xl bg-emerald-50 border border-emerald-200 flex items-center justify-center text-emerald-700 shrink-0">
            <BrainCircuit className="w-6 h-6" />
          </div>
          <div>
            <h2 className="font-display font-bold text-lg text-slate-900">
              {t('dualEngineTitle')}
            </h2>
            <p className="text-xs text-slate-500 mt-0.5">
              Model 1: <code className="font-mono text-emerald-700">{info?.dataset_source}</code> ({info?.dataset_rows} rows) &middot;
              Model 2: <code className="font-mono text-sky-700">{cropModel?.dataset_source}</code> ({cropModel?.dataset_rows} rows)
            </p>
          </div>
        </div>

        <button
          type="button"
          onClick={handleRetrain}
          disabled={retraining}
          className="px-4 py-2.5 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-semibold inline-flex items-center gap-2 transition-colors disabled:opacity-60"
        >
          <RefreshCw className={`w-4 h-4 ${retraining ? 'animate-spin' : ''}`} />
          <span>{retraining ? t('retraining') : t('retrainBtn')}</span>
        </button>
      </div>

      {retrainError && (
        <div className="p-4 rounded-2xl bg-rose-50 border border-rose-200 text-xs font-medium text-rose-800">
          {retrainError}
        </div>
      )}

      {retrainMessage && (
        <div className="p-4 rounded-2xl bg-emerald-50 border border-emerald-200 text-xs font-medium text-emerald-800 flex items-center gap-2">
          <CheckCircle2 className="w-4 h-4 text-emerald-600 shrink-0" />
          <span>{retrainMessage}</span>
        </div>
      )}

      <div>
        <h3 className="font-display font-bold text-sm text-slate-700 mb-3 px-1">
          {t('model1Title')} ({info?.dataset_rows} rows)
        </h3>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <div className="bg-white rounded-2xl border border-slate-200/80 p-5">
            <p className="text-xs font-semibold text-slate-500 uppercase">{t('holdOutAcc')}</p>
            <p className="text-3xl font-display font-bold text-emerald-600 mt-1">{rf.accuracy}%</p>
            <p className="text-xs text-slate-500 mt-1">Baseline LR: {lr.accuracy}%</p>
          </div>
          <div className="bg-white rounded-2xl border border-slate-200/80 p-5">
            <p className="text-xs font-semibold text-slate-500 uppercase">{t('weightedF1')}</p>
            <p className="text-3xl font-display font-bold text-slate-900 mt-1">{rf.f1_weighted}%</p>
            <p className="text-xs text-slate-500 mt-1">Baseline LR: {lr.f1_weighted}%</p>
          </div>
          <div className="bg-white rounded-2xl border border-slate-200/80 p-5">
            <p className="text-xs font-semibold text-slate-500 uppercase">{t('cv5Acc')}</p>
            <p className="text-3xl font-display font-bold text-sky-600 mt-1">{rf.cv5_accuracy_mean}%</p>
            <p className="text-xs text-slate-500 mt-1">&plusmn; {rf.cv5_accuracy_std}%</p>
          </div>
          <div className="bg-white rounded-2xl border border-slate-200/80 p-5">
            <p className="text-xs font-semibold text-slate-500 uppercase">{t('fertClasses')}</p>
            <p className="text-3xl font-display font-bold text-violet-600 mt-1">{(info?.classes || []).length}</p>
            <p className="text-xs text-slate-500 mt-1 truncate">{(info?.classes || []).join(', ')}</p>
          </div>
        </div>
      </div>

      {cropModel && (
        <div>
          <h3 className="font-display font-bold text-sm text-slate-700 mb-3 px-1">
            {t('model2Title')} ({cropModel.dataset_rows} rows · {cropModel.classes?.length})
          </h3>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            <div className="bg-white rounded-2xl border border-slate-200/80 p-5">
              <p className="text-xs font-semibold text-slate-500 uppercase">{t('holdOutAcc')}</p>
              <p className="text-3xl font-display font-bold text-emerald-600 mt-1">{cropRf.accuracy}%</p>
              <p className="text-xs text-slate-500 mt-1">Baseline LR: {cropLr.accuracy}%</p>
            </div>
            <div className="bg-white rounded-2xl border border-slate-200/80 p-5">
              <p className="text-xs font-semibold text-slate-500 uppercase">{t('weightedF1')}</p>
              <p className="text-3xl font-display font-bold text-slate-900 mt-1">{cropRf.f1_weighted}%</p>
              <p className="text-xs text-slate-500 mt-1">{cropModel.train_rows} train / {cropModel.test_rows} test</p>
            </div>
            <div className="bg-white rounded-2xl border border-slate-200/80 p-5">
              <p className="text-xs font-semibold text-slate-500 uppercase">{t('cv5Acc')}</p>
              <p className="text-3xl font-display font-bold text-sky-600 mt-1">{cropRf.cv5_accuracy_mean}%</p>
              <p className="text-xs text-slate-500 mt-1">&plusmn; {cropRf.cv5_accuracy_std}%</p>
            </div>
            <div className="bg-white rounded-2xl border border-slate-200/80 p-5">
              <p className="text-xs font-semibold text-slate-500 uppercase">{t('supportedCrops')}</p>
              <p className="text-3xl font-display font-bold text-amber-600 mt-1">{cropModel.classes?.length}</p>
              <p className="text-xs text-slate-500 mt-1 truncate">{cropModel.classes?.slice(0, 6).join(', ')}...</p>
            </div>
          </div>
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-white rounded-2xl border border-slate-200/80 p-5">
          <div className="flex items-center gap-2 mb-4">
            <Database className="w-4.5 h-4.5 text-emerald-600" />
            <h3 className="font-display font-bold text-base text-slate-900">
              {t('fertClasses')} &amp; {t('holdOutAcc')}
            </h3>
          </div>
          <div className="space-y-2.5">
            {perClass.map((item) => (
              <div
                key={item.fertilizer}
                className="p-3.5 rounded-xl bg-slate-50 border border-slate-200/70 flex items-center justify-between"
              >
                <div>
                  <p className="font-display font-bold text-sm text-slate-900">{item.fertilizer}</p>
                  <p className="text-xs text-slate-500">{item.samples} samples</p>
                </div>
                <span className="text-base font-display font-bold text-emerald-600">
                  {item.test_accuracy}%
                </span>
              </div>
            ))}
          </div>
        </div>

        <div className="space-y-6">
          <div className="bg-white rounded-2xl border border-slate-200/80 p-5">
            <div className="flex items-center gap-2 mb-4">
              <Sparkles className="w-4.5 h-4.5 text-emerald-600" />
              <h3 className="font-display font-bold text-base text-slate-900">
                Fertilizer Model Feature Importances (%)
              </h3>
            </div>
            <div className="space-y-3">
              {importances.map((item) => (
                <div key={item.feature}>
                  <div className="flex items-center justify-between text-xs mb-1">
                    <span className="font-medium text-slate-700">{item.feature}</span>
                    <span className="font-mono font-semibold text-slate-900">{item.importance}%</span>
                  </div>
                  <div className="h-2.5 rounded-full bg-slate-100 overflow-hidden">
                    <div
                      className="h-full rounded-full bg-gradient-to-r from-emerald-500 to-teal-500"
                      style={{ width: `${Math.min(100, Math.max(2, item.importance))}%` }}
                    />
                  </div>
                </div>
              ))}
            </div>
          </div>

          {cropModel?.feature_importances && (
            <div className="bg-white rounded-2xl border border-slate-200/80 p-5">
              <div className="flex items-center gap-2 mb-4">
                <Sprout className="w-4.5 h-4.5 text-sky-600" />
                <h3 className="font-display font-bold text-base text-slate-900">
                  Crop Advisor Feature Importances (%)
                </h3>
              </div>
              <div className="space-y-3">
                {cropModel.feature_importances.map((item) => (
                  <div key={item.feature}>
                    <div className="flex items-center justify-between text-xs mb-1">
                      <span className="font-medium text-slate-700">{item.feature}</span>
                      <span className="font-mono font-semibold text-slate-900">{item.importance}%</span>
                    </div>
                    <div className="h-2.5 rounded-full bg-slate-100 overflow-hidden">
                      <div
                        className="h-full rounded-full bg-gradient-to-r from-sky-500 to-indigo-500"
                        style={{ width: `${Math.min(100, Math.max(2, item.importance))}%` }}
                      />
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
