  import React, { useState } from 'react';
import { IconFileInvoice, IconTools } from '@tabler/icons-react';

const WritAppeal = () => {
  return (
    <div className="flex flex-col w-full h-full relative overflow-y-auto custom-scrollbar">
      <div className="w-full max-w-3xl mx-auto px-4 py-8 sm:py-16 text-center">
        
        <div className="w-20 h-20 bg-red-500 text-white rounded-2xl flex items-center justify-center shadow-md mb-8 mx-auto relative cursor-pointer group transition-all">
          <IconFileInvoice size={44} stroke={1.5} />
          <div className="absolute -bottom-2 -right-2 bg-slate-800 text-white p-1.5 rounded-lg shadow-sm">
            <IconTools size={16} stroke={2} />
          </div>
        </div>
        
        <h1 className="text-3xl font-bold text-slate-800 tracking-tight mb-4">
          Writ Appeal Builder
        </h1>
        
        <div className="bg-white p-8 rounded-2xl shadow-sm border border-slate-200 max-w-lg mx-auto mt-8">
            <h2 className="text-lg font-semibold text-slate-800 mb-2">Currently in Development</h2>
            <p className="text-slate-500 text-sm leading-relaxed mb-6">
              The advanced Writ Appeal generation module is currently being built by the engineering team (Phase 5). This will soon support multi-document cross-referencing and robust DOCX template filling.
            </p>
            
            <div className="w-full h-2 bg-slate-100 rounded-full overflow-hidden">
                <div className="h-full bg-red-500 w-[60%] animate-pulse rounded-full"></div>
            </div>
            <div className="flex justify-between mt-2 text-xs font-medium text-slate-400">
                <span>Phase 5 Progress</span>
                <span>60%</span>
            </div>
        </div>

      </div>
    </div>
  );
};

export default WritAppeal;
