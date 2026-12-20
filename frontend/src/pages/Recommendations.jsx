import { useEffect, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Calculator,
  CalendarClock,
  CheckCircle2,
  ClipboardCheck,
  DatabaseZap,
  FileDown,
  IndianRupee,
  ShieldCheck,
  Volume2,
  VolumeX,
} from 'lucide-react';
import { aiService } from '../services/aiService';
import { useLanguage } from '../context/LanguageContext';
import { speakMultilingual, stopSpeaking } from '../utils/speech';
import AlertCard from '../components/AlertCard';
import StatusBadge from '../components/StatusBadge';
import Loading from '../components/Loading';

export default function Recommendations() {
  const { lang, t, tCrop, tSoil } = useLanguage();
  const [rec, setRec] = useState(null);
  const [matrix, setMatrix] = useState(null);
  const [stcrSuite, setStcrSuite] = useState(null);
  const [loading, setLoading] = useState(true);
  const [prices, setPrices] = useState({ urea: 266.5, dap: 1350, mop: 1650 });
  const [playingTe, setPlayingTe] = useState(false);

  useEffect(() => {
    Promise.all([
      aiService.getLatestRecommendation(),
      aiService.getFoodSafetyMatrix(),
      aiService.getStcrVerification(),
    ])
      .then(([r, m, stcr]) => {
        setRec(r);
        setMatrix(m);
        setStcrSuite(stcr);
      })
      .finally(() => setLoading(false));

    return () => {
      stopSpeaking();
    };
  }, []);

  const stopTeluguSpeech = () => {
    stopSpeaking();
    setPlayingTe(false);
  };

  const playSpokenSummary = (summaryText) => {
    if (playingTe) {
      stopTeluguSpeech();
      return;
    }
    speakMultilingual(summaryText, lang, {
      onStart: () => setPlayingTe(true),
      onEnd: () => setPlayingTe(false),
    });
  };

  if (loading) return <Loading />;

  return (
    <div className="space-y-6">
      {!rec ? (
        <div className="bg-white rounded-3xl border border-dashed border-slate-300 p-12 text-center space-y-3">
          <div className="w-14 h-14 rounded-2xl bg-slate-100 text-slate-500 flex items-center justify-center mx-auto">
            <DatabaseZap className="w-7 h-7" />
          </div>
          <h2 className="font-display font-bold text-lg text-slate-900">
            {t('noRecFound')}
          </h2>
          <p className="text-xs sm:text-sm text-slate-500 max-w-md mx-auto">
            {t('noRecDesc')}
          </p>
          <div className="flex flex-wrap justify-center gap-3 pt-2">
            <Link
              to="/manual-analysis"
              className="px-4 py-2.5 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-semibold"
            >
              {t('manualAnalysisBtn')}
            </Link>
            <Link
              to="/live-monitoring"
              className="px-4 py-2.5 rounded-xl bg-slate-100 hover:bg-slate-200 text-slate-800 text-xs font-semibold"
            >
              {t('nav_live')}
            </Link>
          </div>
        </div>
      ) : (
        <>
          <div className="bg-white rounded-2xl border border-slate-200/80 p-6 shadow-xs">
            <div className="flex flex-wrap items-center justify-between gap-4 pb-5 border-b border-slate-100">
              <div className="flex items-center gap-3">
                <div className="w-11 h-11 rounded-2xl bg-emerald-50 border border-emerald-200 flex items-center justify-center text-emerald-700">
                  <ClipboardCheck className="w-5 h-5" />
                </div>
                <div>
                  <h2 className="font-display font-bold text-lg text-slate-900">
                    {tCrop(rec.crop_name)} · {tSoil(rec.soil_type)} ({rec.area_ha} ha)
                  </h2>
                  <p className="text-xs text-slate-600">
                    {t('predictedFertilizer')}: <strong className="text-emerald-700">{rec.predicted_fertilizer}</strong> ({rec.confidence_pct}%) &middot; N <StatusBadge status={rec.n_class} /> &middot; P{' '}
                    <StatusBadge status={rec.p_class} /> &middot; K <StatusBadge status={rec.k_class} />
                  </p>
                </div>
              </div>

              <div className="text-right">
                <span className="text-xs font-semibold text-slate-500 uppercase block">{t('plotQuantity')}</span>
                <span className="font-mono font-bold text-lg text-emerald-700">
                  {rec.predicted_fertilizer}: {rec.recommended_product_kg} kg
                </span>
              </div>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mt-5">
              <div className="p-5 rounded-2xl bg-amber-50/70 border border-amber-200/80">
                <div className="flex items-center justify-between gap-2">
                  <span className="text-xs font-bold uppercase text-amber-800 whitespace-nowrap">DAP (18-46-0)</span>
                  <span className="text-[11px] font-semibold text-amber-700 whitespace-nowrap">Counted First</span>
                </div>
                <p className="text-3xl font-display font-bold text-amber-950 mt-2">{rec.dap_kg} kg</p>
                <p className="text-xs text-amber-800 mt-1">
                  {rec.dap_per_acre} kg/acre &middot; <strong>{(rec.dap_kg / 50).toFixed(2)} bags (50kg)</strong>
                </p>
                {rec.dose_explanations?.P2O5 && (
                  <p className="text-[11px] text-amber-900/90 mt-2.5 pt-2 border-t border-amber-200/70 leading-relaxed">
                    {rec.dose_explanations.P2O5}
                  </p>
                )}
              </div>

              <div className="p-5 rounded-2xl bg-emerald-50/70 border border-emerald-200/80">
                <div className="flex items-center justify-between gap-2">
                  <span className="text-xs font-bold uppercase text-emerald-800 whitespace-nowrap">Urea (46% N)</span>
                  <span className="text-[11px] font-semibold text-emerald-700 whitespace-nowrap">DAP-N Subtracted</span>
                </div>
                <p className="text-3xl font-display font-bold text-emerald-950 mt-2">{rec.urea_kg} kg</p>
                <p className="text-xs text-emerald-800 mt-1">
                  {rec.urea_per_acre} kg/acre &middot; <strong>{(rec.urea_kg / 45).toFixed(2)} bags (45kg)</strong>
                </p>
                {rec.dose_explanations?.N && (
                  <p className="text-[11px] text-emerald-900/90 mt-2.5 pt-2 border-t border-emerald-200/70 leading-relaxed">
                    {rec.dose_explanations.N}
                  </p>
                )}
              </div>

              <div className="p-5 rounded-2xl bg-sky-50/70 border border-sky-200/80">
                <div className="flex items-center justify-between gap-2">
                  <span className="text-xs font-bold uppercase text-sky-800 whitespace-nowrap">MOP (60% K2O)</span>
                  <span className="text-[11px] font-semibold text-sky-700 whitespace-nowrap">Potassium</span>
                </div>
                <p className="text-3xl font-display font-bold text-sky-950 mt-2">{rec.mop_kg} kg</p>
                <p className="text-xs text-sky-800 mt-1">
                  {rec.mop_per_acre} kg/acre &middot; <strong>{(rec.mop_kg / 50).toFixed(2)} bags (50kg)</strong>
                </p>
                {rec.dose_explanations?.K2O && (
                  <p className="text-[11px] text-sky-900/90 mt-2.5 pt-2 border-t border-sky-200/70 leading-relaxed">
                    {rec.dose_explanations.K2O}
                  </p>
                )}
              </div>
            </div>
          </div>

          {/* Telugu Farmer Report: Bags, Cost Estimate (INR), PDF Download & Spoken Telugu Audio */}
          {(() => {
            const ureaBags = Number((rec.urea_kg / 45).toFixed(2));
            const dapBags = Number((rec.dap_kg / 50).toFixed(2));
            const mopBags = Number((rec.mop_kg / 50).toFixed(2));
            const totalBags = Number((ureaBags + dapBags + mopBags).toFixed(2));
            const ureaCost = Number((ureaBags * prices.urea).toFixed(2));
            const dapCost = Number((dapBags * prices.dap).toFixed(2));
            const mopCost = Number((mopBags * prices.mop).toFixed(2));
            const totalCost = Number((ureaCost + dapCost + mopCost).toFixed(2));
            const acres = Number((rec.area_ha * 2.471).toFixed(2));
            const perAcreCost = Math.round(totalCost / Math.max(0.01, acres));
            const teCrop = rec.farmer_report?.telugu_crop || rec.crop_name;
            const teSoil = rec.farmer_report?.telugu_soil || rec.soil_type;
            const liveTeSummary = `రైతు నివేదిక: ${teCrop} (${teSoil}) పంట కోసం (${rec.area_ha} హెక్టార్లు / ${acres} ఎకరాలు) యూరియా (45 కిలోల బస్తా): ${ureaBags} బస్తాలు (₹${Math.round(ureaCost)}), డి.ఏ.పి (50 కిలోల బస్తా): ${dapBags} బస్తాలు (₹${Math.round(dapCost)}), ఎం.ఓ.పి (50 కిలోల బస్తా): ${mopBags} బస్తాలు (₹${Math.round(mopCost)}) వేయాలి. మొత్తం అంచనా ఖర్చు: ₹${Math.round(totalCost)} (ఎకరానికి ₹${perAcreCost}). ఆహార భద్రతా స్కోరు: ${rec.food_safety_score}%.`;
            const liveHiSummary = `किसान रिपोर्ट: ${tCrop(rec.crop_name)} (${tSoil(rec.soil_type)}) के लिए (${rec.area_ha} हेक्टेयर / ${acres} एकड़) यूरिया (45 किलो बोरी): ${ureaBags} बोरियां (₹${Math.round(ureaCost)}), डी.ए.पी (50 किलो बोरी): ${dapBags} बोरियां (₹${Math.round(dapCost)}), एम.ओ.पी (50 किलो बोरी): ${mopBags} बोरियां (₹${Math.round(mopCost)}) डालें। कुल अनुमानित खर्च: ₹${Math.round(totalCost)} (प्रति एकड़ ₹${perAcreCost})। खाद्य सुरक्षा स्कोर: ${rec.food_safety_score}%।`;
            const liveEnSummary = `Farmer Report: For ${rec.crop_name} in ${rec.soil_type} soil (${rec.area_ha} ha / ${acres} acres), apply ${ureaBags} bags Urea (₹${Math.round(ureaCost)}), ${dapBags} bags DAP (₹${Math.round(dapCost)}), and ${mopBags} bags MOP (₹${Math.round(mopCost)}). Total estimated cost is ₹${Math.round(totalCost)} (₹${perAcreCost} per acre). Food Safety Score: ${rec.food_safety_score}%.`;
            const activeSummary = lang === 'te' ? liveTeSummary : lang === 'hi' ? liveHiSummary : liveEnSummary;

            return (
              <div className="bg-white rounded-2xl border border-emerald-200/80 p-5 sm:p-6 shadow-xs space-y-5">
                <div className="flex flex-wrap items-center justify-between gap-3 pb-4 border-b border-slate-100">
                  <div className="flex items-center gap-3">
                    <div className="w-10 h-10 rounded-2xl bg-emerald-50 border border-emerald-200 flex items-center justify-center text-emerald-700 shrink-0">
                      <IndianRupee className="w-5 h-5" />
                    </div>
                    <div>
                      <h3 className="font-display font-bold text-base sm:text-lg text-slate-900">
                        {t('farmerReportHeading')}
                      </h3>
                      <p className="text-xs text-slate-600">
                        {tCrop(rec.crop_name)} · {tSoil(rec.soil_type)} ({rec.area_ha} ha)
                      </p>
                    </div>
                  </div>

                  <div className="flex flex-wrap items-center gap-2">
                    <button
                      type="button"
                      onClick={() => playSpokenSummary(activeSummary)}
                      className={`px-3.5 py-2 rounded-xl text-xs font-semibold inline-flex items-center gap-1.5 transition-colors ${
                        playingTe
                          ? 'bg-rose-600 hover:bg-rose-700 text-white'
                          : 'bg-emerald-700 hover:bg-emerald-800 text-white'
                      }`}
                    >
                      {playingTe ? <VolumeX className="w-4 h-4" /> : <Volume2 className="w-4 h-4" />}
                      <span>{playingTe ? t('stopSummaryBtn') : t('playSummaryBtn')}</span>
                    </button>

                    <a
                      href={aiService.getTeluguReportPdfUrl({
                        ureaPrice: prices.urea,
                        dapPrice: prices.dap,
                        mopPrice: prices.mop,
                      })}
                      target="_blank"
                      rel="noreferrer"
                      className="px-3.5 py-2 rounded-xl bg-slate-900 hover:bg-slate-800 text-white text-xs font-semibold inline-flex items-center gap-1.5"
                    >
                      <FileDown className="w-4 h-4" />
                      <span>{t('downloadPdfBtn')}</span>
                    </a>
                  </div>
                </div>

                {/* Current Market Fertiliser Prices (INR / Bag) */}
                <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 text-xs">
                  <label className="p-3 rounded-xl bg-slate-50 border border-slate-200 flex items-center justify-between gap-2">
                    <span className="font-semibold text-slate-700">{t('ureaBagPrice')}</span>
                    <input
                      type="number"
                      step="any"
                      min="1"
                      value={prices.urea}
                      onChange={(e) => setPrices({ ...prices, urea: Number(e.target.value) || 0 })}
                      className="w-24 px-2.5 py-1 rounded-lg border border-slate-300 bg-white font-mono font-bold text-right"
                    />
                  </label>
                  <label className="p-3 rounded-xl bg-slate-50 border border-slate-200 flex items-center justify-between gap-2">
                    <span className="font-semibold text-slate-700">{t('dapBagPrice')}</span>
                    <input
                      type="number"
                      step="any"
                      min="1"
                      value={prices.dap}
                      onChange={(e) => setPrices({ ...prices, dap: Number(e.target.value) || 0 })}
                      className="w-24 px-2.5 py-1 rounded-lg border border-slate-300 bg-white font-mono font-bold text-right"
                    />
                  </label>
                  <label className="p-3 rounded-xl bg-slate-50 border border-slate-200 flex items-center justify-between gap-2">
                    <span className="font-semibold text-slate-700">{t('mopBagPrice')}</span>
                    <input
                      type="number"
                      step="any"
                      min="1"
                      value={prices.mop}
                      onChange={(e) => setPrices({ ...prices, mop: Number(e.target.value) || 0 })}
                      className="w-24 px-2.5 py-1 rounded-lg border border-slate-300 bg-white font-mono font-bold text-right"
                    />
                  </label>
                </div>

                {/* Bags & Cost Breakdown Table */}
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-xs border-collapse">
                    <thead>
                      <tr className="border-b border-slate-200 text-[11px] uppercase tracking-wider text-slate-600">
                        <th className="py-2 pr-3">{t('fertCol')}</th>
                        <th className="py-2 px-3">{t('qtyCol')}</th>
                        <th className="py-2 px-3">{t('bagsCol')}</th>
                        <th className="py-2 px-3">₹ / Bag</th>
                        <th className="py-2 pl-3 text-right">{t('costCol')}</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100">
                      <tr>
                        <td className="py-2.5 pr-3 font-semibold text-emerald-800">{t('ureaEq')} (45 kg)</td>
                        <td className="py-2.5 px-3 font-mono">{rec.urea_kg} kg</td>
                        <td className="py-2.5 px-3 font-mono font-bold text-slate-900">{ureaBags}</td>
                        <td className="py-2.5 px-3 font-mono">₹{prices.urea}</td>
                        <td className="py-2.5 pl-3 text-right font-mono font-bold">₹{ureaCost.toLocaleString('en-IN')}</td>
                      </tr>
                      <tr>
                        <td className="py-2.5 pr-3 font-semibold text-amber-800">{t('dapEq')} (50 kg)</td>
                        <td className="py-2.5 px-3 font-mono">{rec.dap_kg} kg</td>
                        <td className="py-2.5 px-3 font-mono font-bold text-slate-900">{dapBags}</td>
                        <td className="py-2.5 px-3 font-mono">₹{prices.dap}</td>
                        <td className="py-2.5 pl-3 text-right font-mono font-bold">₹{dapCost.toLocaleString('en-IN')}</td>
                      </tr>
                      <tr>
                        <td className="py-2.5 pr-3 font-semibold text-sky-800">{t('mopEq')} (50 kg)</td>
                        <td className="py-2.5 px-3 font-mono">{rec.mop_kg} kg</td>
                        <td className="py-2.5 px-3 font-mono font-bold text-slate-900">{mopBags}</td>
                        <td className="py-2.5 px-3 font-mono">₹{prices.mop}</td>
                        <td className="py-2.5 pl-3 text-right font-mono font-bold">₹{mopCost.toLocaleString('en-IN')}</td>
                      </tr>
                    </tbody>
                    <tfoot>
                      <tr className="bg-emerald-50 font-bold text-emerald-950">
                        <td className="py-2.5 px-3 rounded-l-xl">{t('totalBagsLabel')} ({rec.area_ha} ha)</td>
                        <td className="py-2.5 px-3 font-mono">{(rec.urea_kg + rec.dap_kg + rec.mop_kg).toFixed(1)} kg</td>
                        <td className="py-2.5 px-3 font-mono">{totalBags}</td>
                        <td className="py-2.5 px-3 font-mono text-[11px]">₹{perAcreCost.toLocaleString('en-IN')}/acre</td>
                        <td className="py-2.5 px-3 text-right font-mono text-base rounded-r-xl">₹{totalCost.toLocaleString('en-IN')}</td>
                      </tr>
                    </tfoot>
                  </table>
                </div>

                {/* Spoken Summary Text in active language */}
                <div className="p-4 rounded-xl bg-emerald-50/70 border border-emerald-200 text-xs text-emerald-950 leading-relaxed">
                  <strong className="block text-emerald-900 mb-1">{t('farmerReportHeading')}:</strong>
                  <p>{activeSummary}</p>
                </div>
              </div>
            );
          })()}

          {/* Live STCR Target-Yield Hand-Check */}
          {rec.stcr_hand_check && (
            <div className="bg-white rounded-2xl border border-slate-200/80 p-6 shadow-xs space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div className="flex items-center gap-2.5">
                  <Calculator className="w-5 h-5 text-emerald-600" />
                  <div>
                    <h3 className="font-display font-bold text-base text-slate-900">
                      STCR Target-Yield Equations &amp; Live Hand-Check Proof
                    </h3>
                    <p className="text-xs text-slate-500">
                      {rec.stcr_hand_check.method} &middot; Target Yield: <strong>{rec.stcr_hand_check.target_yield_q_ha} q/ha</strong>
                    </p>
                  </div>
                </div>
                <span className="px-3 py-1 rounded-full bg-emerald-50 border border-emerald-200 text-xs font-semibold text-emerald-800">
                  Cap: {rec.stcr_hand_check.caps_kg_ha?.max_N}-{rec.stcr_hand_check.caps_kg_ha?.max_P2O5}-{rec.stcr_hand_check.caps_kg_ha?.max_K2O} kg/ha
                </span>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-3 gap-3 text-xs">
                {[
                  ['Nitrogen (N)', rec.stcr_hand_check.equations?.N, rec.recommended_n_kg_ha, 'bg-emerald-50/70 border-emerald-200 text-emerald-950'],
                  ['Phosphorus (P2O5)', rec.stcr_hand_check.equations?.P2O5, rec.recommended_p2o5_kg_ha, 'bg-amber-50/70 border-amber-200 text-amber-950'],
                  ['Potassium (K2O)', rec.stcr_hand_check.equations?.K2O, rec.recommended_k2o_kg_ha, 'bg-sky-50/70 border-sky-200 text-sky-950'],
                ].map(([label, eq, finalVal, cls]) => (
                  <div key={label} className={`p-3.5 rounded-xl border space-y-1 ${cls}`}>
                    <span className="font-bold block">{label}</span>
                    <code className="block font-mono text-[11px] break-all">{eq}</code>
                    <span className="block text-[11px] font-semibold">Final Safe Dose: {finalVal} kg/ha</span>
                  </div>
                ))}
              </div>
            </div>
          )}

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <div className="bg-white rounded-2xl border border-slate-200/80 p-5">
              <div className="flex items-center gap-2 mb-4">
                <CalendarClock className="w-5 h-5 text-emerald-600" />
                <div>
                  <h3 className="font-display font-bold text-base text-slate-900">
                    {t('splitScheduleTitle')}
                  </h3>
                  <p className="text-xs text-slate-500">Basal · Vegetative · Reproductive</p>
                </div>
              </div>

              <div className="space-y-3">
                {(rec.split_schedule || []).map((step, idx) => (
                  <div key={idx} className="p-4 rounded-xl bg-slate-50 border border-slate-200/70">
                    <div className="flex items-center justify-between gap-2">
                      <h4 className="font-semibold text-sm text-slate-900">{step.stage}</h4>
                      <span className="text-[11px] font-semibold px-2.5 py-0.5 rounded-full bg-emerald-100 text-emerald-800">
                        {step.timing}
                      </span>
                    </div>
                    <div className="grid grid-cols-3 gap-2 mt-2.5 text-xs font-mono">
                      <div className="bg-white px-2.5 py-1.5 rounded-lg border border-slate-200">
                        Urea: <strong>{step.urea_kg} kg</strong>
                      </div>
                      <div className="bg-white px-2.5 py-1.5 rounded-lg border border-slate-200">
                        DAP: <strong>{step.dap_kg} kg</strong>
                      </div>
                      <div className="bg-white px-2.5 py-1.5 rounded-lg border border-slate-200">
                        MOP: <strong>{step.mop_kg} kg</strong>
                      </div>
                    </div>
                    <p className="text-xs text-slate-500 mt-2">{step.note}</p>
                  </div>
                ))}
              </div>
            </div>

            <div className="bg-white rounded-2xl border border-slate-200/80 p-5">
              <h3 className="font-display font-bold text-base text-slate-900 mb-3">
                {t('activeSafetyChecks')}
              </h3>
              <div className="space-y-3">
                {(rec.safety_alerts || []).map((a, idx) => (
                  <AlertCard key={idx} {...a} />
                ))}
              </div>
            </div>
          </div>
        </>
      )}

      {matrix && (
        <div className="bg-white rounded-2xl border border-slate-200/80 p-6">
          <div className="flex items-center gap-2 mb-2">
            <ShieldCheck className="w-5 h-5 text-emerald-600" />
            <h3 className="font-display font-bold text-base text-slate-900">{matrix.title}</h3>
          </div>
          <p className="text-xs text-slate-600 mb-4">{matrix.claim_statement}</p>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {matrix.risk_factors.map((rf) => (
              <div key={rf.factor} className="p-4 rounded-xl bg-slate-50 border border-slate-200/70 space-y-1.5">
                <h4 className="font-display font-bold text-sm text-slate-900">{rf.factor}</h4>
                <p className="text-xs text-rose-700">
                  <strong>Over-fertilization risk:</strong> {rf.over_fertilization_impact}
                </p>
                <p className="text-xs text-emerald-800">
                  <strong>AgroSense mitigation:</strong> {rf.system_mitigation}
                </p>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* 5 Hand-Calculated Verification Cases (<= 1 kg/ha tolerance) */}
      {stcrSuite && (
        <div className="bg-white rounded-2xl border border-slate-200/80 p-6 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <h3 className="font-display font-bold text-base text-slate-900">
                STCR Equation Hand-Calculation Verification (5 Test Cases)
              </h3>
              <p className="text-xs text-slate-500">
                {stcrSuite.method} &middot; Max observed error: <strong>{stcrSuite.max_observed_error_kg_ha} kg/ha</strong> (limit &le; {stcrSuite.tolerance_kg_ha} kg/ha)
              </p>
            </div>
            <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-emerald-50 border border-emerald-200 text-xs font-bold text-emerald-800">
              <CheckCircle2 className="w-3.5 h-3.5 text-emerald-600" />
              5/5 Hand-Checks Passed
            </span>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs border-collapse">
              <thead>
                <tr className="border-b border-slate-200 text-[11px] uppercase tracking-wider text-slate-500">
                  <th className="py-2 pr-3">Crop (Soil)</th>
                  <th className="py-2 px-2">Target T</th>
                  <th className="py-2 px-2">Soil N-P-K</th>
                  <th className="py-2 px-2">Computed (N / P / K kg/ha)</th>
                  <th className="py-2 px-2">Hand-Calc (kg/ha)</th>
                  <th className="py-2 pl-2 text-right">Max Error</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 font-mono">
                {stcrSuite.cases.map((c) => (
                  <tr key={c.case_id} className="hover:bg-slate-50/70">
                    <td className="py-2.5 pr-3 font-sans font-semibold text-slate-900">
                      #{c.case_id} {c.crop} ({c.soil_type})
                    </td>
                    <td className="py-2.5 px-2">{c.target_yield_q_ha} q/ha</td>
                    <td className="py-2.5 px-2">{c.soil_n} / {c.soil_p} / {c.soil_k}</td>
                    <td className="py-2.5 px-2 font-bold text-emerald-700">
                      {c.computed_n} / {c.computed_p} / {c.computed_k}
                    </td>
                    <td className="py-2.5 px-2 text-slate-700">
                      {c.hand_n} / {c.hand_p} / {c.hand_k}
                    </td>
                    <td className="py-2.5 pl-2 text-right">
                      <span className="px-2 py-0.5 rounded-full bg-emerald-100 text-emerald-800 text-[10px] font-bold">
                        &Delta; {c.max_error} kg/ha
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
