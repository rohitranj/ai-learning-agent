import React, { useEffect } from 'react';
import { Routes, Route, Navigate } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import toast from 'react-hot-toast';

import { authService } from './services/auth';
import { apiService } from './services/api';
import LoadingSpinner from './components/LoadingSpinner';
import ProtectedRoute from './components/ProtectedRoute';

// Pages
import LoginPage from './pages/LoginPage';
import DashboardPage from './pages/DashboardPage';
import NotesPage from './pages/NotesPage';
import ChatPage from './pages/ChatPage';
import ProfilePage from './pages/ProfilePage';
import AdminPage from './pages/AdminPage';
import NotFoundPage from './pages/NotFoundPage';

// Layout
import AppLayout from './components/Layout/AppLayout';

const App: React.FC = () => {
  // Initialize authentication state
  const { data: user, isLoading, error } = useQuery({
    queryKey: ['currentUser'],
    queryFn: () => authService.getCurrentUser(),
    retry: false,
    staleTime: 10 * 60 * 1000, // 10 minutes
    gcTime: 30 * 60 * 1000, // 30 minutes
  });

  // Handle authentication errors
  useEffect(() => {
    if (error) {
      console.log('Authentication error, redirecting to login');
      authService.logout();
    }
  }, [error]);

  // Show loading spinner during initial authentication check
  if (isLoading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gray-50">
        <LoadingSpinner size="large" message="Loading application..." />
      </div>
    );
  }

  const isAuthenticated = !!user && !error;

  return (
    <div className="min-h-screen bg-gray-50">
      <Routes>
        {/* Public Routes */}
        <Route
          path="/login"
          element={
            isAuthenticated ? <Navigate to="/dashboard" replace /> : <LoginPage />
          }
        />

        {/* Protected Routes */}
        <Route
          path="/"
          element={
            <ProtectedRoute isAuthenticated={isAuthenticated} user={user}>
              <AppLayout user={user}>
                <Navigate to="/dashboard" replace />
              </AppLayout>
            </ProtectedRoute>
          }
        />

        <Route
          path="/dashboard"
          element={
            <ProtectedRoute isAuthenticated={isAuthenticated} user={user}>
              <AppLayout user={user}>
                <DashboardPage />
              </AppLayout>
            </ProtectedRoute>
          }
        />

        <Route
          path="/notes"
          element={
            <ProtectedRoute isAuthenticated={isAuthenticated} user={user}>
              <AppLayout user={user}>
                <NotesPage />
              </AppLayout>
            </ProtectedRoute>
          }
        />

        <Route
          path="/notes/:noteId"
          element={
            <ProtectedRoute isAuthenticated={isAuthenticated} user={user}>
              <AppLayout user={user}>
                <NotesPage />
              </AppLayout>
            </ProtectedRoute>
          }
        />

        <Route
          path="/chat"
          element={
            <ProtectedRoute isAuthenticated={isAuthenticated} user={user}>
              <AppLayout user={user}>
                <ChatPage />
              </AppLayout>
            </ProtectedRoute>
          }
        />

        <Route
          path="/profile"
          element={
            <ProtectedRoute isAuthenticated={isAuthenticated} user={user}>
              <AppLayout user={user}>
                <ProfilePage />
              </AppLayout>
            </ProtectedRoute>
          }
        />

        {/* Admin Routes */}
        <Route
          path="/admin/*"
          element={
            <ProtectedRoute 
              isAuthenticated={isAuthenticated} 
              user={user}
              requireAdmin={true}
            >
              <AppLayout user={user}>
                <AdminPage />
              </AppLayout>
            </ProtectedRoute>
          }
        />

        {/* Fallback Routes */}
        <Route
          path="/404"
          element={
            isAuthenticated ? (
              <AppLayout user={user}>
                <NotFoundPage />
              </AppLayout>
            ) : (
              <NotFoundPage />
            )
          }
        />

        <Route path="*" element={<Navigate to="/404" replace />} />
      </Routes>
    </div>
  );
};

export default App;