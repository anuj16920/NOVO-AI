import React, { useState, useRef, useEffect } from 'react';
import { Mic, MicOff, Square, Send, Zap, Clock, CheckCircle2, XCircle, Loader2 } from 'lucide-react';
import { useNova } from '../context/NovaContext';
import styles from './HomePage.module.css';

// Waveform bar animation
function Waveform({ active, volume }: { active: boolean, volume: number }) {
  // If active, scale the bars dynamically based on volume (0.0 to 1.0)
  // Give each bar a slight random multiplier so it looks like a real EQ
  return (
    <div className={`${styles.waveform} ${active ? styles.waveformActive : ''}`}>
      {Array.from({ length: 12 }).map((_, i) => {
        const h = active ? Math.max(15, (volume * (100 + Math.random() * 40))) : 15;
        return (
          <div
            key={i}
            className={styles.bar}
            style={{ 
              height: `${Math.min(100, h)}%`,
              transition: 'height 0.1s ease-in-out'
            }}
          />
        );
      })}
    </div>
  );
}

// The central voice orb
function VoiceOrb({ voiceState }: { voiceState: string }) {
  const isListening = voiceState === 'listening';
  const isProcessing = ['transcribing', 'thinking', 'planning', 'executing', 'verifying', 'stopping'].includes(voiceState);
  const isSpeaking = voiceState === 'speaking';
  const isIdle = ['idle', 'completed'].includes(voiceState);
  const isWaiting = voiceState === 'waiting_confirmation';
  const isError = voiceState === 'error';

  return (
    <div className={styles.orbContainer}>
      {/* Outer rings */}
      {isListening && (
        <>
          <div className={`${styles.ring} ${styles.ring1}`} />
          <div className={`${styles.ring} ${styles.ring2}`} />
          <div className={`${styles.ring} ${styles.ring3}`} />
        </>
      )}
      {isSpeaking && (
        <>
          <div className={`${styles.ring} ${styles.ringSpeak1}`} />
          <div className={`${styles.ring} ${styles.ringSpeak2}`} />
        </>
      )}
      {isWaiting && (
        <>
          <div className={`${styles.ring} ${styles.ringWait1}`} />
        </>
      )}

      {/* Main orb */}
      <div className={`${styles.orb} ${styles[voiceState]}`}>
        {isIdle && <Mic size={32} strokeWidth={1.5} />}
        {isListening && <Mic size={32} strokeWidth={1.5} />}
        {isProcessing && <Loader2 size={32} strokeWidth={1.5} className={styles.spin} />}
        {isWaiting && <CheckCircle2 size={32} strokeWidth={1.5} className={styles.pulse} />}
        {isSpeaking && <Zap size={32} strokeWidth={1.5} />}
        {isError && <XCircle size={32} strokeWidth={1.5} />}
      </div>
    </div>
  );
}

export default function HomePage() {
  const { state, sendCommand, stop, startVoice, stopVoice, pushToTalk } = useNova();
  const [input, setInput] = useState('');
  const [voiceActive, setVoiceActive] = useState(false);
  const [sending, setSending] = useState(false);
  const inputRef = useRef<HTMLInputElement>(null);

  const handleSend = async () => {
    const text = input.trim();
    if (!text || sending) return;
    setInput('');
    setSending(true);
    try {
      await sendCommand(text);
    } finally {
      setSending(false);
    }
  };

  const handleKey = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  const toggleVoice = async () => {
    if (voiceActive) {
      await stopVoice();
      setVoiceActive(false);
    } else {
      await startVoice();
      setVoiceActive(true);
    }
  };

  const handlePushToTalk = async () => {
    if (!voiceActive) {
      // Auto-start voice pipeline first
      await startVoice();
      setVoiceActive(true);
      // Small delay for pipeline to initialize
      await new Promise(r => setTimeout(r, 500));
    }
    await pushToTalk();
  };

  const stateLabel: Record<string, string> = {
    idle: 'Click the orb to talk',
    listening: 'Listening… speak now!',
    transcribing: 'Transcribing…',
    thinking: 'Thinking…',
    planning: 'Planning tasks…',
    executing: 'Executing…',
    verifying: 'Verifying result…',
    waiting_confirmation: 'Waiting for your confirmation',
    speaking: 'Speaking…',
    stopping: 'Stopping…',
    completed: 'Task completed',
    error: 'Error',
  };

  return (
    <div className={styles.page}>
      {/* Background glow */}
      <div className={styles.bgGlow} />

      {/* Hero section */}
      <section className={styles.hero}>
        {/* Clickable orb for push-to-talk */}
        <div onClick={handlePushToTalk} style={{ cursor: 'pointer' }}>
          <VoiceOrb voiceState={state.voiceState} />
        </div>

        <div className={styles.stateInfo}>
          <span className={`${styles.stateLabel} ${styles[state.voiceState]}`}>
            {stateLabel[state.voiceState] ?? state.voiceState}
          </span>
          {state.voiceText && (
            <p className={styles.voiceText}>{state.voiceText}</p>
          )}
        </div>

        <Waveform 
          active={state.voiceState === 'listening' || state.voiceState === 'speaking'} 
          volume={state.voiceVolume} 
        />
      </section>

      {/* Command input */}
      <section className={styles.inputSection}>
        <div className={styles.inputBox}>
          <input
            ref={inputRef}
            className={styles.input}
            placeholder='Type a command… e.g. "Open Chrome and search for AI news"'
            value={input}
            onChange={e => setInput(e.target.value)}
            onKeyDown={handleKey}
            disabled={sending}
            autoFocus
          />
          <div className={styles.inputActions}>
            <button
              className={`${styles.voiceBtn} ${voiceActive ? styles.voiceBtnActive : ''}`}
              onClick={toggleVoice}
              title={voiceActive ? 'Stop voice mode' : 'Start voice mode (wake word)'}
            >
              {voiceActive ? <MicOff size={16} /> : <Mic size={16} />}
            </button>
            <button
              className={styles.stopBtn}
              onClick={stop}
              title="Emergency stop"
            >
              <Square size={14} />
            </button>
            <button
              className={styles.sendBtn}
              onClick={handleSend}
              disabled={!input.trim() || sending}
            >
              {sending ? <Loader2 size={16} className={styles.spin} /> : <Send size={16} />}
            </button>
          </div>
        </div>
      </section>

      {/* Result + Activity log */}
      <section className={styles.logSection}>
        {state.currentResult && (
          <div className={styles.resultCard}>
            <div className={styles.resultHeader}>
              <CheckCircle2 size={14} className={styles.successIcon} />
              <span>Result</span>
            </div>
            <p className={styles.resultText}>{state.currentResult}</p>
          </div>
        )}

        <div className={styles.activityLog}>
          <h3 className={styles.logTitle}>
            <Clock size={14} />
            Activity
          </h3>
          <div className={styles.logEntries}>
            {state.activityLog.length === 0 ? (
              <p className={styles.empty}>No activity yet. Send a command to begin.</p>
            ) : (
              state.activityLog.map(entry => (
                <div key={entry.id} className={`${styles.logEntry} ${styles[`entry_${entry.type}`]}`}>
                  <span className={styles.logTime}>{entry.time}</span>
                  <span className={styles.logText}>{entry.text}</span>
                </div>
              ))
            )}
          </div>
        </div>
      </section>
    </div>
  );
}
