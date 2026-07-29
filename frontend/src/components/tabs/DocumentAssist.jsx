import React, { useState, useRef, useEffect } from 'react';
import { IconUpload, IconSend, IconRobot, IconUser, IconFileText, IconLanguage, IconCamera } from '@tabler/icons-react';

/* ──────────────────────────────────────────────────────
   Lightweight Markdown-to-JSX renderer
   Supports: ### headings, **bold**, - bullet lists, newlines.
   No external dependency required.
   ────────────────────────────────────────────────────── */
const renderMarkdown = (text) => {
  if (!text) return null;
  const lines = text.split('\n');
  const elements = [];
  let listBuffer = [];

  const flushList = () => {
    if (listBuffer.length > 0) {
      elements.push(
        <ul key={`ul-${elements.length}`} className="list-disc list-inside space-y-1 my-1.5 pl-1">
          {listBuffer.map((item, i) => (
            <li key={i} className="text-sm leading-relaxed">{formatInline(item)}</li>
          ))}
        </ul>
      );
      listBuffer = [];
    }
  };

  const formatInline = (str) => {
    // Convert **bold** markers
    const parts = str.split(/(\*\*[^*]+\*\*)/g);
    return parts.map((part, i) => {
      if (part.startsWith('**') && part.endsWith('**')) {
        return <strong key={i} className="font-semibold">{part.slice(2, -2)}</strong>;
      }
      return part;
    });
  };

  for (let i = 0; i < lines.length; i++) {
    const line = lines[i];
    const trimmed = line.trim();

    // Headings
    if (trimmed.startsWith('### ')) {
      flushList();
      elements.push(<h4 key={`h-${i}`} className="text-sm font-bold mt-3 mb-1 text-slate-800">{formatInline(trimmed.slice(4))}</h4>);
    } else if (trimmed.startsWith('## ')) {
      flushList();
      elements.push(<h3 key={`h-${i}`} className="text-[15px] font-bold mt-3 mb-1 text-slate-800">{formatInline(trimmed.slice(3))}</h3>);
    } else if (trimmed.startsWith('# ')) {
      flushList();
      elements.push(<h2 key={`h-${i}`} className="text-base font-bold mt-3 mb-1.5 text-slate-800">{formatInline(trimmed.slice(2))}</h2>);
    }
    // Bullet list items
    else if (/^[-•*]\s/.test(trimmed)) {
      listBuffer.push(trimmed.replace(/^[-•*]\s+/, ''));
    }
    // Empty line
    else if (trimmed === '') {
      flushList();
      elements.push(<div key={`br-${i}`} className="h-1.5" />);
    }
    // Regular paragraph
    else {
      flushList();
      elements.push(<p key={`p-${i}`} className="text-sm leading-relaxed">{formatInline(trimmed)}</p>);
    }
  }
  flushList();
  return elements;
};

/* ──────────────────────────────────────────────────────
   Quick-action prompt chips (bilingual)
   ────────────────────────────────────────────────────── */
const QUICK_ACTIONS = [
  { label: '📝 Summary (ସାରାଂଶ)', prompt: 'Summarize' },
  { label: '🔑 Key Points (ମୁଖ୍ୟ ବିନ୍ଦୁ)', prompt: 'Key points' },
  { label: '⚖️ Legal Rulings (ଆଇନଗତ ଆଦେଶ)', prompt: 'What are the legal rulings and directions in this document?' },
  { label: '📋 Facts (ତଥ୍ୟ)', prompt: 'What are the key facts stated in this document?' },
];

const DocumentAssist = () => {
  const [input, setInput] = useState('');
  const [messages, setMessages] = useState([]);
  const [isLoading, setIsLoading] = useState(false);
  const [sessionId, setSessionId] = useState(null);
  const [docLanguage, setDocLanguage] = useState(null);       // "en" | "or"
  const [docLanguageLabel, setDocLanguageLabel] = useState(''); // human-readable
  const [ocrLabel, setOcrLabel] = useState(null);               // OCR status text
  
  const messagesEndRef = useRef(null);
  const fileInputRef = useRef(null);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, isLoading]);

  /* ── File upload ──────────────────────────────────── */
  const handleFileUpload = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    
    setIsLoading(true);
    setMessages(prev => [...prev, { role: 'user', content: `[Uploaded File: ${file.name}]` }]);
    
    const formData = new FormData();
    formData.append('file', file); 
    
    try {
      const res = await fetch('/api/docassist/upload', {
        method: 'POST',
        body: formData,
      });
      
      if (!res.ok) {
        const errorData = await res.json().catch(() => ({}));
        throw new Error(errorData.detail || `Upload failed with status: ${res.status}`);
      }
      
      const data = await res.json();
      
      if (data.session_id) setSessionId(data.session_id);
      if (data.doc_language) setDocLanguage(data.doc_language);
      if (data.doc_language_label) setDocLanguageLabel(data.doc_language_label);
      if (data.ocr_label) setOcrLabel(data.ocr_label); else setOcrLabel(null);
      
      const ocrNote = data.ocr_label ? `\n\nOCR Processing: **${data.ocr_label}**` : '';

      setMessages(prev => [...prev, { 
        role: 'assistant', 
        content: `Successfully analyzed **${data.filename || file.name}**.\n\nDetected language: **${data.doc_language_label || 'English'}**${ocrNote}\n\nYou can now ask questions about this document, or use the quick-action chips below.` 
      }]);
    } catch (error) {
      console.error(error);
      setMessages(prev => [...prev, { role: 'assistant', content: `Upload Error: ${error.message}` }]);
    } finally {
      setIsLoading(false);
      if (fileInputRef.current) fileInputRef.current.value = '';
    }
  };

  /* ── Send message ─────────────────────────────────── */
  const handleSend = async (e, overrideInput) => {
    if (e) e.preventDefault();
    const questionText = overrideInput || input.trim();
    if (!questionText || isLoading) return;

    if (!sessionId) {
      setMessages(prev => [...prev, { role: 'assistant', content: 'Please upload a document first.' }]);
      return;
    }

    const userMessage = { role: 'user', content: questionText };
    setMessages(prev => [...prev, userMessage]);
    setInput('');
    setIsLoading(true);

    try {
      const res = await fetch('/api/docassist/ask', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          question: userMessage.content,
          session_id: sessionId,
          doc_language: docLanguage || 'en',
        })
      });

      if (!res.ok) throw new Error(`API request failed with status: ${res.status}`);
      const data = await res.json();
      
      setMessages(prev => [...prev, { 
        role: 'assistant', 
        content: data.answer || "I received an empty response from the server.",
        sources: [data.snippet].filter(Boolean),
        responseLang: data.response_language_label || null,
      }]);
    } catch (error) {
      console.error(error);
      setMessages(prev => [...prev, { role: 'assistant', content: `Connection Error: ${error.message}` }]);
    } finally {
      setIsLoading(false);
    }
  };

  /* ── Quick-action chip handler ────────────────────── */
  const handleQuickAction = (promptText) => {
    handleSend(null, promptText);
  };

  return (
    <div className="flex flex-col w-full h-full relative">
      <input
        type="file"
        ref={fileInputRef}
        onChange={handleFileUpload}
        className="hidden"
        accept=".pdf,.doc,.docx,.png,.jpg,.jpeg,.bmp,.tiff,.webp"
      />

      {messages.length === 0 ? (
        <div className="flex-1 flex flex-col items-center justify-center w-full max-w-2xl text-center px-4 mx-auto animate-in fade-in zoom-in duration-500">
          <div className="w-16 h-16 sm:w-20 sm:h-20 bg-green-500 text-white rounded-2xl flex items-center justify-center shadow-md mb-6">
            <IconFileText size={44} stroke={1.5} />
          </div>
          <h1 className="text-2xl sm:text-3xl font-bold text-slate-800 tracking-tight">
            Document Assist
          </h1>
          <p className="mt-3 text-sm sm:text-base text-slate-500 max-w-md mx-auto leading-relaxed">
            Upload PDF, DOCX, or scanned images (PNG, JPG, TIFF) to analyze.
          </p>
          <p className="mt-1.5 text-xs text-slate-400">
            Supports English &amp; Odia (ଓଡ଼ିଆ) — Printed &amp; Handwritten Documents
          </p>
        </div>
      ) : (
        <div className="flex-1 w-full max-w-4xl mx-auto overflow-y-auto px-2 sm:px-4 flex flex-col gap-6 py-4 custom-scrollbar">
          {messages.map((msg, idx) => (
            <div key={idx} className={`flex gap-4 ${msg.role === 'user' ? 'flex-row-reverse' : 'flex-row'}`}>
              <div className={`shrink-0 w-8 h-8 rounded-sm flex items-center justify-center mt-1 shadow-xs border ${msg.role === 'user' ? 'bg-[#0D9488] border-teal-600 text-white' : 'bg-white border-slate-200 text-[#115E59]'}`}>
                {msg.role === 'user' ? <IconUser size={18} /> : <IconRobot size={18} />}
              </div>
              <div className={`max-w-[85%] sm:max-w-[75%] rounded-lg p-4 shadow-sm flex flex-col gap-2 ${msg.role === 'user' ? 'bg-[#115E59] text-white rounded-tr-none' : 'bg-white text-slate-700 rounded-tl-none border border-slate-100'}`}>
                {/* Render markdown for assistant, plain for user */}
                <div className="text-sm leading-relaxed">
                  {msg.role === 'assistant' ? renderMarkdown(msg.content) : <span className="whitespace-pre-wrap">{msg.content}</span>}
                </div>
                {/* Response language indicator */}
                {msg.responseLang && (
                  <div className="flex items-center gap-1 mt-1">
                    <IconLanguage size={12} className="text-slate-400" />
                    <span className="text-[10px] text-slate-400">{msg.responseLang}</span>
                  </div>
                )}
                {msg.sources && msg.sources.length > 0 && (
                  <div className={`mt-2 pt-2 text-[11px] ${msg.role === 'user' ? 'border-t border-teal-600' : 'border-t border-slate-200'}`}>
                    <span className="font-semibold block mb-1">Snippet from document:</span>
                    <div className="flex flex-wrap gap-1">
                      {msg.sources.map((src, sIdx) => (
                        <span key={sIdx} className={`px-2 py-0.5 rounded-sm border ${msg.role === 'user' ? 'bg-white/10 border-white/20' : 'bg-slate-50 border-slate-200 text-slate-500'}`}>
                          {src && src.length > 100 ? src.substring(0, 100) + '...' : src}
                        </span>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            </div>
          ))}
          {isLoading && (
            <div className="flex gap-4 flex-row animate-in fade-in duration-300">
              <div className="shrink-0 w-8 h-8 rounded-sm bg-white border-slate-200 text-[#115E59] flex items-center justify-center mt-1 shadow-xs border">
                <IconRobot size={18} />
              </div>
              <div className="bg-white text-slate-700 rounded-lg rounded-tl-none p-4 shadow-sm border border-slate-100 max-w-[85%] sm:max-w-[75%]">
                <div className="flex items-center gap-1.5 h-5 px-1 pb-1">
                  <span className="w-1.5 h-1.5 bg-teal-500 rounded-full animate-bounce" style={{ animationDelay: '0ms' }}></span>
                  <span className="w-1.5 h-1.5 bg-teal-500 rounded-full animate-bounce" style={{ animationDelay: '150ms' }}></span>
                  <span className="w-1.5 h-1.5 bg-teal-500 rounded-full animate-bounce" style={{ animationDelay: '300ms' }}></span>
                </div>
              </div>
            </div>
          )}
          <div ref={messagesEndRef} className="h-4" />
        </div>
      )}

      <div className="w-full max-w-4xl mx-auto mt-auto pt-2 px-2 sm:px-4">
        {/* Language badge + OCR badge + Quick-action chips */}
        {sessionId && (
          <div className="flex flex-wrap items-center gap-2 mb-2.5 px-1">
            {/* Document language badge */}
            {docLanguageLabel && (
              <span className="inline-flex items-center gap-1 px-2.5 py-1 bg-emerald-50 text-emerald-700 border border-emerald-200 rounded-full text-[11px] font-medium shrink-0">
                <IconLanguage size={13} />
                {docLanguageLabel}
              </span>
            )}
            {/* OCR status badge */}
            {ocrLabel && (
              <span className="inline-flex items-center gap-1 px-2.5 py-1 bg-amber-50 text-amber-700 border border-amber-200 rounded-full text-[11px] font-medium shrink-0">
                <IconCamera size={13} />
                {ocrLabel}
              </span>
            )}
            {/* Quick-action chips */}
            {QUICK_ACTIONS.map((action, i) => (
              <button
                key={i}
                onClick={() => handleQuickAction(action.prompt)}
                disabled={isLoading}
                className="px-3 py-1 bg-white border border-slate-200 text-slate-600 text-[11px] rounded-full hover:bg-teal-50 hover:border-teal-300 hover:text-teal-700 transition-all duration-200 cursor-pointer disabled:opacity-40 disabled:cursor-not-allowed whitespace-nowrap shadow-xs"
              >
                {action.label}
              </button>
            ))}
          </div>
        )}

        <form onSubmit={handleSend} className="relative flex items-center bg-white rounded-xl border border-slate-200 focus-within:border-teal-500 focus-within:ring-4 focus-within:ring-teal-500/10 shadow-sm hover:shadow-md transition-all duration-300">
          <input 
            type="text" 
            value={input}
            onChange={(e) => setInput(e.target.value)}
            disabled={isLoading || !sessionId}
            placeholder={!sessionId ? 'Please upload a file or scanned document...' : 'Ask about your document (English / ଓଡ଼ିଆ)...'}
            className="flex-1 bg-transparent border-none py-3.5 sm:py-4 px-4 sm:px-6 outline-none text-slate-700 placeholder:text-slate-400 text-sm sm:text-base selection:bg-teal-100 disabled:opacity-50"
          />
          <div className="flex items-center gap-1.5 sm:gap-2 pr-2 sm:pr-3 py-2 shrink-0">
            <button type="button" onClick={() => fileInputRef.current?.click()} disabled={isLoading} className="p-2 sm:p-2.5 text-slate-400 hover:text-teal-600 hover:bg-teal-50 rounded-lg transition-colors cursor-pointer group disabled:opacity-50">
              <IconUpload size={20} className="group-hover:-translate-y-0.5 transition-transform" />
            </button>
            <button type="submit" disabled={(!input.trim() && !isLoading) || isLoading || !sessionId} className="p-2 sm:p-2.5 bg-[#69C9B4] hover:bg-[#52B49F] disabled:bg-slate-200 disabled:text-slate-400 text-white rounded-lg transition-colors shadow-sm disabled:shadow-none cursor-pointer group">
              <IconSend size={20} className="group-enabled:group-hover:translate-x-0.5 group-enabled:group-hover:-translate-y-0.5 transition-transform" />
            </button>
          </div>
        </form>
        <div className="mt-3 text-center pb-2">
             <span className="text-[11px] text-slate-400">Law Scence may make mistakes. Please verify important information.</span>
        </div>
      </div>
    </div>
  );
};

export default DocumentAssist;
