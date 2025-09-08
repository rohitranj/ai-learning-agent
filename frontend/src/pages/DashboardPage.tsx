import React from 'react';
import { useQuery } from '@tanstack/react-query';
import { Link } from 'react-router-dom';
import {
  DocumentTextIcon,
  ChatBubbleLeftIcon,
  UserGroupIcon,
  ChartBarIcon,
  PlusIcon,
  StarIcon,
  ClockIcon,
} from '@heroicons/react/24/outline';

import { apiService } from '../services/api';
import LoadingSpinner from '../components/LoadingSpinner';
import { Note, User } from '../types';

interface DashboardStats {
  total_notes: number;
  favorite_notes: number;
  categories: Record<string, number>;
  recent_notes: number;
  total_words: number;
}

interface DashboardPageProps {
  user?: User;
}

const DashboardPage: React.FC<DashboardPageProps> = () => {
  // Fetch user statistics
  const { data: stats, isLoading: statsLoading } = useQuery<DashboardStats>({
    queryKey: ['userStats'],
    queryFn: async () => {
      // This would call a stats endpoint when implemented
      // For now, return mock data
      return {
        total_notes: 12,
        favorite_notes: 5,
        categories: {
          'Programming': 4,
          'Mathematics': 3,
          'Science': 2,
          'Personal': 3,
        },
        recent_notes: 3,
        total_words: 2450,
      };
    },
    staleTime: 5 * 60 * 1000,
  });

  // Fetch recent notes
  const { data: recentNotes, isLoading: notesLoading } = useQuery<Note[]>({
    queryKey: ['recentNotes'],
    queryFn: async () => {
      try {
        const response = await apiService.get('/notes', { 
          params: { 
            page: 1, 
            limit: 5,
            sort: 'created_at',
            order: 'desc' 
          } 
        });
        return response.data.items || [];
      } catch (error) {
        return [];
      }
    },
    staleTime: 2 * 60 * 1000,
  });

  const quickActions = [
    {
      title: 'Create Note',
      description: 'Start writing a new note',
      icon: PlusIcon,
      href: '/notes?action=create',
      color: 'bg-blue-500 hover:bg-blue-600',
    },
    {
      title: 'AI Chat',
      description: 'Get AI assistance',
      icon: ChatBubbleLeftIcon,
      href: '/chat',
      color: 'bg-green-500 hover:bg-green-600',
    },
    {
      title: 'Browse Notes',
      description: 'View all your notes',
      icon: DocumentTextIcon,
      href: '/notes',
      color: 'bg-purple-500 hover:bg-purple-600',
    },
  ];

  const statCards = [
    {
      title: 'Total Notes',
      value: stats?.total_notes || 0,
      icon: DocumentTextIcon,
      color: 'text-blue-600',
      bg: 'bg-blue-50',
    },
    {
      title: 'Favorites',
      value: stats?.favorite_notes || 0,
      icon: StarIcon,
      color: 'text-yellow-600',
      bg: 'bg-yellow-50',
    },
    {
      title: 'Recent Notes',
      value: stats?.recent_notes || 0,
      icon: ClockIcon,
      color: 'text-green-600',
      bg: 'bg-green-50',
    },
    {
      title: 'Total Words',
      value: stats?.total_words || 0,
      icon: ChartBarIcon,
      color: 'text-purple-600',
      bg: 'bg-purple-50',
    },
  ];

  if (statsLoading && notesLoading) {
    return (
      <div className="flex items-center justify-center h-64">
        <LoadingSpinner size="large" message="Loading dashboard..." />
      </div>
    );
  }

  return (
    <div className="p-6 max-w-7xl mx-auto space-y-6">
      {/* Header */}
      <div className="mb-8">
        <h1 className="text-2xl font-bold text-gray-900 mb-2">
          Welcome to your AI Learning Dashboard
        </h1>
        <p className="text-gray-600">
          Manage your notes, chat with AI, and track your learning progress.
        </p>
      </div>

      {/* Quick Actions */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-8">
        {quickActions.map((action) => {
          const Icon = action.icon;
          return (
            <Link
              key={action.title}
              to={action.href}
              className={`
                ${action.color} text-white p-6 rounded-xl shadow-sm hover:shadow-md transition-all duration-200 transform hover:scale-105
              `}
            >
              <div className="flex items-center space-x-4">
                <Icon className="w-8 h-8" />
                <div>
                  <h3 className="font-semibold text-lg">{action.title}</h3>
                  <p className="text-sm opacity-90">{action.description}</p>
                </div>
              </div>
            </Link>
          );
        })}
      </div>

      {/* Statistics Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
        {statCards.map((stat) => {
          const Icon = stat.icon;
          return (
            <div
              key={stat.title}
              className="bg-white p-6 rounded-xl shadow-sm border border-gray-100 hover:shadow-md transition-shadow"
            >
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-sm font-medium text-gray-600 mb-1">
                    {stat.title}
                  </p>
                  <p className="text-2xl font-bold text-gray-900">
                    {stat.value.toLocaleString()}
                  </p>
                </div>
                <div className={`${stat.bg} p-3 rounded-lg`}>
                  <Icon className={`w-6 h-6 ${stat.color}`} />
                </div>
              </div>
            </div>
          );
        })}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Recent Notes */}
        <div className="bg-white p-6 rounded-xl shadow-sm border border-gray-100">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-lg font-semibold text-gray-900">Recent Notes</h2>
            <Link
              to="/notes"
              className="text-blue-600 hover:text-blue-700 text-sm font-medium"
            >
              View all →
            </Link>
          </div>

          {notesLoading ? (
            <LoadingSpinner size="medium" />
          ) : recentNotes && recentNotes.length > 0 ? (
            <div className="space-y-3">
              {recentNotes.slice(0, 5).map((note) => (
                <Link
                  key={note.id}
                  to={`/notes/${note.id}`}
                  className="block p-3 rounded-lg hover:bg-gray-50 transition-colors"
                >
                  <div className="flex items-start justify-between">
                    <div className="flex-1 min-w-0">
                      <h3 className="font-medium text-gray-900 truncate">
                        {note.title}
                      </h3>
                      <p className="text-sm text-gray-500 mt-1 line-clamp-2">
                        {note.content_preview}
                      </p>
                      <div className="flex items-center mt-2 text-xs text-gray-400 space-x-3">
                        <span>{note.category || 'Uncategorized'}</span>
                        <span>•</span>
                        <span>{note.word_count} words</span>
                        <span>•</span>
                        <span>
                          {new Date(note.created_at).toLocaleDateString()}
                        </span>
                      </div>
                    </div>
                    {note.is_favorite && (
                      <StarIcon className="w-4 h-4 text-yellow-500 ml-2 flex-shrink-0" />
                    )}
                  </div>
                </Link>
              ))}
            </div>
          ) : (
            <div className="text-center py-8">
              <DocumentTextIcon className="w-12 h-12 text-gray-300 mx-auto mb-4" />
              <p className="text-gray-500 mb-4">No notes yet</p>
              <Link
                to="/notes?action=create"
                className="inline-flex items-center px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors"
              >
                <PlusIcon className="w-4 h-4 mr-2" />
                Create your first note
              </Link>
            </div>
          )}
        </div>

        {/* Categories Overview */}
        <div className="bg-white p-6 rounded-xl shadow-sm border border-gray-100">
          <h2 className="text-lg font-semibold text-gray-900 mb-4">
            Categories Overview
          </h2>
          
          {statsLoading ? (
            <LoadingSpinner size="medium" />
          ) : stats?.categories && Object.keys(stats.categories).length > 0 ? (
            <div className="space-y-3">
              {Object.entries(stats.categories).map(([category, count]) => (
                <div key={category} className="flex items-center justify-between">
                  <div className="flex items-center space-x-3">
                    <div className="w-3 h-3 bg-blue-500 rounded-full"></div>
                    <span className="text-gray-700">{category}</span>
                  </div>
                  <span className="text-gray-500 font-medium">{count}</span>
                </div>
              ))}
            </div>
          ) : (
            <div className="text-center py-8">
              <ChartBarIcon className="w-12 h-12 text-gray-300 mx-auto mb-4" />
              <p className="text-gray-500">No categories yet</p>
              <p className="text-sm text-gray-400 mt-2">
                Categories will appear as you create notes
              </p>
            </div>
          )}
        </div>
      </div>

      {/* Learning Tips */}
      <div className="bg-gradient-to-r from-blue-50 to-purple-50 p-6 rounded-xl border border-blue-100">
        <h2 className="text-lg font-semibold text-gray-900 mb-3">
          💡 Learning Tips
        </h2>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-sm text-gray-700">
          <div className="flex items-start space-x-2">
            <span className="text-blue-600">•</span>
            <span>Use tags to organize your notes for better searchability</span>
          </div>
          <div className="flex items-start space-x-2">
            <span className="text-purple-600">•</span>
            <span>Try the AI chat for explanations and learning assistance</span>
          </div>
          <div className="flex items-start space-x-2">
            <span className="text-green-600">•</span>
            <span>Mark important notes as favorites for quick access</span>
          </div>
          <div className="flex items-start space-x-2">
            <span className="text-orange-600">•</span>
            <span>Regular review of your notes helps with retention</span>
          </div>
        </div>
      </div>
    </div>
  );
};

export default DashboardPage;