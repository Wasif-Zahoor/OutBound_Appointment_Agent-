import React, { useState, useEffect } from 'react'
import { api } from '../api'

function CallStatus({ call, onCallEnded }) {
  const [currentStatus, setCurrentStatus] = useState(call.status)
  const [elapsedSeconds, setElapsedSeconds] = useState(0)
  const [isEnding, setIsEnding] = useState(false)

  // Poll for status updates
  useEffect(() => {
    if (!call || currentStatus === 'completed' || currentStatus === 'failed' || currentStatus === 'no-answer') {
      return
    }

    const pollInterval = setInterval(async () => {
      try {
        const response = await api.get(`/call/status/${call.call_id}`)
        setCurrentStatus(response.data.status)
      } catch (err) {
        console.error('Failed to poll call status:', err)
      }
    }, 3000)

    return () => clearInterval(pollInterval)
  }, [call, currentStatus])

  // Timer for elapsed seconds
  useEffect(() => {
    const timerInterval = setInterval(() => {
      setElapsedSeconds((prev) => prev + 1)
    }, 1000)

    return () => clearInterval(timerInterval)
  }, [])

  // Format elapsed time as MM:SS
  const formatTime = (seconds) => {
    const minutes = Math.floor(seconds / 60)
    const secs = seconds % 60
    return `${String(minutes).padStart(2, '0')}:${String(secs).padStart(2, '0')}`
  }

  // Get status display info
  const getStatusInfo = () => {
    const statusMap = {
      queued: {
        label: 'Queued',
        color: 'warning',
        icon: '●',
      },
      ringing: {
        label: 'Dialing patient...',
        color: 'warning',
        icon: '●',
      },
      'in-progress': {
        label: 'Call in progress',
        color: 'in-progress',
        icon: '●',
        pulsing: true,
      },
      completed: {
        label: 'Call completed',
        color: 'completed',
        icon: '✓',
      },
      failed: {
        label: 'Call failed',
        color: 'failed',
        icon: '✗',
      },
      'no-answer': {
        label: 'No answer',
        color: 'no-answer',
        icon: '○',
      },
      busy: {
        label: 'Line busy',
        color: 'busy',
        icon: '○',
      },
    }
    return statusMap[currentStatus] || statusMap['failed']
  }

  // Get Sofia status message
  const getSofiaMessage = () => {
    const messages = {
      queued: 'Preparing to dial...',
      ringing: 'Ready and waiting for patient to answer...',
      'in-progress': 'Actively speaking with patient',
      completed: 'Call concluded successfully',
      failed: 'Call could not be completed',
      'no-answer': 'Patient did not answer',
      busy: 'Line was busy',
    }
    return messages[currentStatus] || 'Processing call'
  }

  const statusInfo = getStatusInfo()

  const handleEndCall = async () => {
    setIsEnding(true)
    try {
      await api.delete(`/call/${call.call_id}`)
      onCallEnded()
    } catch (err) {
      console.error('Failed to end call:', err)
      setIsEnding(false)
    }
  }

  return (
    <div className="card">
      <div className="card-header">
        <h2 className="card-title">Call in Progress</h2>
      </div>

      {/* Status Badge */}
      <div className={`status-badge ${statusInfo.color}`}>
        <span className={`status-icon ${statusInfo.pulsing ? 'pulsing' : ''}`}>
          {statusInfo.icon}
        </span>
        {statusInfo.label}
      </div>

      {/* Info Grid */}
      <div className="info-grid">
        <div className="info-item">
          <span className="info-label">Call ID</span>
          <span className="info-value">{call.call_id}</span>
        </div>
        <div className="info-item">
          <span className="info-label">Room Name</span>
          <span className="info-value">{call.room_name}</span>
        </div>
        <div className="info-item">
          <span className="info-label">Status</span>
          <span className="info-value">{currentStatus.toUpperCase()}</span>
        </div>
        <div className="info-item">
          <span className="info-label">Duration</span>
          <span className="info-value">{formatTime(elapsedSeconds)}</span>
        </div>
      </div>

      {/* Sofia Status Box */}
      <div className="sofia-box">
        <div className="sofia-label">Sofia — AI Agent</div>
        <div className="sofia-status">{getSofiaMessage()}</div>
      </div>

      {/* End Call Button */}
      <button
        className="btn btn-danger"
        onClick={handleEndCall}
        disabled={isEnding || currentStatus === 'completed' || currentStatus === 'failed'}
        style={{ marginTop: '24px' }}
      >
        {isEnding ? 'Ending...' : 'End Call'}
      </button>
    </div>
  )
}

export default CallStatus
