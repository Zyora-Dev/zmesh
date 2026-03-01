'use client';

import { useEffect, useState } from 'react';
import { Header } from '@/components/Header';
import { api } from '@/lib/api';
import { User } from '@/types';

export default function SettingsPage() {
  const [user, setUser] = useState<User | null>(null);
  const [isOnline, setIsOnline] = useState(false);
  const [autoStart, setAutoStart] = useState(true);
  const [notifications, setNotifications] = useState(true);
  const [showApiKey, setShowApiKey] = useState(false);
  const [apiKey, setApiKey] = useState('zmesh_pk_xxxxxxxxxxxxxxxx');

  useEffect(() => {
    const loadData = async () => {
      try {
        const userData = await api.getMe();
        setUser(userData);

        // Load settings from localStorage
        setAutoStart(localStorage.getItem('zmesh_auto_start') !== 'false');
        setNotifications(localStorage.getItem('zmesh_notifications') !== 'false');
      } catch (error) {
        console.error('Failed to load data:', error);
      }
    };

    loadData();
  }, []);

  const handleToggleOnline = (online: boolean) => {
    setIsOnline(online);
  };

  const handleCopyApiKey = () => {
    navigator.clipboard.writeText(apiKey);
    // Could add toast notification here
  };

  const handleRegenerateApiKey = () => {
    // TODO: Call API to regenerate key
    const newKey = `zmesh_pk_${Math.random().toString(36).substring(2, 18)}`;
    setApiKey(newKey);
  };

  const handleAutoStartChange = (checked: boolean) => {
    setAutoStart(checked);
    localStorage.setItem('zmesh_auto_start', checked.toString());
  };

  const handleNotificationsChange = (checked: boolean) => {
    setNotifications(checked);
    localStorage.setItem('zmesh_notifications', checked.toString());
  };

  return (
    <>
      <Header
        title="Settings"
        userName={user?.name}
        isOnline={isOnline}
        onToggleOnline={handleToggleOnline}
      />

      <main className="p-6 max-w-3xl">
        {/* Profile */}
        <div className="mb-8">
          <h2 className="text-lg font-semibold text-white mb-4">Profile</h2>
          <div className="bg-zinc-900 border border-zinc-800 rounded-lg p-6 space-y-4">
            <div>
              <label className="block text-sm text-zinc-500 mb-2">Name</label>
              <input
                type="text"
                value={user?.name || ''}
                readOnly
                className="w-full px-4 py-3 bg-zinc-800 border border-zinc-700 rounded-lg text-white"
              />
            </div>
            <div>
              <label className="block text-sm text-zinc-500 mb-2">Email</label>
              <input
                type="email"
                value={user?.email || ''}
                readOnly
                className="w-full px-4 py-3 bg-zinc-800 border border-zinc-700 rounded-lg text-white"
              />
            </div>
            <div>
              <label className="block text-sm text-zinc-500 mb-2">Mobile</label>
              <input
                type="tel"
                value={user?.mobile || ''}
                readOnly
                className="w-full px-4 py-3 bg-zinc-800 border border-zinc-700 rounded-lg text-white"
              />
            </div>
          </div>
        </div>

        {/* Agent Settings */}
        <div className="mb-8">
          <h2 className="text-lg font-semibold text-white mb-4">Agent Settings</h2>
          <div className="bg-zinc-900 border border-zinc-800 rounded-lg p-6 space-y-4">
            <label className="flex items-center justify-between cursor-pointer">
              <span className="text-white">Start agent on system boot</span>
              <button
                onClick={() => handleAutoStartChange(!autoStart)}
                className={`relative w-11 h-6 rounded-full transition-colors ${
                  autoStart ? 'bg-white' : 'bg-zinc-700'
                }`}
              >
                <span
                  className={`absolute top-1 w-4 h-4 rounded-full transition-all ${
                    autoStart ? 'left-6 bg-black' : 'left-1 bg-zinc-400'
                  }`}
                />
              </button>
            </label>

            <label className="flex items-center justify-between cursor-pointer">
              <span className="text-white">Enable notifications</span>
              <button
                onClick={() => handleNotificationsChange(!notifications)}
                className={`relative w-11 h-6 rounded-full transition-colors ${
                  notifications ? 'bg-white' : 'bg-zinc-700'
                }`}
              >
                <span
                  className={`absolute top-1 w-4 h-4 rounded-full transition-all ${
                    notifications ? 'left-6 bg-black' : 'left-1 bg-zinc-400'
                  }`}
                />
              </button>
            </label>
          </div>
        </div>

        {/* API Key */}
        <div className="mb-8">
          <h2 className="text-lg font-semibold text-white mb-4">API Key</h2>
          <div className="bg-zinc-900 border border-zinc-800 rounded-lg p-6">
            <p className="text-sm text-zinc-500 mb-4">
              Use this API key to authenticate the ZMESH agent on your machine.
            </p>
            <div className="flex gap-2 mb-4">
              <input
                type={showApiKey ? 'text' : 'password'}
                value={apiKey}
                readOnly
                className="flex-1 px-4 py-3 bg-zinc-800 border border-zinc-700 rounded-lg text-white font-mono text-sm"
              />
              <button
                onClick={() => setShowApiKey(!showApiKey)}
                className="px-4 py-3 bg-zinc-800 border border-zinc-700 rounded-lg text-white hover:bg-zinc-700 transition-colors"
              >
                {showApiKey ? '🙈' : '👁'}
              </button>
              <button
                onClick={handleCopyApiKey}
                className="px-4 py-3 bg-zinc-800 border border-zinc-700 rounded-lg text-white hover:bg-zinc-700 transition-colors"
              >
                📋
              </button>
            </div>
            <button
              onClick={handleRegenerateApiKey}
              className="px-4 py-2 bg-zinc-800 text-white rounded-lg hover:bg-zinc-700 transition-colors text-sm"
            >
              Regenerate Key
            </button>
          </div>
        </div>

        {/* Danger Zone */}
        <div>
          <h2 className="text-lg font-semibold text-red-400 mb-4">Danger Zone</h2>
          <div className="bg-zinc-900 border border-red-900/30 rounded-lg p-6">
            <h3 className="text-white font-medium mb-2">Delete Account</h3>
            <p className="text-sm text-zinc-500 mb-4">
              Once you delete your account, there is no going back. Please be certain.
            </p>
            <button className="px-4 py-2 bg-red-600 text-white rounded-lg hover:bg-red-700 transition-colors text-sm">
              Delete Account
            </button>
          </div>
        </div>
      </main>
    </>
  );
}
