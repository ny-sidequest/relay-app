import { createRoot } from 'react-dom/client'
import App from './App'
import './styles/base.css'
import './styles/teacher.css'
import './styles/parent.css'
import './styles/student.css'

createRoot(document.getElementById('root')!).render(<App />)
