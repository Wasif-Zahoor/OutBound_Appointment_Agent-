import React, { useState } from 'react'
import { api } from '../api'
import ScenarioBadge from './ScenarioBadge'

function CallForm({ scenarios, onCallInitiated, onError, isLoading, setIsLoading }) {
  const [phoneNumber, setPhoneNumber] = useState('')
  const [patientName, setPatientName] = useState('')
  const [doctorName, setDoctorName] = useState('')
  const [appointmentDate, setAppointmentDate] = useState('')
  const [appointmentTime, setAppointmentTime] = useState('')
  const [clinicName, setClinicName] = useState('Greenfield Medical Clinic')
  const [selectedScenario, setSelectedScenario] = useState(
    scenarios.length > 0 ? scenarios[0].id : 'appointment_reminder'
  )
  const [errors, setErrors] = useState({})

  const validateForm = () => {
    const newErrors = {}

    // Phone number validation
    const phoneRegex = /^\+[1-9]\d{9,14}$/
    if (!phoneNumber) {
      newErrors.phoneNumber = 'Phone number is required'
    } else if (!phoneRegex.test(phoneNumber)) {
      newErrors.phoneNumber = 'Invalid phone format (use E.164, e.g., +12125551234)'
    }

    // Patient name
    if (!patientName.trim()) {
      newErrors.patientName = 'Patient name is required'
    }

    // Doctor name
    if (!doctorName.trim()) {
      newErrors.doctorName = 'Doctor name is required'
    }

    // Appointment date
    if (!appointmentDate) {
      newErrors.appointmentDate = 'Date is required'
    }

    // Appointment time
    if (!appointmentTime) {
      newErrors.appointmentTime = 'Time is required'
    }

    setErrors(newErrors)
    return Object.keys(newErrors).length === 0
  }

  const handleSubmit = async (e) => {
    e.preventDefault()

    if (!validateForm()) {
      return
    }

    setIsLoading(true)

    try {
      const response = await api.post('/call/initiate', {
        phone_number: phoneNumber,
        scenario: selectedScenario,
        patient_name: patientName,
        appointment_date: appointmentDate,
        appointment_time: appointmentTime,
        doctor_name: doctorName,
        clinic_name: clinicName,
      })

      onCallInitiated(response.data)
      // Reset form
      setPhoneNumber('')
      setPatientName('')
      setDoctorName('')
      setAppointmentDate('')
      setAppointmentTime('')
      setErrors({})
    } catch (err) {
      const errorMessage = err.response?.data?.detail || 'Failed to initiate call'
      onError(errorMessage)
    }
  }

  return (
    <div className="card">
      <div className="card-header">
        <h2 className="card-title">Initiate Outbound Call</h2>
        <p className="card-description">
          Enter patient and appointment details to begin an automated reminder call
        </p>
      </div>

      <form onSubmit={handleSubmit}>
        {/* Phone Number */}
        <div className="form-group form-grid form-grid-full">
          <div>
            <label className="form-label">Patient Phone Number</label>
            <input
              type="tel"
              className={`form-input ${errors.phoneNumber ? 'error' : ''}`}
              placeholder="+1 234 567 8900"
              value={phoneNumber}
              onChange={(e) => {
                setPhoneNumber(e.target.value)
                if (errors.phoneNumber) {
                  setErrors({ ...errors, phoneNumber: '' })
                }
              }}
              disabled={isLoading}
            />
            <div className="form-helper">E.164 format required (e.g., +12125551234)</div>
            {errors.phoneNumber && (
              <div className="form-error">
                <span>⚠</span> {errors.phoneNumber}
              </div>
            )}
          </div>
        </div>

        {/* Patient Name and Doctor Name */}
        <div className="form-grid">
          <div>
            <label className="form-label">Patient Name</label>
            <input
              type="text"
              className={`form-input ${errors.patientName ? 'error' : ''}`}
              placeholder="John Smith"
              value={patientName}
              onChange={(e) => {
                setPatientName(e.target.value)
                if (errors.patientName) {
                  setErrors({ ...errors, patientName: '' })
                }
              }}
              disabled={isLoading}
            />
            {errors.patientName && (
              <div className="form-error">
                <span>⚠</span> {errors.patientName}
              </div>
            )}
          </div>
          <div>
            <label className="form-label">Doctor Name</label>
            <input
              type="text"
              className={`form-input ${errors.doctorName ? 'error' : ''}`}
              placeholder="Dr. Sarah Johnson"
              value={doctorName}
              onChange={(e) => {
                setDoctorName(e.target.value)
                if (errors.doctorName) {
                  setErrors({ ...errors, doctorName: '' })
                }
              }}
              disabled={isLoading}
            />
            {errors.doctorName && (
              <div className="form-error">
                <span>⚠</span> {errors.doctorName}
              </div>
            )}
          </div>
        </div>

        {/* Appointment Date and Time */}
        <div className="form-grid">
          <div>
            <label className="form-label">Appointment Date</label>
            <input
              type="date"
              className={`form-input ${errors.appointmentDate ? 'error' : ''}`}
              value={appointmentDate}
              onChange={(e) => {
                setAppointmentDate(e.target.value)
                if (errors.appointmentDate) {
                  setErrors({ ...errors, appointmentDate: '' })
                }
              }}
              disabled={isLoading}
            />
            {errors.appointmentDate && (
              <div className="form-error">
                <span>⚠</span> {errors.appointmentDate}
              </div>
            )}
          </div>
          <div>
            <label className="form-label">Appointment Time</label>
            <input
              type="time"
              className={`form-input ${errors.appointmentTime ? 'error' : ''}`}
              value={appointmentTime}
              onChange={(e) => {
                setAppointmentTime(e.target.value)
                if (errors.appointmentTime) {
                  setErrors({ ...errors, appointmentTime: '' })
                }
              }}
              disabled={isLoading}
            />
            {errors.appointmentTime && (
              <div className="form-error">
                <span>⚠</span> {errors.appointmentTime}
              </div>
            )}
          </div>
        </div>

        {/* Clinic Name and Scenario */}
        <div className="form-grid">
          <div>
            <label className="form-label">Clinic Name</label>
            <input
              type="text"
              className="form-input"
              placeholder="Greenfield Medical Clinic"
              value={clinicName}
              onChange={(e) => setClinicName(e.target.value)}
              disabled={isLoading}
            />
          </div>
          <div>
            <label className="form-label">Scenario</label>
            <select
              className="form-select"
              value={selectedScenario}
              onChange={(e) => setSelectedScenario(e.target.value)}
              disabled={isLoading}
            >
              {scenarios.map((scenario) => (
                <option key={scenario.id} value={scenario.id}>
                  {scenario.label}
                </option>
              ))}
            </select>
          </div>
        </div>

        {/* Scenario description */}
        {scenarios.length > 0 && (
          <div
            style={{
              marginBottom: '24px',
              padding: '12px',
              fontSize: '12px',
              color: 'var(--text-secondary)',
              background: 'rgba(13, 31, 56, 0.5)',
              border: '1px solid var(--border-primary)',
              borderRadius: '6px',
            }}
          >
            {scenarios.find((s) => s.id === selectedScenario)?.description}
          </div>
        )}

        {/* Submit Button */}
        <button type="submit" className="btn btn-primary" disabled={isLoading}>
          {isLoading && <div className="spinner"></div>}
          {isLoading ? 'Initiating Call...' : 'Initiate Call'}
        </button>
      </form>
    </div>
  )
}

export default CallForm
