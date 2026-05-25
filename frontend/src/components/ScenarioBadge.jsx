import React from 'react'

function ScenarioBadge({ label, description, selected, onClick }) {
  return (
    <button
      className={`scenario-badge ${selected ? 'selected' : ''}`}
      onClick={onClick}
      type="button"
    >
      {label}
      <div className="scenario-tooltip">{description}</div>
    </button>
  )
}

export default ScenarioBadge
