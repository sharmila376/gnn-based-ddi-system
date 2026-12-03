import { useNavigate, Link } from 'react-router-dom';
import { User, Mail, Phone, Calendar, MapPin, AtSign, ArrowLeft } from 'lucide-react';
import { motion } from 'framer-motion';
import { useAppContext } from '../context/AppContext';

const Profile = () => {
  const navigate = useNavigate();
  const { user } = useAppContext();

  if (!user) {
    return (
      <div className="text-center py-20">
        <p className="text-gray-500 mb-4">Please login to view your profile.</p>
        <Link to="/login" className="text-blue-600 font-bold">Go to Login</Link>
      </div>
    );
  }

  const fields = [
    { icon: User, label: 'Name', value: user.name },
    { icon: AtSign, label: 'Username', value: user.username },
    { icon: Mail, label: 'Email', value: user.email },
    { icon: Phone, label: 'Mobile', value: user.mobile },
    { icon: Calendar, label: 'Date of Birth', value: user.dob },
    { icon: MapPin, label: 'Address', value: user.address },
  ];

  return (
    <div className="max-w-3xl mx-auto px-4 py-8">
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        className="bg-white rounded-3xl shadow-xl p-8 border border-gray-100"
      >
        <button onClick={() => navigate('/')} className="flex items-center text-gray-500 hover:text-blue-600 mb-6 transition">
          <ArrowLeft className="w-4 h-4 mr-1" /> Back to Home
        </button>

        <div className="text-center mb-8">
          <div className="w-24 h-24 bg-gradient-to-br from-blue-500 to-indigo-600 rounded-full flex items-center justify-center mx-auto mb-4 shadow-lg shadow-blue-200">
            <span className="text-4xl font-black text-white">
              {user.name.charAt(0).toUpperCase()}
            </span>
          </div>
          <h2 className="text-2xl font-bold text-gray-900">{user.name}</h2>
          <p className="text-gray-500">@{user.username}</p>
        </div>

        <div className="grid md:grid-cols-2 gap-4">
          {fields.map((field) => (
            <div key={field.label} className="bg-gray-50 rounded-2xl p-4 border border-gray-100 flex items-start gap-3">
              <div className="w-10 h-10 bg-blue-100 text-blue-600 rounded-xl flex items-center justify-center shrink-0">
                <field.icon className="w-5 h-5" />
              </div>
              <div className="min-w-0">
                <p className="text-xs font-bold text-gray-400 uppercase tracking-wide">{field.label}</p>
                <p className="text-sm font-semibold text-gray-800 break-words">{field.value || '—'}</p>
              </div>
            </div>
          ))}
        </div>
      </motion.div>
    </div>
  );
};

export default Profile;
