'use client';

import { useEffect, useState } from 'react';
import { Header } from '@/components/Header';
import { api } from '@/lib/api';
import { User, Provider, ProviderStats } from '@/types';

export default function DashboardPage() {
  const [user, setUser] = useState<User | null>(null);
  const [provider, setProvider] = useState<Provider | null>(null);
  const [stats, setStats] = useState<ProviderStats | null>(null);
  const [isOnline, setIsOnline] = useState(false);
  const [serverStatus, setServerStatus] = useState<'checking' | 'online' | 'offline'>('checking');
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    const loadData = async () => {
      try {
        // Load user
        const userData = await api.getMe();
        setUser(userData);

        // Check server health
        try {
          await api.checkHealth();
          setServerStatus('online');
        } catch {
          setServerStatus('offline');
        }

        // Load provider and stats if registered
        if (userData.is_provider) {
          try {
            const [providerData, statsData] = await Promise.all([
              api.getMyProvider(),
              api.getMyProviderStats(),
            ]);
            setProvider(providerData);
            setStats(statsData);
            setIsOnline(providerData.status === 'online' || providerData.status === 'busy');
          } catch (err) {
            console.log('Provider data not yet available:', err);
          }
        }
      } catch (error) {
        console.error('Failed to load data:', error);
      } finally {
        setIsLoading(false);
      }
    };

    loadData();
  }, []);

  const handleToggleOnline = async (online: boolean) => {
    setIsOnline(online);
    // TODO: Update provider status via API heartbeat
  };

  const formatCurrency = (amount: number) => {
    return new Intl.NumberFormat('en-IN', {
      style: 'currency',
      currency: 'INR',
      minimumFractionDigits: 2,
    }).format(amount);
  };

  return (
    <>
      <Header
        title="Overview"
        userName={user?.name}
        isOnline={isOnline}
        onToggleOnline={handleToggleOnline}
      />

      <main className="p-6">
        {isLoading ? (
          <div className="flex items-center justify-center h-64">
            <div className="text-zinc-500">Loading...</div>
          </div>
        ) : (
          <>
            {/* Stats Grid */}
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
              <div className="bg-zinc-900 border border-zinc-800 rounded-lg p-5">
                <div className="flex items-center gap-3 mb-3">
                  <div className="w-10 h-10 rounded-lg bg-zinc-800 flex items-center justify-center text-lg">
                    ₹
                  </div>
                  <span className="text-zinc-500 text-sm">Total Earnings</span>
                </div>
                <div className="text-2xl font-semibold text-white">
                  {formatCurrency(stats?.total_earnings ?? 0)}
                </div>
              </div>

              <div className="bg-zinc-900 border border-zinc-800 rounded-lg p-5">
                <div className="flex items-center gap-3 mb-3">
                  <div className="w-10 h-10 rounded-lg bg-zinc-800 flex items-center justify-center text-lg">
                    ⏱
                  </div>
                  <span className="text-zinc-500 text-sm">Active Hours</span>
                </div>
                <div className="text-2xl font-semibold text-white">
                  {(stats?.active_hours ?? 0).toFixed(1)}h
                </div>
              </div>

              <div className="bg-zinc-900 border border-zinc-800 rounded-lg p-5">
                <div className="flex items-center gap-3 mb-3">
                  <div className="w-10 h-10 rounded-lg bg-zinc-800 flex items-center justify-center text-lg">
                    📦
                  </div>
                  <span className="text-zinc-500 text-sm">Jobs Completed</span>
                </div>
                <div className="text-2xl font-semibold text-white">
                  {stats?.jobs_completed ?? 0}
                </div>
              </div>

              <div className="bg-zinc-900 border border-zinc-800 rounded-lg p-5">
                <div className="flex items-center gap-3 mb-3">
                  <div className="w-10 h-10 rounded-lg bg-zinc-800 flex items-center justify-center text-lg">
                    🎮
                  </div>
                  <span className="text-zinc-500 text-sm">VRAM Shared</span>
                </div>
                <div className="text-2xl font-semibold text-white">
                  {stats?.vram_shared ?? 0} GB
                </div>
              </div>
            </div>

            {/* Provider Status Banner */}
            {!user?.is_provider && (
              <div className="mb-8 bg-zinc-900 border border-zinc-800 rounded-lg p-6">
                <h3 className="text-white font-semibold mb-2">Not Registered as Provider</h3>
                <p className="text-zinc-500 text-sm mb-4">
                  Configure your hardware to start earning by sharing your GPU.
                </p>
                <a
                  href="/dashboard/hardware"
                  className="inline-block px-4 py-2 bg-white text-black font-medium rounded-lg hover:bg-zinc-200 transition-colors"
                >
                  Setup Hardware
                </a>
              </div>
            )}

            {/* Quick Actions */}
            <div className="mb-8">
              <h2 className="text-lg font-semibold text-white mb-4">Quick Actions</h2>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div className="bg-zinc-900 border border-zinc-800 rounded-lg p-6">
                  <div className="text-3xl mb-4">⬇️</div>
                  <h3 className="text-white font-semibold mb-2">Download Agent</h3>
                  <p className="text-zinc-500 text-sm mb-4">
                    Get the ZMESH Connector to start sharing your GPU
                  </p>
                  <a
                    href="/dashboard/download"
                    className="inline-block px-4 py-2 bg-white text-black font-medium rounded-lg hover:bg-zinc-200 transition-colors"
                  >
                    Download
                  </a>
                </div>

                <div className="bg-zinc-900 border border-zinc-800 rounded-lg p-6">
                  <div className="text-3xl mb-4">🔧</div>
                  <h3 className="text-white font-semibold mb-2">Configure VRAM</h3>
                  <p className="text-zinc-500 text-sm mb-4">
                    Set how much VRAM you want to share
                  </p>
                  <a
                    href="/dashboard/hardware"
                    className="inline-block px-4 py-2 bg-zinc-800 text-white font-medium rounded-lg hover:bg-zinc-700 transition-colors"
                  >
                    Configure
                  </a>
                </div>
              </div>
            </div>

            {/* Connection Status */}
            <div>
              <h2 className="text-lg font-semibold text-white mb-4">Connection Status</h2>
              <div className="bg-zinc-900 border border-zinc-800 rounded-lg p-5">
                <div className="space-y-3">
                  <div className="flex items-center gap-3">
                    <div className={`w-2.5 h-2.5 rounded-full ${
                      serverStatus === 'online' ? 'bg-green-500' :
                      serverStatus === 'offline' ? 'bg-red-500' : 'bg-yellow-500 animate-pulse'
                    }`} />
                    <span className="text-zinc-400">Server:</span>
                    <span className="text-white font-medium capitalize">{serverStatus}</span>
                  </div>
                  <div className="flex items-center gap-3">
                    <div className={`w-2.5 h-2.5 rounded-full ${isOnline ? 'bg-green-500' : 'bg-zinc-600'}`} />
                    <span className="text-zinc-400">Agent:</span>
                    <span className="text-white font-medium">{isOnline ? 'Connected' : 'Not Connected'}</span>
                  </div>
                  {provider && (
                    <div className="flex items-center gap-3">
                      <div className={`w-2.5 h-2.5 rounded-full ${
                        provider.status === 'online' ? 'bg-green-500' :
                        provider.status === 'busy' ? 'bg-yellow-500' :
                        provider.status === 'pending' ? 'bg-blue-500' : 'bg-zinc-600'
                      }`} />
                      <span className="text-zinc-400">Provider Status:</span>
                      <span className="text-white font-medium capitalize">{provider.status}</span>
                    </div>
                  )}
                </div>
              </div>
            </div>
          </>
        )}
      </main>
    </>
  );
}
