import { useNavigate } from 'react-router-dom';
import { Pill, Activity, ShieldCheck, ArrowRight } from 'lucide-react';
import { motion } from 'framer-motion';

const Home = () => {
  const navigate = useNavigate();

  return (
    <div className="max-w-4xl mx-auto text-center py-12 px-4">
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.5 }}
      >
        <img
          src="/landing1.jpg"
          alt="Drug-Drug Interaction Detection"
          className="w-full max-w-3xl mx-auto mb-10 rounded-3xl shadow-xl border border-gray-100 object-cover"
        />

        <h1 className="text-5xl font-extrabold text-blue-900 mb-6 leading-tight">
          Graph Neural Network-Based <br />
          <span className="text-blue-600">Drug-Drug Interaction Detection</span>
        </h1>
        <p className="text-xl text-gray-600 mb-10 max-w-2xl mx-auto">
          A clinical decision support system that used to protect patients by detecting harmful interactions between medications instantly.
        </p>

        <div className="grid md:grid-cols-3 gap-8 mb-12">
          <div className="bg-white p-6 rounded-2xl shadow-sm border border-gray-100">
            <div className="w-12 h-12 bg-blue-50 text-blue-600 rounded-xl flex items-center justify-center mx-auto mb-4">
              <Pill className="w-6 h-6" />
            </div>
            <h3 className="font-bold text-gray-900 mb-2">Smart Detection</h3>
            <p className="text-sm text-gray-500">Detect interactions via text or image upload of prescriptions.</p>
          </div>
          <div className="bg-white p-6 rounded-2xl shadow-sm border border-gray-100">
            <div className="w-12 h-12 bg-green-50 text-green-600 rounded-xl flex items-center justify-center mx-auto mb-4">
              <ShieldCheck className="w-6 h-6" />
            </div>
            <h3 className="font-bold text-gray-900 mb-2">Patient Focused</h3>
            <p className="text-sm text-gray-500">Results are tailored to your age, health history, and conditions.</p>
          </div>
          <div className="bg-white p-6 rounded-2xl shadow-sm border border-gray-100">
            <div className="w-12 h-12 bg-purple-50 text-purple-600 rounded-xl flex items-center justify-center mx-auto mb-4">
              <Activity className="w-6 h-6" />
            </div>
            <h3 className="font-bold text-gray-900 mb-2">GNN Powered</h3>
            <p className="text-sm text-gray-500">Advanced graph neural networks provide high-confidence results.</p>
          </div>
        </div>

        <button
          onClick={() => navigate('/input')}
          className="bg-blue-600 text-white px-8 py-4 rounded-full text-lg font-bold hover:bg-blue-700 transition flex items-center mx-auto gap-2 shadow-lg shadow-blue-200"
        >
          Start Analysis <ArrowRight className="w-5 h-5" />
        </button>
      </motion.div>
    </div>
  );
};

export default Home;
