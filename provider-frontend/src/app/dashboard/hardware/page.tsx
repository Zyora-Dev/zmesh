'use client';

import { useEffect, useState } from 'react';
import { Header } from '@/components/Header';
import { api } from '@/lib/api';
import { User, HardwareInfo, Provider } from '@/types';

export default function HardwarePage() {
  const [user, setUser] = useState<User | null>(null);
  const [provider, setProvider] = useState<Provider | null>(null);
  const [isOnline, setIsOnline] = useState(false);
  const [hardware, setHardware] = useState<HardwareInfo | null>(null);
  const [isDetecting, setIsDetecting] = useState(true);
  const [vramPercent, setVramPercent] = useState(50);
  const [isSaving, setIsSaving] = useState(false);
  const [saveMessage, setSaveMessage] = useState('');

  useEffect(() => {
    const loadData = async () => {
      try {
        const userData = await api.getMe();
        setUser(userData);

        // Try to load existing provider data
        if (userData.is_provider) {
          try {
            const providerData = await api.getMyProvider();
            setProvider(providerData);
            setIsOnline(providerData.status === 'online' || providerData.status === 'busy');
            
            // Set hardware from provider data
            setHardware({
              gpu: {
                vendor: providerData.gpu_vendor,
                name: providerData.gpu_model,
                vram_total_gb: providerData.vram_total_gb,
                vram_available_gb: providerData.vram_available_gb,
              },
            });
            
            // Set vram slider based on current allocation
            const percent = Math.round((providerData.vram_allocated_gb / providerData.vram_total_gb) * 100);
            setVramPercent(percent);
            setIsDetecting(false);
            return;
          } catch {
            console.log('Provider data not available');
          }
        }

        // Try to detect hardware from local agent
        try {
          const response = await fetch('http://localhost:9999/hardware', {
            method: 'GET',
            mode: 'cors',
          });
          if (response.ok) {
            const data = await response.json();
            setHardware(data);
          }
        } catch {
          // Agent not running - hardware will be null
        }
      } catch (error) {
        console.error('Failed to load data:', error);
      } finally {
        setIsDetecting(false);
      }
    };

    loadData();
  }, []);

  const totalVram = hardware?.gpu.vram_total_gb || 0;
  const sharedVram = Math.round((vramPercent / 100) * totalVram * 10) / 10;
  const hourlyEarnings = sharedVram * 5; // ₹5/GB/hour

  const handleSave = async () => {
    if (!hardware) {
      setSaveMessage('No hardware detected. Please run the ZMESH Agent.');
      return;
    }

    setIsSaving(true);
    setSaveMessage('');

    try {
      if (provider) {
        // Update existing provider's VRAM allocation
        await api.updateVramAllocation(sharedVram);
        setSaveMessage('VRAM allocation updated successfully!');
      } else {
        // Register as new provider
        const newProvider = await api.registerProvider({
          gpu_vendor: hardware.gpu.vendor,
          gpu_model: hardware.gpu.name,
          vram_total_gb: totalVram,
          vram_available_gb: sharedVram,
        });
        setProvider(newProvider);
        setSaveMessage('Registered as provider successfully!');
      }
    } catch (error) {
      setSaveMessage(error instanceof Error ? error.message : 'Failed to save');
    } finally {
      setIsSaving(false);
    }
  };

  const handleToggleOnline = (online: boolean) => {
    setIsOnline(online);
  };

  const getVendorColor = (vendor: string) => {
    switch (vendor.toLowerCase()) {
      case 'nvidia':
        return 'bg-green-600';
      case 'amd':
        return 'bg-red-600';
      case 'apple':
        return 'bg-zinc-600';
      default:
        return 'bg-blue-600';
    }
  };

  return (
    <>
      <Header
        title="Hardware"
        userName={user?.name}
        isOnline={isOnline}
        onToggleOnline={handleToggleOnline}
      />

      <main className="p-6">
        {/* Detected Hardware */}
        <div className="mb-8">
          <h2 className="text-lg font-semibold text-white mb-4">Detected Hardware</h2>
          <div className="bg-zinc-900 border border-zinc-800 rounded-lg p-6">
            {isDetecting ? (
              <div className="flex items-center justify-center py-8">
                <div className="flex items-center gap-3 text-zinc-500">
                  <div className="w-5 h-5 border-2 border-zinc-600 border-t-white rounded-full animate-spin" />
                  <span>Detecting hardware...</span>
                </div>
              </div>
            ) : hardware ? (
              <div className="space-y-4">
                <div className="flex items-center gap-3">
                  <span className={`px-2 py-1 text-xs font-semibold text-white rounded ${getVendorColor(hardware.gpu.vendor)}`}>
                    {hardware.gpu.vendor.toUpperCase()}
                  </span>
                  <h3 className="text-xl font-semibold text-white">{hardware.gpu.name}</h3>
                </div>

                <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                  <div>
                    <div className="text-xs text-zinc-500 mb-1">Total VRAM</div>
                    <div className="text-white font-medium">{hardware.gpu.vram_total_gb} GB</div>
                  </div>
                  <div>
                    <div className="text-xs text-zinc-500 mb-1">Available</div>
                    <div className="text-white font-medium">{hardware.gpu.vram_available_gb} GB</div>
                  </div>
                  <div>
                    <div className="text-xs text-zinc-500 mb-1">Driver</div>
                    <div className="text-white font-medium">{hardware.gpu.driver || 'N/A'}</div>
                  </div>
                  <div>
                    <div className="text-xs text-zinc-500 mb-1">CUDA</div>
                    <div className="text-white font-medium">{hardware.gpu.cuda_version || 'N/A'}</div>
                  </div>
                </div>
              </div>
            ) : (
              <div className="text-center py-8">
                <p className="text-zinc-500 mb-4">No GPU detected. Make sure the ZMESH Agent is running.</p>
                <button
                  onClick={() => window.location.reload()}
                  className="px-4 py-2 bg-zinc-800 text-white rounded-lg hover:bg-zinc-700 transition-colors"
                >
                  Retry Detection
                </button>
              </div>
            )}
          </div>
        </div>

        {/* VRAM Allocation */}
        <div>
          <h2 className="text-lg font-semibold text-white mb-4">VRAM Allocation</h2>
          <div className="bg-zinc-900 border border-zinc-800 rounded-lg p-6">
            <div className="mb-6">
              <label className="block text-sm text-zinc-400 mb-4">Share VRAM:</label>
              <input
                type="range"
                min="0"
                max="100"
                value={vramPercent}
                onChange={(e) => setVramPercent(parseInt(e.target.value))}
                className="w-full h-2 bg-zinc-800 rounded-lg appearance-none cursor-pointer accent-white"
              />
              <div className="flex justify-between mt-4">
                <span className="text-3xl font-bold text-white">{sharedVram} GB</span>
                <span className="text-zinc-500 text-lg">/ {totalVram} GB</span>
              </div>
            </div>

            <div className="bg-zinc-800/50 rounded-lg p-4 mb-6">
              <div className="text-center">
                <div className="text-sm text-zinc-500 mb-1">Estimated hourly earnings</div>
                <div className="text-2xl font-bold text-white">₹{hourlyEarnings}/hr</div>
                <div className="text-xs text-zinc-600 mt-1">Based on ₹5/GB/hour</div>
              </div>
            </div>

            {saveMessage && (
              <div className={`p-3 rounded-lg mb-4 text-sm ${
                saveMessage.includes('success')
                  ? 'bg-green-500/10 border border-green-500/20 text-green-400'
                  : 'bg-red-500/10 border border-red-500/20 text-red-400'
              }`}>
                {saveMessage}
              </div>
            )}

            <button
              onClick={handleSave}
              disabled={isSaving}
              className="w-full py-3 bg-white text-black font-medium rounded-lg hover:bg-zinc-200 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
            >
              {isSaving ? 'Saving...' : 'Save Configuration'}
            </button>
          </div>
        </div>
      </main>
    </>
  );
}
