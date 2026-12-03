import { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { Pill, UserPlus, Eye, EyeOff, Loader2 } from 'lucide-react';
import { motion } from 'framer-motion';
import axios from 'axios';
import { useAppContext } from '../context/AppContext';

const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000';

const SECURITY_QUESTIONS = [
  "What is your mother's maiden name?",
  "What was the name of your first pet?",
  "What is the name of the town where you were born?",
  "What was your first school's name?",
  "What is your favourite book?",
  "What was your childhood nickname?",
];

const Register = () => {
  const navigate = useNavigate();
  const { login } = useAppContext();

  const [form, setForm] = useState({
    name: '',
    username: '',
    dob: '',
    mobile: '',
    address: '',
    email: '',
    password: '',
    confirm_password: '',
  });
  const [selectedQuestions, setSelectedQuestions] = useState<string[]>(['', '', '']);
  const [answers, setAnswers] = useState<string[]>(['', '', '']);
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const update = (field: string, value: string) => setForm({ ...form, [field]: value });

  const handleQuestionChange = (index: number, question: string) => {
    const next = [...selectedQuestions];
    next[index] = question;
    setSelectedQuestions(next);
  };

  const handleAnswerChange = (index: number, value: string) => {
    const next = [...answers];
    next[index] = value;
    setAnswers(next);
  };

  const validate = (): string | null => {
    if (form.password !== form.confirm_password) return 'Passwords do not match';
    if (form.password.length < 6) return 'Password must be at least 6 characters';
    if (!/^\d{10}$/.test(form.mobile)) return 'Mobile number must be exactly 10 digits';
    if (selectedQuestions.some((q) => !q)) return 'Please select 3 security questions';
    if (answers.some((a) => !a.trim())) return 'Please answer all 3 security questions';
    // ensure questions are unique
    if (new Set(selectedQuestions).size !== 3) return 'Please select 3 different security questions';
    return null;
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    const validationError = validate();
    if (validationError) {
      setError(validationError);
      return;
    }
    setError('');
    setLoading(true);
    try {
      const security_questions = selectedQuestions.map((q, i) => ({
        question: q,
        answer: answers[i].trim(),
      }));
      const res = await axios.post(`${API_BASE}/auth/register`, {
        ...form,
        security_questions,
      });
      login(res.data.token, res.data.user);
      navigate('/');
    } catch (err: any) {
      const detail = err?.response?.data?.detail;
      setError(typeof detail === 'string' ? detail : 'Registration failed. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center px-4 py-12 bg-gradient-to-br from-blue-50 via-white to-indigo-50">
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        className="w-full max-w-2xl"
      >
        <div className="text-center mb-8">
          <div className="inline-flex items-center justify-center w-14 h-14 bg-blue-600 rounded-2xl mb-4 shadow-lg shadow-blue-200">
            <Pill className="w-8 h-8 text-white" />
          </div>
          <h1 className="text-3xl font-black text-blue-900">
            Drug<span className="text-blue-600">Interact</span>
          </h1>
          <p className="text-gray-500 mt-2">Create your account</p>
        </div>

        <div className="bg-white rounded-3xl shadow-xl p-8 border border-gray-100">
          <h2 className="text-xl font-bold text-gray-900 mb-6">Register</h2>

          {error && (
            <div className="bg-red-50 border border-red-200 text-red-700 text-sm rounded-xl px-4 py-3 mb-4">
              {error}
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-5">
            <div className="grid md:grid-cols-2 gap-5">
              <div>
                <label className="block text-sm font-semibold text-gray-700 mb-2">Name</label>
                <input
                  type="text"
                  value={form.name}
                  onChange={(e) => update('name', e.target.value)}
                  required
                  className="w-full p-4 bg-white text-gray-900 border border-gray-200 rounded-2xl focus:ring-2 focus:ring-blue-500 outline-none transition placeholder:text-gray-400"
                  placeholder="Full name"
                />
              </div>
              <div>
                <label className="block text-sm font-semibold text-gray-700 mb-2">Username</label>
                <input
                  type="text"
                  value={form.username}
                  onChange={(e) => update('username', e.target.value)}
                  required
                  className="w-full p-4 bg-white text-gray-900 border border-gray-200 rounded-2xl focus:ring-2 focus:ring-blue-500 outline-none transition placeholder:text-gray-400"
                  placeholder="Username"
                />
              </div>
            </div>

            <div className="grid md:grid-cols-2 gap-5">
              <div>
                <label className="block text-sm font-semibold text-gray-700 mb-2">Date of Birth</label>
                <input
                  type="date"
                  value={form.dob}
                  onChange={(e) => update('dob', e.target.value)}
                  required
                  className="w-full p-4 bg-white text-gray-900 border border-gray-200 rounded-2xl focus:ring-2 focus:ring-blue-500 outline-none transition"
                />
              </div>
              <div>
                <label className="block text-sm font-semibold text-gray-700 mb-2">Mobile Number</label>
                <input
                  type="tel"
                  value={form.mobile}
                  onChange={(e) => update('mobile', e.target.value)}
                  required
                  maxLength={10}
                  className="w-full p-4 bg-white text-gray-900 border border-gray-200 rounded-2xl focus:ring-2 focus:ring-blue-500 outline-none transition placeholder:text-gray-400"
                  placeholder="10-digit mobile number"
                />
              </div>
            </div>

            <div>
              <label className="block text-sm font-semibold text-gray-700 mb-2">Address</label>
              <textarea
                value={form.address}
                onChange={(e) => update('address', e.target.value)}
                required
                className="w-full p-4 bg-white text-gray-900 border border-gray-200 rounded-2xl focus:ring-2 focus:ring-blue-500 outline-none transition h-20 resize-none placeholder:text-gray-400"
                placeholder="Your address"
              />
            </div>

            <div>
              <label className="block text-sm font-semibold text-gray-700 mb-2">Email</label>
              <input
                type="email"
                value={form.email}
                onChange={(e) => update('email', e.target.value)}
                required
                className="w-full p-4 bg-white text-gray-900 border border-gray-200 rounded-2xl focus:ring-2 focus:ring-blue-500 outline-none transition placeholder:text-gray-400"
                placeholder="you@example.com"
              />
            </div>

            <div className="grid md:grid-cols-2 gap-5">
              <div>
                <label className="block text-sm font-semibold text-gray-700 mb-2">Password</label>
                <div className="relative">
                  <input
                    type={showPassword ? 'text' : 'password'}
                    value={form.password}
                    onChange={(e) => update('password', e.target.value)}
                    required
                    className="w-full p-4 pr-12 bg-white text-gray-900 border border-gray-200 rounded-2xl focus:ring-2 focus:ring-blue-500 outline-none transition placeholder:text-gray-400"
                    placeholder="Min 6 characters"
                  />
                  <button
                    type="button"
                    onClick={() => setShowPassword(!showPassword)}
                    className="absolute right-4 top-1/2 -translate-y-1/2 text-gray-400 hover:text-gray-600"
                  >
                    {showPassword ? <EyeOff className="w-5 h-5" /> : <Eye className="w-5 h-5" />}
                  </button>
                </div>
              </div>
              <div>
                <label className="block text-sm font-semibold text-gray-700 mb-2">Confirm Password</label>
                <input
                  type={showPassword ? 'text' : 'password'}
                  value={form.confirm_password}
                  onChange={(e) => update('confirm_password', e.target.value)}
                  required
                  className="w-full p-4 bg-white text-gray-900 border border-gray-200 rounded-2xl focus:ring-2 focus:ring-blue-500 outline-none transition placeholder:text-gray-400"
                  placeholder="Re-enter password"
                />
              </div>
            </div>

            <div className="pt-2">
              <h3 className="text-sm font-bold text-gray-900 mb-3">Security Questions (for password recovery)</h3>
              <div className="space-y-4">
                {[0, 1, 2].map((i) => (
                  <div key={i} className="bg-gray-50 rounded-2xl p-4 border border-gray-100">
                    <label className="block text-xs font-semibold text-gray-600 mb-2">Question {i + 1}</label>
                    <select
                      value={selectedQuestions[i]}
                      onChange={(e) => handleQuestionChange(i, e.target.value)}
                      required
                      className="w-full p-3 bg-white text-gray-900 border border-gray-200 rounded-xl focus:ring-2 focus:ring-blue-500 outline-none transition mb-2"
                    >
                      <option value="">Select a question...</option>
                      {SECURITY_QUESTIONS.map((q) => (
                        <option key={q} value={q}>{q}</option>
                      ))}
                    </select>
                    <input
                      type="text"
                      value={answers[i]}
                      onChange={(e) => handleAnswerChange(i, e.target.value)}
                      required
                      className="w-full p-3 bg-white text-gray-900 border border-gray-200 rounded-xl focus:ring-2 focus:ring-blue-500 outline-none transition placeholder:text-gray-400"
                      placeholder="Your answer"
                    />
                  </div>
                ))}
              </div>
            </div>

            <button
              type="submit"
              disabled={loading}
              className="w-full bg-blue-600 text-white py-4 rounded-2xl font-bold hover:bg-blue-700 disabled:bg-gray-300 transition flex items-center justify-center gap-2 shadow-lg shadow-blue-100"
            >
              {loading ? <Loader2 className="animate-spin w-5 h-5" /> : <UserPlus className="w-5 h-5" />}
              {loading ? 'Creating account...' : 'Register'}
            </button>
          </form>

          <div className="mt-6 pt-6 border-t border-gray-100 text-center">
            <p className="text-sm text-gray-600">
              Already have an account?{' '}
              <Link to="/login" className="text-blue-600 hover:underline font-bold">
                Login here
              </Link>
            </p>
          </div>
        </div>
      </motion.div>
    </div>
  );
};

export default Register;
