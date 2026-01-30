import { Routes, Route, Navigate } from 'react-router-dom'
import Layout from './components/LayoutNew'
import Dashboard from './pages/DashboardNew'
import Jobs from './pages/Jobs'
import JobDetail from './pages/JobDetail'
import Profile from './pages/Profile'
import Resumes from './pages/Resumes'
import History from './pages/History'
import Settings from './pages/Settings'
import Analytics from './pages/Analytics'
import ResumeBuilder from './pages/ResumeBuilder'
import CoverLetterBuilder from './pages/CoverLetterBuilder'
import JobTracker from './pages/JobTracker'
import GmailIntegration from './pages/GmailIntegration'

function App() {
  return (
    <Routes>
      <Route path="/" element={<Layout />}>
        <Route index element={<Dashboard />} />
        <Route path="jobs" element={<Jobs />} />
        <Route path="jobs/:id" element={<JobDetail />} />
        <Route path="profile" element={<Profile />} />
        <Route path="resumes" element={<Resumes />} />
        <Route path="resume-builder" element={<ResumeBuilder />} />
        <Route path="cover-letter" element={<CoverLetterBuilder />} />
        <Route path="history" element={<History />} />
        <Route path="tracker" element={<JobTracker />} />
        <Route path="analytics" element={<Analytics />} />
        <Route path="gmail" element={<GmailIntegration />} />
        <Route path="settings" element={<Settings />} />
      </Route>
      
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}

export default App
