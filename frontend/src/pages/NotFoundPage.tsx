import React from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { HomeIcon, ArrowLeftIcon } from '@heroicons/react/24/outline';

const NotFoundPage: React.FC = () => {
  const navigate = useNavigate();

  return (
    <div className="min-h-screen bg-gray-50 flex items-center justify-center px-4 sm:px-6 lg:px-8">
      <div className="max-w-md w-full space-y-8 text-center">
        {/* 404 Illustration */}
        <div className="space-y-4">
          <div className="mx-auto w-24 h-24 bg-gradient-to-br from-blue-100 to-purple-100 rounded-full flex items-center justify-center">
            <span className="text-4xl font-bold text-transparent bg-clip-text bg-gradient-to-r from-blue-600 to-purple-600">
              404
            </span>
          </div>
          <h1 className="text-3xl font-bold text-gray-900">Page not found</h1>
          <p className="text-gray-600">
            Sorry, we couldn't find the page you're looking for. The page might have been moved, deleted, or you entered the wrong URL.
          </p>
        </div>

        {/* Action Buttons */}
        <div className="space-y-4">
          <div className="flex flex-col sm:flex-row gap-3 justify-center">
            <button
              onClick={() => navigate(-1)}
              className="inline-flex items-center justify-center px-4 py-2 border border-gray-300 bg-white text-gray-700 rounded-lg hover:bg-gray-50 transition-colors"
            >
              <ArrowLeftIcon className="w-4 h-4 mr-2" />
              Go Back
            </button>
            <Link
              to="/dashboard"
              className="inline-flex items-center justify-center px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors"
            >
              <HomeIcon className="w-4 h-4 mr-2" />
              Go to Dashboard
            </Link>
          </div>

          {/* Quick Links */}
          <div className="pt-6 border-t border-gray-200">
            <p className="text-sm text-gray-500 mb-4">Looking for something specific?</p>
            <div className="grid grid-cols-2 gap-2 text-sm">
              <Link
                to="/notes"
                className="text-blue-600 hover:text-blue-700 hover:underline"
              >
                My Notes
              </Link>
              <Link
                to="/chat"
                className="text-blue-600 hover:text-blue-700 hover:underline"
              >
                AI Chat
              </Link>
              <Link
                to="/profile"
                className="text-blue-600 hover:text-blue-700 hover:underline"
              >
                Profile Settings
              </Link>
              <Link
                to="/dashboard"
                className="text-blue-600 hover:text-blue-700 hover:underline"
              >
                Dashboard
              </Link>
            </div>
          </div>
        </div>

        {/* Footer */}
        <div className="pt-8 text-xs text-gray-400">
          <p>AI Learning Notes Platform</p>
          <p>Error Code: 404 - Page Not Found</p>
        </div>
      </div>
    </div>
  );
};

export default NotFoundPage;