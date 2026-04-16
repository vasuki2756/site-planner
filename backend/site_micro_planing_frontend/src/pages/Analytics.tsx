import { useEffect, useState } from 'react';
import { motion } from 'framer-motion';
import {
  LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer,
  BarChart, Bar, PieChart, Pie, Cell,
} from 'recharts';
import { getRLWeights, getFeedbackHistory, getRLWeightHistory } from '../services/api';
import { useAuth } from '../context/AuthContext';
import { TrendingUp, TrendingDown, Minus, RefreshCw } from 'lucide-react';
import toast from 'react-hot-toast';

interface WeightHistoryPoint {
  epoch: number;
  general_weight: number;
  manpower_penalty: number;
  weather_penalty: number;
}

interface FeedbackRecord {
  id: number;
  task_id: string;
  task_status: string;
  reason: string | null;
  reward: number;
  created_at: string;
}

export default function Analytics() {
  const { user } = useAuth();
  const [weights, setWeights] = useState<Record<string, number>>({});
  const [weightHistory, setWeightHistory] = useState<WeightHistoryPoint[]>([]);
  const [feedbacks, setFeedbacks] = useState<FeedbackRecord[]>([]);
  const [loading, setLoading] = useState(true);

  // RL weights are global/shared across all users.
  const globalRlCacheKey = 'global:analytics:rl';
  const userFeedbackCacheKey = user?.id ? `user:${user.id}:analytics:feedback` : 'analytics:feedback';

  const fetchAll = () => {
    setLoading(true);
    Promise.all([
      getRLWeights().then((r) => r.data).catch(() => ({ general_weight: 0, manpower_penalty: 0, weather_penalty: 0 })),
      getRLWeightHistory().then((r) => r.data).catch(() => []),
      getFeedbackHistory().then((r) => r.data).catch(() => []),
    ]).then(([w, wh, fb]) => {
      setWeights(w);
      setWeightHistory(wh);
      setFeedbacks(fb);
      localStorage.setItem(globalRlCacheKey, JSON.stringify({ weights: w, weightHistory: wh }));
      localStorage.setItem(userFeedbackCacheKey, JSON.stringify({ feedbacks: fb }));
      setLoading(false);
    });
  };

  useEffect(() => {
    try {
      const cachedRl = localStorage.getItem(globalRlCacheKey);
      if (cachedRl) {
        const parsedRl = JSON.parse(cachedRl);
        setWeights(parsedRl.weights || {});
        setWeightHistory(parsedRl.weightHistory || []);
      }

      const cachedFeedback = localStorage.getItem(userFeedbackCacheKey);
      if (cachedFeedback) {
        const parsedFeedback = JSON.parse(cachedFeedback);
        setFeedbacks(parsedFeedback.feedbacks || []);
      }
    } catch {
      // Ignore cache parsing issues and fetch from API.
    }
    fetchAll();
  }, [globalRlCacheKey, userFeedbackCacheKey]);

  // Derive outcome counts from real feedback
  const completed = feedbacks.filter((f) => f.task_status === 'completed').length;
  const delayed = feedbacks.filter((f) => f.task_status === 'delayed').length;
  const cancelled = feedbacks.filter((f) => f.task_status === 'cancelled').length;

  const taskOutcomes = [
    { name: 'Completed', count: completed, color: '#10b981' },
    { name: 'Delayed', count: delayed, color: '#f59e0b' },
    { name: 'Cancelled', count: cancelled, color: '#ef4444' },
  ];

  // Derive delay reasons from real feedback
  const manpowerDelays = feedbacks.filter((f) => f.reason === 'manpower').length;
  const weatherDelays = feedbacks.filter((f) => f.reason === 'weather').length;
  const otherDelays = feedbacks.filter((f) => f.task_status !== 'completed' && !f.reason).length;
  const totalDelayReasons = manpowerDelays + weatherDelays + otherDelays || 1;
  const delayReasons = [
    { name: 'Manpower', value: Math.round((manpowerDelays / totalDelayReasons) * 100), color: '#f59e0b' },
    { name: 'Weather', value: Math.round((weatherDelays / totalDelayReasons) * 100), color: '#6366f1' },
    { name: 'Other/Unknown', value: Math.round((otherDelays / totalDelayReasons) * 100), color: '#94a3b8' },
  ];

  const weightCards = [
    { key: 'general_weight', label: 'General Weight', color: '#1e293b' },
    { key: 'manpower_penalty', label: 'Manpower Penalty', color: '#f59e0b' },
    { key: 'weather_penalty', label: 'Weather Penalty', color: '#6366f1' },
  ];

  const noData = feedbacks.length === 0 && weightHistory.length === 0;

  return (
    <div>
      <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} className="flex items-center justify-between mb-8">
        <div>
          <h1 className="text-2xl font-bold text-gray-900 flex items-center gap-2">
            <span>📈</span> Analytics
          </h1>
          <p className="text-sm text-gray-500 mt-1">Global RL model insights (shared for all users), delay patterns, and performance metrics.</p>
        </div>
        <button onClick={() => { fetchAll(); toast.success('Refreshed'); }} className="p-2 rounded-xl bg-white border border-gray-200 hover:bg-gray-50 transition-all">
          <RefreshCw className="w-4 h-4 text-gray-500" />
        </button>
      </motion.div>

      {noData && !loading && (
        <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="bg-amber-50 border border-amber-200 rounded-2xl p-6 mb-8 text-center">
          <p className="text-sm text-amber-700 font-medium">No feedback data yet.</p>
          <p className="text-xs text-amber-500 mt-1">Submit feedback on your generated plan to start seeing real analytics here.</p>
        </motion.div>
      )}

      {/* Current RL Weights */}
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.1 }}
        className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-8"
      >
        {weightCards.map((wc, i) => {
          const val = weights[wc.key] ?? 0;
          return (
            <motion.div
              key={wc.key}
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.1 + i * 0.05 }}
              className="bg-white rounded-2xl border border-gray-100 p-5 hover:shadow-lg transition-shadow"
            >
              <div className="flex items-center justify-between mb-3">
                <span className="text-xs text-gray-400 font-semibold uppercase">{wc.label}</span>
                <div className="w-3 h-3 rounded-full" style={{ background: wc.color }} />
              </div>
              {loading ? (
                <div className="h-8 bg-gray-100 rounded animate-pulse" />
              ) : (
                <p className={`text-3xl font-bold tabular-nums ${val >= 0 ? 'text-gray-900' : 'text-red-500'}`}>
                  {val >= 0 ? '+' : ''}{val.toFixed(3)}
                </p>
              )}
              <div className="flex items-center gap-1 mt-2">
                {val > 0 ? <TrendingUp className="w-3 h-3 text-emerald-500" /> : val < 0 ? <TrendingDown className="w-3 h-3 text-red-500" /> : <Minus className="w-3 h-3 text-gray-400" />}
                <span className="text-[11px] text-gray-400">{feedbacks.length} feedback cycles</span>
              </div>
            </motion.div>
          );
        })}
      </motion.div>

      {/* Charts Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-6">
        {/* Weight Evolution */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.2 }}
          className="bg-white rounded-2xl border border-gray-100 p-5"
        >
          <div className="flex items-center justify-between mb-5">
            <h3 className="text-sm font-semibold text-gray-700">📊 Weight Evolution</h3>
            <div className="flex gap-3">
              {weightCards.map((wc) => (
                <div key={wc.key} className="flex items-center gap-1.5">
                  <div className="w-2 h-2 rounded-full" style={{ background: wc.color }} />
                  <span className="text-[10px] text-gray-400">{wc.label.split(' ')[0]}</span>
                </div>
              ))}
            </div>
          </div>
          {weightHistory.length > 0 ? (
            <ResponsiveContainer width="100%" height={260}>
              <LineChart data={weightHistory} margin={{ top: 5, right: 10, left: -15, bottom: 5 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" vertical={false} />
                <XAxis dataKey="epoch" tick={{ fontSize: 11, fill: '#94a3b8' }} axisLine={false} tickLine={false} />
                <YAxis tick={{ fontSize: 11, fill: '#94a3b8' }} axisLine={false} tickLine={false} />
                <Tooltip
                  contentStyle={{
                    fontSize: 12,
                    border: 'none',
                    borderRadius: 12,
                    boxShadow: '0 10px 25px -5px rgba(0,0,0,0.1)',
                    background: '#fff',
                  }}
                />
                <Line type="monotone" dataKey="general_weight" stroke="#1e293b" strokeWidth={2.5} dot={{ r: 3, fill: '#1e293b' }} name="General" />
                <Line type="monotone" dataKey="manpower_penalty" stroke="#f59e0b" strokeWidth={2.5} dot={{ r: 3, fill: '#f59e0b' }} name="Manpower" />
                <Line type="monotone" dataKey="weather_penalty" stroke="#6366f1" strokeWidth={2.5} dot={{ r: 3, fill: '#6366f1' }} name="Weather" />
              </LineChart>
            </ResponsiveContainer>
          ) : (
            <div className="flex items-center justify-center h-[260px] text-gray-300 text-sm">No history yet — submit feedback to see trends</div>
          )}
          <p className="text-[11px] text-gray-400 mt-3 text-center">Each epoch = one feedback cycle</p>
        </motion.div>

        {/* Delay Reasons Pie */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.3 }}
          className="bg-white rounded-2xl border border-gray-100 p-5"
        >
          <h3 className="text-sm font-semibold text-gray-700 mb-5">🥧 Delay Reasons</h3>
          {feedbacks.filter((f) => f.task_status !== 'completed').length > 0 ? (
            <>
              <div className="flex items-center justify-center">
                <ResponsiveContainer width="100%" height={220}>
                  <PieChart>
                    <Pie
                      data={delayReasons.filter((d) => d.value > 0)}
                      cx="50%"
                      cy="50%"
                      innerRadius={60}
                      outerRadius={90}
                      paddingAngle={4}
                      dataKey="value"
                    >
                      {delayReasons.filter((d) => d.value > 0).map((entry) => (
                        <Cell key={entry.name} fill={entry.color} />
                      ))}
                    </Pie>
                    <Tooltip
                      contentStyle={{ fontSize: 12, border: 'none', borderRadius: 12, boxShadow: '0 10px 25px -5px rgba(0,0,0,0.1)' }}
                    />
                  </PieChart>
                </ResponsiveContainer>
              </div>
              <div className="flex justify-center gap-6 mt-2">
                {delayReasons.filter((d) => d.value > 0).map((d) => (
                  <div key={d.name} className="flex items-center gap-1.5">
                    <div className="w-2.5 h-2.5 rounded-full" style={{ background: d.color }} />
                    <span className="text-xs text-gray-500">{d.name} ({d.value}%)</span>
                  </div>
                ))}
              </div>
            </>
          ) : (
            <div className="flex items-center justify-center h-[220px] text-gray-300 text-sm">No delays reported yet</div>
          )}
        </motion.div>
      </div>

      {/* Task Outcomes Bar Chart */}
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.4 }}
        className="bg-white rounded-2xl border border-gray-100 p-5"
      >
        <h3 className="text-sm font-semibold text-gray-700 mb-5">📋 Task Outcomes Overview</h3>
        {feedbacks.length > 0 ? (
          <ResponsiveContainer width="100%" height={200}>
            <BarChart data={taskOutcomes} margin={{ top: 5, right: 10, left: -15, bottom: 5 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" vertical={false} />
              <XAxis dataKey="name" tick={{ fontSize: 12, fill: '#64748b' }} axisLine={false} tickLine={false} />
              <YAxis tick={{ fontSize: 11, fill: '#94a3b8' }} axisLine={false} tickLine={false} />
              <Tooltip
                contentStyle={{ fontSize: 12, border: 'none', borderRadius: 12, boxShadow: '0 10px 25px -5px rgba(0,0,0,0.1)' }}
              />
              <Bar dataKey="count" radius={[8, 8, 0, 0]}>
                {taskOutcomes.map((entry) => (
                  <Cell key={entry.name} fill={entry.color} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        ) : (
          <div className="flex items-center justify-center h-[200px] text-gray-300 text-sm">No task outcomes yet</div>
        )}
      </motion.div>
    </div>
  );
}
