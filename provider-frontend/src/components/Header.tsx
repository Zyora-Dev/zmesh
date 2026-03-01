'use client';

import { useState } from 'react';
import { useRouter } from 'next/navigation';
import { api } from '@/lib/api';

interface HeaderProps {
  title: string;
  userName?: string;
  isOnline?: boolean;
  onToggleOnline?: (online: boolean) => void;
}

export function Header({ title, userName = 'User', isOnline = false, onToggleOnline }: HeaderProps) {
  const router = useRouter();
  const [showDropdown, setShowDropdown] = useState(false);

  const handleLogout = () => {
    api.logout();
    router.push('/login');
  };

  return (
    <header className="h-16 border-b border-zinc-800 bg-black flex items-center justify-between px-6">
      <h1 className="text-lg font-semibold text-white">{title}</h1>

      <div className="flex items-center gap-6">
        {/* Provider Toggle */}
        {onToggleOnline && (
          <div className="flex items-center gap-3">
            <span className={`text-sm ${isOnline ? 'text-green-400' : 'text-zinc-500'}`}>
              {isOnline ? 'Online' : 'Offline'}
            </span>
            <button
              onClick={() => onToggleOnline(!isOnline)}
              className={`relative w-11 h-6 rounded-full transition-colors ${
                isOnline ? 'bg-green-500' : 'bg-zinc-700'
              }`}
            >
              <span
                className={`absolute top-1 w-4 h-4 bg-white rounded-full transition-transform ${
                  isOnline ? 'left-6' : 'left-1'
                }`}
              />
            </button>
          </div>
        )}

        {/* User Dropdown */}
        <div className="relative">
          <button
            onClick={() => setShowDropdown(!showDropdown)}
            className="flex items-center gap-2 text-sm text-zinc-400 hover:text-white transition-colors"
          >
            <div className="w-8 h-8 rounded-full bg-zinc-800 flex items-center justify-center text-white font-medium">
              {userName.charAt(0).toUpperCase()}
            </div>
            <span className="hidden sm:inline">{userName}</span>
            <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M19 9l-7 7-7-7" />
            </svg>
          </button>

          {showDropdown && (
            <>
              <div
                className="fixed inset-0 z-10"
                onClick={() => setShowDropdown(false)}
              />
              <div className="absolute right-0 top-full mt-2 w-48 bg-zinc-900 border border-zinc-800 rounded-lg shadow-xl z-20">
                <button
                  onClick={handleLogout}
                  className="w-full px-4 py-2.5 text-left text-sm text-zinc-400 hover:text-white hover:bg-zinc-800 rounded-lg transition-colors"
                >
                  Sign Out
                </button>
              </div>
            </>
          )}
        </div>
      </div>
    </header>
  );
}
