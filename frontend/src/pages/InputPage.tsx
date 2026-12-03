import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Upload, Pill, ArrowLeft, Loader2, Plus, X } from 'lucide-react';
import { motion, AnimatePresence } from 'framer-motion';
import axios from 'axios';
import { useAppContext } from '../context/AppContext';

const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000';

const InputPage = () => {
  const navigate = useNavigate();
  const { setDrugs, loading, setLoading } = useAppContext();
  const [drugInputs, setDrugInputs] = useState<string[]>(['']);
  const [images, setImages] = useState<File[]>([]);

  const handleAddInput = () => {
    setDrugInputs([...drugInputs, '']);
  };

  const handleRemoveInput = (index: number) => {
    const newInputs = drugInputs.filter((_, i) => i !== index);
    setDrugInputs(newInputs.length ? newInputs : ['']);
  };

  const handleInputChange = (index: number, value: string) => {
    const newInputs = [...drugInputs];
    newInputs[index] = value;
    setDrugInputs(newInputs);
  };

  const handleFilesSelected = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files) {
      const newFiles = Array.from(e.target.files);
      setImages((prev) => {
        const existingNames = new Set(prev.map((f) => f.name));
        const unique = newFiles.filter((f) => !existingNames.has(f.name));
        return [...prev, ...unique];
      });
    }
  };

  const handleRemoveImage = (index: number) => {
    setImages((prev) => prev.filter((_, i) => i !== index));
  };

  const handleIdentifyDrugs = async () => {
    setLoading(true);
    const formData = new FormData();
    
    // Join multiple inputs with a comma for the backend
    const combinedText = drugInputs.filter(d => d.trim()).join(',');
    if (combinedText) formData.append('text_input', combinedText);
    images.forEach((img) => formData.append('images', img));

    try {
      // 90 second timeout: image analysis (Gemini Vision) can take a while for multiple images
      const res = await axios.post(`${API_BASE}/identify-drugs`, formData, { timeout: 90000 });
      const identified = res.data.identified_drugs || [];
      if (identified.length === 0) {
        const msg = res.data.message || 'No medications could be identified. Please check the image clarity or type the drug names manually.';
        alert(msg);
        setDrugs([]);
        return;
      }
      setDrugs(identified);
      navigate('/patient');
    } catch (err: any) {
      if (err.code === 'ECONNABORTED' || err.message?.includes('timeout')) {
        alert('Identification is taking too long. Please try again or type the drug names manually.');
      } else if (!err.response) {
        alert('Cannot connect to the backend. Please make sure the backend server is running (python main.py).');
      } else {
        alert('Error identifying drugs. Please try again or type the drug names manually.');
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
        <button onClick={() => navigate('/')} className="flex items-center text-gray-500 hover:text-blue-600 mb-6 transition">
          <ArrowLeft className="w-4 h-4 mr-1" /> Back to Home
        </button>

        <h2 className="text-2xl font-bold text-gray-900 mb-6 flex items-center">
          <Pill className="mr-2 text-blue-600" /> Medication Input
        </h2>

        <div className="space-y-6">
          <div className="space-y-3">
            <label className="block text-sm font-semibold text-gray-700">Drug Names</label>
            <AnimatePresence>
              {drugInputs.map((input, index) => (
                <motion.div 
                  key={index}
                  initial={{ opacity: 0, height: 0 }}
                  animate={{ opacity: 1, height: 'auto' }}
                  exit={{ opacity: 0, height: 0 }}
                  className="flex gap-2"
                >
                  <div className="relative flex-1">
                    <input
                      type="text"
                      value={input}
                      onChange={(e) => handleInputChange(index, e.target.value)}
                      className="w-full p-4 bg-white text-gray-900 border border-gray-200 rounded-2xl focus:ring-2 focus:ring-blue-500 outline-none transition placeholder:text-gray-400"
                      placeholder={`Enter tablet name #${index + 1}`}
                    />
                    <Pill className="absolute right-4 top-4 w-5 h-5 text-gray-300" />
                  </div>
                  {drugInputs.length > 1 && (
                    <button 
                      onClick={() => handleRemoveInput(index)}
                      className="p-4 text-red-400 hover:text-red-600 hover:bg-red-50 rounded-2xl transition"
                    >
                      <X className="w-5 h-5" />
                    </button>
                  )}
                </motion.div>
              ))}
            </AnimatePresence>
            
            <button
              onClick={handleAddInput}
              className="w-full py-3 border-2 border-dashed border-gray-200 rounded-2xl text-gray-500 font-bold hover:border-blue-400 hover:text-blue-600 hover:bg-blue-50 transition flex items-center justify-center gap-2 mt-2"
            >
              <Plus className="w-4 h-4" /> Add More Tablets
            </button>
          </div>

          <div className="relative py-4">
            <div className="absolute inset-0 flex items-center" aria-hidden="true">
              <div className="w-full border-t border-gray-200"></div>
            </div>
            <div className="relative flex justify-center text-sm">
              <span className="px-4 bg-white text-gray-400 font-medium">OR USE IMAGE</span>
            </div>
          </div>

          <div>
            <div className="border-2 border-dashed border-gray-200 rounded-2xl p-8 text-center hover:border-blue-400 transition cursor-pointer bg-gray-50">
              <input
                type="file"
                id="file-upload"
                className="hidden"
                multiple
                accept="image/*"
                onChange={handleFilesSelected}
              />
              <label htmlFor="file-upload" className="cursor-pointer flex flex-col items-center">
                <div className="w-16 h-16 bg-white rounded-full shadow-sm flex items-center justify-center mb-4">
                  <Upload className="w-8 h-8 text-blue-600" />
                </div>
                <span className="text-gray-600 font-medium">Upload tablet photo</span>
                <span className="text-xs text-gray-400 mt-1">Supports JPG, PNG — select multiple</span>
              </label>
            </div>

            {images.length > 0 && (
              <div className="mt-4 space-y-2">
                {images.map((img, index) => (
                  <div
                    key={`${img.name}-${index}`}
                    className="flex items-center justify-between bg-blue-50 border border-blue-100 rounded-xl px-4 py-3"
                  >
                    <div className="flex items-center gap-3 min-w-0">
                      <div className="w-10 h-10 bg-white rounded-lg flex items-center justify-center shrink-0">
                        <Upload className="w-4 h-4 text-blue-500" />
                      </div>
                      <span className="text-sm font-medium text-gray-700 truncate">{img.name}</span>
                    </div>
                    <button
                      type="button"
                      onClick={() => handleRemoveImage(index)}
                      className="p-1.5 text-red-400 hover:text-red-600 hover:bg-red-100 rounded-lg transition shrink-0"
                    >
                      <X className="w-4 h-4" />
                    </button>
                  </div>
                ))}
              </div>
            )}
          </div>

          <button
            onClick={handleIdentifyDrugs}
            disabled={loading || (drugInputs.every(d => !d.trim()) && images.length === 0)}
            className="w-full bg-blue-600 text-white py-4 rounded-2xl font-bold hover:bg-blue-700 disabled:bg-gray-300 transition flex items-center justify-center gap-2 shadow-lg shadow-blue-100"
          >
            {loading ? <Loader2 className="animate-spin w-5 h-5" /> : 'Identify Medications'}
          </button>
        </div>
      </motion.div>
    </div>
  );
};

export default InputPage;
