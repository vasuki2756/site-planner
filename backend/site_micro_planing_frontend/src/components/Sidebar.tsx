import { useState } from 'react';
import { NavLink, useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { motion, AnimatePresence } from 'framer-motion';
import {
  LayoutDashboard,
  Upload,
  Sparkles,
  CreditCard,
  MessageSquarePlus,
  BarChart3,
  LogOut,
  ChevronLeft,
  ChevronRight,
  HardHat,
} from 'lucide-react';

const navItems = [
  { to: '/', label: 'Dashboard', icon: LayoutDashboard, emoji: '📊' },
  { to: '/upload-tasks', label: 'Upload Tasks', icon: Upload, emoji: '📁' },
  { to: '/generate-plan', label: 'Generate Plan', icon: Sparkles, emoji: '🤖' },
  { to: '/plan-cards', label: 'Plan Cards', icon: CreditCard, emoji: '🗂️' },
  { to: '/submit-feedback', label: 'Feedback', icon: MessageSquarePlus, emoji: '💬' },
  { to: '/analytics', label: 'Analytics', icon: BarChart3, emoji: '📈' },
];

export default function Sidebar() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [collapsed, setCollapsed] = useState(false);

  const handleLogout = async () => {
    await logout();
    navigate('/login');
  };

  return (
    <motion.aside
      animate={{ width: collapsed ? 72 : 240 }}
      transition={{ duration: 0.3, ease: 'easeInOut' }}
      className="min-h-screen flex flex-col relative overflow-hidden shrink-0"
      style={{
        background: 'linear-gradient(180deg, #0f172a 0%, #1e293b 100%)',
        borderRight: '1px solid rgba(255,255,255,0.06)',
      }}
    >
      {/* Brand */}
      <div className="px-4 pt-5 pb-4 flex items-center gap-3">
        <div
          className="w-10 h-10 rounded-xl flex items-center justify-center shrink-0"
          style={{ background: 'linear-gradient(135deg, #f59e0b, #ef4444)' }}
        >
          <HardHat className="w-5 h-5 text-white" />
        </div>
        <AnimatePresence>
          {!collapsed && (
            <motion.div
              initial={{ opacity: 0, x: -10 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: -10 }}
              transition={{ duration: 0.2 }}
            >
              <p className="text-white text-sm font-bold leading-tight">SitePlanner</p>
              <p className="text-gray-500 text-[10px]">AI Micro-Planning</p>
            </motion.div>
          )}
        </AnimatePresence>
      </div>

      {/* Collapse toggle */}
      <button
        onClick={() => setCollapsed(!collapsed)}
        className="absolute top-5 right-0 translate-x-1/2 z-50 w-6 h-6 rounded-full flex items-center justify-center text-gray-400 hover:text-white transition-colors"
        style={{ background: '#334155', border: '1px solid #475569' }}
      >
        {collapsed ? <ChevronRight size={12} /> : <ChevronLeft size={12} />}
      </button>

      {/* Nav */}
      <nav className="flex-1 px-3 mt-2 space-y-1">
        {!collapsed && (
          <p className="text-gray-600 text-[10px] uppercase tracking-widest font-semibold px-3 mb-2">
            Menu
          </p>
        )}
        {navItems.map((item) => (
          <NavLink
            key={item.to}
            to={item.to}
            end={item.to === '/'}
            className={({ isActive }) =>
              `group flex items-center gap-3 px-3 py-2.5 rounded-xl text-[13px] font-medium transition-all relative ${
                isActive
                  ? 'text-amber-400'
                  : 'text-gray-400 hover:text-gray-200'
              }`
            }
            style={({ isActive }) =>
              isActive
                ? {
                    background: 'linear-gradient(135deg, rgba(245,158,11,0.15), rgba(239,68,68,0.08))',
                    boxShadow: '0 0 20px rgba(245,158,11,0.1)',
                  }
                : {}
            }
          >
            {({ isActive }: { isActive: boolean }) => (
              <>
                {isActive && (
                  <motion.div
                    layoutId="activeIndicator"
                    className="absolute left-0 top-1/2 -translate-y-1/2 w-1 h-6 rounded-r-full bg-amber-400"
                    transition={{ type: 'spring', stiffness: 300, damping: 30 }}
                  />
                )}
                <span className="text-base shrink-0">{item.emoji}</span>
                <AnimatePresence>
                  {!collapsed && (
                    <motion.span
                      initial={{ opacity: 0 }}
                      animate={{ opacity: 1 }}
                      exit={{ opacity: 0 }}
                      transition={{ duration: 0.2 }}
                    >
                      {item.label}
                    </motion.span>
                  )}
                </AnimatePresence>
              </>
            )}
          </NavLink>
        ))}
      </nav>

      {/* User & Logout */}
      <div className="px-3 pb-4">
        <div
          className="rounded-xl p-3 flex items-center gap-3"
          style={{ background: 'rgba(255,255,255,0.04)' }}
        >
          <div className="w-8 h-8 rounded-lg flex items-center justify-center text-white text-xs font-bold shrink-0"
            style={{ background: 'linear-gradient(135deg, #f59e0b, #ea580c)' }}>
            {user?.email?.[0]?.toUpperCase() || 'U'}
          </div>
          <AnimatePresence>
            {!collapsed && (
              <motion.div
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                exit={{ opacity: 0 }}
                className="flex-1 min-w-0"
              >
                <p className="text-white text-xs font-medium truncate">
                  {user?.display_name || user?.email?.split('@')[0] || 'Manager'}
                </p>
                <p className="text-gray-500 text-[10px] truncate">{user?.email || ''}</p>
              </motion.div>
            )}
          </AnimatePresence>
          <button
            onClick={handleLogout}
            className="text-gray-500 hover:text-red-400 transition-colors shrink-0"
            title="Logout"
          >
            <LogOut size={16} />
          </button>
        </div>
      </div>
    </motion.aside>
  );
}
