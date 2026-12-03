import { BrowserRouter as Router, Routes, Route, Link, useNavigate, useLocation } from 'react-router-dom';
import { Pill, LogOut, User } from 'lucide-react';
import { AppProvider, useAppContext } from './context/AppContext';
import Home from './pages/Home';
import InputPage from './pages/InputPage';
import PatientPage from './pages/PatientPage';
import ResultPage from './pages/ResultPage';
import Methodology from './pages/Methodology';
import Login from './pages/Login';
import Register from './pages/Register';
import Profile from './pages/Profile';
import ForgotPassword from './pages/ForgotPassword';
import type { ReactNode } from 'react';

// Pages that should NOT show the navbar/footer (auth pages)
const isAuthPage = (path: string) =>
  path === '/login' || path === '/register' || path === '/forgot-password';

const ProtectedRoute = ({ children }: { children: ReactNode }) => {
  const { user } = useAppContext();
  const navigate = useNavigate();
  if (!user) {
    navigate('/login');
    return null;
  }
  return <>{children}</>;
};

const Navbar = () => {
  const { user, logout } = useAppContext();
  const navigate = useNavigate();
  const handleLogout = () => {
    logout();
    navigate('/login');
  };
  return (
    <nav className="bg-white border-b border-gray-100 sticky top-0 z-50">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex justify-between h-20 items-center">
          <Link to="/" className="flex items-center gap-2 group">
            <div className="w-10 h-10 bg-blue-600 rounded-xl flex items-center justify-center text-white shadow-lg shadow-blue-200 group-hover:bg-blue-700 transition">
              <Pill className="w-6 h-6" />
            </div>
            <span className="text-xl font-black text-blue-900 tracking-tight">Drug<span className="text-blue-600">Interact</span></span>
          </Link>
          <div className="hidden md:flex items-center gap-8">
            <Link to="/" className="text-sm font-bold text-gray-500 hover:text-blue-600 transition">Home</Link>
            <Link to="/input" className="text-sm font-bold text-gray-500 hover:text-blue-600 transition">Analyzer</Link>
            <Link to="/methodology" className="text-sm font-bold text-gray-500 hover:text-blue-600 transition">Methodology</Link>
            {user ? (
              <div className="flex items-center gap-3">
                <Link to="/profile" className="flex items-center gap-2 text-sm font-bold text-gray-700 hover:text-blue-600 transition">
                  <div className="w-8 h-8 bg-blue-100 text-blue-600 rounded-full flex items-center justify-center">
                    <User className="w-4 h-4" />
                  </div>
                  {user.name}
                </Link>
                <button onClick={handleLogout} className="flex items-center gap-1 text-sm font-bold text-red-500 hover:text-red-700 transition">
                  <LogOut className="w-4 h-4" /> Logout
                </button>
              </div>
            ) : (
              <Link to="/login" className="bg-blue-50 text-blue-600 px-5 py-2.5 rounded-xl text-sm font-bold hover:bg-blue-100 transition">
                Login
              </Link>
            )}
          </div>
        </div>
      </div>
    </nav>
  );
};

function AppContent() {
  const location = useLocation();
  const hideChrome = isAuthPage(location.pathname);

  return (
    <div className="min-h-screen bg-[#F8FAFC] font-sans text-gray-900 flex flex-col">
      {!hideChrome && <Navbar />}
      <main className={`flex-1 ${hideChrome ? '' : 'py-10'}`}>
        <Routes>
          <Route path="/login" element={<Login />} />
          <Route path="/register" element={<Register />} />
          <Route path="/forgot-password" element={<ForgotPassword />} />
          <Route path="/" element={<ProtectedRoute><Home /></ProtectedRoute>} />
          <Route path="/input" element={<ProtectedRoute><InputPage /></ProtectedRoute>} />
          <Route path="/patient" element={<ProtectedRoute><PatientPage /></ProtectedRoute>} />
          <Route path="/result" element={<ProtectedRoute><ResultPage /></ProtectedRoute>} />
          <Route path="/methodology" element={<ProtectedRoute><Methodology /></ProtectedRoute>} />
          <Route path="/profile" element={<ProtectedRoute><Profile /></ProtectedRoute>} />
        </Routes>
      </main>
    </div>
  );
}

function App() {
  return (
    <AppProvider>
      <Router>
        <AppContent />
      </Router>
    </AppProvider>
  );
}

export default App;
