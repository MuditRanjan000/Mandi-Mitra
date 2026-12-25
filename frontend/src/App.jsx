import React, { useState, useEffect } from 'react';
import Onboarding from './components/Onboarding';
import FarmerView from './components/FarmerView';
import TechnicalView from './components/TechnicalView';
import demoFixture from './data/demo_fixture.json';
import './styles/main.css';

function App() {
  const [selectedLanguage, setSelectedLanguage] = useState(null); // 'hi-IN' or 'en-IN'
  const [showTechnical, setShowTechnical] = useState(false);
  const [data, setData] = useState(null);
  const [testMode, setTestMode] = useState('actionable'); // 'actionable' or 'no-action'

  useEffect(() => {
    if (demoFixture && demoFixture.recommendations) {
      setData(demoFixture.recommendations);
    }
  }, []);

  if (!data) {
    return <div className="container" style={{ textAlign: 'center' }}>Loading...</div>;
  }

  // Filter the current record based on language and test mode
  let currentRecord = null;
  if (testMode === 'no-action') {
    currentRecord = data.find(r => r.action === 'SKIPPED_INSUFFICIENT_EVIDENCE');
  } else if (selectedLanguage) {
    currentRecord = data.find(r => 
      r.recommendation && 
      r.recommendation.language && 
      (selectedLanguage === 'hi-IN' ? r.recommendation.language.toLowerCase() === 'hindi' : r.recommendation.language.toLowerCase() === 'english')
    );
  }

  if (!selectedLanguage) {
    return <Onboarding onSelectLanguage={setSelectedLanguage} />;
  }

  const isHindi = selectedLanguage === 'hi-IN';

  return (
    <div className="container">
      {/* Top Bar */}
      <header className="app-header">
        <div className="logo-area">
          <span className="logo-icon">🌿</span>
          <span className="logo-text">Mandi Mitra</span>
        </div>
        <button className="lang-switcher" onClick={() => setSelectedLanguage(null)}>
          {isHindi ? 'English / अन्य भाषाएँ' : 'हिंदी / Other Languages'}
        </button>
      </header>

      {/* Primary Farmer View */}
      <main className="main-content">
        <FarmerView data={currentRecord} isHindi={isHindi} />
      </main>

      {/* Technical Toggle */}
      <div className="technical-toggle-container">
        <button 
          className="technical-toggle-btn"
          onClick={() => setShowTechnical(!showTechnical)}
        >
          {showTechnical ? '▲ Hide Details (For Judges)' : '▼ Show Details (For Judges)'}
        </button>
      </div>

      {showTechnical && (
        <section className="technical-section">
          <div className="test-controls">
            <span>Test Scenario:</span>
            <button 
              className={`test-btn ${testMode === 'actionable' ? 'active' : ''}`}
              onClick={() => setTestMode('actionable')}
            >
              Actionable
            </button>
            <button 
              className={`test-btn ${testMode === 'no-action' ? 'active' : ''}`}
              onClick={() => setTestMode('no-action')}
            >
              No-Action
            </button>
          </div>
          <TechnicalView data={currentRecord} />
        </section>
      )}

      {/* Footer */}
      <footer className="app-footer">
        <p><strong>Note:</strong> This is a credential-free static demo powered by AWS Step Functions, Bedrock, and Polly.</p>
      </footer>
    </div>
  );
}

export default App;
