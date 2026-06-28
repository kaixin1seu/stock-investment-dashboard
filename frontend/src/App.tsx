import { BrowserRouter as Router, Routes, Route } from 'react-router-dom'
import Dashboard from './pages/Dashboard'
import StrategyManagement from './pages/StrategyManagement'
import Navigation from './components/layout/Navigation'

function App() {
  return (
    <Router>
      <div className="min-h-screen bg-background-dark text-text-primary">
        <Navigation />
        <main className="pt-20 p-6">
          <Routes>
            <Route path="/" element={<Dashboard />} />
            <Route path="/strategy" element={<StrategyManagement />} />
          </Routes>
        </main>
      </div>
    </Router>
  )
}

export default App