import React, { useState, useEffect } from 'react';
import ChatHeader from './components/ChatHeader';
import ChatMessages from './components/ChatMessages';
import ChatInput from './components/ChatInput';
import SessionSidebar from './components/SessionSidebar';
import { useChat } from './hooks/useChat';
import { useLocalStorage } from './hooks/useLocalStorage';

function App() {
  const [darkMode, setDarkMode] = useLocalStorage('darkMode', false);
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const { messages, isLoading, error, sessionId, sendMessage, clearChat } = useChat();

  useEffect(() => {
    if (darkMode) {
      document.documentElement.classList.add('dark');
    } else {
      document.documentElement.classList.remove('dark');
    }
  }, [darkMode]);

  const handleNewChat = () => {
    clearChat();
    setSidebarOpen(false);
  };

  const handleSelectSession = (selectedSessionId: string) => {
    // For now, just start a new chat with this session ID
    // In a full implementation, you'd load the session history
    clearChat();
  };

  return (
    <div className="flex flex-col h-screen bg-gray-50 dark:bg-gray-900">
      <ChatHeader
        onNewChat={handleNewChat}
        onToggleSidebar={() => setSidebarOpen(!sidebarOpen)}
        darkMode={darkMode}
        onToggleDarkMode={() => setDarkMode(!darkMode)}
      />

      <SessionSidebar
        isOpen={sidebarOpen}
        onClose={() => setSidebarOpen(false)}
        currentSessionId={sessionId}
        onSelectSession={handleSelectSession}
      />

      <div className="flex-1 flex flex-col overflow-hidden">
        {error && (
          <div className="bg-red-50 dark:bg-red-900/20 border-b border-red-200 dark:border-red-800 px-4 py-2">
            <p className="text-sm text-red-600 dark:text-red-400">⚠️ {error}</p>
          </div>
        )}

        <ChatMessages messages={messages} isLoading={isLoading} />
        <ChatInput onSend={sendMessage} disabled={isLoading} />
      </div>

      {sessionId && (
        <div className="fixed bottom-20 right-4 bg-gray-800 dark:bg-gray-700 text-white text-xs px-3 py-1 rounded-full">
          Session: {sessionId.slice(0, 8)}...
        </div>
      )}
    </div>
  );
}

export default App;
