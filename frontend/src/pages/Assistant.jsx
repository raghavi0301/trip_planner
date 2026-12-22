import React, { useState } from 'react';
import { Bot, Mic, MicOff, Send, Volume2, Loader2 } from 'lucide-react';
import { useTrips } from '../context/TripContext';
import { api } from '../services/api';
import DataBadge from '../components/DataBadge';

const LANGS = {
  en: { label: 'English', code: 'en-IN' },
  ta: { label: 'தமிழ் (Tamil)', code: 'ta-IN' },
  hi: { label: 'हिन्दी (Hindi)', code: 'hi-IN' },
};

export default function Assistant() {
  const { activeTrip, refreshAll } = useTrips();
  const [lang, setLang] = useState('en');
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [listening, setListening] = useState(false);
  const [messages, setMessages] = useState([
    { role: 'assistant', text: 'Hi! I am SoonaPaana AI. Ask me about weather, currency, nearby restaurants, or say "It is raining tomorrow. Change my itinerary."', tools: [], label: 'Demo' },
  ]);

  const speak = (text, l) => {
    if (!('speechSynthesis' in window)) return;
    window.speechSynthesis.cancel();
    const u = new SpeechSynthesisUtterance(text);
    u.lang = LANGS[l]?.code || 'en-IN';
    window.speechSynthesis.speak(u);
  };

  const send = async (txt) => {
    const q = (txt ?? input).trim();
    if (!q || loading) return;
    setInput('');
    setMessages((p) => [...p, { role: 'user', text: q }]);
    setLoading(true);
    try {
      const res = await api.agentChat({ message: q, trip_id: activeTrip?.id || 'active', language: lang });
      setMessages((p) => [...p, { role: 'assistant', text: res.reply, tools: res.tools_used || [], label: res.data_label }]);
      await refreshAll();
      speak(res.reply, lang);
    } catch (err) {
      setMessages((p) => [...p, { role: 'assistant', text: err.message, tools: [], label: 'Demo' }]);
    } finally {
      setLoading(false);
    }
  };

  const toggleMic = () => {
    const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SR) {
      alert('Web Speech API requires Chrome or Edge.');
      return;
    }
    const rec = new SR();
    rec.lang = LANGS[lang].code;
    rec.onstart = () => setListening(true);
    rec.onend = () => setListening(false);
    rec.onresult = (e) => {
      const t = e.results[0][0].transcript;
      setInput(t);
      send(t);
    };
    rec.start();
  };

  return (
    <div className="max-w-4xl space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold flex items-center gap-2"><Bot className="w-6 h-6 text-[#12B8A6]" /> AI Assistant & Voice</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">Context-aware multilingual travel help (English, Tamil, Hindi).</p>
        </div>
        <div className="flex gap-1.5">
          {Object.entries(LANGS).map(([k, v]) => (
            <button key={k} onClick={() => setLang(k)} className={`px-3 py-1.5 rounded-xl text-xs font-semibold border ${lang === k ? 'bg-[#12B8A6] text-white border-[#12B8A6]' : 'border-slate-300 dark:border-slate-600'}`}>
              {v.label}
            </button>
          ))}
        </div>
      </div>

      <div className="rounded-2xl bg-white dark:bg-[#1F2937] border border-slate-200 dark:border-slate-700 flex flex-col h-[28rem]">
        <div className="flex-1 overflow-y-auto p-5 space-y-3">
          {messages.map((m, i) => (
            <div key={i} className={`flex ${m.role === 'user' ? 'justify-end' : 'justify-start'}`}>
              <div className={`max-w-[85%] rounded-2xl px-4 py-3 text-sm whitespace-pre-line ${m.role === 'user' ? 'bg-[#12B8A6] text-white' : 'bg-slate-100 dark:bg-slate-800'}`}>
                <p>{m.text}</p>
                {m.role === 'assistant' && (
                  <div className="mt-2 flex items-center gap-2">
                    <DataBadge label={m.label} />
                    <button onClick={() => speak(m.text, lang)} className="ml-auto text-slate-500 hover:text-[#12B8A6]"><Volume2 className="w-4 h-4" /></button>
                  </div>
                )}
              </div>
            </div>
          ))}
          {loading && <div className="text-xs text-slate-400 flex items-center gap-2"><Loader2 className="w-4 h-4 animate-spin text-[#12B8A6]" /> Thinking...</div>}
        </div>

        <form onSubmit={(e) => { e.preventDefault(); send(); }} className="p-3 border-t border-slate-200 dark:border-slate-700 flex gap-2">
          <button type="button" onClick={toggleMic} className={`p-2.5 rounded-xl border ${listening ? 'bg-rose-500 text-white' : 'border-slate-300 dark:border-slate-600'}`}>
            {listening ? <MicOff className="w-5 h-5" /> : <Mic className="w-5 h-5" />}
          </button>
          <input value={input} onChange={(e) => setInput(e.target.value)} placeholder={`Message in ${LANGS[lang].label}...`} className="flex-1 px-4 py-2 rounded-xl border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-800 text-sm" />
          <button type="submit" disabled={loading || !input.trim()} className="p-2.5 rounded-xl bg-[#12B8A6] text-white disabled:opacity-50"><Send className="w-5 h-5" /></button>
        </form>
      </div>
    </div>
  );
}

