import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { motion, AnimatePresence } from 'framer-motion';
import {
  MapPin,
  AlertTriangle,
  CloudRain,
  Sparkles,
  ArrowRight,
  ShieldCheck,
  ShieldAlert,
  ShieldX,
  CheckCircle2,
  XCircle,
  TimerReset,
  Loader2,
  ChevronDown,
  ChevronUp,
  Clock3,
} from 'lucide-react';
import { getPlanDetail, getPlans, submitFeedback } from '../services/api';
import { useAuth } from '../context/AuthContext';
import toast from 'react-hot-toast';

interface PlanTask {
  task_id: string;
  task_name: string;
  zone: string;
  trade: string;
  duration_hours: number;
  priority_score: number;
  weather_sensitive: boolean;
  dependency?: string;
  dependency_ids?: string[];
  scheduled_after?: string[];
  predicted_delay_risk?: number;
  risk_label?: string;
  scheduled_start_hour?: number;
  scheduled_end_hour?: number;
}

type TaskStatus = 'pending' | 'completed' | 'delayed' | 'cancelled';
type DependencyImpact = {
  type: 'blocked' | 'at-risk';
  dependencyTaskId: string;
};

const riskConfig: Record<string, { color: string; bg: string; Icon: any }> = {
  Low: { color: '#10b981', bg: '#f0fdf4', Icon: ShieldCheck },
  Medium: { color: '#f59e0b', bg: '#fffbeb', Icon: ShieldAlert },
  High: { color: '#ef4444', bg: '#fef2f2', Icon: ShieldX },
};

const statusConfig: Record<string, { color: string; bg: string; border: string; label: string; dot: string }> = {
  pending: { color: '#94a3b8', bg: '#f8fafc', border: '#e2e8f0', label: 'Pending', dot: 'bg-amber-400' },
  completed: { color: '#10b981', bg: '#f0fdf4', border: '#bbf7d0', label: 'Completed', dot: 'bg-emerald-500' },
  delayed: { color: '#f59e0b', bg: '#fffbeb', border: '#fde68a', label: 'Delayed', dot: 'bg-amber-500' },
  cancelled: { color: '#ef4444', bg: '#fef2f2', border: '#fecaca', label: 'Cancelled', dot: 'bg-red-500' },
};

export default function PlanCards() {
  const { user, loading: authLoading } = useAuth();
  const [tasks, setTasks] = useState<PlanTask[]>([]);
  const [summary, setSummary] = useState<string>('');
  const [alerts, setAlerts] = useState<string[]>([]);
  const [planId, setPlanId] = useState<number | null>(null);
  const [taskStatuses, setTaskStatuses] = useState<Record<string, TaskStatus>>({});
  const [expandedCard, setExpandedCard] = useState<string | null>(null);
  const [submittingId, setSubmittingId] = useState<string | null>(null);
  const [issueReasonByTask, setIssueReasonByTask] = useState<Record<string, string>>({});
  const [issueOtherByTask, setIssueOtherByTask] = useState<Record<string, string>>({});
  const [loadingPlan, setLoadingPlan] = useState(true);

  const userPrefix = user?.id ? `user:${user.id}:` : '';
  const statusStorageKey = planId ? `${userPrefix}taskStatuses:${planId}` : `${userPrefix}taskStatuses`;

  useEffect(() => {
    if (authLoading) return;

    let cancelled = false;

    const loadLatestPlan = async () => {
      setLoadingPlan(true);
      try {
        const listRes = await getPlans();
        const plans = listRes?.data?.plans || [];

        if (plans.length > 0) {
          const latestPlanId = plans[0].id as number;
          const detailRes = await getPlanDetail(latestPlanId);
          const detail = detailRes.data;
          if (cancelled) return;

          setPlanId(detail.id);
          setTasks(Array.isArray(detail.selected_tasks) ? detail.selected_tasks : []);
          setSummary(detail.pm_summary || '');
          setAlerts(Array.isArray(detail.risk_alerts) ? detail.risk_alerts : []);
          const cachedPayload = {
            plan_id: detail.id,
            plan: {
              selected_tasks: detail.selected_tasks,
              pm_summary: detail.pm_summary,
              risk_alerts: detail.risk_alerts,
            },
          };
          localStorage.setItem(`${userPrefix}lastPlan`, JSON.stringify(cachedPayload));
          localStorage.setItem(`${userPrefix}lastPlanId`, String(detail.id));
          if (detail.location) {
            localStorage.setItem(`${userPrefix}lastPlanLocation`, detail.location);
          }
          return;
        }

        const stored = userPrefix
          ? localStorage.getItem(`${userPrefix}lastPlan`)
          : localStorage.getItem('lastPlan');
        const storedPlanId = userPrefix
          ? localStorage.getItem(`${userPrefix}lastPlanId`)
          : localStorage.getItem('lastPlanId');
        if (storedPlanId) {
          setPlanId(parseInt(storedPlanId, 10));
        }
        if (!stored) return;

        const data = JSON.parse(stored);
        const plan = data.plan ?? data;
        if (typeof plan === 'string') {
          const jsonMatch = plan.match(/\{[\s\S]*\}/);
          if (jsonMatch) {
            const parsed = JSON.parse(jsonMatch[0]);
            setTasks(parsed.selected_tasks || []);
            setSummary(parsed.pm_summary || '');
            setAlerts(parsed.risk_alerts || []);
          }
        } else if (plan.selected_tasks) {
          setTasks(plan.selected_tasks);
          setSummary(plan.pm_summary || '');
          setAlerts(plan.risk_alerts || []);
        }
      } catch {
        // Keep empty state if backend/cache is unavailable.
      } finally {
        if (!cancelled) setLoadingPlan(false);
      }
    };

    loadLatestPlan();
    return () => {
      cancelled = true;
    };
  }, [authLoading, userPrefix]);

  useEffect(() => {
    try {
      const savedStatuses = userPrefix
        ? localStorage.getItem(statusStorageKey)
        : (localStorage.getItem(statusStorageKey) || localStorage.getItem('taskStatuses'));
      if (savedStatuses) {
        setTaskStatuses(JSON.parse(savedStatuses));
      } else {
        setTaskStatuses({});
      }
    } catch {
      setTaskStatuses({});
    }
  }, [statusStorageKey]);

  const handleFeedback = async (taskId: string, status: 'completed' | 'delayed' | 'cancelled', reason?: string) => {
    const normalizedReason = (reason || '').trim();
    if (status === 'delayed') {
      if (!normalizedReason) {
        toast.error('Select a delay reason');
        return;
      }
      if (normalizedReason.toLowerCase().startsWith('other:')) {
        const customPart = normalizedReason.split(':', 2)[1]?.trim() || '';
        if (customPart.length < 3) {
          toast.error('Enter at least 3 characters for Other reason');
          return;
        }
      }
    }

    setSubmittingId(taskId);
    try {
      await submitFeedback({ 
        task_id: taskId, 
        task_status: status, 
        reason: normalizedReason,
        plan_id: planId || undefined 
      });
      const newStatuses = { ...taskStatuses, [taskId]: status as TaskStatus };
      setTaskStatuses(newStatuses);
      localStorage.setItem(statusStorageKey, JSON.stringify(newStatuses));
      if (!userPrefix) {
        localStorage.setItem('taskStatuses', JSON.stringify(newStatuses));
      }
      setIssueReasonByTask((prev) => ({ ...prev, [taskId]: '' }));
      setIssueOtherByTask((prev) => ({ ...prev, [taskId]: '' }));
      setExpandedCard(null);
      toast.success(`${taskId} marked as ${status}`);
    } catch {
      toast.error('Failed to submit feedback');
    } finally {
      setSubmittingId(null);
    }
  };

  const completedCount = Object.values(taskStatuses).filter((s) => s === 'completed').length;
  const delayedCount = Object.values(taskStatuses).filter((s) => s === 'delayed').length;
  const cancelledCount = Object.values(taskStatuses).filter((s) => s === 'cancelled').length;
  const pendingCount = tasks.length - completedCount - delayedCount - cancelledCount;
  const tasksForDisplay = [...tasks].sort(
    (a, b) => (a.scheduled_start_hour ?? Number.MAX_SAFE_INTEGER) - (b.scheduled_start_hour ?? Number.MAX_SAFE_INTEGER)
  );

  const ganttTasks = tasksForDisplay
    .filter(
      (task) =>
        typeof task.scheduled_start_hour === 'number' &&
        typeof task.scheduled_end_hour === 'number' &&
        (task.scheduled_end_hour as number) > (task.scheduled_start_hour as number)
    )
    .map((task) => ({
      ...task,
      scheduled_start_hour: task.scheduled_start_hour as number,
      scheduled_end_hour: task.scheduled_end_hour as number,
    }));

  const ganttMaxHour = Math.max(
    8,
    ...ganttTasks.map((task) => Math.ceil(task.scheduled_end_hour))
  );

  const ganttTickStep = ganttMaxHour > 12 ? 2 : 1;
  const ganttTicks = Array.from(
    { length: Math.floor(ganttMaxHour / ganttTickStep) + 1 },
    (_, idx) => idx * ganttTickStep
  );

  const taskBarColor = (status: TaskStatus) => {
    if (status === 'completed') return '#10b981';
    if (status === 'delayed') return '#f59e0b';
    if (status === 'cancelled') return '#ef4444';
    return '#3b82f6';
  };

  const formatPlanHour = (value?: number) => {
    if (typeof value !== 'number' || Number.isNaN(value)) return '-';
    return `${value.toFixed(1)}h`;
  };

  const formatDependencyText = (task: PlanTask) => {
    const deps = [
      ...(Array.isArray(task.dependency_ids) ? task.dependency_ids : []),
      ...(Array.isArray(task.scheduled_after) ? task.scheduled_after : []),
    ]
      .map((dep) => String(dep).trim())
      .filter((dep) => dep.length > 0);

    if (deps.length > 0) {
      return deps[0] === task.dependency ? deps.join(', ') : deps.join(', ');
    }

    return task.dependency?.trim() || '';
  };

  const dependencyImpactByTask: Record<string, DependencyImpact> = tasks.reduce((acc, task) => {
    const dep = (task.dependency || '').trim();
    if (!dep) return acc;

    const depStatus = taskStatuses[dep];
    if (depStatus === 'cancelled') {
      acc[task.task_id] = { type: 'blocked', dependencyTaskId: dep };
    } else if (depStatus === 'delayed') {
      acc[task.task_id] = { type: 'at-risk', dependencyTaskId: dep };
    }
    return acc;
  }, {} as Record<string, DependencyImpact>);

  if (loadingPlan) {
    return (
      <div className="bg-white rounded-2xl border border-gray-100 p-12 text-center">
        <Loader2 className="w-10 h-10 text-gray-300 animate-spin mx-auto mb-4" />
        <h3 className="text-lg font-semibold text-gray-700 mb-1">Loading your plans</h3>
        <p className="text-sm text-gray-400">Fetching latest saved plan for your account...</p>
      </div>
    );
  }

  if (tasks.length === 0) {
    return (
      <div>
        <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }}>
          <h1 className="text-2xl font-bold text-gray-900 flex items-center gap-2">
            <span>🗂️</span> Plan Cards
          </h1>
          <p className="text-sm text-gray-500 mt-1 mb-8">View your AI-generated task schedule.</p>
        </motion.div>

        <motion.div
          initial={{ opacity: 0, scale: 0.95 }}
          animate={{ opacity: 1, scale: 1 }}
          className="bg-white rounded-2xl border border-gray-100 p-12 text-center"
        >
          <Sparkles className="w-12 h-12 text-gray-200 mx-auto mb-4" />
          <h3 className="text-lg font-semibold text-gray-700 mb-2">No Plan Generated Yet</h3>
          <p className="text-sm text-gray-400 mb-6">Generate a plan first to see your task cards here.</p>
          <Link
            to="/generate-plan"
            className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl text-sm font-semibold text-white"
            style={{ background: 'linear-gradient(135deg, #f59e0b, #ef4444)' }}
          >
            Generate Plan <ArrowRight className="w-4 h-4" />
          </Link>
        </motion.div>
      </div>
    );
  }

  return (
    <div>
      <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }}>
        <h1 className="text-2xl font-bold text-gray-900 flex items-center gap-2">
          <span>🗂️</span> Plan Cards
        </h1>
        <p className="text-sm text-gray-500 mt-1 mb-2">Tomorrow's scheduled tasks — {tasks.length} tasks queued.</p>
      </motion.div>

      {/* Progress bar */}
      <motion.div
        initial={{ opacity: 0, y: 10 }}
        animate={{ opacity: 1, y: 0 }}
        className="mb-6 bg-white rounded-2xl border border-gray-100 p-4"
      >
        <div className="flex items-center justify-between mb-2">
          <span className="text-xs font-semibold text-gray-500">Task Progress</span>
          <span className="text-xs text-gray-400">{completedCount + delayedCount + cancelledCount}/{tasks.length} reported</span>
        </div>
        <div className="flex h-2 rounded-full overflow-hidden bg-gray-100 mb-3">
          {completedCount > 0 && <div className="bg-emerald-500 transition-all" style={{ width: `${(completedCount / tasks.length) * 100}%` }} />}
          {delayedCount > 0 && <div className="bg-amber-400 transition-all" style={{ width: `${(delayedCount / tasks.length) * 100}%` }} />}
          {cancelledCount > 0 && <div className="bg-red-400 transition-all" style={{ width: `${(cancelledCount / tasks.length) * 100}%` }} />}
        </div>
        <div className="flex gap-4 text-[11px]">
          <span className="flex items-center gap-1"><span className="w-2 h-2 rounded-full bg-amber-400 inline-block" /> {pendingCount} Pending</span>
          <span className="flex items-center gap-1"><span className="w-2 h-2 rounded-full bg-emerald-500 inline-block" /> {completedCount} Completed</span>
          <span className="flex items-center gap-1"><span className="w-2 h-2 rounded-full bg-amber-500 inline-block" /> {delayedCount} Delayed</span>
          <span className="flex items-center gap-1"><span className="w-2 h-2 rounded-full bg-red-500 inline-block" /> {cancelledCount} Cancelled</span>
        </div>
      </motion.div>

      {/* Risk alerts */}
      {alerts.length > 0 && (
        <motion.div
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          className="mb-6 p-4 rounded-2xl bg-amber-50 border border-amber-200"
        >
          <h3 className="text-sm font-semibold text-amber-800 flex items-center gap-2 mb-2">
            <AlertTriangle className="w-4 h-4" /> Risk Alerts
          </h3>
          <ul className="space-y-1">
            {alerts.map((a, i) => (
              <li key={i} className="text-xs text-amber-700">• {a}</li>
            ))}
          </ul>
        </motion.div>
      )}

      {/* PM Summary */}
      {summary && (
        <motion.div
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.1 }}
          className="mb-6 p-4 rounded-2xl bg-blue-50 border border-blue-200"
        >
          <p className="text-sm text-blue-800">{summary}</p>
        </motion.div>
      )}

      {/* Gantt Visualization */}
      {ganttTasks.length > 0 && (
        <motion.div
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.15 }}
          className="mb-6 p-4 rounded-2xl bg-white border border-gray-100"
        >
          <div className="flex items-center justify-between gap-3 mb-3">
            <h3 className="text-sm font-semibold text-gray-800">Gantt Timeline (Generated Plan)</h3>
            <p className="text-[11px] text-gray-400">Hour scale based on scheduled task windows</p>
          </div>

          <div className="overflow-x-auto pb-2">
            <div className="min-w-[680px]">
              <div className="grid grid-cols-[180px_1fr] gap-3 mb-2">
                <div className="text-[11px] font-semibold text-gray-500 uppercase tracking-wide">Task / Zone</div>
                <div className="relative h-5">
                  {ganttTicks.map((tick) => (
                    <div
                      key={`tick-label-${tick}`}
                      className="absolute -translate-x-1/2 text-[10px] text-gray-400"
                      style={{ left: `${(tick / ganttMaxHour) * 100}%` }}
                    >
                      {tick}h
                    </div>
                  ))}
                </div>
              </div>

              <div className="space-y-2">
                {ganttTasks.map((task) => {
                  const leftPct = (task.scheduled_start_hour / ganttMaxHour) * 100;
                  const widthPct = ((task.scheduled_end_hour - task.scheduled_start_hour) / ganttMaxHour) * 100;
                  const currentStatus = taskStatuses[task.task_id] || 'pending';

                  return (
                    <div key={`gantt-${task.task_id}`} className="grid grid-cols-[180px_1fr] gap-3 items-center">
                      <div className="truncate">
                        <p className="text-xs font-semibold text-gray-700 truncate">{task.task_name}</p>
                        <p className="text-[11px] text-gray-400">Zone {task.zone}</p>
                      </div>

                      <div className="relative h-8 rounded-lg bg-gray-50 border border-gray-200 overflow-hidden">
                        {ganttTicks.map((tick) => (
                          <div
                            key={`tick-line-${task.task_id}-${tick}`}
                            className="absolute top-0 bottom-0 border-l border-gray-200/80"
                            style={{ left: `${(tick / ganttMaxHour) * 100}%` }}
                          />
                        ))}

                        <div
                          className="absolute top-1 bottom-1 rounded-md px-2 flex items-center text-[10px] font-medium text-white whitespace-nowrap"
                          style={{
                            left: `${leftPct}%`,
                            width: `${Math.max(widthPct, 4)}%`,
                            backgroundColor: taskBarColor(currentStatus),
                          }}
                          title={`${task.task_name}: ${task.scheduled_start_hour.toFixed(1)}h - ${task.scheduled_end_hour.toFixed(1)}h`}
                        >
                          {task.task_id}
                        </div>
                      </div>
                    </div>
                  );
                })}
              </div>

              <div className="flex items-center gap-4 mt-4 text-[11px] text-gray-500">
                <span className="flex items-center gap-1.5">
                  <span className="w-2.5 h-2.5 rounded-full" style={{ backgroundColor: '#3b82f6' }} /> Pending
                </span>
                <span className="flex items-center gap-1.5">
                  <span className="w-2.5 h-2.5 rounded-full" style={{ backgroundColor: '#10b981' }} /> Completed
                </span>
                <span className="flex items-center gap-1.5">
                  <span className="w-2.5 h-2.5 rounded-full" style={{ backgroundColor: '#f59e0b' }} /> Delayed
                </span>
                <span className="flex items-center gap-1.5">
                  <span className="w-2.5 h-2.5 rounded-full" style={{ backgroundColor: '#ef4444' }} /> Cancelled
                </span>
              </div>
            </div>
          </div>
        </motion.div>
      )}

      {/* Task Cards Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4 mb-6">
        {tasksForDisplay.map((task, i) => {
          const risk = riskConfig[task.risk_label || 'Low'] || riskConfig.Low;
          const currentStatus = taskStatuses[task.task_id] || 'pending';
          const sc = statusConfig[currentStatus];
          const isExpanded = expandedCard === task.task_id;
          const isSubmitting = submittingId === task.task_id;
          const isDone = currentStatus !== 'pending';
          const dependencyImpact = dependencyImpactByTask[task.task_id];
          const isBlockedByDependency = dependencyImpact?.type === 'blocked';
          const isAtRiskByDependency = dependencyImpact?.type === 'at-risk';

          const reasonOptions = [
            { value: 'manpower', label: '👷 Manpower shortage' },
            { value: 'weather', label: '🌧️ Weather' },
            { value: 'material_shortage', label: '📦 Material shortage' },
            { value: 'equipment_breakdown', label: '🛠️ Equipment breakdown' },
            { value: 'permit_delay', label: '📄 Permit delay' },
            { value: 'quality_rework', label: '🔁 Quality rework' },
            { value: 'safety_incident', label: '⛑️ Safety incident' },
            { value: 'access_restriction', label: '🚧 Access restriction' },
            { value: 'utility_conflict', label: '⚡ Utility conflict' },
            { value: 'design_change', label: '📝 Design change' },
            { value: 'inspection_hold', label: '🔍 Inspection hold' },
            { value: 'logistics_delay', label: '🚚 Logistics delay' },
            { value: 'subcontractor_delay', label: '🤝 Subcontractor delay' },
            { value: 'client_change', label: '🏢 Client change' },
            { value: 'other', label: '✍️ Other (Type)' },
          ];

          const buildReasonPayload = () => {
            const selectedReason = issueReasonByTask[task.task_id] || 'manpower';
            if (selectedReason === 'other') {
              const customText = (issueOtherByTask[task.task_id] || '').trim();
              return customText ? `other: ${customText}` : 'other:';
            }
            return selectedReason;
          };

          return (
            <motion.div
              key={task.task_id}
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: i * 0.05 }}
              whileHover={!isDone ? { y: -2, boxShadow: '0 10px 25px -5px rgba(0,0,0,0.1)' } : {}}
              className="bg-white rounded-2xl border transition-all overflow-hidden"
              style={{ borderColor: isDone ? sc.border : '#f3f4f6' }}
            >
              <div className="p-5">
                <div className="flex items-start justify-between mb-3">
                  <div>
                    <h3 className="text-sm font-bold text-gray-800">{task.task_name}</h3>
                    <span className="text-[11px] text-gray-400">#{task.task_id}</span>
                  </div>
                  <div
                    className="px-2.5 py-1 rounded-lg text-[11px] font-bold flex items-center gap-1"
                    style={{ background: risk.bg, color: risk.color }}
                  >
                    <risk.Icon className="w-3 h-3" />
                    {task.risk_label || 'Low'}
                  </div>
                </div>

                <div className="space-y-2 mb-4">
                  <div className="flex items-center gap-2 text-xs text-gray-500">
                    <MapPin className="w-3.5 h-3.5" /> Zone {task.zone}
                  </div>
                  {(typeof task.scheduled_start_hour === 'number' || typeof task.scheduled_end_hour === 'number') && (
                    <div className="flex items-center gap-2 text-xs text-gray-500">
                      <Clock3 className="w-3.5 h-3.5" />
                      Time {formatPlanHour(task.scheduled_start_hour)} - {formatPlanHour(task.scheduled_end_hour)}
                    </div>
                  )}
                  {formatDependencyText(task) && (
                    <div className="flex items-center gap-2 text-xs text-gray-500">
                      <TimerReset className="w-3.5 h-3.5" /> Depends on #{formatDependencyText(task)}
                    </div>
                  )}
                  {task.weather_sensitive && (
                    <div className="flex items-center gap-2 text-xs text-amber-500">
                      <CloudRain className="w-3.5 h-3.5" /> Weather Sensitive
                    </div>
                  )}
                  {isBlockedByDependency && (
                    <div className="text-xs text-red-600 bg-red-50 border border-red-200 rounded-lg px-2 py-1">
                      ⛔ Blocked: prerequisite #{dependencyImpact?.dependencyTaskId} is cancelled.
                    </div>
                  )}
                  {isAtRiskByDependency && (
                    <div className="text-xs text-amber-700 bg-amber-50 border border-amber-200 rounded-lg px-2 py-1">
                      ⚠️ At risk: prerequisite #{dependencyImpact?.dependencyTaskId} is delayed.
                    </div>
                  )}
                </div>

                <div className="flex items-center justify-between pt-3 border-t border-gray-100">
                  <span className="text-[11px] text-gray-400">{task.trade}</span>
                  <div className="flex items-center gap-1.5">
                    <div className={`w-1.5 h-1.5 rounded-full ${sc.dot}`} />
                    <span className="text-[11px] font-medium" style={{ color: sc.color }}>{sc.label}</span>
                  </div>
                </div>

                {!isDone && (
                  <div className="mt-3 pt-3 border-t border-gray-50">
                    {!isExpanded ? (
                      <div className="flex gap-2">
                        <button
                          onClick={() => {
                            if (isBlockedByDependency) {
                              toast.error(`Cannot complete this task. Dependency #${dependencyImpact?.dependencyTaskId} is cancelled.`);
                              return;
                            }
                            if (isAtRiskByDependency) {
                              toast.error(`This task is impacted because dependency #${dependencyImpact?.dependencyTaskId} is delayed.`);
                              return;
                            }
                            handleFeedback(task.task_id, 'completed');
                          }}
                          disabled={isSubmitting}
                          className="flex-1 flex items-center justify-center gap-1.5 py-2 rounded-xl bg-emerald-50 text-emerald-600 text-xs font-semibold hover:bg-emerald-100 transition-colors disabled:opacity-40"
                        >
                          {isSubmitting ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <CheckCircle2 className="w-3.5 h-3.5" />}
                          Complete
                        </button>
                        <button
                          onClick={() => setExpandedCard(task.task_id)}
                          className="flex items-center justify-center gap-1.5 px-3 py-2 rounded-xl bg-gray-50 text-gray-500 text-xs font-semibold hover:bg-gray-100 transition-colors"
                        >
                          Report Issue <ChevronDown className="w-3 h-3" />
                        </button>
                      </div>
                    ) : (
                      <div>
                        <button
                          onClick={() => setExpandedCard(null)}
                          className="flex items-center gap-1 text-[11px] text-gray-400 hover:text-gray-600 mb-2"
                        >
                          <ChevronUp className="w-3 h-3" /> Collapse
                        </button>
                      </div>
                    )}
                  </div>
                )}
              </div>

              <AnimatePresence>
                {isExpanded && !isDone && (
                  <motion.div
                    initial={{ height: 0, opacity: 0 }}
                    animate={{ height: 'auto', opacity: 1 }}
                    exit={{ height: 0, opacity: 0 }}
                    transition={{ duration: 0.2 }}
                    className="border-t border-gray-100 bg-gray-50/50"
                  >
                    <div className="p-4 space-y-3">
                      <p className="text-[11px] font-semibold text-gray-500 uppercase tracking-wide">Report Issue</p>

                      <div className="space-y-2">
                        <p className="text-[11px] text-gray-400">Delayed because of:</p>
                        <div className="space-y-2">
                          <select
                            value={issueReasonByTask[task.task_id] || 'manpower'}
                            onChange={(e) => {
                              const selected = e.target.value;
                              setIssueReasonByTask((prev) => ({ ...prev, [task.task_id]: selected }));
                              if (selected !== 'other') {
                                setIssueOtherByTask((prev) => ({ ...prev, [task.task_id]: '' }));
                              }
                            }}
                            className="w-full border border-gray-200 rounded-xl px-3 py-2.5 text-xs text-gray-700 bg-white focus:outline-none focus:ring-2 focus:ring-amber-500/30"
                          >
                            {reasonOptions.map((option) => (
                              <option key={option.value} value={option.value}>{option.label}</option>
                            ))}
                          </select>

                          {(issueReasonByTask[task.task_id] || 'manpower') === 'other' && (
                            <input
                              type="text"
                              value={issueOtherByTask[task.task_id] || ''}
                              onChange={(e) => setIssueOtherByTask((prev) => ({ ...prev, [task.task_id]: e.target.value }))}
                              placeholder="Type custom delay reason"
                              className="w-full border border-gray-200 rounded-xl px-3 py-2.5 text-xs text-gray-700 bg-white focus:outline-none focus:ring-2 focus:ring-amber-500/30"
                            />
                          )}

                          <button
                            onClick={() => handleFeedback(task.task_id, 'delayed', buildReasonPayload())}
                            disabled={isSubmitting}
                            className="w-full flex items-center justify-center gap-1.5 py-2.5 rounded-xl bg-amber-50 border border-amber-200 text-amber-700 text-xs font-medium hover:bg-amber-100 transition-colors disabled:opacity-40"
                          >
                            {isSubmitting ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <TimerReset className="w-3.5 h-3.5" />}
                            Submit Delayed Issue
                          </button>
                        </div>
                      </div>

                      <button
                        onClick={() => handleFeedback(task.task_id, 'cancelled')}
                        disabled={isSubmitting}
                        className="w-full flex items-center justify-center gap-1.5 py-2 rounded-xl bg-red-50 border border-red-200 text-red-600 text-xs font-medium hover:bg-red-100 transition-colors disabled:opacity-40"
                      >
                        {isSubmitting ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <XCircle className="w-3.5 h-3.5" />}
                        Cancel Task
                      </button>
                    </div>
                  </motion.div>
                )}
              </AnimatePresence>
            </motion.div>
          );
        })}
      </div>

      <div className="flex items-center justify-between">
        <p className="text-xs text-gray-400">Risk levels computed by logistic regression model.</p>
        <Link
          to="/analytics"
          className="inline-flex items-center gap-1 text-xs text-amber-600 hover:text-amber-700 font-medium"
        >
          View Analytics <ArrowRight size={12} />
        </Link>
      </div>
    </div>
  );
}
