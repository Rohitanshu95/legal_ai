import React, { useState } from 'react';
import { IconScale, IconUpload, IconFileCheck, IconLoader2, IconDownload, IconEdit, IconFileText, IconPdf, IconFileWord } from '@tabler/icons-react';
import jsPDF from 'jspdf';
import { Document, Packer, Paragraph, TextRun } from 'docx';

const CounterAffidavit = () => {
  const [sjoFile, setSjoFile] = useState(null);
  const [wpFile, setWpFile] = useState(null);
  const [isGenerating, setIsGenerating] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);
  const [showEditor, setShowEditor] = useState(false);
  const [editedText, setEditedText] = useState('');

  const handleGenerate = async (e) => {
    e.preventDefault();
    if (!sjoFile || !wpFile) {
      setError("Please upload both the Single Judge Order and the Writ Petition.");
      return;
    }

    setError(null);
    setIsGenerating(true);
    setResult(null);

    const formData = new FormData();
    formData.append('single_judge_order', sjoFile);
    formData.append('writ_petition', wpFile);

    try {
      const res = await fetch('/api/generation/generate', {
        method: 'POST',
        body: formData,
      });

      if (!res.ok) {
        const errData = await res.json().catch(() => ({}));
        throw new Error(errData.detail || `Generation failed: ${res.status}`);
      }

      const data = await res.json();
      setResult(data.affidavit_text);
      setEditedText(data.affidavit_text); // Initialize edited text with generated result
    } catch (err) {
      console.error(err);
      setError(err.message);
    } finally {
      setIsGenerating(false);
    }
  };

  const downloadText = () => {
    if (!result) return;
    const blob = new Blob([result], { type: 'text/plain' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'Counter_Affidavit_Draft.txt';
    a.click();
    URL.revokeObjectURL(url);
  };

  const downloadEditedText = (format) => {
    if (!editedText) return;
    
    if (format === 'txt') {
      const blob = new Blob([editedText], { type: 'text/plain' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = 'Counter_Affidavit_Edited.txt';
      a.click();
      URL.revokeObjectURL(url);
    } else if (format === 'pdf') {
      const pdf = new jsPDF();
      const lines = pdf.splitTextToSize(editedText, 180);
      pdf.text(lines, 15, 25);
      pdf.save('Counter_Affidavit_Edited.pdf');
    } else if (format === 'docx') {
      const doc = new Document({
        sections: [{
          properties: {},
          children: [
            new Paragraph({
              children: [new TextRun(editedText)],
            }),
          ],
        }],
      });
      
      Packer.toBlob(doc).then(blob => {
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = 'Counter_Affidavit_Edited.docx';
        a.click();
        URL.revokeObjectURL(url);
      });
    }
  };

  return (
    <div className="flex flex-col w-full h-full relative overflow-y-auto custom-scrollbar">
      <div className="w-full max-w-3xl mx-auto px-4 py-8 sm:py-12">
        <div className="text-center mb-10">
          <div className="w-16 h-16 sm:w-20 sm:h-20 bg-amber-500 text-white rounded-2xl flex items-center justify-center shadow-md mb-6 mx-auto">
            <IconScale size={44} stroke={1.5} />
          </div>
          <h1 className="text-2xl sm:text-3xl font-bold text-slate-800 tracking-tight">
            Counter Affidavit Generator
          </h1>
          <p className="mt-3 text-sm sm:text-base text-slate-500 max-w-lg mx-auto leading-relaxed">
            Upload the mandatory Annexures to automatically extract facts and generate a structured Counter Affidavit draft.
          </p>
        </div>

        {!result ? (
          <form onSubmit={handleGenerate} className="bg-white p-6 sm:p-8 rounded-2xl shadow-sm border border-slate-200">
            {error && (
              <div className="mb-6 p-4 bg-red-50 text-red-700 text-sm rounded-lg border border-red-100 flex items-start gap-3">
                <span className="font-semibold">Error:</span> {error}
              </div>
            )}

            <div className="grid grid-cols-1 md:grid-cols-2 gap-6 mb-8">
              {/* Single Judge Order Upload */}
              <div className="flex flex-col gap-2">
                <label className="text-sm font-semibold text-slate-700">1. Single Judge Order (SJO)</label>
                <label className={`relative flex flex-col items-center justify-center w-full h-32 border-2 border-dashed rounded-xl cursor-pointer transition-colors ${sjoFile ? 'border-amber-500 bg-amber-50' : 'border-slate-300 hover:bg-slate-50 hover:border-slate-400 bg-white'}`}>
                  <div className="flex flex-col items-center justify-center pt-5 pb-6 text-center px-4">
                    {sjoFile ? (
                      <>
                        <IconFileCheck className="w-8 h-8 text-amber-500 mb-2" stroke={1.5} />
                        <p className="text-sm text-slate-700 font-medium truncate max-w-[180px]">{sjoFile.name}</p>
                      </>
                    ) : (
                      <>
                        <IconUpload className="w-8 h-8 text-slate-400 mb-2" stroke={1.5} />
                        <p className="text-xs text-slate-500"><span className="font-semibold text-amber-600">Click to upload</span> SJO</p>
                      </>
                    )}
                  </div>
                  <input type="file" className="hidden" accept=".pdf,.doc,.docx,.txt" onChange={(e) => setSjoFile(e.target.files[0])} />
                </label>
              </div>

              {/* Writ Petition Upload */}
              <div className="flex flex-col gap-2">
                <label className="text-sm font-semibold text-slate-700">2. Writ Petition (WP)</label>
                <label className={`relative flex flex-col items-center justify-center w-full h-32 border-2 border-dashed rounded-xl cursor-pointer transition-colors ${wpFile ? 'border-amber-500 bg-amber-50' : 'border-slate-300 hover:bg-slate-50 hover:border-slate-400 bg-white'}`}>
                  <div className="flex flex-col items-center justify-center pt-5 pb-6 text-center px-4">
                    {wpFile ? (
                      <>
                        <IconFileCheck className="w-8 h-8 text-amber-500 mb-2" stroke={1.5} />
                        <p className="text-sm text-slate-700 font-medium truncate max-w-[180px]">{wpFile.name}</p>
                      </>
                    ) : (
                      <>
                        <IconUpload className="w-8 h-8 text-slate-400 mb-2" stroke={1.5} />
                        <p className="text-xs text-slate-500"><span className="font-semibold text-amber-600">Click to upload</span> WP</p>
                      </>
                    )}
                  </div>
                  <input type="file" className="hidden" accept=".pdf,.doc,.docx,.txt" onChange={(e) => setWpFile(e.target.files[0])} />
                </label>
              </div>
            </div>

            <button 
              type="submit" 
              disabled={isGenerating || !sjoFile || !wpFile}
              className="w-full py-3.5 px-4 bg-[#F59E0B] hover:bg-[#D97706] disabled:bg-slate-200 disabled:text-slate-400 text-white rounded-xl font-medium transition-all shadow-sm flex items-center justify-center gap-2"
            >
              {isGenerating ? (
                <>
                  <IconLoader2 className="animate-spin" size={20} />
                  Analyzing Documents & Generating Draft...
                </>
              ) : (
                <>
                  <IconScale size={20} />
                  Generate Counter Affidavit
                </>
              )}
            </button>
          </form>
        ) : (
          <div className="bg-white rounded-2xl shadow-sm border border-slate-200 overflow-hidden flex flex-col">
            <div className="bg-slate-50 border-b border-slate-200 p-4 flex items-center justify-between">
              <h2 className="font-semibold text-slate-800 flex items-center gap-2">
                <IconFileCheck className="text-amber-500" size={20} />
                Draft Generated Successfully
              </h2>
              <div className="flex gap-2">
                <button 
                  onClick={() => setShowEditor(true)}
                  className="text-sm flex items-center gap-1.5 px-3 py-1.5 bg-amber-500 text-white rounded-lg hover:bg-amber-600 transition-colors shadow-xs"
                >
                  <IconEdit size={16} />
                  Edit Draft
                </button>
                <button 
                  onClick={downloadText}
                  className="text-sm flex items-center gap-1.5 px-3 py-1.5 bg-white border border-slate-200 rounded-lg hover:bg-slate-50 text-slate-700 transition-colors shadow-xs"
                >
                  <IconDownload size={16} />
                  Download Text
                </button>
              </div>
            </div>
            
            <div className="p-6 sm:p-8 bg-white overflow-y-auto max-h-[500px] custom-scrollbar">
              <div className="prose prose-sm sm:prose-base max-w-none text-slate-700 whitespace-pre-wrap font-serif">
                {result}
              </div>
            </div>
            
            <div className="bg-slate-50 border-t border-slate-200 p-4 flex justify-end">
              <button 
                onClick={() => { setResult(null); setSjoFile(null); setWpFile(null); }}
                className="text-sm px-4 py-2 bg-white border border-slate-200 rounded-lg hover:bg-slate-50 transition-colors font-medium text-slate-600"
              >
                Start New Draft
              </button>
            </div>
          </div>
        )}
        {showEditor && (
          <div className="bg-white rounded-2xl shadow-sm border border-slate-200 overflow-hidden flex flex-col mt-6">
            <div className="bg-slate-50 border-b border-slate-200 p-4 flex items-center justify-between">
              <h2 className="font-semibold text-slate-800 flex items-center gap-2">
                <IconEdit className="text-amber-500" size={20} />
                Edit Counter Affidavit Draft
              </h2>
              <div className="flex gap-2">
                <button 
                  onClick={() => downloadEditedText('txt')}
                  className="text-sm flex items-center gap-1.5 px-3 py-1.5 bg-white border border-slate-200 rounded-lg hover:bg-slate-50 text-slate-700 transition-colors shadow-xs"
                >
                  <IconFileText size={16} />
                  Download TXT
                </button>
                <button 
                  onClick={() => downloadEditedText('pdf')}
                  className="text-sm flex items-center gap-1.5 px-3 py-1.5 bg-white border border-slate-200 rounded-lg hover:bg-slate-50 text-slate-700 transition-colors shadow-xs"
                >
                  <IconPdf size={16} />
                  Download PDF
                </button>
                <button 
                  onClick={() => downloadEditedText('docx')}
                  className="text-sm flex items-center gap-1.5 px-3 py-1.5 bg-white border border-slate-200 rounded-lg hover:bg-slate-50 text-slate-700 transition-colors shadow-xs"
                >
                  <IconFileWord size={16} />
                  Download DOCX
                </button>
              </div>
            </div>
            
            <div className="p-6 sm:p-8 bg-white">
              <textarea
                value={editedText}
                onChange={(e) => setEditedText(e.target.value)}
                className="w-full h-96 p-4 border border-slate-200 rounded-lg font-serif text-sm resize-none focus:outline-none focus:ring-2 focus:ring-amber-500 focus:border-transparent"
                placeholder="Edit your counter affidavit draft here..."
              />
            </div>
            
            <div className="bg-slate-50 border-t border-slate-200 p-4 flex justify-between">
              <button 
                onClick={() => setShowEditor(false)}
                className="text-sm px-4 py-2 bg-white border border-slate-200 rounded-lg hover:bg-slate-50 transition-colors font-medium text-slate-600"
              >
                Back to Preview
              </button>
              <button 
                onClick={() => { setResult(editedText); setShowEditor(false); }}
                className="text-sm px-4 py-2 bg-amber-500 text-white rounded-lg hover:bg-amber-600 transition-colors font-medium"
              >
                Save Changes
              </button>
            </div>
          </div>
        )}      </div>
    </div>
  );
};

export default CounterAffidavit;
