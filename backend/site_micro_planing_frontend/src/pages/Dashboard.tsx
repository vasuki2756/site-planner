import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { motion } from 'framer-motion';
import { useAuth } from '../context/AuthContext';
import {
  ArrowRight,
  Upload,
  Sparkles,
  CreditCard,
  MessageSquarePlus,
  TrendingUp,
  AlertTriangle,
  CheckCircle2,
  CloudSun,
} from 'lucide-react';
import { getDashboardStats, getWeather } from '../services/api';

const fadeIn = {
  initial: { opacity: 0, y: 20 },
  animate: { opacity: 1, y: 0 },
  transition: { duration: 0.5 },
};

interface RecentPlan {
  id: number;
  plan_name: string;
  total_tasks: number;
  feasibility_score: number;
  status: string;
  created_at: string | null;
}

interface DashStats {
  task_count: number;
  feedback_count: number;
  plan_count: number;
  completed: number;
  delayed: number;
  cancelled: number;
  rl_weights: Record<string, number>;
  recent_plans: RecentPlan[];
  user_id: string;
}

interface WeatherData {
  temperature: number;
  rain_probability: number;
  description: string;
}

export default function Dashboard() {
  const { user } = useAuth();
  const [stats, setStats] = useState<DashStats | null>(null);
  const [weather, setWeather] = useState<WeatherData | null>(null);
  const [planAlerts, setPlanAlerts] = useState(0);
  const [tasksFromPlan, setTasksFromPlan] = useState(0);
  const name = user?.displayName || user?.email?.split('@')[0] || 'Project Manager';

  useEffect(() => {
    getDashboardStats()
      .then((res) => setStats(res.data))
      .catch(() =>
        setStats({
          task_count: 0,
          feedback_count: 0,
          plan_count: 0,
          completed: 0,
          delayed: 0,
          cancelled: 0,
          rl_weights: { general_weight: 0.0, manpower_penalty: 0.0, weather_penalty: 0.0 },
          recent_plans: [],
          user_id: '',
        })
      );

    // Try to get weather and plan info from last plan for this user.
    const userPrefix = user?.id ? `user:${user.id}:` : '';
    const lastPlan = userPrefix
      ? localStorage.getItem(`${userPrefix}lastPlan`)
      : localStorage.getItem('lastPlan');
    if (lastPlan) {
      try {
        const data = JSON.parse(lastPlan);
        // Response structure: { plan: { selected_tasks, risk_alerts, pm_summary }, weather, rl_weights, tasks_considered }
        const innerPlan = data.plan ?? data;
        const riskAlerts = innerPlan.risk_alerts || data.risk_alerts || [];
        setPlanAlerts(riskAlerts.length);

        // Store tasks_considered for display
        if (data.tasks_considered) {
          setTasksFromPlan(data.tasks_considered);
        } else if (innerPlan.selected_tasks) {
          setTasksFromPlan(innerPlan.selected_tasks.length);
        }

        const loc = userPrefix
          ? localStorage.getItem(`${userPrefix}lastPlanLocation`)
          : localStorage.getItem('lastPlanLocation');
        if (loc) {
          getWeather(loc)
            .then((res) => setWeather(res.data))
            .catch(() => {});
        }
      } catch { /* ignore */ }
    }
  }, [user?.id]);

  const weights = stats?.rl_weights || {};

  const workflows = [
    { step: '01', title: 'Upload Tasks CSV', desc: 'Import construction tasks for your project site.', to: '/upload-tasks', icon: Upload, color: '#3b82f6' },
    { step: '02', title: 'Generate AI Plan', desc: 'Let AI analyze weather, risk & history to build a schedule.', to: '/generate-plan', icon: Sparkles, color: '#f59e0b' },
    { step: '03', title: 'Review Plan Cards', desc: 'Check scheduled tasks, zones, and risk assignments.', to: '/plan-cards', icon: CreditCard, color: '#10b981' },
    { step: '04', title: 'Submit Feedback', desc: 'Report task outcomes so the RL model improves.', to: '/submit-feedback', icon: MessageSquarePlus, color: '#8b5cf6' },
  ];

  return (
    <div>
      {/* Header */}
      <motion.div {...fadeIn} className="mb-8">
        <h1 className="text-2xl font-bold text-gray-900">
          Good {new Date().getHours() < 12 ? 'morning' : new Date().getHours() < 17 ? 'afternoon' : 'evening'}, {name} 👋
        </h1>
        <p className="text-sm text-gray-500 mt-1">Here's your construction planning overview for today.</p>
      </motion.div>

      {/* Stats Row */}
      <motion.div {...fadeIn} transition={{ delay: 0.1 }} className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
        {[
          { label: 'Tasks Loaded', value: stats ? String(stats.task_count || tasksFromPlan) : '...', icon: CheckCircle2, color: '#10b981', bg: '#f0fdf4' },
          { label: 'Feedback Submitted', value: stats ? String(stats.feedback_count) : '...', icon: Sparkles, color: '#f59e0b', bg: '#fffbeb' },
          { label: 'Risk Alerts', value: String(planAlerts), icon: AlertTriangle, color: '#ef4444', bg: '#fef2f2' },
          { label: 'RL Learning Cycles', value: stats && stats.feedback_count > 0 ? `${stats.feedback_count} cycles` : '—', icon: TrendingUp, color: '#6366f1', bg: '#eef2ff' },
        ].map((stat, i) => (
          <motion.div
            key={stat.label}
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.1 + i * 0.05 }}
            className="bg-white rounded-2xl p-5 border border-gray-100 hover:shadow-lg transition-shadow"
          >
            <div className="flex items-center justify-between mb-3">
              <div className="w-10 h-10 rounded-xl flex items-center justify-center" style={{ background: stat.bg }}>
                <stat.icon className="w-5 h-5" style={{ color: stat.color }} />
              </div>
            </div>
            <p className="text-2xl font-bold text-gray-900">{stat.value}</p>
            <p className="text-xs text-gray-500 mt-1">{stat.label}</p>
          </motion.div>
        ))}
      </motion.div>

      {/* Main Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Workflow */}
        <motion.div {...fadeIn} transition={{ delay: 0.2 }} className="lg:col-span-2">
          <h2 className="text-sm font-semibold text-gray-700 mb-4 flex items-center gap-2">
            <span className="text-lg">🚀</span> Your Workflow
          </h2>
          <div className="space-y-3">
            {workflows.map((item, i) => (
              <motion.div
                key={item.step}
                initial={{ opacity: 0, x: -20 }}
                animate={{ opacity: 1, x: 0 }}
                transition={{ delay: 0.3 + i * 0.1 }}
              >
                <Link
                  to={item.to}
                  className="flex items-center gap-4 bg-white rounded-2xl border border-gray-100 p-4 hover:shadow-md hover:border-gray-200 transition-all group"
                >
                  <div
                    className="w-12 h-12 rounded-xl flex items-center justify-center shrink-0 group-hover:scale-110 transition-transform"
                    style={{ background: `${item.color}15` }}
                  >
                    <item.icon className="w-5 h-5" style={{ color: item.color }} />
                  </div>
                  <div className="flex-1">
                    <div className="flex items-center gap-2">
                      <span className="text-[10px] font-bold text-gray-300 uppercase">Step {item.step}</span>
                    </div>
                    <p className="text-sm font-semibold text-gray-800">{item.title}</p>
                    <p className="text-xs text-gray-400 mt-0.5">{item.desc}</p>
                  </div>
                  <ArrowRight className="w-4 h-4 text-gray-300 group-hover:text-gray-500 group-hover:translate-x-1 transition-all" />
                </Link>
              </motion.div>
            ))}
          </div>
        </motion.div>

        {/* Right Panel */}
        <motion.div {...fadeIn} transition={{ delay: 0.4 }} className="space-y-4">
          {/* Weather */}
          {weather && (
            <div className="bg-white rounded-2xl border border-gray-100 p-5">
              <h3 className="text-sm font-semibold text-gray-700 mb-3 flex items-center gap-2">
                <CloudSun className="w-4 h-4 text-amber-500" /> Site Weather
              </h3>
              <div className="space-y-2 text-xs">
                <div className="flex justify-between">
                  <span className="text-gray-400">Temperature</span>
                  <span className="font-medium text-gray-700">{weather.temperature}°C</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-gray-400">Rain Probability</span>
                  <span className={`font-medium ${weather.rain_probability > 50 ? 'text-red-500' : 'text-emerald-600'}`}>{weather.rain_probability}%</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-gray-400">Conditions</span>
                  <span className="font-medium text-gray-700">{weather.description}</span>
                </div>
              </div>
            </div>
          )}

          {/* RL Weights */}
          <div className="bg-white rounded-2xl border border-gray-100 p-5">
            <h3 className="text-sm font-semibold text-gray-700 mb-4 flex items-center gap-2">
              <span className="text-lg">🧠</span> RL Model State (Global)
            </h3>
            {Object.keys(weights).length > 0 ? (
              <div className="space-y-3">
                {(
                  [
                    ['general_weight', weights.general_weight ?? 0],
                    ['manpower_penalty', weights.manpower_penalty ?? 0],
                    ['weather_penalty', weights.weather_penalty ?? 0],
                  ] as Array<[string, number]>
                ).map(([key, val]) => {
                  const label = key.replace(/_/g, ' ').replace(/\b\w/g, (c: string) => c.toUpperCase());
                  const numericVal = Number(val);
                  const isNeg = numericVal < 0;
                  return (
                    <div key={key} className="flex items-center justify-between">
                      <span className="text-xs text-gray-500">{label}</span>
                      <span className={`text-sm font-bold tabular-nums ${isNeg ? 'text-red-500' : 'text-emerald-600'}`}>
                        {numericVal >= 0 ? '+' : ''}{numericVal.toFixed(3)}
                      </span>
                    </div>
                  );
                })}
              </div>
            ) : (
              <p className="text-xs text-gray-400">No weights loaded yet. Submit feedback to train the model.</p>
            )}
            <Link
              to="/analytics"
              className="mt-4 inline-flex items-center gap-1 text-xs text-amber-600 hover:text-amber-700 font-medium"
            >
              View full analytics <ArrowRight size={12} />
            </Link>
          </div>

          {/* Feedback Summary */}
          {stats && stats.feedback_count > 0 && (
            <div className="bg-white rounded-2xl border border-gray-100 p-5">
              <h3 className="text-sm font-semibold text-gray-700 mb-3 flex items-center gap-2">
                <span className="text-lg">📊</span> Feedback Summary
              </h3>
              <div className="space-y-2 text-xs">
                <div className="flex justify-between">
                  <span className="text-gray-400">Completed</span>
                  <span className="font-medium text-emerald-600">{stats.completed}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-gray-400">Delayed</span>
                  <span className="font-medium text-amber-500">{stats.delayed}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-gray-400">Cancelled</span>
                  <span className="font-medium text-red-500">{stats.cancelled}</span>
                </div>
              </div>
            </div>
          )}

          {/* Recent Plans */}
          {stats && stats.recent_plans && stats.recent_plans.length > 0 && (
            <div className="bg-white rounded-2xl border border-gray-100 p-5">
              <h3 className="text-sm font-semibold text-gray-700 mb-3 flex items-center gap-2">
                <span className="text-lg">📋</span> Your Recent Plans
              </h3>
              <div className="space-y-2">
                {stats.recent_plans.slice(0, 3).map((plan) => (
                  <div key={plan.id} className="p-2 rounded-lg bg-gray-50 border border-gray-100">
                    <div className="flex items-center justify-between mb-1">
                      <span className="text-xs font-medium text-gray-700 truncate max-w-[150px]">
                        {plan.plan_name}
                      </span>
                      <span className={`text-[10px] px-1.5 py-0.5 rounded font-medium ${
                        plan.status === 'active' ? 'bg-emerald-100 text-emerald-700' :
                        plan.status === 'completed' ? 'bg-blue-100 text-blue-700' :
                        'bg-gray-100 text-gray-600'
                      }`}>
                        {plan.status}
                      </span>
                    </div>
                    <div className="flex items-center justify-between text-[10px] text-gray-400">
                      <span>{plan.total_tasks} tasks</span>
                      <span className={`font-medium ${
                        plan.feasibility_score >= 0.8 ? 'text-emerald-600' :
                        plan.feasibility_score >= 0.5 ? 'text-amber-500' : 'text-red-500'
                      }`}>
                        {Math.round(plan.feasibility_score * 100)}% feasible
                      </span>
                    </div>
                  </div>
                ))}
              </div>
              {stats.plan_count > 3 && (
                <Link
                  to="/plan-cards"
                  className="mt-3 inline-flex items-center gap-1 text-xs text-amber-600 hover:text-amber-700 font-medium"
                >
                  View all {stats.plan_count} plans <ArrowRight size={12} />
                </Link>
              )}
            </div>
          )}

          {/* System info */}
          <div className="bg-white rounded-2xl border border-gray-100 p-5">
            <h3 className="text-sm font-semibold text-gray-700 mb-4 flex items-center gap-2">
              <span className="text-lg">⚙️</span> System Info
            </h3>
            <div className="space-y-2.5 text-xs">
              {[
                ['LLM Model', 'distilgpt2 (local)'],
                ['Risk Engine', 'Logistic Regression'],
                ['RL Engine', 'Q-Learning (α=0.1)'],
                ['Database', 'SQLite'],
                ['Backend', 'FastAPI @ :8000'],
              ].map(([k, v]) => (
                <div key={k} className="flex items-center justify-between">
                  <span className="text-gray-400">{k}</span>
                  <span className="text-gray-700 font-medium">{v}</span>
                </div>
              ))}
            </div>
          </div>
        </motion.div>
      </div>
    </div>
  );
}
