// frontend/src/App.jsx (Final Version with Moods & Pre-generation)

import { useState, useEffect } from 'react';
import './App.css';

function App() {
  // State Management
  const [voices, setVoices] = useState([]);
  const [selectedVoice, setSelectedVoice] = useState('');
  const [userName, setUserName] = useState('');
  const [alarmTime, setAlarmTime] = useState('');
  const [selectedMood, setSelectedMood] = useState('witty'); // Replaces 'author'
  const [status, setStatus] = useState('Please set an alarm.');
  const [alarmPhase, setAlarmPhase] = useState('idle');
  const [alarmStage, setAlarmStage] = useState(1);
  const [alarmTimeoutId, setAlarmTimeoutId] = useState(null);
  const [sequenceId, setSequenceId] = useState(null);
  const [audioPlayer] = useState(new Audio());
  const [dreamEntry, setDreamEntry] = useState('');

  const moods = ['witty', 'kind', 'motivational', 'stern']; // Available moods

  // Fetch available voices on component mount
  useEffect(() => {
    const fetchVoices = async () => {
      try {
        const response = await fetch('http://localhost:8000/voices');
        const data = await response.json();
        if (data.voices && data.voices.length > 0) {
          setVoices(data.voices);
          setSelectedVoice(data.voices[0]);
        }
      } catch (error) {
        console.error("Failed to fetch voices:", error);
        setStatus("Error: Could not connect to the backend.");
      }
    };
    fetchVoices();
  }, []);

  // Set Alarm: Triggers the backend to pre-generate all audio files for the sequence
  const handleSetAlarm = async () => {
    if (!alarmTime || !userName) {
      setStatus("Please enter your name and a valid alarm time.");
      return;
    }
    setStatus("Setting up alarm and generating personalized audio...");
    setAlarmPhase('setting');

    try {
      // Call the setup endpoint, now sending 'mood' instead of 'author'
      const response = await fetch('http://localhost:8000/setup-alarm', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          voice_name: selectedVoice,
          user_name: userName,
          mood: selectedMood 
        }),
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || 'Failed to setup alarm.');

      setSequenceId(data.sequence_id);

      // Schedule the alarm trigger (same as before)
      const [hours, minutes] = alarmTime.split(':');
      const now = new Date();
      const alarmDate = new Date();
      alarmDate.setHours(hours, minutes, 0, 0);
      if (alarmDate < now) alarmDate.setDate(alarmDate.getDate() + 1);
      const timeToAlarm = alarmDate.getTime() - now.getTime();

      const timeoutId = setTimeout(() => playAlarmAudio(1, data.sequence_id), timeToAlarm);
      setAlarmTimeoutId(timeoutId);
      
      setAlarmPhase('set');
      setStatus(`Alarm set for ${alarmDate.toLocaleTimeString()}. Audio is ready.`);

    } catch (error) {
      console.error("Error setting up alarm:", error);
      setStatus(`Error: ${error.message}`);
      setAlarmPhase('idle');
    }
  };
  
  // Plays a pre-generated audio file by constructing its URL
  const playAlarmAudio = (stage, currentSequenceId) => {
    setStatus(`Wake up! (Stage ${stage})`);
    setAlarmPhase('ringing');
    setAlarmStage(stage);
    
    const audioUrl = `http://localhost:8000/get-audio/${currentSequenceId}/${stage}`;
    audioPlayer.src = audioUrl;
    audioPlayer.play();
    audioPlayer.onended = () => setStatus(`Alarm finished. Snooze or wake up.`);
  };

  // Snooze logic remains the same, just increments the stage
  const handleSnooze = () => {
    audioPlayer.pause();
    const snoozeMinutes = 1;
    setStatus(`Snoozed for ${snoozeMinutes} minute(s).`);
    setAlarmPhase('set');
    
    const nextStage = alarmStage + 1;
    const timeoutId = setTimeout(() => playAlarmAudio(nextStage, sequenceId), snoozeMinutes * 60 * 1000);
    setAlarmTimeoutId(timeoutId);
  };
  
  // Wake up logic remains the same, transitions to dream journal
  const handleWakeUp = () => {
    audioPlayer.pause();
    if (alarmTimeoutId) clearTimeout(alarmTimeoutId);
    setAlarmTimeoutId(null);
    setAlarmPhase('dream');
    setStatus("Great! You're awake. Did you have any interesting dreams?");
    
    // Play the pre-generated dream journal prompt (stage 4)
    playAlarmAudio(4, sequenceId);
  };
  
  const handleCancelAlarm = () => {
    if (alarmTimeoutId) clearTimeout(alarmTimeoutId);
    setAlarmTimeoutId(null);
    setAlarmPhase('idle');
    setStatus('Alarm canceled. Please set a new alarm.');
  };

  const handleSaveDream = () => {
    console.log("Dream journal entry saved:", dreamEntry);
    setStatus("Your dream has been saved. Have a great day!");
    setDreamEntry('');
  };

  return (
    <div className="container">
      <h1>AI Voice Assistant</h1>

      {['idle', 'setting'].includes(alarmPhase) && (
        <div className="card">
          <h2>Set a New Alarm</h2>
          <div className="form-group">
            <label htmlFor="voice-select">Cloned Voice:</label>
            <select id="voice-select" value={selectedVoice} onChange={(e) => setSelectedVoice(e.target.value)} disabled={alarmPhase === 'setting'}>
              {voices.map(voice => (<option key={voice} value={voice}>{voice}</option>))}
            </select>
          </div>
          {/* --- NEW: Mood Selector --- */}
          <div className="form-group">
            <label htmlFor="mood-select">Message Mood:</label>
            <select id="mood-select" value={selectedMood} onChange={(e) => setSelectedMood(e.target.value)} disabled={alarmPhase === 'setting'}>
              {moods.map(mood => (<option key={mood} value={mood} style={{textTransform: 'capitalize'}}>{mood}</option>))}
            </select>
          </div>
          <div className="form-group">
            <label htmlFor="name-input">Your Name:</label>
            <input id="name-input" type="text" value={userName} onChange={(e) => setUserName(e.target.value)} placeholder="E.g., Yash" disabled={alarmPhase === 'setting'} />
          </div>
          <div className="form-group">
            <label htmlFor="time-input">Alarm Time:</label>
            <input id="time-input" type="time" value={alarmTime} onChange={(e) => setAlarmTime(e.target.value)} disabled={alarmPhase === 'setting'} />
          </div>
          <button onClick={handleSetAlarm} disabled={alarmPhase === 'setting'}>
            {alarmPhase === 'setting' ? 'Generating Audio...' : 'Set Alarm'}
          </button>
        </div>
      )}

      {/* --- SET PHASE: Show the 'set' message and a cancel button --- */}
      {alarmPhase === 'set' && (
        <div className="card">
          <h2>Alarm Is Set</h2>
          <p>Your alarm will go off at the scheduled time.</p>
          <button onClick={handleCancelAlarm} style={{ backgroundColor: '#aa4a44' }}>Cancel Alarm</button>
        </div>
      )}

      {/* --- RINGING PHASE: Show the wake-up controls --- */}
      {alarmPhase === 'ringing' && (
        <div className="card">
          <h2>Wake Up, {userName}!</h2>
          <div className="wakeup-buttons">
            <button onClick={handleSnooze} style={{ backgroundColor: '#f39c12' }}>Snooze (1 min)</button>
            <button onClick={handleWakeUp} style={{ backgroundColor: '#2ecc71' }}>I'm Awake!</button>
          </div>
        </div>
      )}

      {/* --- DREAM JOURNAL PHASE --- */}
      {alarmPhase === 'dream' && (
        <div className="card">
          <h2>Dream Journal</h2>
          <textarea
            className="dream-textarea"
            value={dreamEntry}
            onChange={(e) => setDreamEntry(e.target.value)}
            placeholder="Write down anything you remember from your dreams..."
          />
          <button onClick={handleSaveDream} style={{ marginTop: '1rem' }}>Save Dream</button>
          <button onClick={() => setAlarmPhase('idle')} style={{ marginTop: '1rem', backgroundColor: '#555' }}>Set Another Alarm</button>
        </div>
      )}
      
      <div className="status-area">
        <p>Status: {status}</p>
      </div>
    </div>
  );
}

export default App;