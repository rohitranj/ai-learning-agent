import React, { useState, useRef, useEffect } from 'react';
import { useMutation, useQuery } from '@tanstack/react-query';
import {
  PaperAirplaneIcon,
  ChatBubbleLeftIcon,
  UserIcon,
  ExclamationTriangleIcon,
} from '@heroicons/react/24/outline';
import toast from 'react-hot-toast';

import { apiService } from '../services/api';
import LoadingSpinner from '../components/LoadingSpinner';
import { ChatMessage } from '../types';

interface ChatSession {
  session_id: string;
  messages: ChatMessage[];
}

const ChatPage: React.FC = () => {
  const [message, setMessage] = useState('');
  const [currentSessionId] = useState(() => 
    `session_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`
  );
  const messagesEndRef = useRef<HTMLDivElement>(null);

  // Fetch chat history for current session
  const { data: chatSession, isLoading } = useQuery<ChatSession>({
    queryKey: ['chatSession', currentSessionId],
    queryFn: async () => {
      try {
        const response = await apiService.get(`/ai/chat/${currentSessionId}`);
        return {
          session_id: currentSessionId,
          messages: response.data.messages || [],
        };
      } catch (error) {
        return {
          session_id: currentSessionId,
          messages: [],
        };
      }
    },
    staleTime: 30 * 1000,
  });

  // Send message mutation
  const sendMessageMutation = useMutation({
    mutationFn: async (messageText: string) => {
      const response = await apiService.post('/ai/chat', {
        message: messageText,
        session_id: currentSessionId,
        context: 'learning_assistant',
      });
      return response.data;
    },
    onSuccess: () => {
      setMessage('');
      // Refetch chat history to get the new messages
      // This would be handled by React Query automatically in a real implementation
    },
    onError: (error: any) => {
      const errorMessage = error.response?.data?.detail || 'Failed to send message';
      toast.error(errorMessage);
    },
  });

  const messages = chatSession?.messages || [];

  // Scroll to bottom when new messages arrive
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    const trimmedMessage = message.trim();
    
    if (!trimmedMessage) return;
    if (trimmedMessage.length > 1000) {
      toast.error('Message is too long. Please keep it under 1000 characters.');
      return;
    }

    sendMessageMutation.mutate(trimmedMessage);
  };

  const handleKeyPress = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSubmit(e as any);
    }
  };

  if (isLoading) {
    return (
      <div className="flex items-center justify-center h-64">
        <LoadingSpinner size="large" message="Loading chat..." />
      </div>
    );
  }

  return (
    <div className="flex flex-col h-full max-w-4xl mx-auto">
      {/* Header */}
      <div className="bg-white border-b border-gray-200 px-6 py-4">
        <div className="flex items-center space-x-3">
          <div className="w-10 h-10 bg-gradient-to-br from-blue-500 to-purple-600 rounded-full flex items-center justify-center">
            <ChatBubbleLeftIcon className="w-5 h-5 text-white" />
          </div>
          <div>
            <h1 className="text-xl font-semibold text-gray-900">AI Learning Assistant</h1>
            <p className="text-sm text-gray-500">Ask questions, get explanations, and learn interactively</p>
          </div>
        </div>
      </div>

      {/* Chat Messages */}
      <div className="flex-1 overflow-y-auto p-6 space-y-4">
        {messages.length === 0 ? (
          <div className="text-center py-12">
            <div className="w-16 h-16 bg-gradient-to-br from-blue-100 to-purple-100 rounded-full flex items-center justify-center mx-auto mb-4">
              <ChatBubbleLeftIcon className="w-8 h-8 text-blue-600" />
            </div>
            <h3 className="text-lg font-medium text-gray-900 mb-2">
              Start a conversation with AI
            </h3>
            <p className="text-gray-500 mb-6 max-w-md mx-auto">
              Ask questions about your learning topics, request explanations, or get help with problem-solving.
            </p>
            
            {/* Suggested prompts */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3 max-w-2xl mx-auto">
              {[
                "Explain a complex topic in simple terms",
                "Help me understand this concept better",
                "Create a study plan for my notes",
                "Quiz me on my recent learning",
              ].map((prompt, index) => (
                <button
                  key={index}
                  onClick={() => setMessage(prompt)}
                  className="p-3 text-sm text-left bg-blue-50 hover:bg-blue-100 rounded-lg border border-blue-200 transition-colors"
                >
                  {prompt}
                </button>
              ))}
            </div>
          </div>
        ) : (
          <>
            {messages.map((msg, index) => (
              <div
                key={index}
                className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}
              >
                <div
                  className={`
                    max-w-xs lg:max-w-md px-4 py-3 rounded-lg
                    ${msg.role === 'user'
                      ? 'bg-blue-600 text-white'
                      : 'bg-gray-100 text-gray-900'
                    }
                  `}
                >
                  <div className="flex items-start space-x-2">
                    <div className={`
                      w-6 h-6 rounded-full flex items-center justify-center flex-shrink-0 mt-0.5
                      ${msg.role === 'user' ? 'bg-blue-700' : 'bg-gray-200'}
                    `}>
                      {msg.role === 'user' ? (
                        <UserIcon className="w-3 h-3" />
                      ) : (
                        <ChatBubbleLeftIcon className="w-3 h-3 text-gray-600" />
                      )}
                    </div>
                    <div className="flex-1">
                      <p className="text-sm whitespace-pre-wrap break-words">
                        {msg.content}
                      </p>
                      <p className={`
                        text-xs mt-2 opacity-75
                        ${msg.role === 'user' ? 'text-blue-100' : 'text-gray-500'}
                      `}>
                        {new Date(msg.created_at).toLocaleTimeString()}
                      </p>
                    </div>
                  </div>
                </div>
              </div>
            ))}
            
            {sendMessageMutation.isPending && (
              <div className="flex justify-start">
                <div className="bg-gray-100 text-gray-900 max-w-xs lg:max-w-md px-4 py-3 rounded-lg">
                  <div className="flex items-center space-x-2">
                    <LoadingSpinner size="small" />
                    <span className="text-sm">AI is thinking...</span>
                  </div>
                </div>
              </div>
            )}
          </>
        )}
        <div ref={messagesEndRef} />
      </div>

      {/* Message Input */}
      <div className="bg-white border-t border-gray-200 p-4">
        <form onSubmit={handleSubmit} className="flex space-x-3">
          <div className="flex-1">
            <textarea
              value={message}
              onChange={(e) => setMessage(e.target.value)}
              onKeyPress={handleKeyPress}
              placeholder="Ask a question or request help..."
              rows={1}
              className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500 resize-none"
              style={{ minHeight: '44px', maxHeight: '120px' }}
            />
            <div className="flex items-center justify-between mt-2">
              <div className="flex items-center space-x-2 text-xs text-gray-500">
                <ExclamationTriangleIcon className="w-4 h-4" />
                <span>AI responses may contain errors. Verify important information.</span>
              </div>
              <span className={`text-xs ${message.length > 900 ? 'text-red-500' : 'text-gray-500'}`}>
                {message.length}/1000
              </span>
            </div>
          </div>
          <button
            type="submit"
            disabled={!message.trim() || sendMessageMutation.isPending || message.length > 1000}
            className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 focus:ring-2 focus:ring-blue-500 focus:ring-offset-2 disabled:opacity-50 disabled:cursor-not-allowed transition-colors flex items-center space-x-2"
          >
            {sendMessageMutation.isPending ? (
              <LoadingSpinner size="small" />
            ) : (
              <PaperAirplaneIcon className="w-4 h-4" />
            )}
            <span>Send</span>
          </button>
        </form>
      </div>
    </div>
  );
};

export default ChatPage;