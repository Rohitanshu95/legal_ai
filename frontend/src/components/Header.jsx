import React from 'react';
import { IconBook2, IconMenu2, IconX, IconFileText, IconScale, IconFileInvoice } from '@tabler/icons-react';

const iconMap = {
  'Knowledge Base': { icon: IconBook2, color: 'text-blue-500', bg: 'bg-blue-50' },
  'Document Assist': { icon: IconFileText, color: 'text-green-500', bg: 'bg-green-50' },
  'Counter Affidavit': { icon: IconScale, color: 'text-amber-500', bg: 'bg-amber-50' },
  'Writ Appeal': { icon: IconFileInvoice, color: 'text-red-500', bg: 'bg-red-50' },
};

const Header = ({ activeTab }) => {
  const TabIcon = iconMap[activeTab]?.icon || IconBook2;
  const iconColor = iconMap[activeTab]?.color || 'text-blue-500';
  const iconBg = iconMap[activeTab]?.bg || 'bg-blue-50';

  return (
    <header className="h-16 flex items-center px-4 sm:px-6 bg-white border-b border-slate-200 justify-between shrink-0 w-full z-10 transition-all duration-300">
      <div className="flex items-center gap-2 sm:gap-3 flex-1 min-w-0">
        <button className="p-2 text-slate-500 hover:text-slate-900 rounded-sm hover:bg-slate-100 transition-colors cursor-pointer md:hidden shrink-0">
          <IconMenu2 size={24} />
        </button>
        
        <div className={`flex items-center gap-3 px-3 py-1.5 ${iconBg} bg-opacity-50 rounded-sm max-w-full overflow-hidden shrink-0`}>
          <div className={`w-8 h-8 rounded-sm shrink-0 flex items-center justify-center ${iconColor} bg-white shadow-xs border border-white`}>
            <TabIcon size={20} stroke={2} />
          </div>
          <div className="flex flex-col min-w-0">
             <span className="font-semibold text-sm leading-tight text-slate-800 truncate">{activeTab}</span>
             <span className="text-xs text-slate-500 hidden sm:block truncate">AI-powered legal assistance</span>
          </div>
        </div>
      </div>
      
      <div className="shrink-0 flex items-center gap-2">
        <button className="text-slate-400 hover:text-slate-600 p-2 rounded-sm transition-colors cursor-pointer hover:bg-slate-100 hidden sm:block">
          <IconX size={20} stroke={2} />
        </button>
      </div>
    </header>
  );
};

export default Header;
