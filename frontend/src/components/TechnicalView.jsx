import React from 'react';
import EvidenceView from './EvidenceView';
import Architecture from './Architecture';
import '../styles/TechnicalView.css';

function TechnicalView({ data }) {
  if (!data) return null;

  return (
    <div className="technical-view-container">
      <h2>Technical Details (For Judges)</h2>
      <p className="technical-intro">
        This section exposes the internal state, deterministic logic, and architecture powering the decision above.
        In a production environment, farmers would never see this view.
      </p>

      {data.is_sufficient ? (
        <EvidenceView data={data} />
      ) : (
        <div className="card">
          <h3>SufficiencyGate Result</h3>
          <pre>{JSON.stringify(data, null, 2)}</pre>
        </div>
      )}

      <hr className="divider" />
      <Architecture />
    </div>
  );
}

export default TechnicalView;
