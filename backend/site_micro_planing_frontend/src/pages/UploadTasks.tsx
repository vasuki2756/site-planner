import { useState, useCallback } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Upload, FileSpreadsheet, CheckCircle2, XCircle, Loader2, Info } from 'lucide-react';
import { uploadTasks } from '../services/api';
import toast from 'react-hot-toast';

export default function UploadTasks() {
  const [file, setFile] = useState<File | null>(null);
  const [status, setStatus] = useState<'idle' | 'uploading' | 'success' | 'error'>('idle');
  const [message, setMessage] = useState('');
  const [dragOver, setDragOver] = useState(false);

  const handleFile = useCallback((f: File | null) => {
    if (f && !f.name.endsWith('.csv')) {
      toast.error('Please upload a .csv file');
      return;
    }
    setFile(f);
    setStatus('idle');
  }, []);

  const handleDrop = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    setDragOver(false);
    const f = e.dataTransfer.files[0];
    handleFile(f);
  }, [handleFile]);

  const handleUpload = async () => {
    if (!file) return;
    setStatus('uploading');
    const formData = new FormData();
    formData.append('file', file);
    try {
      const res = await uploadTasks(formData);
      setStatus('success');
      const count = res.data?.total_tasks ?? res.data?.tasks_count ?? '';
      setMessage(`${count} tasks uploaded successfully!`);
      toast.success(`${count} tasks imported! 🎉`);
    } catch (err: any) {
      setStatus('error');
      setMessage(err?.response?.data?.detail ?? 'Upload failed. Check your CSV format.');
      toast.error('Upload failed');
    }
  };

  return (
    <div>
      <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }}>
        <h1 className="text-2xl font-bold text-gray-900 flex items-center gap-2">
          <span>📁</span> Upload Tasks
        </h1>
        <p className="text-sm text-gray-500 mt-1 mb-8">Import your construction tasks from a CSV file.</p>
      </motion.div>

      <div className="grid grid-cols-1 lg:grid-cols-5 gap-6">
        {/* Upload area */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.1 }}
          className="lg:col-span-3"
        >
          <div className="bg-white rounded-2xl border border-gray-100 p-6 hover:shadow-lg transition-shadow">
            <div
              onDragOver={(e) => { e.preventDefault(); setDragOver(true); }}
              onDragLeave={() => setDragOver(false)}
              onDrop={handleDrop}
              onClick={() => document.getElementById('csv-upload')?.click()}
              className={`border-2 border-dashed rounded-2xl p-12 text-center cursor-pointer transition-all ${
                dragOver
                  ? 'border-amber-400 bg-amber-50/50'
                  : file
                  ? 'border-emerald-300 bg-emerald-50/30'
                  : 'border-gray-200 hover:border-amber-300 hover:bg-amber-50/20'
              }`}
            >
              <input
                type="file"
                accept=".csv"
                className="hidden"
                id="csv-upload"
                onChange={(e) => handleFile(e.target.files?.[0] ?? null)}
              />
              <motion.div
                animate={{ scale: dragOver ? 1.1 : 1 }}
                transition={{ type: 'spring', stiffness: 300 }}
              >
                {file ? (
                  <>
                    <FileSpreadsheet className="w-12 h-12 text-emerald-500 mx-auto mb-3" />
                    <p className="text-sm font-semibold text-gray-800">{file.name}</p>
                    <p className="text-xs text-gray-400 mt-1">{(file.size / 1024).toFixed(1)} KB • Ready to upload</p>
                  </>
                ) : (
                  <>
                    <Upload className="w-12 h-12 text-gray-300 mx-auto mb-3" />
                    <p className="text-sm font-medium text-gray-600">Drop your CSV here or click to browse</p>
                    <p className="text-xs text-gray-400 mt-1">Supports .csv files with task data</p>
                  </>
                )}
              </motion.div>
            </div>

            <motion.button
              whileHover={{ scale: 1.01 }}
              whileTap={{ scale: 0.99 }}
              onClick={handleUpload}
              disabled={!file || status === 'uploading'}
              className="mt-5 w-full py-3 rounded-xl text-sm font-semibold text-white flex items-center justify-center gap-2 transition-all disabled:opacity-40 disabled:cursor-not-allowed"
              style={{ background: !file || status === 'uploading' ? '#94a3b8' : 'linear-gradient(135deg, #f59e0b, #ef4444)' }}
            >
              {status === 'uploading' ? (
                <><Loader2 className="w-4 h-4 animate-spin" /> Uploading...</>
              ) : (
                <><Upload className="w-4 h-4" /> Upload Tasks</>
              )}
            </motion.button>

            <AnimatePresence>
              {status === 'success' && (
                <motion.div
                  initial={{ opacity: 0, height: 0 }}
                  animate={{ opacity: 1, height: 'auto' }}
                  exit={{ opacity: 0, height: 0 }}
                  className="mt-4 flex items-start gap-3 p-4 rounded-xl bg-emerald-50 border border-emerald-200"
                >
                  <CheckCircle2 className="w-5 h-5 text-emerald-500 shrink-0 mt-0.5" />
                  <div>
                    <p className="text-sm font-medium text-emerald-800">{message}</p>
                    <p className="text-xs text-emerald-600 mt-1">Head to Generate Plan to create your next-day schedule.</p>
                  </div>
                </motion.div>
              )}
              {status === 'error' && (
                <motion.div
                  initial={{ opacity: 0, height: 0 }}
                  animate={{ opacity: 1, height: 'auto' }}
                  exit={{ opacity: 0, height: 0 }}
                  className="mt-4 flex items-start gap-3 p-4 rounded-xl bg-red-50 border border-red-200"
                >
                  <XCircle className="w-5 h-5 text-red-500 shrink-0 mt-0.5" />
                  <p className="text-sm text-red-700">{message}</p>
                </motion.div>
              )}
            </AnimatePresence>
          </div>
        </motion.div>

        {/* Info panel */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.2 }}
          className="lg:col-span-2 space-y-4"
        >
          <div className="bg-white rounded-2xl border border-gray-100 p-5">
            <h3 className="text-sm font-semibold text-gray-700 mb-3 flex items-center gap-2">
              <Info className="w-4 h-4 text-blue-500" /> Expected CSV Format
            </h3>
            <div className="bg-slate-900 rounded-xl p-4 font-mono text-[11px] leading-relaxed">
              <div className="text-gray-500 mb-1"># required columns</div>
              <span className="text-emerald-400">task_id, task_name, zone, trade,<br />duration_hours</span>
              <div className="text-gray-500 mt-2 mb-1"># optional columns</div>
              <span className="text-blue-400">priority_score, weather_sensitive,<br />risk_level, manpower_required</span>
            </div>
            <p className="text-xs text-gray-400 mt-3">Only 5 columns required. Optional fields use smart defaults. Duplicates rejected.</p>
          </div>

          <div className="bg-white rounded-2xl border border-gray-100 p-5">
            <h3 className="text-sm font-semibold text-gray-700 mb-3 flex items-center gap-2">
              <span>💡</span> Example Rows
            </h3>
            <div className="bg-slate-900 rounded-xl p-4 font-mono text-[11px] text-amber-300 leading-relaxed overflow-x-auto">
              T001,Foundation Excavation,<br />
              Zone A,Earthwork,8,0.9,Yes,Medium,6<br />
              <span className="text-gray-500">---</span><br />
              T002,Rebar Installation,<br />
              Zone A,Structural,6
            </div>
          </div>
        </motion.div>
      </div>
    </div>
  );
}
