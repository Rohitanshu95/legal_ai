import React, { useState, useEffect, useRef } from 'react';
import {
  IconUpload,
  IconSend,
  IconRobot,
  IconUser,
  IconFileText,
  IconLanguage,
  IconCheck,
  IconLoader2,
  IconAlertCircle,
  IconSearch,
  IconBook2,
  IconHelpCircle,
  IconInfoCircle,
  IconSparkles,
  IconTrash,
  IconMessagePlus
} from '@tabler/icons-react';

/* Lightweight Markdown-to-JSX renderer */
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
    const parts = str.split(/(\*\*[^*]+\*\*|\[Page \d+\])/g);
    return parts.map((part, i) => {
      if (part.startsWith('**') && part.endsWith('**')) {
        return <strong key={i} className="font-semibold text-slate-900">{part.slice(2, -2)}</strong>;
      }
      if (/^\[Page \d+\]$/.test(part)) {
        return (
          <span key={i} className="inline-flex items-center px-1.5 py-0.5 rounded text-xs font-semibold bg-teal-100 text-teal-800 border border-teal-200 mx-0.5">
            {part}
          </span>
        );
      }
      return part;
    });
  };

  for (let i = 0; i < lines.length; i++) {
    const line = lines[i];
    const trimmed = line.trim();

    if (trimmed.startsWith('### ')) {
      flushList();
      elements.push(<h4 key={`h-${i}`} className="text-sm font-bold mt-3 mb-1 text-slate-800">{formatInline(trimmed.slice(4))}</h4>);
    } else if (trimmed.startsWith('## ')) {
      flushList();
      elements.push(<h3 key={`h-${i}`} className="text-base font-bold mt-3 mb-1 text-slate-800">{formatInline(trimmed.slice(3))}</h3>);
    } else if (/^[-•*]\s/.test(trimmed)) {
      listBuffer.push(trimmed.replace(/^[-•*]\s+/, ''));
    } else if (trimmed === '') {
      flushList();
    } else {
      flushList();
      elements.push(<p key={`p-${i}`} className="text-sm leading-relaxed my-1">{formatInline(trimmed)}</p>);
    }
  }
  flushList();
  return elements;
};

const INITIAL_GLOBAL_WELCOME = {
  role: 'assistant',
  content: 'ନମସ୍କାର! I am your Odia Document Assistant. Upload any document — PDF, Image, Word document, Excel spreadsheet, or Text file — and I will summarize it and answer your questions in Odia or English.',
  sources: []
};

const STAGE_DESCRIPTIONS = {
  PENDING: '⏳ Initializing document...',
  UPLOADING: '📤 Uploading document...',
  PREPROCESSING: '📄 Preprocessing & enhancing page images...',
  EXTRACTING_OCR: '⚡ Extracting Odia OCR text (Gemini VLM)...',
  CLEANING_TEXT: '✨ Restoring Odia matras & grammar...',
  INDEXING: '🧠 Indexing vectors into ChromaDB...',
  COMPLETED: '✅ Processing complete!',
  FAILED: '❌ Processing failed'
};

const OdiaDocumentAI = () => {
  const [tasks, setTasks] = useState([]);
  const [selectedTaskId, setSelectedTaskId] = useState(null);
  const [uploading, setUploading] = useState(false);
  const [activeTask, setActiveTask] = useState(null);
  const [summaryData, setSummaryData] = useState(null);
  const [query, setQuery] = useState('');
  const [loadingChat, setLoadingChat] = useState(false);

  // Per-document chat session state map: { [taskId || 'global']: Array<Message> }
  const [chatSessions, setChatSessions] = useState({
    global: [INITIAL_GLOBAL_WELCOME]
  });

  // Deletion modal state & optimistic UI
  const [deleteCandidate, setDeleteCandidate] = useState(null);
  const [deleting, setDeleting] = useState(false);

  const fileInputRef = useRef(null);
  const chatBottomRef = useRef(null);

  // Key for active chat session
  const activeSessionKey = selectedTaskId || 'global';

  // Current active chat messages
  const activeMessages = chatSessions[activeSessionKey] || [
    {
      role: 'assistant',
      content: selectedTaskId
        ? `ନମସ୍କାର! Starting a new chat session for this document. Ask any questions in Odia or English.`
        : INITIAL_GLOBAL_WELCOME.content,
      sources: []
    }
  ];

  // Helper to append message to current active session
  const appendMessageToActiveSession = (newMsg) => {
    setChatSessions((prev) => {
      const existing = prev[activeSessionKey] || [
        {
          role: 'assistant',
          content: 'ନମସ୍କାର! Ask any question in Odia or English.',
          sources: []
        }
      ];
      return {
        ...prev,
        [activeSessionKey]: [...existing, newMsg]
      };
    });
  };

  // Clear chat history for currently active session
  const handleClearCurrentChat = () => {
    const taskObj = tasks.find((t) => t.task_id === selectedTaskId);
    const label = taskObj ? `"${taskObj.filename}"` : 'the global session';

    if (window.confirm(`Clear chat history for ${label}?`)) {
      setChatSessions((prev) => ({
        ...prev,
        [activeSessionKey]: [
          {
            role: 'assistant',
            content: selectedTaskId
              ? `ନମସ୍କାର! Chat history cleared for ${label}. Ask any questions in Odia or English.`
              : INITIAL_GLOBAL_WELCOME.content,
            sources: []
          }
        ]
      }));
    }
  };

  useEffect(() => {
    fetchTasks();
  }, []);

  // Poll task status
  useEffect(() => {
    let interval = null;
    if (activeTask && activeTask.status !== 'COMPLETED' && activeTask.status !== 'FAILED') {
      interval = setInterval(() => {
        pollTaskStatus(activeTask.task_id);
      }, 2000);
    }
    return () => {
      if (interval) clearInterval(interval);
    };
  }, [activeTask]);

  // Fetch summary when selectedTaskId changes & initialize session if missing
  useEffect(() => {
    if (selectedTaskId) {
      fetchDocumentSummary(selectedTaskId);

      // Initialize chat session for selected task if not present
      setChatSessions((prev) => {
        if (!prev[selectedTaskId]) {
          const taskObj = tasks.find((t) => t.task_id === selectedTaskId);
          const fname = taskObj ? taskObj.filename : 'Document';
          return {
            ...prev,
            [selectedTaskId]: [
              {
                role: 'assistant',
                content: `ନମସ୍କାର! Starting a new chat session for "${fname}". Ask any questions in Odia or English.`,
                sources: []
              }
            ]
          };
        }
        return prev;
      });
    } else {
      setSummaryData(null);
    }
  }, [selectedTaskId]);

  useEffect(() => {
    chatBottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [chatSessions, selectedTaskId, summaryData]);

  const fetchTasks = async () => {
    try {
      const res = await fetch('http://localhost:8000/api/v1/odia/tasks');
      if (res.ok) {
        const data = await res.json();
        setTasks(data);
      }
    } catch (err) {
      console.error('Error fetching tasks:', err);
    }
  };

  const fetchDocumentSummary = async (taskId) => {
    try {
      const res = await fetch(`http://localhost:8000/api/v1/odia/documents/${taskId}/summary`);
      if (res.ok) {
        const data = await res.json();
        setSummaryData(data);
      }
    } catch (err) {
      console.error('Error fetching document summary:', err);
    }
  };

  const pollTaskStatus = async (taskId) => {
    try {
      const res = await fetch(`http://localhost:8000/api/v1/odia/tasks/${taskId}`);
      if (res.ok) {
        const updated = await res.json();
        setActiveTask(updated);
        if (updated.status === 'COMPLETED') {
          setSelectedTaskId(updated.task_id);
          if (updated.summary) {
            setSummaryData(updated.summary);
          } else {
            fetchDocumentSummary(updated.task_id);
          }
          fetchTasks();
        }
      }
    } catch (err) {
      console.error('Error polling task:', err);
    }
  };

  const handleFileUpload = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;

    setUploading(true);
    const formData = new FormData();
    formData.append('file', file);

    try {
      const res = await fetch('http://localhost:8000/api/v1/odia/upload', {
        method: 'POST',
        body: formData
      });

      if (!res.ok) {
        const errData = await res.json();
        throw new Error(errData.detail || 'Upload failed');
      }

      const data = await res.json();
      const newTaskId = data.task_id;
      const newFilename = file.name || data.filename;

      const initialTask = {
        task_id: newTaskId,
        filename: newFilename,
        status: data.status,
        progress_percentage: 0,
        processed_pages: 0,
        total_pages: 0
      };
      setActiveTask(initialTask);

      // ALWAYS OPEN A NEW CHAT SESSION for newly uploaded document
      setChatSessions((prev) => ({
        ...prev,
        [newTaskId]: [
          {
            role: 'assistant',
            content: `ନମସ୍କାର! New chat session initialized for "${newFilename}". Processing document content...`,
            sources: []
          }
        ]
      }));

      // Immediately switch to the new document's dedicated chat session
      setSelectedTaskId(newTaskId);
    } catch (err) {
      alert('File upload failed: ' + err.message);
    } finally {
      setUploading(false);
      if (fileInputRef.current) fileInputRef.current.value = '';
    }
  };

  /* Deletion handler: Purges document metadata, physical files, ChromaDB vectors/chunks, and chat history */
  const handleDeleteConfirm = async () => {
    if (!deleteCandidate) return;
    const targetTask = deleteCandidate;
    const targetId = targetTask.task_id;

    // 1. Optimistic UI update: Remove item from list and session map
    const previousTasks = [...tasks];
    const previousSessions = { ...chatSessions };

    setTasks((prev) => prev.filter((t) => t.task_id !== targetId));
    setChatSessions((prev) => {
      const copy = { ...prev };
      delete copy[targetId];
      return copy;
    });

    if (selectedTaskId === targetId) {
      setSelectedTaskId(null);
      setSummaryData(null);
    }

    setDeleteCandidate(null);
    setDeleting(true);

    try {
      // 2. Call backend DELETE API endpoint (deletes SQLite metadata, disk files, and ChromaDB vector chunks)
      const res = await fetch(`http://localhost:8000/api/v1/odia/documents/${targetId}`, {
        method: 'DELETE'
      });

      if (!res.ok) {
        const errData = await res.json();
        throw new Error(errData.detail || 'Failed to delete document');
      }
    } catch (err) {
      // 3. Rollback state if API fails
      setTasks(previousTasks);
      setChatSessions(previousSessions);
      alert(`Document Deletion Failed: ${err.message}`);
    } finally {
      setDeleting(false);
    }
  };

  const submitQuery = async (textToSubmit) => {
    if (!textToSubmit.trim() || loadingChat) return;

    const userMessage = { role: 'user', content: textToSubmit };
    appendMessageToActiveSession(userMessage);
    setQuery('');
    setLoadingChat(true);

    try {
      const res = await fetch('http://localhost:8000/api/v1/odia/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          query: textToSubmit,
          task_id: selectedTaskId,
          top_k: 5
        })
      });

      if (!res.ok) {
        throw new Error('Chat API returned error');
      }

      const data = await res.json();
      const assistantMessage = {
        role: 'assistant',
        content: data.answer,
        sources: data.sources || []
      };
      appendMessageToActiveSession(assistantMessage);
    } catch (err) {
      appendMessageToActiveSession({
        role: 'assistant',
        content: 'Error: Could not retrieve answer. Please make sure backend is running.',
        sources: []
      });
    } finally {
      setLoadingChat(false);
    }
  };

  const handleFormSubmit = (e) => {
    e.preventDefault();
    submitQuery(query);
  };

  return (
    <div className="flex-1 flex flex-col md:flex-row h-full w-full overflow-hidden bg-slate-50 relative">
      {/* Delete Confirmation Modal Dialog */}
      {deleteCandidate && (
        <div className="fixed inset-0 bg-slate-900/50 backdrop-blur-xs flex items-center justify-center z-50 p-4">
          <div className="bg-white rounded-xl shadow-xl max-w-md w-full p-6 border border-slate-200 animate-in fade-in zoom-in duration-200">
            <div className="flex items-center gap-3 text-red-600 mb-3">
              <div className="p-2 bg-red-100 rounded-full">
                <IconAlertCircle size={24} />
              </div>
              <h3 className="font-bold text-lg text-slate-800">Delete Document & Vectors?</h3>
            </div>
            <p className="text-sm text-slate-600 mb-2 leading-relaxed">
              Are you sure you want to delete <strong className="text-slate-900">{deleteCandidate.filename}</strong>?
            </p>
            <p className="text-xs text-red-600 bg-red-50 border border-red-200 p-2.5 rounded-md mb-5">
              ⚠️ This action will permanently purge document metadata, disk files, chat history, and all stored text chunks & vector embeddings from ChromaDB.
            </p>
            <div className="flex items-center justify-end gap-3">
              <button
                onClick={() => setDeleteCandidate(null)}
                className="px-4 py-2 text-xs font-semibold text-slate-600 hover:text-slate-800 bg-slate-100 hover:bg-slate-200 rounded-lg transition-colors cursor-pointer"
              >
                Cancel
              </button>
              <button
                onClick={handleDeleteConfirm}
                className="px-4 py-2 text-xs font-semibold text-white bg-red-600 hover:bg-red-700 rounded-lg transition-colors cursor-pointer flex items-center gap-1.5 shadow-sm"
              >
                <IconTrash size={16} />
                Purge All Vectors & Delete
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Left Column: Multi-Format Upload & Task Monitor */}
      <div className="w-full md:w-80 bg-white border-r border-slate-200 flex flex-col h-auto md:h-full p-4 overflow-y-auto">
        <div className="flex items-center gap-2 mb-4 pb-3 border-b border-slate-100">
          <div className="p-2 bg-teal-500 text-white rounded-md">
            <IconLanguage size={20} />
          </div>
          <div>
            <h2 className="font-bold text-slate-800 text-sm">Odia Document AI</h2>
            <p className="text-xs text-slate-500">Universal Multi-Format Parsing</p>
          </div>
        </div>

        {/* Upload Area */}
        <div className="mb-4">
          <input
            type="file"
            ref={fileInputRef}
            onChange={handleFileUpload}
            accept=".pdf,.png,.jpg,.jpeg,.bmp,.tiff,.webp,.docx,.doc,.xlsx,.xls,.csv,.txt,.md"
            className="hidden"
          />
          <button
            onClick={() => fileInputRef.current?.click()}
            disabled={uploading}
            className="w-full py-3.5 px-4 border-2 border-dashed border-teal-400 hover:border-teal-600 bg-teal-50/50 hover:bg-teal-50 rounded-lg flex flex-col items-center justify-center gap-1.5 transition-colors cursor-pointer group"
          >
            {uploading ? (
              <IconLoader2 className="animate-spin text-teal-600" size={24} />
            ) : (
              <IconUpload className="text-teal-600 group-hover:scale-110 transition-transform" size={24} />
            )}
            <span className="text-xs font-semibold text-teal-800 text-center">
              {uploading ? 'Uploading File...' : 'Upload Odia Document'}
            </span>
            <span className="text-[10px] text-slate-500 text-center">
              PDF · Image · Word · Excel · Text
            </span>
          </button>
        </div>

        {/* Active Task Progress Banner with Smooth Stage-Weighted Progress */}
        {activeTask && activeTask.status !== 'COMPLETED' && activeTask.status !== 'FAILED' && (
          <div className="mb-4 p-3 bg-gradient-to-r from-teal-50 to-emerald-50 border border-teal-200 rounded-lg shadow-xs animate-in fade-in duration-300">
            <div className="flex items-center justify-between text-xs font-bold text-teal-950 mb-1.5">
              <span className="flex items-center gap-1.5 truncate">
                <IconLoader2 className="animate-spin text-teal-600 flex-shrink-0" size={14} />
                <span className="truncate">{STAGE_DESCRIPTIONS[activeTask.status] || activeTask.status}</span>
              </span>
              <span className="font-mono text-teal-800 ml-2">{Math.max(10, Math.min(99, activeTask.progress_percentage || 15))}%</span>
            </div>
            
            <div className="w-full bg-teal-200/80 h-2.5 rounded-full overflow-hidden mb-2 relative p-0.5">
              <div
                className="bg-gradient-to-r from-teal-500 to-emerald-600 h-full rounded-full transition-all duration-500 ease-out shadow-xs"
                style={{ width: `${Math.max(10, Math.min(99, activeTask.progress_percentage || 15))}%` }}
              />
            </div>
            
            <div className="flex items-center justify-between text-[11px] text-teal-700 font-medium">
              <span>Processed {activeTask.processed_pages || 0} / {activeTask.total_pages || 1} pages</span>
              <span className="text-[10px] text-teal-600 font-semibold italic">Processing live...</span>
            </div>
          </div>
        )}

        {/* Document Selector & Recent Tasks List */}
        <div className="flex-1">
          <div className="flex items-center justify-between text-xs font-bold text-slate-400 mb-2 tracking-wider">
            <span>INDEXED DOCUMENTS</span>
            <button onClick={fetchTasks} className="text-teal-600 hover:underline">Refresh</button>
          </div>

          <div className="space-y-1.5">
            <button
              onClick={() => setSelectedTaskId(null)}
              className={`w-full text-left p-2.5 rounded-md text-xs font-medium flex items-center gap-2 border transition-colors ${
                selectedTaskId === null
                  ? 'bg-teal-600 text-white border-teal-600'
                  : 'bg-white text-slate-700 border-slate-200 hover:bg-slate-50'
              }`}
            >
              <IconBook2 size={16} />
              <span>All Indexed Documents</span>
            </button>

            {tasks.map((task) => (
              <div
                key={task.task_id}
                className={`w-full p-2.5 rounded-md text-xs font-medium flex items-center justify-between border transition-colors ${
                  selectedTaskId === task.task_id
                    ? 'bg-teal-600 text-white border-teal-600'
                    : 'bg-white text-slate-700 border-slate-200 hover:bg-slate-50'
                }`}
              >
                <div
                  onClick={() => setSelectedTaskId(task.task_id)}
                  className="flex-1 flex flex-col gap-1 cursor-pointer min-w-0 pr-2"
                >
                  <div className="flex items-center justify-between w-full">
                    <span className="font-semibold truncate max-w-[140px]">{task.filename}</span>
                    <span
                      className={`px-1.5 py-0.5 rounded text-[10px] font-bold ${
                        selectedTaskId === task.task_id
                          ? 'bg-teal-700 text-white border border-teal-400'
                          : task.status === 'COMPLETED'
                          ? 'bg-green-100 text-green-800'
                          : 'bg-yellow-100 text-yellow-800'
                      }`}
                    >
                      {task.status}
                    </span>
                  </div>
                  <span className="text-[10px] opacity-80">{task.total_pages || 0} pages</span>
                </div>

                {/* Trash Deletion Icon Button */}
                <button
                  onClick={(e) => {
                    e.stopPropagation();
                    setDeleteCandidate(task);
                  }}
                  title="Purge document vectors & delete"
                  className={`p-1.5 rounded hover:bg-red-500/20 transition-colors cursor-pointer flex-shrink-0 ${
                    selectedTaskId === task.task_id ? 'text-white hover:text-red-200' : 'text-slate-400 hover:text-red-600'
                  }`}
                >
                  <IconTrash size={16} />
                </button>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Right Column: Bilingual RAG Chat Window & Summary Card */}
      <div className="flex-1 flex flex-col h-full overflow-hidden bg-white">
        {/* Header */}
        <div className="h-14 px-6 border-b border-slate-100 flex items-center justify-between bg-white">
          <div className="flex items-center gap-2">
            <IconFileText className="text-teal-600" size={20} />
            <h3 className="font-bold text-slate-800 text-sm">
              {selectedTaskId ? 'Querying Selected Document' : 'Querying Entire Odia Knowledge Index'}
            </h3>
          </div>
          <div className="flex items-center gap-2">
            <span className="text-xs text-slate-400 bg-slate-100 px-2.5 py-1 rounded-full flex items-center gap-1.5">
              <IconMessagePlus size={14} className="text-teal-600" />
              <span>Dedicated Chat Session</span>
            </span>
            <button
              onClick={handleClearCurrentChat}
              title="Clear chat history for this document"
              className="px-2.5 py-1 text-xs font-medium text-slate-500 hover:text-red-600 bg-slate-100 hover:bg-red-50 border border-slate-200 hover:border-red-200 rounded-full flex items-center gap-1 transition-colors cursor-pointer"
            >
              <IconTrash size={13} />
              <span>Clear Chat</span>
            </button>
          </div>
        </div>

        {/* Main Content Area */}
        <div className="flex-1 p-6 overflow-y-auto space-y-4">
          {/* Document Summary Card when a document is selected */}
          {summaryData && (
            <div className="mb-4 p-4 bg-teal-50/70 border border-teal-200 rounded-xl shadow-xs space-y-3">
              <div className="flex items-center gap-2 text-teal-800 font-bold text-sm border-b border-teal-200/60 pb-2">
                <IconSparkles size={18} className="text-teal-600" />
                <span>Document Overview & Summary / ନଥିପତ୍ର ସାରାଂଶ</span>
              </div>

              {/* English Summary */}
              {summaryData.summary_english && (
                <div>
                  <span className="text-[11px] font-bold text-teal-900 block mb-0.5">English Summary:</span>
                  <p className="text-xs text-slate-700 leading-relaxed">{summaryData.summary_english}</p>
                </div>
              )}

              {/* Odia Summary */}
              {summaryData.summary_odia && (
                <div>
                  <span className="text-[11px] font-bold text-teal-900 block mb-0.5">ଓଡ଼ିଆ ସାରାଂଶ:</span>
                  <p className="text-xs text-slate-800 leading-relaxed">{summaryData.summary_odia}</p>
                </div>
              )}

              {/* Clickable Suggested Questions Chips */}
              {summaryData.suggested_questions && summaryData.suggested_questions.length > 0 && (
                <div className="pt-2 border-t border-teal-200/60">
                  <span className="text-[11px] font-bold text-teal-900 block mb-2 flex items-center gap-1">
                    <IconHelpCircle size={14} />
                    <span>Suggested Questions / ସୁପାରିଶ କରାଯାଇଥିବା ପ୍ରଶ୍ନ (Click to ask):</span>
                  </span>
                  <div className="flex flex-wrap gap-2">
                    {summaryData.suggested_questions.map((sq, idx) => (
                      <button
                        key={idx}
                        onClick={() => submitQuery(sq)}
                        className="px-3 py-1.5 bg-white hover:bg-teal-600 hover:text-white border border-teal-300 text-teal-900 rounded-full text-xs font-medium transition-all shadow-2xs cursor-pointer text-left"
                      >
                        💡 {sq}
                      </button>
                    ))}
                  </div>
                </div>
              )}
            </div>
          )}

          {/* Active Chat Session Messages */}
          {activeMessages.map((msg, index) => (
            <div
              key={index}
              className={`flex gap-3 ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}
            >
              {msg.role === 'assistant' && (
                <div className="w-8 h-8 rounded-full bg-teal-600 text-white flex items-center justify-center flex-shrink-0">
                  <IconRobot size={18} />
                </div>
              )}

              <div
                className={`max-w-[80%] rounded-xl p-4 text-sm ${
                  msg.role === 'user'
                    ? 'bg-teal-600 text-white rounded-br-none'
                    : 'bg-slate-50 border border-slate-200 text-slate-800 rounded-bl-none shadow-sm'
                }`}
              >
                {msg.role === 'assistant' ? renderMarkdown(msg.content) : msg.content}

                {/* Render Source Citation Chips */}
                {msg.sources && msg.sources.length > 0 && (
                  <div className="mt-3 pt-2 border-t border-slate-200/60">
                    <span className="text-[11px] font-bold text-slate-400 block mb-1">
                      SOURCES USED:
                    </span>
                    <div className="flex flex-wrap gap-1.5">
                      {msg.sources.map((src, sIdx) => (
                        <div
                          key={sIdx}
                          className="px-2 py-1 bg-white border border-slate-200 rounded text-[11px] text-slate-700 shadow-2xs"
                        >
                          <span className="font-semibold text-teal-700">Page {src.page_number}</span>
                          <span className="text-slate-400 ml-1">({src.filename})</span>
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </div>

              {msg.role === 'user' && (
                <div className="w-8 h-8 rounded-full bg-slate-800 text-white flex items-center justify-center flex-shrink-0">
                  <IconUser size={18} />
                </div>
              )}
            </div>
          ))}

          {loadingChat && (
            <div className="flex items-center gap-2 text-slate-400 text-xs italic">
              <IconLoader2 className="animate-spin text-teal-600" size={16} />
              Searching Odia vector index & synthesizing answer...
            </div>
          )}
          <div ref={chatBottomRef} />
        </div>

        {/* Input Bar */}
        <form onSubmit={handleFormSubmit} className="p-4 border-t border-slate-100 bg-white">
          <div className="flex items-center gap-2 bg-slate-50 border border-slate-200 rounded-lg p-2 focus-within:border-teal-500 transition-colors">
            <input
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Ask any question in Odia or English (e.g. ନଥିପତ୍ରର ମୁଖ୍ୟ ସାରାଂଶ କ’ଣ? / Summarize this document)"
              className="flex-1 bg-transparent px-2 py-1 text-sm outline-none text-slate-800 placeholder-slate-400"
            />
            <button
              type="submit"
              disabled={!query.trim() || loadingChat}
              className="p-2 bg-teal-600 hover:bg-teal-700 disabled:opacity-50 text-white rounded-md transition-colors cursor-pointer"
            >
              <IconSend size={18} />
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};

export default OdiaDocumentAI;
