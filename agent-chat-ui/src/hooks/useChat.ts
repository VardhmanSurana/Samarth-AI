import { useState, useCallback } from 'react';
import { chatAPI } from '../services/api';
import { Message } from '../services/types';

export const useChat = (initialSessionId?: string) => {
  const [messages, setMessages] = useState<Message[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [currentSessionId, setCurrentSessionId] = useState(initialSessionId);

  const sendMessage = useCallback(async (content: string) => {
    const userMessage: Message = {
      id: Date.now().toString(),
      role: 'user',
      content,
      timestamp: new Date().toISOString(),
    };
    setMessages(prev => [...prev, userMessage]);
    setIsLoading(true);
    setError(null);

    try {
      const response = await chatAPI.sendQuery(content, currentSessionId);
      setCurrentSessionId(response.session_id);

      const aiMessage: Message = {
        id: (Date.now() + 1).toString(),
        role: 'assistant',
        content: response.answer,
        timestamp: response.timestamp,
        sources: response.api_sources,
        citations: response.citations,
        errors: response.errors,
      };
      setMessages(prev => [...prev, aiMessage]);
    } catch (err: any) {
      const errorMsg = err.response?.data?.detail || 'Failed to send message';
      setError(errorMsg);
    } finally {
      setIsLoading(false);
    }
  }, [currentSessionId]);

  const clearChat = useCallback(() => {
    setMessages([]);
    setCurrentSessionId(undefined);
  }, []);

  return {
    messages,
    isLoading,
    error,
    sessionId: currentSessionId,
    sendMessage,
    clearChat,
  };
};
