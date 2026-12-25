import React, { useRef, useState } from 'react';
import '../styles/FarmerView.css';

function FarmerView({ data, isHindi }) {
  const audioRef = useRef(null);
  const [isPlaying, setIsPlaying] = useState(false);

  if (!data) return null;

  // Labels
  const L = {
    actionTitle: isHindi ? 'आज क्या करें?' : 'What should I do today?',
    whyTitle: isHindi ? 'क्यों?' : 'Why?',
    listen: isHindi ? 'सुनें' : 'Listen',
    stop: isHindi ? 'रोकें' : 'Stop',
    noAction: isHindi ? 'आज सलाह नहीं दी जा सकती।' : 'No recommendation available today.',
    noActionReason: isHindi 
      ? 'क्योंकि पर्याप्त बाजार जानकारी नहीं मिली। आवाज़ भी नहीं भेजी गई।' 
      : 'Because sufficient market data was not found. No voice message was generated.',
  };

  const getCropIcon = (crop) => {
    const icons = { 'Onion': '🧅', 'Tomato': '🍅', 'Potato': '🥔' };
    return icons[crop] || '🌾';
  };

  const cropName = isHindi && data.crop === 'Onion' ? 'प्याज़' 
                 : isHindi && data.crop === 'Tomato' ? 'टमाटर' 
                 : data.crop;

  // Handle Action display
  let actionText = '';
  let actionIcon = '';
  let actionClass = '';

  if (data.is_sufficient) {
    if (data.recommendation.action === 'SELL_TODAY') {
      actionText = isHindi ? 'आज बेचने पर विचार करें' : 'Consider selling today';
      actionIcon = '🟢';
      actionClass = 'action-sell';
    } else if (data.recommendation.action === 'CONSIDER_WAITING') {
      actionText = isHindi ? 'थोड़ा इंतज़ार करें' : 'Consider waiting';
      actionIcon = '🟡';
      actionClass = 'action-wait';
    }
  }

  const toggleAudio = () => {
    if (audioRef.current) {
      if (isPlaying) {
        audioRef.current.pause();
        audioRef.current.currentTime = 0;
      } else {
        audioRef.current.play();
      }
      setIsPlaying(!isPlaying);
    }
  };

  // No Action State
  if (!data.is_sufficient) {
    return (
      <div className="farmer-view-card no-action-state">
        <div className="crop-header">
          <span className="crop-icon">{getCropIcon(data.crop)}</span>
          <h2>{cropName}</h2>
        </div>
        
        <div className="action-box">
          <h3 className="section-label">{L.actionTitle}</h3>
          <div className="action-result action-none">
            <span className="action-icon">⚪</span>
            <span className="action-text">{L.noAction}</span>
          </div>
        </div>

        <div className="no-action-reason">
          {L.noActionReason}
        </div>
      </div>
    );
  }

  // Actionable State
  return (
    <div className="farmer-view-card">
      <div className="crop-header">
        <span className="crop-icon">{getCropIcon(data.crop)}</span>
        <h2>{cropName}</h2>
      </div>

      <div className="action-box">
        <h3 className="section-label">{L.actionTitle}</h3>
        <div className={`action-result ${actionClass}`}>
          <span className="action-icon">{actionIcon}</span>
          <span className="action-text">{actionText}</span>
        </div>
      </div>

      <div className="mandi-box">
        <span className="mandi-icon">📍</span>
        <span className="mandi-name">
          {isHindi ? 'पिंपलगांव बसवंत मंडी' : data.evidence?.candidate_mandi + ' Mandi'}
        </span>
      </div>

      {data.audio && data.audio.url && (
        <div className="voice-box">
          <button className={`play-btn ${isPlaying ? 'playing' : ''}`} onClick={toggleAudio}>
            <span className="play-icon">{isPlaying ? '⏹' : '🔊'}</span>
            <span className="play-text">{isPlaying ? L.stop : L.listen}</span>
          </button>
          <audio 
            ref={audioRef} 
            src={data.audio.url} 
            onEnded={() => setIsPlaying(false)} 
          />
          
          <div className="transcript-box">
            {data.audio.transcript || data.recommendation.voice_message}
          </div>
        </div>
      )}

      <div className="why-box">
        <h3 className="section-label">{L.whyTitle}</h3>
        {!isHindi && <p className="short-reason">{data.recommendation.reason_short}</p>}
        
        <div className="simple-stats">
          <div className="stat-item">
            <span className="stat-icon">📈</span>
            <div className="stat-details">
              <span className="stat-label">{isHindi ? 'भाव का रुझान' : 'Price Trend'}</span>
              <span className="stat-value">{isHindi && data.evidence?.trend === 'RISING' ? '↗ ऊपर' : data.evidence?.trend}</span>
            </div>
          </div>
          <div className="stat-item">
            <span className="stat-icon">💰</span>
            <div className="stat-details">
              <span className="stat-label">{isHindi ? 'अनुमानित मूल्य' : 'Est. Price'}</span>
              <span className="stat-value">₹{data.evidence?.net_value_estimate}/q</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

export default FarmerView;
