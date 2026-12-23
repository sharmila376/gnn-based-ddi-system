import { createContext, useContext, useState, useEffect } from 'react';
import type { ReactNode } from 'react';

export interface User {
  id: string;
  name: string;
  username: string;
  dob: string;
  mobile: string;
  address: string;
  email: string;
}

interface AppContextType {
  drugs: any[];
  setDrugs: (drugs: any[]) => void;
  patientInfo: {
    age: string;
    conditions: string;
    diseases: string;
  };
  setPatientInfo: (info: any) => void;
  result: any;
  setResult: (result: any) => void;
  loading: boolean;
  setLoading: (loading: boolean) => void;
  // Auth
  user: User | null;
  token: string | null;
  login: (token: string, user: User) => void;
  logout: () => void;
}

const AppContext = createContext<AppContextType | undefined>(undefined);

const TOKEN_KEY = 'ddi_token';
const USER_KEY = 'ddi_user';

export const AppProvider = ({ children }: { children: ReactNode }) => {
  const [drugs, setDrugs] = useState<any[]>([]);
  const [patientInfo, setPatientInfo] = useState({
    age: '',
    conditions: '',
    diseases: ''
  });
  const [result, setResult] = useState<any>(null);
  const [loading, setLoading] = useState(false);

  const [user, setUser] = useState<User | null>(null);
  const [token, setToken] = useState<string | null>(null);

  useEffect(() => {
    const savedToken = sessionStorage.getItem(TOKEN_KEY);
    const savedUser = sessionStorage.getItem(USER_KEY);
    if (savedToken && savedUser) {
      setToken(savedToken);
      try {
        setUser(JSON.parse(savedUser));
      } catch {
        // ignore
      }
    }
  }, []);

  const login = (newToken: string, newUser: User) => {
    setToken(newToken);
    setUser(newUser);
    sessionStorage.setItem(TOKEN_KEY, newToken);
    sessionStorage.setItem(USER_KEY, JSON.stringify(newUser));
  };

  const logout = () => {
    setToken(null);
    setUser(null);
    sessionStorage.removeItem(TOKEN_KEY);
    sessionStorage.removeItem(USER_KEY);
  };

  return (
    <AppContext.Provider value={{
      drugs, setDrugs,
      patientInfo, setPatientInfo,
      result, setResult,
      loading, setLoading,
      user, token, login, logout
    }}>
      {children}
    </AppContext.Provider>
  );
};

export const useAppContext = () => {
  const context = useContext(AppContext);
  if (!context) throw new Error('useAppContext must be used within an AppProvider');
  return context;
};
