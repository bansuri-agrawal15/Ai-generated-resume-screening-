import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import Landing from './pages/Landing';
import Login from './pages/Login';
import Register from './pages/Register';
import Dashboard from './pages/Dashboard';
import JobDescription from './pages/JobDescription';
import UploadResume from './pages/UploadResume';
import Results from './pages/Results';
import CandidateProfile from './pages/CandidateProfile';
import Analytics from './pages/Analytics';
import Reports from './pages/Reports';
import Settings from './pages/Settings';
import { session } from './services/api';

/** Private pages require a signed-in recruiter. */
function Protected({ children }) {
  return session.isAuthenticated() ? children : <Navigate to="/login" replace />;
}

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<Landing />} />
        <Route path="/login" element={<Login />} />
        <Route path="/register" element={<Register />} />
        <Route path="/dashboard" element={<Protected><Dashboard /></Protected>} />
        <Route path="/jobs" element={<Protected><JobDescription /></Protected>} />
        <Route path="/upload" element={<Protected><UploadResume /></Protected>} />
        <Route path="/candidates" element={<Protected><Results /></Protected>} />
        <Route path="/candidates/:id" element={<Protected><CandidateProfile /></Protected>} />
        <Route path="/analytics" element={<Protected><Analytics /></Protected>} />
        <Route path="/reports" element={<Protected><Reports /></Protected>} />
        <Route path="/settings" element={<Protected><Settings /></Protected>} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </BrowserRouter>
  );
}
