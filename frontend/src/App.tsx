import { BrowserRouter, Route, Routes } from 'react-router-dom'
import DemoDrawer from './components/DemoDrawer'
import FrameBridge from './components/FrameBridge'
import { LiveProvider } from './lib/live'
import { embedded } from './lib/speech'
import Demo from './pages/Demo'
import Home, { TeacherChooser } from './pages/Home'
import Parent from './pages/Parent'
import StudentHome from './pages/student/Home'
import Leg from './pages/student/Leg'
import ClassPage from './pages/teacher/ClassPage'
import Doorbell from './pages/teacher/Doorbell'
import Homework from './pages/teacher/Homework'
import Log from './pages/teacher/Log'
import Report from './pages/teacher/Report'
import Today from './pages/teacher/Today'

export default function App() {
  return (
    <LiveProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<Home />} />
          <Route path="/demo" element={<Demo />} />
          <Route path="/teacher" element={<TeacherChooser />} />
          <Route path="/wa/teacher/:id" element={<Doorbell />} />
          <Route path="/teacher/:id" element={<Today />} />
          <Route path="/teacher/:id/log/:section" element={<Log />} />
          <Route path="/teacher/:id/homework/:section" element={<Homework />} />
          <Route path="/teacher/:id/report/:section?" element={<Report />} />
          <Route path="/teacher/:id/classes/:section?" element={<ClassPage />} />
          <Route path="/student/:id" element={<StudentHome />} />
          <Route path="/student/:id/:leg" element={<Leg />} />
          <Route path="/parent/:id" element={<Parent />} />
          <Route path="*" element={<div className="state"><b>Page not found</b><a href="/">Back to home</a></div>} />
        </Routes>
        {embedded ? <FrameBridge /> : <DemoDrawer />}
      </BrowserRouter>
    </LiveProvider>
  )
}
