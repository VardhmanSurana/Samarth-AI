import React, { useEffect, useRef } from 'react';
import { Message } from '../services/types';
import ChatMessage from './ChatMessage';
import TypingIndicator from './TypingIndicator';

interface ChatMessagesProps {
  messages: Message[];
  isLoading: boolean;
}

const ChatMessages: React.FC<ChatMessagesProps> = ({ messages, isLoading }) => {
  const messagesEndRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, isLoading]);

  if (messages.length === 0 && !isLoading) {
    return (
      <div className="flex-1 flex items-center justify-center p-8">
        <div className="text-center max-w-md">
          <h2 className="text-2xl font-bold text-gray-900 dark:text-gray-100 mb-2">
            Welcome to Agent Workflow Chat
          </h2>
          <p className="text-gray-600 dark:text-gray-400">
            Ask questions about agricultural and climate datasets. I'll help you find the information you need.
          </p>
          <div className="mt-6 space-y-2 text-sm text-gray-500 dark:text-gray-500">
            <p>💡 Try asking:</p>
            <p className="italic">"What is the wheat production in Maharashtra?"</p>
            <p className="italic">"Show me rice production trends"</p>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="flex-1 overflow-y-auto">
      <div className="max-w-4xl mx-auto">
        {messages.map((message) => (
          <ChatMessage key={message.id} message={message} />
        ))}
        {isLoading && <TypingIndicator />}
        <div ref={messagesEndRef} />
      </div>
    </div>
  );
};

export default ChatMessages;
