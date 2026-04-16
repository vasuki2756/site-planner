import { useState, useEffect } from 'react';
import { motion } from 'framer-motion';
import { MessageSquarePlus, CheckCircle2, XCircle, Clock, Loader2, ListChecks } from 'lucide-react';
import { submitFeedback } from '../services/api';
import { useAuth } from '../context/AuthContext';
import toast from 'react-hot-toast';

interface PlanTask {
  task_id: string;
  task_name: string;
  zone?: string;
  risk_score?: number;
}

export default function SubmitFeedback() {
  const { user } = useAuth();
  const [planTasks, setPlanTasks] = useState<PlanTask[]>([]);
  const [planId, setPlanId] = useState<number | null>(null);
  const [form, setForm] = useState({
    task_id: '',
    task_status: 'completed',
    reason: '',
  });
  const [otherReasonText, setOtherReasonText] = useState('');
  const [status, setStatus] = useState<'idle' | 'submitting' | 'success' | 'error'>('idle');
  const [message, setMessage] = useState('');

  useEffect(() => {
    try {
      const userPrefix = user?.id ? `user:${user.id}:` : '';
      const raw = userPrefix
        ? localStorage.getItem(`${userPrefix}lastPlan`)
        : localStorage.getItem('lastPlan');
      const storedPlanId = userPrefix
        ? localStorage.getItem(`${userPrefix}lastPlanId`)
        : localStorage.getItem('lastPlanId');
      if (storedPlanId) {
        setPlanId(parseInt(storedPlanId, 10));
      }
      if (raw) {
        const data = JSON.parse(raw);
        const plan = data?.plan ?? data;
        if (Array.isArray(plan?.selected_tasks)) {
          setPlanTasks(plan.selected_tasks);
        }
      }
    } catch { /* ignore */ }
  }, [user?.id]);

  const statusOptions = [
    { value: 'completed', label: 'Completed', icon: CheckCircle2, color: '#10b981', bg: '#f0fdf4', emoji: '✅', reward: '+1.0' },
    { value: 'delayed', label: 'Delayed', icon: Clock, color: '#f59e0b', bg: '#fffbeb', emoji: '⏳', reward: '-0.5' },
    { value: 'cancelled', label: 'Cancelled', icon: XCircle, color: '#ef4444', bg: '#fef2f2', emoji: '❌', reward: '-1.0' },
  ];

  const reasonOptions = [
    { value: 'manpower', label: '👷 Manpower Shortage', desc: 'Not enough workers available' },
    { value: 'weather', label: '🌧️ Bad Weather', desc: 'Rain, storm, or unsafe conditions' },
    { value: 'material_shortage', label: '📦 Material Shortage', desc: 'Material not available on time' },
    { value: 'equipment_breakdown', label: '🛠️ Equipment Breakdown', desc: 'Machine/tool failure' },
    { value: 'permit_delay', label: '📄 Permit Delay', desc: 'Permit/approval not received' },
    { value: 'quality_rework', label: '🔁 Quality Rework', desc: 'Rework required due to quality issues' },
    { value: 'safety_incident', label: '⛑️ Safety Incident', desc: 'Safety event stopped work' },
    { value: 'access_restriction', label: '🚧 Access Restriction', desc: 'Site/zone access blocked' },
    { value: 'utility_conflict', label: '⚡ Utility Conflict', desc: 'Unexpected utility clash' },
    { value: 'design_change', label: '📝 Design Change', desc: 'Drawing/spec changed during execution' },
    { value: 'inspection_hold', label: '🔍 Inspection Hold', desc: 'Work paused pending inspection' },
    { value: 'logistics_delay', label: '🚚 Logistics Delay', desc: 'Transport/supply chain delay' },
    { value: 'subcontractor_delay', label: '🤝 Subcontractor Delay', desc: 'Subcontractor not mobilized on time' },
    { value: 'client_change', label: '🏢 Client Change', desc: 'Client-driven scope/timing change' },
    { value: 'other', label: '✍️ Other (Type)', desc: 'Enter a custom reason' },
  ];

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!form.task_id.trim()) {
      toast.error('Select or enter a task ID');
      return;
    }

    if (form.task_status !== 'completed') {
      if (!form.reason) {
        toast.error('Select a reason');
        return;
      }
      if (form.reason === 'other' && otherReasonText.trim().length < 3) {
        toast.error('Enter at least 3 characters for Other reason');
        return;
      }
    }

    const payloadReason =
      form.task_status === 'completed'
        ? ''
        : form.reason === 'other'
          ? `other: ${otherReasonText.trim()}`
          : form.reason;

    setStatus('submitting');
    try {
      const res = await submitFeedback({ ...form, reason: payloadReason, plan_id: planId || undefined });
      const weights = res.data?.updated_weights;
      const weightStr = weights
        ? Object.entries(weights).map(([k, v]) => `${k}: ${(v as number).toFixed(3)}`).join(' | ')
        : '';
      setStatus('success');
      setMessage(`Feedback recorded! Updated weights: ${weightStr}`);
      toast.success('Feedback submitted! RL model updated 🧠');
      setForm({ task_id: '', task_status: 'completed', reason: '' });
      setOtherReasonText('');
    } catch (err: any) {
      setStatus('error');
      setMessage(err?.response?.data?.detail ?? 'Submission failed.');
      toast.error('Submission failed');
    }
  };

  return (
    <div>
      <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }}>
        <h1 className="text-2xl font-bold text-gray-900 flex items-center gap-2">
          <span>💬</span> Submit Feedback
        </h1>
        <p className="text-sm text-gray-500 mt-1 mb-8">Report task outcomes so the RL model learns and improves.</p>
      </motion.div>

      <div className="grid grid-cols-1 lg:grid-cols-5 gap-6">
        {/* Form */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.1 }}
          className="lg:col-span-3"
        >
          <form onSubmit={handleSubmit} className="bg-white rounded-2xl border border-gray-100 p-6 hover:shadow-lg transition-shadow">
            {/* Task Selection from Plan */}
            {planTasks.length > 0 && (
              <div className="mb-5">
                <label className="block text-xs font-semibold text-gray-500 uppercase tracking-wide mb-2 flex items-center gap-1">
                  <ListChecks className="w-3.5 h-3.5" /> Select Task from Last Plan
                </label>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                  {planTasks.map((t) => (
                    <motion.button
                      key={t.task_id}
                      type="button"
                      whileHover={{ scale: 1.01 }}
                      whileTap={{ scale: 0.98 }}
                      onClick={() => setForm({ ...form, task_id: t.task_id })}
                      className={`p-3 rounded-xl border-2 text-left transition-all ${
                        form.task_id === t.task_id
                          ? 'border-amber-400 bg-amber-50 shadow-sm'
                          : 'border-gray-100 hover:border-gray-200'
                      }`}
                    >
                      <p className="text-sm font-semibold text-gray-700">{t.task_id}</p>
                      <p className="text-xs text-gray-400 truncate">{t.task_name}</p>
                      {t.zone && <span className="text-[10px] text-gray-300">{t.zone}</span>}
                    </motion.button>
                  ))}
                </div>
              </div>
            )}

            {/* Task ID Manual Input */}
            <div className="mb-5">
              <label className="block text-xs font-semibold text-gray-500 uppercase tracking-wide mb-2">
                {planTasks.length > 0 ? 'Or Enter Task ID Manually' : 'Task ID'}
              </label>
              <input
                type="text"
                required
                placeholder="e.g. T101"
                value={form.task_id}
                onChange={(e) => setForm({ ...form, task_id: e.target.value })}
                className="w-full border border-gray-200 rounded-xl px-4 py-3 text-sm focus:outline-none focus:ring-2 focus:ring-amber-500/30 focus:border-amber-400 transition-all"
              />
            </div>

            {/* Status Cards */}
            <div className="mb-5">
              <label className="block text-xs font-semibold text-gray-500 uppercase tracking-wide mb-2">Task Outcome</label>
              <div className="grid grid-cols-3 gap-3">
                {statusOptions.map((opt) => (
                  <motion.button
                    key={opt.value}
                    type="button"
                    whileHover={{ scale: 1.02 }}
                    whileTap={{ scale: 0.98 }}
                    onClick={() => setForm({ ...form, task_status: opt.value })}
                    className={`p-4 rounded-xl border-2 text-center transition-all ${
                      form.task_status === opt.value
                        ? 'shadow-md'
                        : 'border-gray-100 hover:border-gray-200'
                    }`}
                    style={
                      form.task_status === opt.value
                        ? { borderColor: opt.color, background: opt.bg }
                        : {}
                    }
                  >
                    <span className="text-2xl block mb-1">{opt.emoji}</span>
                    <p className="text-sm font-semibold text-gray-700">{opt.label}</p>
                    <p className="text-[11px] text-gray-400 mt-0.5">Reward: {opt.reward}</p>
                  </motion.button>
                ))}
              </div>
            </div>

            {/* Reason */}
            {form.task_status !== 'completed' && (
              <motion.div
                initial={{ opacity: 0, height: 0 }}
                animate={{ opacity: 1, height: 'auto' }}
                className="mb-5"
              >
                <label className="block text-xs font-semibold text-gray-500 uppercase tracking-wide mb-2">Reason</label>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                  {reasonOptions.map((r) => (
                    <motion.button
                      key={r.value}
                      type="button"
                      whileHover={{ scale: 1.02 }}
                      whileTap={{ scale: 0.98 }}
                      onClick={() => {
                        const newReason = form.reason === r.value ? '' : r.value;
                        setForm({ ...form, reason: newReason });
                        if (newReason !== 'other') {
                          setOtherReasonText('');
                        }
                      }}
                      className={`p-3 rounded-xl border-2 text-left transition-all ${
                        form.reason === r.value
                          ? 'border-amber-400 bg-amber-50'
                          : 'border-gray-100 hover:border-gray-200'
                      }`}
                    >
                      <p className="text-sm font-medium text-gray-700">{r.label}</p>
                      <p className="text-[11px] text-gray-400 mt-0.5">{r.desc}</p>
                    </motion.button>
                  ))}
                </div>

                {form.reason === 'other' && (
                  <div className="mt-3">
                    <label className="block text-[11px] font-semibold text-gray-500 uppercase tracking-wide mb-1">
                      Type Other Reason
                    </label>
                    <input
                      type="text"
                      value={otherReasonText}
                      onChange={(e) => setOtherReasonText(e.target.value)}
                      placeholder="e.g. crane permit delay due to local event"
                      className="w-full border border-gray-200 rounded-xl px-4 py-3 text-sm focus:outline-none focus:ring-2 focus:ring-amber-500/30 focus:border-amber-400 transition-all"
                    />
                  </div>
                )}
              </motion.div>
            )}

            <motion.button
              whileHover={{ scale: 1.01 }}
              whileTap={{ scale: 0.99 }}
              type="submit"
              disabled={status === 'submitting'}
              className="w-full py-3 rounded-xl text-sm font-bold text-white flex items-center justify-center gap-2 transition-all disabled:opacity-40"
              style={{ background: status === 'submitting' ? '#94a3b8' : 'linear-gradient(135deg, #f59e0b, #ef4444)' }}
            >
              {status === 'submitting' ? (
                <><Loader2 className="w-4 h-4 animate-spin" /> Submitting...</>
              ) : (
                <><MessageSquarePlus className="w-4 h-4" /> Submit Feedback</>
              )}
            </motion.button>

            {status === 'success' && (
              <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="mt-4 p-4 rounded-xl bg-emerald-50 border border-emerald-200">
                <p className="text-sm text-emerald-700 font-medium">{message}</p>
              </motion.div>
            )}
            {status === 'error' && (
              <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="mt-4 p-4 rounded-xl bg-red-50 border border-red-200">
                <p className="text-sm text-red-700">{message}</p>
              </motion.div>
            )}
          </form>
        </motion.div>

        {/* Reward Info */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.2 }}
          className="lg:col-span-2"
        >
          <div className="bg-white rounded-2xl border border-gray-100 p-5">
            <h3 className="text-sm font-semibold text-gray-700 mb-4 flex items-center gap-2">
              <span>🧠</span> How RL Learning Works
            </h3>
            <div className="space-y-4">
              {statusOptions.map((opt) => (
                <div key={opt.value} className="flex items-start gap-3">
                  <div
                    className="w-10 h-10 rounded-xl flex items-center justify-center text-sm font-bold shrink-0"
                    style={{ background: opt.bg, color: opt.color }}
                  >
                    {opt.reward}
                  </div>
                  <div>
                    <p className="text-sm font-medium text-gray-700">{opt.label}</p>
                    <p className="text-xs text-gray-400 mt-0.5">
                      {opt.value === 'completed' && 'Positive reward strengthens current plan strategy.'}
                      {opt.value === 'delayed' && 'Moderate penalty. Reason weights get increased.'}
                      {opt.value === 'cancelled' && 'Full penalty. Manpower/weather weights increase.'}
                    </p>
                  </div>
                </div>
              ))}
            </div>

            <div className="mt-5 p-3 rounded-xl bg-slate-50 border border-slate-100">
              <p className="text-[11px] text-gray-500 leading-relaxed">
                <strong>Formula:</strong> weight_new = weight_old + α × reward<br />
                <strong>Alpha (α):</strong> 0.1 — learning rate for gradual improvement
              </p>
            </div>
          </div>
        </motion.div>
      </div>
    </div>
  );
}
