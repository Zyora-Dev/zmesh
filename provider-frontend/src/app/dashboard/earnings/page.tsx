'use client';

import { useEffect, useState } from 'react';
import { Header } from '@/components/Header';
import { api } from '@/lib/api';
import { User, ProviderStats, Provider } from '@/types';

export default function EarningsPage() {
  const [user, setUser] = useState<User | null>(null);
  const [provider, setProvider] = useState<Provider | null>(null);
  const [stats, setStats] = useState<ProviderStats | null>(null);
  const [isOnline, setIsOnline] = useState(false);
  const [isLoading, setIsLoading] = useState(true);
  const minPayout = 500;

  useEffect(() => {
    const loadData = async () => {
      try {
        const userData = await api.getMe();
        setUser(userData);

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
            console.log('Provider data not available:', err);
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

  const handleToggleOnline = (online: boolean) => {
    setIsOnline(online);
  };

  const formatCurrency = (amount: number) => {
    return new Intl.NumberFormat('en-IN', {
      style: 'currency',
      currency: 'INR',
      minimumFractionDigits: 2,
    }).format(amount);
  };

  const payoutBalance = stats?.payout_balance ?? 0;
  const canRequestPayout = payoutBalance >= minPayout;

  return (
    <>
      <Header
        title="Earnings"
        userName={user?.name}
        isOnline={isOnline}
        onToggleOnline={handleToggleOnline}
      />

      <main className="p-6">
        {isLoading ? (
          <div className="flex items-center justify-center h-64">
            <div className="text-zinc-500">Loading...</div>
          </div>
        ) : !user?.is_provider ? (
          <div className="bg-zinc-900 border border-zinc-800 rounded-lg p-6 text-center">
            <h3 className="text-white font-semibold mb-2">Not Registered as Provider</h3>
            <p className="text-zinc-500 text-sm mb-4">
              Configure your hardware to start earning.
            </p>
            <a
              href="/dashboard/hardware"
              className="inline-block px-4 py-2 bg-white text-black font-medium rounded-lg hover:bg-zinc-200 transition-colors"
            >
              Setup Hardware
            </a>
          </div>
        ) : (
          <>
            {/* Earnings Summary */}
            <div className="mb-8">
              <h2 className="text-lg font-semibold text-white mb-4">Earnings Summary</h2>
              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
                <div className="bg-zinc-900 border border-zinc-800 rounded-lg p-5">
                  <div className="text-sm text-zinc-500 mb-2">Today</div>
                  <div className="text-2xl font-semibold text-white">{formatCurrency(stats?.earnings_today ?? 0)}</div>
                </div>

                <div className="bg-zinc-900 border border-zinc-800 rounded-lg p-5">
                  <div className="text-sm text-zinc-500 mb-2">This Week</div>
                  <div className="text-2xl font-semibold text-white">{formatCurrency(stats?.earnings_week ?? 0)}</div>
                </div>

                <div className="bg-zinc-900 border border-zinc-800 rounded-lg p-5">
                  <div className="text-sm text-zinc-500 mb-2">This Month</div>
                  <div className="text-2xl font-semibold text-white">{formatCurrency(stats?.earnings_month ?? 0)}</div>
                </div>

                <div className="bg-white rounded-lg p-5">
                  <div className="text-sm text-zinc-600 mb-2">Total Earned</div>
                  <div className="text-2xl font-semibold text-black">{formatCurrency(stats?.total_earnings ?? 0)}</div>
                </div>
              </div>
            </div>

            {/* Earnings Chart Placeholder */}
            <div className="mb-8">
              <h2 className="text-lg font-semibold text-white mb-4">Earnings History</h2>
              <div className="bg-zinc-900 border border-zinc-800 rounded-lg p-6">
                <div className="h-48 flex items-center justify-center text-zinc-600">
                  <div className="text-center">
                    <svg className="w-12 h-12 mx-auto mb-3 text-zinc-700" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
                      <path strokeLinecap="round" strokeLinejoin="round" d="M3 13.125C3 12.504 3.504 12 4.125 12h2.25c.621 0 1.125.504 1.125 1.125v6.75C7.5 20.496 6.996 21 6.375 21h-2.25A1.125 1.125 0 013 19.875v-6.75zM9.75 8.625c0-.621.504-1.125 1.125-1.125h2.25c.621 0 1.125.504 1.125 1.125v11.25c0 .621-.504 1.125-1.125 1.125h-2.25a1.125 1.125 0 01-1.125-1.125V8.625zM16.5 4.125c0-.621.504-1.125 1.125-1.125h2.25C20.496 3 21 3.504 21 4.125v15.75c0 .621-.504 1.125-1.125 1.125h-2.25a1.125 1.125 0 01-1.125-1.125V4.125z" />
                    </svg>
                    <p>No earnings history yet</p>
                    <p className="text-sm text-zinc-700 mt-1">Complete jobs to see your earnings over time</p>
                  </div>
                </div>
              </div>
            </div>

            {/* Payout */}
            <div>
              <h2 className="text-lg font-semibold text-white mb-4">Payout</h2>
              <div className="bg-zinc-900 border border-zinc-800 rounded-lg p-6">
                <div className="space-y-4">
                  <div className="flex justify-between items-center">
                    <span className="text-zinc-400">Minimum payout</span>
                    <span className="text-white font-medium">{formatCurrency(minPayout)}</span>
                  </div>
                  <div className="flex justify-between items-center">
                    <span className="text-zinc-400">Available balance</span>
                    <span className="text-white font-medium">{formatCurrency(payoutBalance)}</span>
                  </div>

                  {/* Progress to minimum */}
                  <div>
                    <div className="flex justify-between text-xs text-zinc-500 mb-1">
                      <span>Progress to minimum payout</span>
                      <span>{Math.min(100, (payoutBalance / minPayout) * 100).toFixed(0)}%</span>
                    </div>
                    <div className="w-full h-2 bg-zinc-800 rounded-full overflow-hidden">
                      <div
                        className="h-full bg-white transition-all duration-300"
                        style={{ width: `${Math.min(100, (payoutBalance / minPayout) * 100)}%` }}
                      />
                    </div>
                  </div>

                  <button
                    disabled={!canRequestPayout}
                    className="w-full py-3 bg-white text-black font-medium rounded-lg hover:bg-zinc-200 transition-colors disabled:opacity-30 disabled:cursor-not-allowed mt-4"
                  >
                    Request Payout
                  </button>

                  {!canRequestPayout && (
                    <p className="text-xs text-zinc-600 text-center">
                      You need {formatCurrency(minPayout - payoutBalance)} more to request a payout
                    </p>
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
