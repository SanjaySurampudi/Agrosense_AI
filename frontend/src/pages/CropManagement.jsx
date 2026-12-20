import { useEffect, useState } from 'react';
import { Plus, Sprout, Trash2 } from 'lucide-react';
import { cropService } from '../services/cropService';
import { useLanguage } from '../context/LanguageContext';
import StatusBadge from '../components/StatusBadge';
import Loading from '../components/Loading';

const cropImageMap = {
  paddy: '/images/crop-rice.png',
  rice: '/images/crop-rice.png',
  wheat: '/images/crop-wheat.png',
  tomato: '/images/crop-tomato.png',
};

export default function CropManagement() {
  const { t } = useLanguage();
  const [crops, setCrops] = useState([]);
  const [loading, setLoading] = useState(true);
  const [showAdd, setShowAdd] = useState(false);
  const [error, setError] = useState('');
  const [form, setForm] = useState({
    name: '',
    category: 'Cereal',
    base_n: 100,
    base_p2o5: 50,
    base_k2o: 50,
    max_n: 140,
    max_p2o5: 75,
    max_k2o: 75,
    active_area_ha: 1.0,
    current_stage: 'Vegetative',
  });

  const fetchCrops = async () => {
    try {
      const data = await cropService.list();
      setCrops(data);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchCrops();
  }, []);

  const handleCreate = async (e) => {
    e.preventDefault();
    setError('');
    try {
      await cropService.create({
        ...form,
        base_n: Number(form.base_n),
        base_p2o5: Number(form.base_p2o5),
        base_k2o: Number(form.base_k2o),
        max_n: Number(form.max_n),
        max_p2o5: Number(form.max_p2o5),
        max_k2o: Number(form.max_k2o),
        active_area_ha: Number(form.active_area_ha),
      });
      setShowAdd(false);
      setForm({ ...form, name: '' });
      fetchCrops();
    } catch (err) {
      setError(err.response?.data?.detail || 'Could not create crop.');
    }
  };

  const handleStageUpdate = async (crop, current_stage) => {
    setError('');
    try {
      await cropService.update(crop.id, { current_stage });
      fetchCrops();
    } catch (err) {
      setError(err.response?.data?.detail || 'Permission denied: cannot update crop.');
    }
  };

  const handleDelete = async (id) => {
    setError('');
    try {
      await cropService.remove(id);
      fetchCrops();
    } catch (err) {
      setError(err.response?.data?.detail || 'Permission denied: only Admin can delete crops.');
    }
  };

  if (loading) return <Loading />;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="font-display font-bold text-lg text-slate-900">
            {t('cropReqTitle')} ({crops.length})
          </h2>
          <p className="text-xs text-slate-500">{t('sub_crops')}</p>
        </div>

        <button
          type="button"
          onClick={() => setShowAdd((v) => !v)}
          className="px-4 py-2.5 rounded-xl bg-emerald-700 hover:bg-emerald-800 text-white text-xs font-semibold inline-flex items-center gap-2"
        >
          <Plus className="w-4 h-4" />
          <span>{showAdd ? t('cancel') : t('addCustomCrop')}</span>
        </button>
      </div>

      {error && !showAdd && (
        <div className="p-3.5 rounded-xl bg-rose-50 border border-rose-200 text-xs font-semibold text-rose-700">
          {error}
        </div>
      )}

      {showAdd && (
        <form
          onSubmit={handleCreate}
          className="bg-white rounded-2xl border border-emerald-200 p-5 space-y-4 shadow-xs"
        >
          <h3 className="font-display font-bold text-sm text-slate-900">{t('addCustomCrop')}</h3>
          {error && <p className="text-xs text-rose-600 font-medium">{error}</p>}
          <div className="grid grid-cols-1 sm:grid-cols-3 lg:grid-cols-6 gap-3">
            <input
              type="text"
              required
              placeholder="Crop Name"
              value={form.name}
              onChange={(e) => setForm({ ...form, name: e.target.value })}
              className="px-3 py-2 rounded-xl border border-slate-200 text-xs"
            />
            <input
              type="text"
              placeholder="Category"
              value={form.category}
              onChange={(e) => setForm({ ...form, category: e.target.value })}
              className="px-3 py-2 rounded-xl border border-slate-200 text-xs"
            />
            <input
              type="number"
              required
              placeholder="Base N"
              value={form.base_n}
              onChange={(e) => setForm({ ...form, base_n: e.target.value })}
              className="px-3 py-2 rounded-xl border border-slate-200 text-xs"
            />
            <input
              type="number"
              required
              placeholder="Base P2O5"
              value={form.base_p2o5}
              onChange={(e) => setForm({ ...form, base_p2o5: e.target.value })}
              className="px-3 py-2 rounded-xl border border-slate-200 text-xs"
            />
            <input
              type="number"
              required
              placeholder="Base K2O"
              value={form.base_k2o}
              onChange={(e) => setForm({ ...form, base_k2o: e.target.value })}
              className="px-3 py-2 rounded-xl border border-slate-200 text-xs"
            />
            <button
              type="submit"
              className="px-4 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-semibold"
            >
              {t('saveCrop')}
            </button>
          </div>
        </form>
      )}

      <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-5">
        {crops.map((crop) => {
          const img = cropImageMap[crop.name.toLowerCase()];
          return (
            <div
              key={crop.id}
              className="bg-white rounded-2xl border border-slate-200/80 overflow-hidden shadow-xs flex flex-col justify-between"
            >
              <div>
                {img ? (
                  <div className="h-28 w-full bg-emerald-950 relative overflow-hidden">
                    <img src={img} alt={crop.name} className="w-full h-full object-cover opacity-90" />
                    <div className="absolute inset-0 bg-gradient-to-t from-slate-950/75 to-transparent" />
                    <div className="absolute bottom-3 left-4 right-4 flex items-center justify-between text-white">
                      <span className="font-display font-bold text-base">{crop.name}</span>
                      <StatusBadge status="Optimal" label={crop.category} />
                    </div>
                  </div>
                ) : (
                  <div className="h-28 px-4 bg-gradient-to-br from-emerald-900 to-teal-900 text-white flex items-end pb-3 justify-between">
                    <div className="flex items-center gap-2.5">
                      <div className="w-8 h-8 rounded-xl bg-white/15 flex items-center justify-center text-emerald-200">
                        <Sprout className="w-4 h-4" />
                      </div>
                      <div>
                        <h3 className="font-display font-bold text-base">{crop.name}</h3>
                        <p className="text-[11px] text-emerald-200/80">{crop.category}</p>
                      </div>
                    </div>
                    {!crop.is_core_crop && (
                      <button
                        type="button"
                        onClick={() => handleDelete(crop.id)}
                        className="p-1.5 rounded-lg text-emerald-200 hover:text-rose-300"
                      >
                        <Trash2 className="w-4 h-4" />
                      </button>
                    )}
                  </div>
                )}

                <div className="p-4 space-y-3">
                  <div className="grid grid-cols-3 gap-2 text-center">
                    <div className="p-2.5 rounded-xl bg-emerald-50/70 border border-emerald-100">
                      <span className="text-[10px] font-semibold text-emerald-700 block">Base N</span>
                      <span className="font-display font-bold text-sm text-slate-900">{crop.base_n} kg</span>
                    </div>
                    <div className="p-2.5 rounded-xl bg-amber-50/70 border border-amber-100">
                      <span className="text-[10px] font-semibold text-amber-700 block">Base P2O5</span>
                      <span className="font-display font-bold text-sm text-slate-900">{crop.base_p2o5} kg</span>
                    </div>
                    <div className="p-2.5 rounded-xl bg-sky-50/70 border border-sky-100">
                      <span className="text-[10px] font-semibold text-sky-700 block">Base K2O</span>
                      <span className="font-display font-bold text-sm text-slate-900">{crop.base_k2o} kg</span>
                    </div>
                  </div>

                  <div className="flex items-center justify-between text-xs text-slate-600">
                    <span>Cap: {crop.max_n}-{crop.max_p2o5}-{crop.max_k2o}</span>
                    <span>pH: <strong>{crop.optimal_ph_min}–{crop.optimal_ph_max}</strong></span>
                    <span>Plot: <strong>{crop.active_area_ha} ha</strong></span>
                  </div>

                  <p className="text-[11px] text-slate-500 leading-relaxed">{crop.food_safety_note}</p>
                </div>
              </div>

              <div className="px-4 py-3 bg-slate-50 border-t border-slate-100 flex items-center justify-between text-xs">
                <span className="text-slate-500 font-medium">{t('growthStage')}</span>
                <select
                  value={crop.current_stage}
                  onChange={(e) => handleStageUpdate(crop, e.target.value)}
                  className="px-2.5 py-1 rounded-lg border border-slate-200 bg-white font-semibold text-slate-700"
                >
                  {['Basal', 'Vegetative', 'Tillering', 'Crown Root Initiation', 'Knee-High', 'Square Formation', 'Pegging', 'Flowering', 'Panicle Initiation'].map(
                    (st) => (
                      <option key={st} value={st}>
                        {st}
                      </option>
                    )
                  )}
                </select>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
