import { useState } from 'react';
import { ExternalLink, Globe, Landmark, Leaf, ShieldCheck, Wallet } from 'lucide-react';
import { useLanguage } from '../context/LanguageContext';

const SCHEME_ITEMS = [
  {
    id: 'fert_dept',
    href: 'https://www.fert.gov.in/',
    domain: 'fert.gov.in',
    titleKey: 'scheme_fert_dept',
    descKey: 'scheme_fert_dept_desc',
    category: 'fertilizer',
    scopeKey: 'scopeCentral',
    icon: Landmark,
  },
  {
    id: 'fert_subsidy',
    href: 'https://www.fert.gov.in/en/department/our-wings/fertilizer-subsidy',
    domain: 'fert.gov.in',
    titleKey: 'scheme_fert_subsidy',
    descKey: 'scheme_fert_subsidy_desc',
    category: 'fertilizer',
    scopeKey: 'scopeCentral',
    icon: Wallet,
  },
  {
    id: 'pkvy',
    href: 'https://www.myscheme.gov.in/schemes/pkvy',
    domain: 'myscheme.gov.in',
    titleKey: 'scheme_pkvy',
    descKey: 'scheme_pkvy_desc',
    category: 'fertilizer',
    scopeKey: 'scopeCentral',
    icon: Leaf,
  },
  {
    id: 'mda',
    href: 'https://www.fert.gov.in/en/offerings/schemes-services/market-development-assistance',
    domain: 'fert.gov.in',
    titleKey: 'scheme_mda',
    descKey: 'scheme_mda_desc',
    category: 'fertilizer',
    scopeKey: 'scopeCentral',
    icon: Leaf,
  },
  {
    id: 'gobardhan',
    href: 'https://gobardhan.sbm.gov.in/',
    domain: 'gobardhan.sbm.gov.in',
    titleKey: 'scheme_gobardhan',
    descKey: 'scheme_gobardhan_desc',
    category: 'fertilizer',
    scopeKey: 'scopeCentral',
    icon: Leaf,
  },
  {
    id: 'pmkisan',
    href: 'https://pmkisan.gov.in/',
    domain: 'pmkisan.gov.in',
    titleKey: 'scheme_pmkisan',
    descKey: 'scheme_pmkisan_desc',
    category: 'support',
    scopeKey: 'scopeCentral',
    icon: Wallet,
  },
  {
    id: 'annadata',
    href: 'https://annadathasukhibhava.ap.gov.in/index.html',
    domain: 'annadathasukhibhava.ap.gov.in',
    titleKey: 'scheme_annadata',
    descKey: 'scheme_annadata_desc',
    category: 'support',
    scopeKey: 'scopeAP',
    icon: Wallet,
  },
  {
    id: 'pmfby',
    href: 'https://pmfby.gov.in/',
    domain: 'pmfby.gov.in',
    titleKey: 'scheme_pmfby',
    descKey: 'scheme_pmfby_desc',
    category: 'insurance',
    scopeKey: 'scopeCentral',
    icon: ShieldCheck,
  },
  {
    id: 'ecrop',
    href: 'https://karshak.ap.gov.in/ecrop/',
    domain: 'karshak.ap.gov.in',
    titleKey: 'scheme_ecrop',
    descKey: 'scheme_ecrop_desc',
    category: 'insurance',
    scopeKey: 'scopeAP',
    icon: ShieldCheck,
  },
];

const CATEGORIES = [
  { key: 'all', labelKey: 'schemeCatAll' },
  { key: 'fertilizer', labelKey: 'schemeCatFertilizer' },
  { key: 'support', labelKey: 'schemeCatSupport' },
  { key: 'insurance', labelKey: 'schemeCatInsurance' },
];

const CATEGORY_BADGE = {
  fertilizer: 'bg-emerald-50 text-emerald-800 border-emerald-200',
  support: 'bg-sky-50 text-sky-800 border-sky-200',
  insurance: 'bg-amber-50 text-amber-800 border-amber-200',
};

export default function GovernmentSchemes() {
  const { t } = useLanguage();
  const [activeCategory, setActiveCategory] = useState('all');

  const filtered =
    activeCategory === 'all'
      ? SCHEME_ITEMS
      : SCHEME_ITEMS.filter((item) => item.category === activeCategory);

  return (
    <div className="space-y-6">
      <div className="bg-white rounded-2xl border border-slate-200/80 p-5 shadow-xs flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div className="flex items-start gap-3">
          <div className="p-2.5 rounded-xl bg-emerald-50 border border-emerald-200 text-emerald-700 shrink-0">
            <Landmark className="w-5 h-5" />
          </div>
          <div>
            <h2 className="font-display font-bold text-lg text-slate-900">
              {t('govSchemesHeading')}
            </h2>
            <p className="text-xs sm:text-sm text-slate-600 mt-0.5">
              {t('sub_schemes')}
            </p>
          </div>
        </div>

        <div className="flex flex-wrap gap-2">
          {CATEGORIES.map(({ key, labelKey }) => (
            <button
              key={key}
              type="button"
              onClick={() => setActiveCategory(key)}
              className={`px-3.5 py-1.5 rounded-xl text-xs font-semibold border transition-colors ${
                activeCategory === key
                  ? 'bg-emerald-700 text-white border-emerald-700 shadow-xs'
                  : 'bg-slate-50 text-slate-700 border-slate-200 hover:bg-emerald-50 hover:border-emerald-200 hover:text-emerald-800'
              }`}
            >
              {t(labelKey)}
            </button>
          ))}
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
        {filtered.map((item) => {
          const Icon = item.icon;
          const catLabelKey =
            item.category === 'fertilizer'
              ? 'schemeCatFertilizer'
              : item.category === 'support'
              ? 'schemeCatSupport'
              : 'schemeCatInsurance';

          return (
            <article
              key={item.id}
              className="bg-white rounded-2xl border border-slate-200/80 p-5 shadow-xs hover:shadow-md hover:border-emerald-300/80 transition-all flex flex-col justify-between gap-4"
            >
              <div className="space-y-3">
                <div className="flex items-start justify-between gap-3">
                  <div className="p-2.5 rounded-xl bg-emerald-50 text-emerald-700 border border-emerald-100 shrink-0">
                    <Icon className="w-5 h-5" />
                  </div>
                  <div className="flex flex-wrap justify-end gap-1.5">
                    <span
                      className={`px-2 py-0.5 rounded-full text-[10px] font-semibold border ${
                        CATEGORY_BADGE[item.category]
                      }`}
                    >
                      {t(catLabelKey)}
                    </span>
                    <span className="px-2 py-0.5 rounded-full text-[10px] font-semibold border bg-slate-50 text-slate-700 border-slate-200">
                      {t(item.scopeKey)}
                    </span>
                  </div>
                </div>

                <div>
                  <h3 className="font-display font-bold text-base text-slate-900 leading-snug">
                    {t(item.titleKey)}
                  </h3>
                  <p className="text-xs text-slate-600 leading-relaxed mt-1.5">
                    {t(item.descKey)}
                  </p>
                </div>
              </div>

              <div className="pt-3 border-t border-slate-100 space-y-2.5">
                <div className="flex items-center gap-1.5 text-[11px] text-slate-500 min-w-0">
                  <Globe className="w-3.5 h-3.5 shrink-0 text-slate-400" />
                  <span className="truncate">{item.domain}</span>
                </div>
                <a
                  href={item.href}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="w-full px-4 py-2 rounded-xl bg-emerald-700 hover:bg-emerald-800 text-white text-xs font-semibold inline-flex items-center justify-center gap-2 transition-colors"
                >
                  <span>{t('openPortalBtn')}</span>
                  <ExternalLink className="w-3.5 h-3.5 shrink-0" />
                </a>
              </div>
            </article>
          );
        })}
      </div>
    </div>
  );
}
