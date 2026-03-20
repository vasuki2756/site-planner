import axios from 'axios';

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api';

const api = axios.create({
  baseURL: API_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Add JWT token to every request
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('auth_token');
  
  if (token) {
    config.headers['Authorization'] = `Bearer ${token}`;
  }
  
  return config;
});

// Handle 401 responses (unauthorized)
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      // Clear auth data and redirect to login
      localStorage.removeItem('auth_token');
      localStorage.removeItem('auth_user');
      window.location.href = '/login';
    }
    return Promise.reject(error);
  }
);

// Task Management
export const uploadTasks = (formData: FormData) =>
  api.post('/upload-tasks/', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  });

export const getTasks = () => api.get('/tasks/');

// Plan Generation
export const generatePlan = (payload: { location: string; manpower_availability: number; plan_name?: string }) =>
  api.post('/generate-plan/', payload);

export const getPlans = () => api.get('/plans/');

export const getPlanDetail = (planId: number) => api.get(`/plans/${planId}`);

export const updatePlanStatus = (planId: number, status: string) =>
  api.patch(`/plans/${planId}/status`, null, { params: { status } });

// Feedback
export const submitFeedback = (payload: { task_id: string; task_status: string; reason: string; plan_id?: number }) =>
  api.post('/submit-feedback/', payload);

export const getFeedbackHistory = () => api.get('/feedback-history/');

// Analytics & Dashboard
export const getRLWeights = () => api.get('/rl-weights');

export const getWeather = (location: string) =>
  api.get(`/weather/${encodeURIComponent(location)}`);

export const getDashboardStats = () => api.get('/dashboard-stats');

export const getRLWeightHistory = () => api.get('/rl-weight-history/');

// User
export const getCurrentUser = () => api.get('/auth/me');

export default api;
