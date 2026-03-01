'use client';

import { useEffect, useState } from 'react';
import { Header } from '@/components/Header';
import { api } from '@/lib/api';
import { User } from '@/types';

type Platform = 'macos' | 'windows' | 'linux' | 'unknown';

interface DownloadInfo {
  platform: Platform;
  filename: string;
  size: string;
  url: string;
}

const downloads: Record<Platform, DownloadInfo> = {
  macos: {
    platform: 'macos',
    filename: 'zmesh-connector-macos.zip',
    size: '18 KB',
    url: '/downloads/zmesh-connector-macos.zip',
  },
  windows: {
    platform: 'windows',
    filename: 'zmesh-connector-windows.zip',
    size: '18 KB',
    url: '/downloads/zmesh-connector-windows.zip',
  },
  linux: {
    platform: 'linux',
    filename: 'zmesh-connector-linux.zip',
    size: '18 KB',
    url: '/downloads/zmesh-connector-linux.zip',
  },
  unknown: {
    platform: 'unknown',
    filename: 'zmesh-connector-macos.zip',
    size: '18 KB',
    url: '/downloads/zmesh-connector-macos.zip',
  },
};

export default function DownloadPage() {
  const [user, setUser] = useState<User | null>(null);
  const [isOnline, setIsOnline] = useState(false);
  const [platform, setPlatform] = useState<Platform>('unknown');
  const [apiKey, setApiKey] = useState<string>('');
  const [showApiKey, setShowApiKey] = useState(false);
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    // Detect platform
    const detectPlatform = (): Platform => {
      if (typeof window === 'undefined') return 'unknown';
      const ua = navigator.userAgent.toLowerCase();
      if (ua.includes('mac')) return 'macos';
      if (ua.includes('win')) return 'windows';
      if (ua.includes('linux')) return 'linux';
      return 'unknown';
    };

    setPlatform(detectPlatform());

    const loadData = async () => {
      try {
        const userData = await api.getMe();
        setUser(userData);

        // Generate or fetch API key
        // For now, generate a placeholder based on user ID
        const key = `zmesh_${userData.id}_${Math.random().toString(36).substring(2, 10)}`;
        setApiKey(key);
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
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  const currentDownload = downloads[platform];
  const platformNames: Record<Platform, string> = {
    macos: 'macOS',
    windows: 'Windows',
    linux: 'Linux',
    unknown: 'Your Platform',
  };

  const platformIcons: Record<Platform, string> = {
    macos: '🍎',
    windows: '🪟',
    linux: '🐧',
    unknown: '💻',
  };

  return (
    <>
      <Header
        title="Download Agent"
        userName={user?.name}
        isOnline={isOnline}
        onToggleOnline={handleToggleOnline}
      />

      <main className="p-6 max-w-4xl">
        {/* Hero Download Section */}
        <div className="bg-zinc-900 border border-zinc-800 rounded-lg p-8 mb-8">
          <div className="text-center mb-6">
            <div className="text-5xl mb-4">⬇️</div>
            <h2 className="text-2xl font-bold text-white mb-2">ZMESH Connector</h2>
            <p className="text-zinc-400">
              Share your GPU and start earning. Simple setup, runs in the background.
            </p>
          </div>

          {/* Main Download Button */}
          <div className="flex justify-center mb-6">
            <a
              href={currentDownload.url}
              download
              className="flex items-center gap-3 px-8 py-4 bg-white text-black font-semibold rounded-lg hover:bg-zinc-200 transition-colors"
            >
              <span className="text-2xl">{platformIcons[platform]}</span>
              <div className="text-left">
                <div>Download for {platformNames[platform]}</div>
                <div className="text-xs text-zinc-600">{currentDownload.filename} • {currentDownload.size}</div>
              </div>
            </a>
          </div>

          {/* Other Platforms */}
          <div className="flex justify-center gap-4 text-sm">
            {(['macos', 'windows', 'linux'] as Platform[]).filter(p => p !== platform).map(p => (
              <a
                key={p}
                href={downloads[p].url}
                download
                className="text-zinc-500 hover:text-white transition-colors"
              >
                {platformIcons[p]} {platformNames[p]}
              </a>
            ))}
          </div>
        </div>

        {/* API Key Section */}
        <div className="bg-zinc-900 border border-zinc-800 rounded-lg p-6 mb-8">
          <h3 className="text-lg font-semibold text-white mb-4">Your API Key</h3>
          <p className="text-zinc-500 text-sm mb-4">
            You&apos;ll need this key to connect the agent to your account.
          </p>

          <div className="flex gap-2">
            <input
              type={showApiKey ? 'text' : 'password'}
              value={apiKey}
              readOnly
              className="flex-1 px-4 py-3 bg-zinc-800 border border-zinc-700 rounded-lg text-white font-mono text-sm"
            />
            <button
              onClick={() => setShowApiKey(!showApiKey)}
              className="px-4 py-3 bg-zinc-800 border border-zinc-700 rounded-lg text-white hover:bg-zinc-700 transition-colors"
              title={showApiKey ? 'Hide' : 'Show'}
            >
              {showApiKey ? '🙈' : '👁'}
            </button>
            <button
              onClick={handleCopyApiKey}
              className="px-4 py-3 bg-zinc-800 border border-zinc-700 rounded-lg text-white hover:bg-zinc-700 transition-colors"
              title="Copy"
            >
              {copied ? '✓' : '📋'}
            </button>
          </div>
        </div>

        {/* Installation Steps */}
        <div className="bg-zinc-900 border border-zinc-800 rounded-lg p-6 mb-8">
          <h3 className="text-lg font-semibold text-white mb-4">Quick Setup</h3>

          <div className="space-y-6">
            <div className="flex gap-4">
              <div className="flex-shrink-0 w-8 h-8 rounded-full bg-white text-black font-bold flex items-center justify-center text-sm">
                1
              </div>
              <div>
                <h4 className="text-white font-medium mb-1">Download & Extract</h4>
                <p className="text-zinc-500 text-sm">
                  Download the zip file and extract it to a folder.
                </p>
              </div>
            </div>

            <div className="flex gap-4">
              <div className="flex-shrink-0 w-8 h-8 rounded-full bg-white text-black font-bold flex items-center justify-center text-sm">
                2
              </div>
              <div>
                <h4 className="text-white font-medium mb-1">Run the Launcher</h4>
                <p className="text-zinc-500 text-sm">
                  Double-click <code className="px-1.5 py-0.5 bg-zinc-800 rounded text-white text-xs">Start ZMESH Connector</code> 
                  {' '}(.command on Mac, .bat on Windows)
                </p>
              </div>
            </div>

            <div className="flex gap-4">
              <div className="flex-shrink-0 w-8 h-8 rounded-full bg-white text-black font-bold flex items-center justify-center text-sm">
                3
              </div>
              <div>
                <h4 className="text-white font-medium mb-1">Enter API Key</h4>
                <p className="text-zinc-500 text-sm">
                  When prompted, paste your API key (copy from above) to connect.
                </p>
              </div>
            </div>

            <div className="flex gap-4">
              <div className="flex-shrink-0 w-8 h-8 rounded-full bg-white text-black font-bold flex items-center justify-center text-sm">
                4
              </div>
              <div>
                <h4 className="text-white font-medium mb-1">Start Earning</h4>
                <p className="text-zinc-500 text-sm">
                  The agent runs in the background. You&apos;ll earn when your GPU is used for jobs.
                </p>
              </div>
            </div>
          </div>
        </div>

        {/* Manual Installation (for developers) */}
        <div className="bg-zinc-900 border border-zinc-800 rounded-lg p-6">
          <h3 className="text-lg font-semibold text-white mb-4">Manual Installation (Advanced)</h3>
          <p className="text-zinc-500 text-sm mb-4">
            For developers who want to run from source:
          </p>

          <div className="bg-zinc-800 rounded-lg p-4 font-mono text-sm overflow-x-auto">
            <pre className="text-zinc-300">
{`# Clone the repository
git clone https://github.com/zyoralabs/zmesh.git
cd zmesh/provider-app

# Install dependencies
pip install -r requirements.txt

# Set your API key
export ZMESH_API_KEY="${apiKey}"

# Run the agent
python main.py`}
            </pre>
          </div>

          <div className="mt-4 p-4 bg-zinc-800/50 rounded-lg border border-zinc-700">
            <div className="flex items-start gap-3">
              <span className="text-yellow-500">⚠️</span>
              <div>
                <h4 className="text-white font-medium text-sm">Requirements</h4>
                <ul className="text-zinc-500 text-sm mt-1 space-y-1">
                  <li>• Python 3.10 or higher</li>
                  <li>• NVIDIA GPU with CUDA support (for NVIDIA cards)</li>
                  <li>• macOS 12+, Windows 10+, or Ubuntu 20.04+</li>
                </ul>
              </div>
            </div>
          </div>
        </div>
      </main>
    </>
  );
}
