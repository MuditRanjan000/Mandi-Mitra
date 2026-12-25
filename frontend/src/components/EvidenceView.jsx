import React from 'react';

const EvidenceView = ({ data }) => {
  if (!data || !data.is_sufficient) return null;

  const { evidence } = data;
  if (!evidence) return null;

  return (
    <div className="card">
      <h4 style={{ marginBottom: '1rem', color: 'var(--text-secondary)' }}>Market Evidence</h4>
      
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1rem' }}>
        <div>
          <p className="text-muted">Target Mandi</p>
          <p style={{ fontWeight: 500 }}>{evidence.candidate_mandi}</p>
        </div>
        
        <div>
          <p className="text-muted">Market Trend</p>
          <span className={`badge ${evidence.trend === 'RISING' ? 'badge-success' : 'badge-neutral'}`}>
            {evidence.trend}
          </span>
        </div>

        <div>
          <p className="text-muted">Net Value Estimate</p>
          <p style={{ fontWeight: 500, fontSize: '1.2rem', color: 'var(--primary-color)' }}>
            ₹{evidence.net_value_estimate}
          </p>
        </div>

        <div>
          <p className="text-muted">Benchmark Mandis</p>
          <p style={{ fontSize: '0.9rem' }}>{evidence.benchmark_mandis.join(', ')}</p>
        </div>
      </div>
    </div>
  );
};

export default EvidenceView;
