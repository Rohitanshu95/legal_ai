import React from 'react';
import {
  IconBook2,
  IconFileText,
  IconScale,
  IconFileInvoice,
  IconUserCircle,
  IconGavel
} from '@tabler/icons-react';
import clsx from 'clsx';
import { twMerge } from 'tailwind-merge';

// Helper for tailwind class merging
export function cn(...inputs) {
  return twMerge(clsx(inputs));
}

const MENU_ITEMS = [
  {
    name: 'Knowledge Base',
    icon: IconBook2,
    iconBg: 'bg-transparent', // When active, the whole button is colored
    inactiveIconBg: 'bg-emerald-500', 
    inactiveIconColor: 'text-white'
  },
  {
    name: 'Document Assist',
    icon: IconFileText,
    iconBg: 'bg-transparent',
    inactiveIconBg: 'bg-green-500',
    inactiveIconColor: 'text-white'
  },
  {
    name: 'Counter Affidavit',
    icon: IconScale,
    iconBg: 'bg-transparent',
    inactiveIconBg: 'bg-amber-500',
    inactiveIconColor: 'text-white'
  },
  {
    name: 'Writ Appeal',
    icon: IconFileInvoice,
    iconBg: 'bg-transparent',
    inactiveIconBg: 'bg-red-500',
    inactiveIconColor: 'text-white'
  }
];

const Sidebar = ({ activeTab, setActiveTab }) => {
  return (
    <aside className="w-64 flex-shrink-0 bg-white border-r border-slate-200 flex flex-col h-full z-10 hidden md:flex">
      {/* Logo Area */}
      <div className="h-16 flex items-center px-6 border-b border-slate-100 mt-2 mb-4">
        <div className="flex items-center gap-3">
          <div className="h-10 w-10 bg-slate-900 rounded-sm flex items-center justify-center text-white shadow-sm">
            <IconGavel size={24} stroke={1.5} />
          </div>
          <div className="flex flex-col">
            <span className="font-bold text-slate-900 text-lg leading-tight tracking-tight">Law Scence</span>
            <span className="text-slate-500 text-xs font-medium">Legal Assistant</span>
          </div>
        </div>
      </div>

      {/* Navigation */}
      <div className="flex-1 px-4 py-4 overflow-y-auto">
        <div className="text-xs font-semibold text-slate-400 mb-3 px-2 tracking-wider">
          FEATURES
        </div>
        <nav className="space-y-1.5">
          {MENU_ITEMS.map((item) => {
            const isActive = activeTab === item.name;

            return (
              <button
                key={item.name}
                onClick={() => setActiveTab(item.name)}
                className={cn(
                  'w-full flex items-center gap-3 px-3 py-2.5 rounded-sm transition-all duration-200 group text-sm font-medium border border-transparent outline-none cursor-pointer',
                  isActive
                    ? 'bg-[#0D9488] text-white shadow-sm'
                    : 'text-slate-600 hover:bg-slate-50 hover:text-slate-900'
                )}
              >
                <div 
                  className={cn(
                    'w-8 h-8 rounded-sm flex items-center justify-center transition-colors',
                    isActive ? 'text-white' : cn(item.inactiveIconBg, item.inactiveIconColor)
                  )}
                >
                  <item.icon size={18} stroke={isActive ? 2 : 1.5} />
                </div>
                <span>{item.name}</span>
              </button>
            );
          })}
        </nav>
      </div>

      {/* Bottom Profile Area */}
      <div className="p-4 border-t border-slate-100 flex flex-col gap-2">
        <button className="flex items-center gap-3 px-3 py-2 text-sm text-slate-600 hover:text-slate-900 transition-colors w-full rounded-sm hover:bg-slate-50 cursor-pointer">
          <IconScale size={18} stroke={1.5} className="text-slate-400" />
          <span>Subscribe</span>
        </button>
        <button className="flex items-center gap-3 px-3 py-2.5 mt-1 transition-colors w-full rounded-sm hover:bg-slate-50 cursor-pointer group">
          <div className="w-8 h-8 bg-teal-800 text-white rounded-sm flex items-center justify-center text-sm font-bold">
            LS
          </div>
          <span className="text-sm font-medium text-slate-700 group-hover:text-slate-900">Law Scence Admin</span>
        </button>
      </div>
    </aside>
  );
};

export default Sidebar;
