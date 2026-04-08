import { useState, useEffect, useRef, useCallback } from "react";
import { Hand, Smile, Type, Volume2, VolumeX, Trash2, Wifi, WifiOff, AlertCircle } from "lucide-react";

const WS_URL = "ws://localhost:8000/ws";
const VIDEO_URL = "http://localhost:8000/api/video-feed";

// ─── Source Badge ─────────────────────────────────────────────────────────────
function SourceBadge({ source }) {
  const config = {
    hand: { icon: <Hand size={14} />, label: "Hand", color: "#4ade80" },
    face: { icon: <Smile size={14} />, label: "Face", color: "#60a5fa" },
    sign: { icon: <Type size={14} />, label: "Sign", color: "#f472b6" },
  };
  const s = config[source] || { icon: null, label: source, color: "#9ca3af" };
  return (
    <span style={{
      display: "inline-flex", alignItems: "center", gap: 4,
      padding: "2px 10px", borderRadius: 99, fontSize: 12, fontWeight: 600,
      background: s.color + "22", color: s.color, border: `1px solid ${s.color}44`
    }}>
      {s.icon} {s.label}
    </span>
  );
}

// ─── Status Dot ──────────────────────────────────────────────────────────────
function StatusDot({ connected }) {
  return (
    <span style={{ display: "flex", alignItems: "center", gap: 6, fontSize: 13 }}>
      {connected
        ? <><span style={{ width: 8, height: 8, borderRadius: "50%", background: "#4ade80", display: "inline-block", boxShadow: "0 0 6px #4ade80" }} /><span style={{ color: "#4ade80" }}>Connected</span></>
        : <><span style={{ width: 8, height: 8, borderRadius: "50%", background: "#f87171", display: "inline-block" }} /><span style={{ color: "#f87171" }}>Disconnected</span></>
      }
    </span>
  );
}

// ─── Main App ─────────────────────────────────────────────────────────────────
export default function App() {
  const [connected, setConnected] = useState(false);
  const [currentMessage, setCurrentMessage] = useState(null);
  const [currentLetter, setCurrentLetter] = useState(null);
  const [wordBuffer, setWordBuffer] = useState("");
  const [sentence, setSentence] = useState("");
  const [history, setHistory] = useState([]);
  const [ttsEnabled, setTtsEnabled] = useState(true);
  const [activeDetectors, setActiveDetectors] = useState({ hand: false, face: false, sign: false });
  const [lastGesture, setLastGesture] = useState(null);

  const wsRef = useRef(null);
  const reconnectTimer = useRef(null);

  // ─── WebSocket ──────────────────────────────────────────────────────────────
  const connect = useCallback(() => {
    try {
      const ws = new WebSocket(WS_URL);
      wsRef.current = ws;

      ws.onopen = () => {
        setConnected(true);
        clearTimeout(reconnectTimer.current);
      };

      ws.onclose = () => {
        setConnected(false);
        reconnectTimer.current = setTimeout(connect, 3000);
      };

      ws.onmessage = (e) => {
        const data = JSON.parse(e.data);
        handleEvent(data);
      };

      ws.onerror = () => ws.close();
    } catch (err) {
      setTimeout(connect, 3000);
    }
  }, []);

  useEffect(() => {
    connect();
    return () => {
      clearTimeout(reconnectTimer.current);
      wsRef.current?.close();
    };
  }, [connect]);

  const handleEvent = (data) => {
    if (data.type === "gesture_detected") {
      setActiveDetectors(prev => ({ ...prev, [data.source]: true }));
      setLastGesture({ source: data.source, gesture: data.gesture, confidence: data.confidence, ts: Date.now() });
      setTimeout(() => setActiveDetectors(prev => ({ ...prev, [data.source]: false })), 1500);
    }

    if (data.type === "sign_language") {
      setCurrentLetter(data.letter);
      setWordBuffer(data.word_buffer);
      setSentence(data.sentence);
    }

    if (data.type === "message") {
      const entry = {
        text: data.text,
        source: lastGesture?.source || "system",
        ts: new Date().toLocaleTimeString(),
      };
      setCurrentMessage(entry);
      setHistory(prev => [entry, ...prev].slice(0, 30));

      if (ttsEnabled && "speechSynthesis" in window) {
        const utt = new SpeechSynthesisUtterance(data.text);
        utt.rate = 1;
        window.speechSynthesis.speak(utt);
      }
    }
  };

  const sendCommand = (action, extra = {}) => {
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify({ action, ...extra }));
    }
  };

  const clearAll = () => {
    sendCommand("clear_sign");
    sendCommand("clear_history");
    setHistory([]);
    setCurrentMessage(null);
    setWordBuffer("");
    setSentence("");
    setCurrentLetter(null);
  };

  // ─── UI ──────────────────────────────────────────────────────────────────────
  return (
    <div style={{
      minHeight: "100vh", background: "#0a0f1e",
      color: "#e2e8f0", fontFamily: "'Segoe UI', system-ui, sans-serif",
      display: "flex", flexDirection: "column",
    }}>
      {/* Header */}
      <header style={{
        background: "rgba(255,255,255,0.04)", borderBottom: "1px solid rgba(255,255,255,0.08)",
        padding: "14px 24px", display: "flex", alignItems: "center", justifyContent: "space-between",
      }}>
        <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
          <span style={{ fontSize: 26 }}>🤲</span>
          <div>
            <div style={{ fontWeight: 700, fontSize: 18, letterSpacing: "-0.3px" }}>
              Motion Message Conveyer
            </div>
            <div style={{ fontSize: 12, color: "#64748b" }}>Assistive Communication System</div>
          </div>
        </div>
        <div style={{ display: "flex", alignItems: "center", gap: 16 }}>
          <StatusDot connected={connected} />
          <button onClick={() => setTtsEnabled(v => !v)} style={{
            background: "none", border: "1px solid rgba(255,255,255,0.12)",
            borderRadius: 8, padding: "6px 12px", color: "#94a3b8",
            cursor: "pointer", display: "flex", alignItems: "center", gap: 6, fontSize: 13,
          }}>
            {ttsEnabled ? <Volume2 size={15} /> : <VolumeX size={15} />}
            {ttsEnabled ? "TTS On" : "TTS Off"}
          </button>
          <button onClick={clearAll} style={{
            background: "none", border: "1px solid rgba(255,255,255,0.12)",
            borderRadius: 8, padding: "6px 12px", color: "#94a3b8",
            cursor: "pointer", display: "flex", alignItems: "center", gap: 6, fontSize: 13,
          }}>
            <Trash2 size={15} /> Clear
          </button>
        </div>
      </header>

      {/* Main Content */}
      <div style={{ flex: 1, display: "grid", gridTemplateColumns: "1fr 340px", gap: 0 }}>

        {/* Left: Camera + Current Message */}
        <div style={{ padding: 24, display: "flex", flexDirection: "column", gap: 20 }}>

          {/* Camera Feed */}
          <div style={{
            background: "rgba(255,255,255,0.03)", border: "1px solid rgba(255,255,255,0.08)",
            borderRadius: 16, overflow: "hidden", position: "relative",
            aspectRatio: "16/9",
          }}>
            {connected ? (
              <img
                src={VIDEO_URL}
                alt="Camera feed"
                style={{ width: "100%", height: "100%", objectFit: "cover", display: "block" }}
                onError={(e) => { e.target.style.display = "none"; }}
              />
            ) : (
              <div style={{
                width: "100%", height: "100%", display: "flex", flexDirection: "column",
                alignItems: "center", justifyContent: "center", gap: 12, color: "#475569",
              }}>
                <WifiOff size={40} />
                <span>Connecting to backend...</span>
                <span style={{ fontSize: 12 }}>Make sure backend is running on port 8000</span>
              </div>
            )}

            {/* Detector Indicators Overlay */}
            <div style={{
              position: "absolute", top: 12, right: 12,
              display: "flex", flexDirection: "column", gap: 6,
            }}>
              {[
                { key: "hand", icon: "✋", label: "Hand" },
                { key: "face", icon: "😶", label: "Face" },
                { key: "sign", icon: "🤟", label: "Sign" },
              ].map(({ key, icon, label }) => (
                <div key={key} style={{
                  display: "flex", alignItems: "center", gap: 6, padding: "4px 10px",
                  borderRadius: 20, fontSize: 12, fontWeight: 600, transition: "all 0.3s",
                  background: activeDetectors[key] ? "rgba(74,222,128,0.2)" : "rgba(0,0,0,0.5)",
                  border: `1px solid ${activeDetectors[key] ? "#4ade80" : "rgba(255,255,255,0.1)"}`,
                  color: activeDetectors[key] ? "#4ade80" : "#64748b",
                }}>
                  {icon} {label}
                </div>
              ))}
            </div>
          </div>

          {/* Current Message Display */}
          <div style={{
            background: currentMessage
              ? "linear-gradient(135deg, rgba(74,222,128,0.1), rgba(96,165,250,0.1))"
              : "rgba(255,255,255,0.03)",
            border: `1px solid ${currentMessage ? "rgba(74,222,128,0.3)" : "rgba(255,255,255,0.08)"}`,
            borderRadius: 16, padding: 28, minHeight: 120,
            display: "flex", flexDirection: "column", justifyContent: "center",
            transition: "all 0.4s",
          }}>
            <div style={{ fontSize: 12, color: "#64748b", marginBottom: 8, display: "flex", gap: 8, alignItems: "center" }}>
              <AlertCircle size={12} /> Current Message
              {currentMessage && <SourceBadge source={currentMessage.source} />}
            </div>
            <div style={{
              fontSize: currentMessage ? 32 : 20, fontWeight: 700,
              color: currentMessage ? "#e2e8f0" : "#334155",
              letterSpacing: "-0.5px", lineHeight: 1.2,
            }}>
              {currentMessage ? `"${currentMessage.text}"` : "Waiting for gesture..."}
            </div>
          </div>

          {/* ASL Builder */}
          <div style={{
            background: "rgba(255,255,255,0.03)", border: "1px solid rgba(255,255,255,0.08)",
            borderRadius: 16, padding: 20,
          }}>
            <div style={{ fontSize: 12, color: "#64748b", marginBottom: 14, display: "flex", gap: 6, alignItems: "center" }}>
              <Type size={12} /> ASL Finger Spelling
            </div>
            <div style={{ display: "flex", gap: 16, alignItems: "center", marginBottom: 12 }}>
              <div style={{
                width: 64, height: 64, borderRadius: 12, background: "rgba(244,114,182,0.15)",
                border: "2px solid rgba(244,114,182,0.4)", display: "flex", alignItems: "center",
                justifyContent: "center", fontSize: 36, fontWeight: 800, color: "#f472b6",
                flexShrink: 0,
              }}>
                {currentLetter || "—"}
              </div>
              <div style={{ flex: 1 }}>
                <div style={{ fontSize: 12, color: "#64748b" }}>Building word:</div>
                <div style={{
                  fontSize: 24, fontWeight: 700, letterSpacing: 4,
                  color: wordBuffer ? "#e2e8f0" : "#334155", minHeight: 32,
                }}>
                  {wordBuffer || "···"}
                </div>
              </div>
            </div>
            <div style={{
              background: "rgba(255,255,255,0.05)", borderRadius: 8, padding: "10px 14px",
              fontSize: 15, color: sentence ? "#c7d2fe" : "#334155", minHeight: 40,
              fontStyle: sentence ? "normal" : "italic",
            }}>
              {sentence || "Spell letters by holding ASL poses"}
            </div>
          </div>
        </div>

        {/* Right: History Panel */}
        <div style={{
          borderLeft: "1px solid rgba(255,255,255,0.08)",
          display: "flex", flexDirection: "column",
        }}>
          <div style={{
            padding: "16px 20px", borderBottom: "1px solid rgba(255,255,255,0.06)",
            fontSize: 13, fontWeight: 600, color: "#64748b",
          }}>
            Message History
          </div>
          <div style={{ flex: 1, overflowY: "auto", padding: 12, display: "flex", flexDirection: "column", gap: 8 }}>
            {history.length === 0 ? (
              <div style={{ color: "#334155", textAlign: "center", marginTop: 40, fontSize: 13 }}>
                No messages yet.<br />Start gesturing!
              </div>
            ) : history.map((item, i) => (
              <div key={i} style={{
                background: "rgba(255,255,255,0.04)", border: "1px solid rgba(255,255,255,0.07)",
                borderRadius: 10, padding: "10px 14px",
                opacity: 1 - i * 0.05,
              }}>
                <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 4, alignItems: "center" }}>
                  <SourceBadge source={item.source} />
                  <span style={{ fontSize: 11, color: "#475569" }}>{item.ts}</span>
                </div>
                <div style={{ fontSize: 15, fontWeight: 500 }}>{item.text}</div>
              </div>
            ))}
          </div>

          {/* Quick Actions */}
          <div style={{ padding: 16, borderTop: "1px solid rgba(255,255,255,0.06)" }}>
            <div style={{ fontSize: 11, color: "#475569", marginBottom: 10 }}>Quick Speak</div>
            {["Help!", "Yes", "No", "Water", "Pain", "Thank you"].map(phrase => (
              <button key={phrase} onClick={() => {
                if (ttsEnabled && "speechSynthesis" in window) {
                  window.speechSynthesis.speak(new SpeechSynthesisUtterance(phrase));
                }
                const entry = { text: phrase, source: "system", ts: new Date().toLocaleTimeString() };
                setCurrentMessage(entry);
                setHistory(prev => [entry, ...prev].slice(0, 30));
              }} style={{
                display: "inline-block", margin: "0 4px 6px 0",
                padding: "5px 12px", borderRadius: 20, fontSize: 12, fontWeight: 500,
                background: "rgba(255,255,255,0.06)", border: "1px solid rgba(255,255,255,0.1)",
                color: "#94a3b8", cursor: "pointer",
              }}>
                {phrase}
              </button>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
