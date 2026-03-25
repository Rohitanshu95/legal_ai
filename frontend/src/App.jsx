import React, { useState } from 'react';
import Sidebar from './components/Sidebar';
import Header from './components/Header';
import ChatArea from './components/ChatArea';

const App = () => {
  const [activeTab, setActiveTab] = useState('Knowledge Base');

  return (
    <div className="flex h-screen w-full bg-slate-50 overflow-hidden font-sans">
      <Sidebar activeTab={activeTab} setActiveTab={setActiveTab} />
      
      <div className="flex-1 flex flex-col min-w-0 bg-[#E8F6F4]">
        <Header activeTab={activeTab} />
        <ChatArea activeTab={activeTab} />
      </div>
    </div>
  );
};

export default App;
