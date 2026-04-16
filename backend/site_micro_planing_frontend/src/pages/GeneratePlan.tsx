import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { motion } from 'framer-motion';
import { Sparkles, MapPin, Users, Loader2, Zap, Cloud, Shield, Brain, FileText, CheckCircle } from 'lucide-react';
import { generatePlan } from '../services/api';
import { useAuth } from '../context/AuthContext';
import toast from 'react-hot-toast';

export default function GeneratePlan() {
  const navigate = useNavigate();
  const { user } = useAuth();
  const [planName, setPlanName] = useState('');
  const [location, setLocation] = useState('');
  const [manpower, setManpower] = useState('');
  const [loading, setLoading] = useState(false);
  const [currentStep, setCurrentStep] = useState('');

  const steps = [
    { icon: Cloud, label: 'Fetching weather data...', color: '#3b82f6' },
    { icon: Shield, label: 'Computing risk scores...', color: '#ef4444' },
    { icon: Brain, label: 'Applying RL weights...', color: '#8b5cf6' },
    { icon: Sparkles, label: 'Running AI planner...', color: '#f59e0b' },
    { icon: CheckCircle, label: 'Checking feasibility...', color: '#10b981' },
  ];

  const handleGenerate = async () => {
    if (!location.trim() || !manpower.trim()) {
      toast.error('Please fill in both fields');
      return;
    }
    setLoading(true);

    // Simulate pipeline steps visually
    for (const step of steps) {
      setCurrentStep(step.label);
      await new Promise((r) => setTimeout(r, 700));
    }

    try {
      const res = await generatePlan({
        location: location.trim(),
        manpower_availability: parseInt(manpower),
        plan_name: planName.trim() || undefined,
      });
      
      // Check feasibility and show appropriate message
      const feasibility = res.data.feasibility;
      if (feasibility && !feasibility.is_feasible) {
        toast.error('Plan generated with feasibility warnings!', { duration: 4000 });
      } else if (feasibility && feasibility.warnings?.length > 0) {
        toast('Plan generated with some warnings', { icon: '⚠️', duration: 3000 });
      } else {
        toast.success('Plan generated successfully! 🎉');
      }
      
      // Cache latest plan for this specific user in browser storage.
      const userPrefix = user?.id ? `user:${user.id}:` : '';
      localStorage.setItem(`${userPrefix}lastPlan`, JSON.stringify(res.data));
      localStorage.setItem(`${userPrefix}lastPlanLocation`, location.trim());
      localStorage.setItem(`${userPrefix}lastPlanId`, res.data.plan_id?.toString() || '');

      navigate('/plan-cards');
    } catch (err: any) {
      const errorMessage = err?.response?.data?.detail || 'Plan generation failed';
      if (errorMessage.includes('No tasks found') || errorMessage.includes('Authentication required')) {
        toast.error(errorMessage);
      } else {
        toast.error(errorMessage);
      }
    } finally {
      setLoading(false);
      setCurrentStep('');
    }
  };

  return (
    <div>
      <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }}>
        <h1 className="text-2xl font-bold text-gray-900 flex items-center gap-2">
          <span>🤖</span> Generate Plan
        </h1>
        <p className="text-sm text-gray-500 mt-1 mb-8">Enter your site details and let AI build the optimal next-day schedule.</p>
      </motion.div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
        {/* Input Form */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.1 }}
        >
          <div className="bg-white rounded-2xl border border-gray-100 p-8 hover:shadow-lg transition-shadow">
            <h2 className="text-lg font-semibold text-gray-800 mb-6">Site Parameters</h2>

            <div className="space-y-5">
              <div>
                <label className="block text-xs font-semibold text-gray-500 uppercase tracking-wide mb-2">
                  📋 Plan Name (Optional)
                </label>
                <div className="relative">
                  <FileText className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-400" />
                  <input
                    type="text"
                    placeholder="e.g. Phase 2 - Foundation Work"
                    value={planName}
                    onChange={(e) => setPlanName(e.target.value)}
                    className="w-full pl-10 pr-4 py-3 rounded-xl border border-gray-200 text-sm focus:outline-none focus:ring-2 focus:ring-amber-500/30 focus:border-amber-400 transition-all"
                  />
                </div>
              </div>

              <div>
                <label className="block text-xs font-semibold text-gray-500 uppercase tracking-wide mb-2">
                  📍 Location
                </label>
                <div className="relative">
                  <MapPin className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-400" />
                  <input
                    type="text"
                    placeholder="e.g. New York, Mumbai, London"
                    value={location}
                    onChange={(e) => setLocation(e.target.value)}
                    className="w-full pl-10 pr-4 py-3 rounded-xl border border-gray-200 text-sm focus:outline-none focus:ring-2 focus:ring-amber-500/30 focus:border-amber-400 transition-all"
                  />
                </div>
              </div>

              <div>
                <label className="block text-xs font-semibold text-gray-500 uppercase tracking-wide mb-2">
                  👷 Available Manpower
                </label>
                <div className="relative">
                  <Users className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-400" />
                  <input
                    type="number"
                    placeholder="e.g. 25"
                    min="1"
                    value={manpower}
                    onChange={(e) => setManpower(e.target.value)}
                    className="w-full pl-10 pr-4 py-3 rounded-xl border border-gray-200 text-sm focus:outline-none focus:ring-2 focus:ring-amber-500/30 focus:border-amber-400 transition-all"
                  />
                </div>
              </div>
            </div>

            <motion.button
              whileHover={{ scale: 1.01 }}
              whileTap={{ scale: 0.98 }}
              onClick={handleGenerate}
              disabled={loading || !location.trim() || !manpower.trim()}
              className="mt-8 w-full py-3.5 rounded-xl text-sm font-bold text-white flex items-center justify-center gap-2 transition-all disabled:opacity-40"
              style={{
                background: loading || !location.trim() || !manpower.trim()
                  ? '#94a3b8'
                  : 'linear-gradient(135deg, #f59e0b, #ef4444)',
              }}
            >
              {loading ? (
                <><Loader2 className="w-4 h-4 animate-spin" /> Generating...</>
              ) : (
                <><Zap className="w-4 h-4" /> Generate Next-Day Plan</>
              )}
            </motion.button>
          </div>
        </motion.div>

        {/* Pipeline Visualization */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.2 }}
        >
          <div className="bg-white rounded-2xl border border-gray-100 p-8">
            <h2 className="text-lg font-semibold text-gray-800 mb-6">AI Pipeline</h2>
            <p className="text-xs text-gray-400 mb-6">
              When you click Generate, the system runs this pipeline automatically:
            </p>

            <div className="space-y-4">
              {steps.map((step, i) => {
                const isActive = loading && currentStep === step.label;
                const isDone = loading && steps.findIndex((s) => s.label === currentStep) > i;

                return (
                  <motion.div
                    key={step.label}
                    animate={isActive ? { scale: [1, 1.02, 1] } : {}}
                    transition={{ repeat: Infinity, duration: 1.5 }}
                    className={`flex items-center gap-4 p-4 rounded-xl border transition-all ${
                      isActive
                        ? 'border-amber-300 bg-amber-50/50 shadow-md'
                        : isDone
                        ? 'border-emerald-200 bg-emerald-50/50'
                        : 'border-gray-100 bg-gray-50/50'
                    }`}
                  >
                    <div
                      className="w-10 h-10 rounded-xl flex items-center justify-center shrink-0"
                      style={{ background: `${step.color}15` }}
                    >
                      {isActive ? (
                        <Loader2 className="w-5 h-5 animate-spin" style={{ color: step.color }} />
                      ) : (
                        <step.icon className="w-5 h-5" style={{ color: isDone ? '#10b981' : step.color }} />
                      )}
                    </div>
                    <div>
                      <p className={`text-sm font-medium ${isActive ? 'text-amber-700' : isDone ? 'text-emerald-700' : 'text-gray-600'}`}>
                        {step.label.replace('...', '')}
                      </p>
                      <p className="text-[11px] text-gray-400">
                        {isActive ? 'Processing...' : isDone ? 'Complete ✓' : 'Waiting'}
                      </p>
                    </div>
                  </motion.div>
                );
              })}
            </div>

            {/* Pipeline flow */}
            <div className="mt-6 p-4 rounded-xl bg-slate-50 border border-slate-100">
              <p className="text-[11px] text-gray-500 font-mono leading-relaxed text-center">
                Tasks → Weather → Risk Model → RL Weights → LLM → Plan Cards
              </p>
            </div>
          </div>
        </motion.div>
      </div>
    </div>
  );
}
