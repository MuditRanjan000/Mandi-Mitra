import React from 'react';
import '../styles/Onboarding.css';

function Onboarding({ onSelectLanguage }) {
  return (
    <div className="onboarding-container">
      <div className="onboarding-content">
        <h1 className="onboarding-title">मंडी का भाव समझिए।<br/>बेचने का सही समय जानिए।</h1>
        
        <div className="language-card">
          <h2>आप किस भाषा में जानकारी चाहते हैं?</h2>
          <div className="language-buttons">
            <button 
              className="lang-btn primary-lang" 
              onClick={() => onSelectLanguage('hi-IN')}
            >
              हिंदी
            </button>
            <button 
              className="lang-btn secondary-lang" 
              onClick={() => onSelectLanguage('en-IN')}
            >
              English
            </button>
          </div>
          
          <div className="planned-languages">
            <h3>Planned regional language support:</h3>
            <div className="regional-grid">
              <span>मराठी</span>
              <span>ਪੰਜਾਬੀ</span>
              <span>বাংলা</span>
              <span>தமிழ்</span>
              <span>తెలుగు</span>
              <span>ગુજરાતી</span>
              <span>ಕನ್ನಡ</span>
              <span>മലയാളം</span>
              <span>ଓଡ଼ିଆ</span>
            </div>
            <p className="architecture-note">Built for India's languages with an extensible regional TTS architecture.</p>
          </div>
        </div>
      </div>
    </div>
  );
}

export default Onboarding;
