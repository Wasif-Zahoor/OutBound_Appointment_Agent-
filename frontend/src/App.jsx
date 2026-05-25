import React, { useState, useEffect } from 'react'
import { api } from './api'
import CallForm from './components/CallForm'
import CallStatus from './components/CallStatus'

function App() {
  const [scenarios, setScenarios] = useState([])
  const [activeCall, setActiveCall] = useState(null)
  const [isLoading, setIsLoading] = useState(false)
  const [error, setError] = useState(null)

  // Fetch scenarios on mount
  useEffect(() => {
    const fetchScenarios = async () => {
      try {
        const response = await api.get('/call/scenarios')
        setScenarios(response.data)
      } catch (err) {
        console.error('Failed to fetch scenarios:', err)
        setError('Failed to load scenarios. Please refresh the page.')
      }
    }

    fetchScenarios()
  }, [])

  // Auto-dismiss error toast after 5 seconds
  useEffect(() => {
    if (error) {
      const timer = setTimeout(() => setError(null), 5000)
      return () => clearTimeout(timer)
    }
  }, [error])

  const handleCallInitiated = (callData) => {
    setActiveCall(callData)
    setIsLoading(false)
  }

  const handleCallEnded = () => {
    setActiveCall(null)
  }

  const handleError = (errorMessage) => {
    setError(errorMessage)
    setIsLoading(false)
  }

  return (
    <div className="container">
      <header className="header">
        <div className="header-left">
          <h1 className="header-title">MedCall</h1>
          <p className="header-subtitle">Voice AI Agent</p>
        </div>
        <div className="header-right">
          <div className="live-indicator"></div>
          <span className="live-badge">LIVE</span>
        </div>
      </header>

      <main>
        {!activeCall ? (
          <CallForm
            scenarios={scenarios}
            onCallInitiated={handleCallInitiated}
            onError={handleError}
            isLoading={isLoading}
            setIsLoading={setIsLoading}
          />
        ) : (
          <CallStatus call={activeCall} onCallEnded={handleCallEnded} />
        )}
      </main>

      {error && (
        <div className="toast">
          <span>{error}</span>
          <button className="toast-close" onClick={() => setError(null)}>
            ×
          </button>
        </div>
      )}
    </div>
  )
}

export default App
