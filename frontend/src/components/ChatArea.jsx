import React from 'react';
import KnowledgeBase from './tabs/KnowledgeBase';
import DocumentAssist from './tabs/DocumentAssist';
import CounterAffidavit from './tabs/CounterAffidavit';
import WritAppeal from './tabs/WritAppeal';

const ChatArea = ({ activeTab }) => {
  return (
    <div className="flex-1 flex flex-col w-full h-full relative overflow-hidden bg-gradient-to-br from-white via-[#E8F6F4] to-[#F1FAF8]">
      {activeTab === 'Knowledge Base' && <KnowledgeBase />}
      {activeTab === 'Document Assist' && <DocumentAssist />}
      {activeTab === 'Counter Affidavit' && <CounterAffidavit />}
      {activeTab === 'Writ Appeal' && <WritAppeal />}
    </div>
  );
};

export default ChatArea;
