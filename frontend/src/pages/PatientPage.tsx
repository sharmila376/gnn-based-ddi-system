import { useNavigate } from 'react-router-dom';
import { User, ArrowLeft, Loader2, Activity } from 'lucide-react';
import { motion } from 'framer-motion';
import axios from 'axios';
import { useAppContext } from '../context/AppContext';

const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000';

const PatientPage = () => {
  const navigate = useNavigate();
  const { drugs, patientInfo, setPatientInfo, setResult, loading, setLoading } = useAppContext();

  const handleCheckInteraction = async () => {
    setLoading(true);
    try {
      // 120 second timeout: GNN inference + LLM explanation can take time
      const res = await axios.post(`${API_BASE}/check-interaction`, {
        drugs: drugs.map(d => d.name),
        patient_age: parseInt(patientInfo.age),
        health_conditions: patientInfo.conditions,
        diseases: patientInfo.diseases
      }, { timeout: 120000 });
      setResult(res.data);
      navigate('/result');
    } catch (err: any) {
      if (err.code === 'ECONNABORTED' || err.message?.includes('timeout')) {
        alert('Analysis is taking too long. Please try again.');
      } else if (!err.response) {
        alert('Cannot connect to the backend. Please make sure the backend server is running.');
      } else {
        alert('Error analyzing interactions. Please try again.');
      }
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="max-w-2xl mx-auto px-4 py-8">
      <motion.div
        initial={{ opacity: 0, x: -20 }}
        animate={{ opacity: 1, x: 0 }}
        className="bg-white rounded-3xl shadow-xl p-8 border border-gray-100"
      >
        <button onClick={() => navigate('/input')} className="flex items-center text-gray-500 hover:text-blue-600 mb-6 transition">
          <ArrowLeft className="w-4 h-4 mr-1" /> Back to Medication
        </button>

        <h2 className="text-2xl font-bold text-gray-900 mb-6 flex items-center">
          <User className="mr-2 text-blue-600" /> Patient Context
        </h2>

        <div className="space-y-6">
          <div className="grid md:grid-cols-2 gap-6">
            <div>
              <label className="block text-sm font-semibold text-gray-700 mb-2">Age</label>
              <input
                type="number"
                value={patientInfo.age}
                onChange={(e) => setPatientInfo({ ...patientInfo, age: e.target.value })}
                className="w-full p-4 bg-white text-gray-900 border border-gray-200 rounded-2xl focus:ring-2 focus:ring-blue-500 outline-none transition placeholder:text-gray-400"
                placeholder="e.g. 45"
              />
            </div>
            <div>
              <label className="block text-sm font-semibold text-gray-700 mb-2">Primary Disease (Optional)</label>
              <input
                type="text"
                value={patientInfo.diseases}
                onChange={(e) => setPatientInfo({ ...patientInfo, diseases: e.target.value })}
                className="w-full p-4 bg-white text-gray-900 border border-gray-200 rounded-2xl focus:ring-2 focus:ring-blue-500 outline-none transition placeholder:text-gray-400"
                placeholder="e.g. Hypertension"
              />
            </div>
          </div>

          <div>
            <label className="block text-sm font-semibold text-gray-700 mb-2">Health History & Conditions</label>
            <textarea
              value={patientInfo.conditions}
              onChange={(e) => setPatientInfo({ ...patientInfo, conditions: e.target.value })}
              className="w-full p-4 bg-white text-gray-900 border border-gray-200 rounded-2xl focus:ring-2 focus:ring-blue-500 outline-none transition h-32 resize-none placeholder:text-gray-400"
              placeholder="List any other conditions (e.g., Liver problems, Diabetes, Allergies)"
            />
          </div>

          <div className="bg-blue-50 p-4 rounded-2xl border border-blue-100 mb-4">
            <h4 className="text-sm font-bold text-blue-900 mb-1 flex items-center">
              <Activity className="w-4 h-4 mr-2" /> Summary
            </h4>
            <p className="text-xs text-blue-700">
              Analyzing {drugs.length} identified drugs: {drugs.map(d => d.name).join(', ')}
            </p>
          </div>

          <button
            onClick={handleCheckInteraction}
            disabled={loading || !patientInfo.age}
            className="w-full bg-blue-600 text-white py-4 rounded-2xl font-bold hover:bg-blue-700 disabled:bg-gray-300 transition flex items-center justify-center gap-2"
          >
            {loading ? <Loader2 className="animate-spin" /> : 'Run AI Analysis'}
          </button>
        </div>
      </motion.div>
    </div>
  );
};

export default PatientPage;
