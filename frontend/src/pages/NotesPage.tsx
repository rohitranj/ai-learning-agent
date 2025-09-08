import React, { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { useSearchParams, Link } from 'react-router-dom';
import {
  PlusIcon,
  MagnifyingGlassIcon,
  FunnelIcon,
  StarIcon,
  ArchiveBoxIcon,
} from '@heroicons/react/24/outline';
import { StarIcon as StarSolidIcon } from '@heroicons/react/24/solid';

import { apiService } from '../services/api';
import LoadingSpinner from '../components/LoadingSpinner';
import { Note } from '../types';

const NotesPage: React.FC = () => {
  const [searchParams, setSearchParams] = useSearchParams();
  const [searchQuery, setSearchQuery] = useState(searchParams.get('search') || '');
  const [selectedCategory, setSelectedCategory] = useState(searchParams.get('category') || 'all');
  const [showFavorites, setShowFavorites] = useState(searchParams.get('favorites') === 'true');

  // Fetch notes with filters
  const { data: notesData, isLoading } = useQuery({
    queryKey: ['notes', searchQuery, selectedCategory, showFavorites],
    queryFn: async () => {
      const params: any = {
        page: 1,
        limit: 50,
      };

      if (searchQuery) {
        params.search = searchQuery;
      }
      if (selectedCategory !== 'all') {
        params.category = selectedCategory;
      }
      if (showFavorites) {
        params.favorites_only = true;
      }

      try {
        const response = await apiService.get('/notes', { params });
        return response.data;
      } catch (error) {
        return { items: [], total: 0 };
      }
    },
    staleTime: 30 * 1000,
  });

  // Fetch categories
  const { data: categories } = useQuery({
    queryKey: ['categories'],
    queryFn: async () => {
      try {
        const response = await apiService.get('/notes/categories');
        return response.data || [];
      } catch (error) {
        return [];
      }
    },
    staleTime: 5 * 60 * 1000,
  });

  const notes = notesData?.items || [];
  const totalNotes = notesData?.total || 0;

  const handleSearch = (value: string) => {
    setSearchQuery(value);
    if (value) {
      searchParams.set('search', value);
    } else {
      searchParams.delete('search');
    }
    setSearchParams(searchParams);
  };

  const handleCategoryChange = (category: string) => {
    setSelectedCategory(category);
    if (category !== 'all') {
      searchParams.set('category', category);
    } else {
      searchParams.delete('category');
    }
    setSearchParams(searchParams);
  };

  const handleFavoritesToggle = () => {
    const newValue = !showFavorites;
    setShowFavorites(newValue);
    if (newValue) {
      searchParams.set('favorites', 'true');
    } else {
      searchParams.delete('favorites');
    }
    setSearchParams(searchParams);
  };

  if (isLoading) {
    return (
      <div className="flex items-center justify-center h-64">
        <LoadingSpinner size="large" message="Loading notes..." />
      </div>
    );
  }

  return (
    <div className="p-6 max-w-7xl mx-auto">
      {/* Header */}
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-2xl font-bold text-gray-900 mb-2">Notes</h1>
          <p className="text-gray-600">
            {totalNotes} {totalNotes === 1 ? 'note' : 'notes'} found
          </p>
        </div>
        <Link
          to="/notes/new"
          className="inline-flex items-center px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors"
        >
          <PlusIcon className="w-4 h-4 mr-2" />
          New Note
        </Link>
      </div>

      {/* Filters */}
      <div className="bg-white p-4 rounded-lg shadow-sm border border-gray-200 mb-6">
        <div className="flex flex-col lg:flex-row lg:items-center space-y-4 lg:space-y-0 lg:space-x-4">
          {/* Search */}
          <div className="flex-1 relative">
            <MagnifyingGlassIcon className="absolute left-3 top-1/2 transform -translate-y-1/2 w-5 h-5 text-gray-400" />
            <input
              type="text"
              placeholder="Search notes..."
              value={searchQuery}
              onChange={(e) => handleSearch(e.target.value)}
              className="w-full pl-10 pr-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
            />
          </div>

          {/* Category Filter */}
          <div className="flex items-center space-x-2">
            <FunnelIcon className="w-5 h-5 text-gray-400" />
            <select
              value={selectedCategory}
              onChange={(e) => handleCategoryChange(e.target.value)}
              className="border border-gray-300 rounded-lg px-3 py-2 focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
            >
              <option value="all">All Categories</option>
              {categories?.map((category: any) => (
                <option key={category.name} value={category.name}>
                  {category.name}
                </option>
              ))}
            </select>
          </div>

          {/* Favorites Toggle */}
          <button
            onClick={handleFavoritesToggle}
            className={`
              inline-flex items-center px-3 py-2 rounded-lg border transition-colors
              ${showFavorites
                ? 'bg-yellow-50 border-yellow-300 text-yellow-700'
                : 'bg-white border-gray-300 text-gray-700 hover:bg-gray-50'
              }
            `}
          >
            <StarIcon className="w-4 h-4 mr-1" />
            Favorites Only
          </button>
        </div>
      </div>

      {/* Notes Grid */}
      {notes.length > 0 ? (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {notes.map((note: Note) => (
            <div
              key={note.id}
              className="bg-white rounded-lg shadow-sm border border-gray-200 hover:shadow-md transition-shadow"
            >
              <div className="p-6">
                {/* Note Header */}
                <div className="flex items-start justify-between mb-3">
                  <div className="flex-1 min-w-0">
                    <Link
                      to={`/notes/${note.id}`}
                      className="block font-semibold text-gray-900 hover:text-blue-600 line-clamp-2"
                    >
                      {note.title}
                    </Link>
                  </div>
                  <div className="flex items-center space-x-2 ml-2">
                    {note.is_favorite && (
                      <StarSolidIcon className="w-4 h-4 text-yellow-500" />
                    )}
                    {note.is_archived && (
                      <ArchiveBoxIcon className="w-4 h-4 text-gray-400" />
                    )}
                  </div>
                </div>

                {/* Note Content Preview */}
                <p className="text-gray-600 text-sm mb-4 line-clamp-3">
                  {note.content_preview}
                </p>

                {/* Note Metadata */}
                <div className="flex items-center justify-between text-xs text-gray-500">
                  <div className="flex items-center space-x-2">
                    {note.category && (
                      <span className="px-2 py-1 bg-blue-100 text-blue-700 rounded">
                        {note.category}
                      </span>
                    )}
                  </div>
                  <div className="flex items-center space-x-2">
                    <span>{note.word_count} words</span>
                    <span>•</span>
                    <span>{note.reading_time} min read</span>
                  </div>
                </div>

                {/* Tags */}
                {note.tags && note.tags.length > 0 && (
                  <div className="mt-3 flex flex-wrap gap-1">
                    {note.tags.slice(0, 3).map((tag: string) => (
                      <span
                        key={tag}
                        className="px-2 py-1 bg-gray-100 text-gray-600 rounded text-xs"
                      >
                        #{tag}
                      </span>
                    ))}
                    {note.tags.length > 3 && (
                      <span className="px-2 py-1 bg-gray-100 text-gray-600 rounded text-xs">
                        +{note.tags.length - 3} more
                      </span>
                    )}
                  </div>
                )}

                {/* Note Footer */}
                <div className="mt-4 pt-3 border-t border-gray-100 flex items-center justify-between">
                  <span className="text-xs text-gray-500">
                    {new Date(note.updated_at).toLocaleDateString()}
                  </span>
                  <Link
                    to={`/notes/${note.id}`}
                    className="text-blue-600 hover:text-blue-700 text-sm font-medium"
                  >
                    Read more →
                  </Link>
                </div>
              </div>
            </div>
          ))}
        </div>
      ) : (
        <div className="text-center py-12">
          <div className="w-16 h-16 bg-gray-100 rounded-full flex items-center justify-center mx-auto mb-4">
            <MagnifyingGlassIcon className="w-8 h-8 text-gray-400" />
          </div>
          <h3 className="text-lg font-medium text-gray-900 mb-2">No notes found</h3>
          <p className="text-gray-500 mb-6">
            {searchQuery || selectedCategory !== 'all' || showFavorites
              ? 'Try adjusting your search or filters'
              : "You haven't created any notes yet"}
          </p>
          <Link
            to="/notes/new"
            className="inline-flex items-center px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors"
          >
            <PlusIcon className="w-4 h-4 mr-2" />
            Create your first note
          </Link>
        </div>
      )}
    </div>
  );
};

export default NotesPage;