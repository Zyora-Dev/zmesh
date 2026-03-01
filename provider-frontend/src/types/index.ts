// User types
export interface User {
  id: number;
  name: string;
  email: string;
  mobile: string;
  is_provider: boolean;
  is_verified: boolean;
  created_at: string;
}

// Auth types
export interface TokenPair {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in: number;
}

export interface AuthResponse {
  user: User;
  tokens: TokenPair;
}

export interface LoginRequest {
  email: string;
  password: string;
}

export interface RegisterRequest {
  name: string;
  email: string;
  mobile: string;
  password: string;
  is_provider?: boolean;
}

// Provider types
export interface Provider {
  id: number;
  gpu_vendor: 'nvidia' | 'amd' | 'apple' | 'intel';
  gpu_model: string;
  vram_total_gb: number;
  vram_available_gb: number;
  vram_allocated_gb: number;
  status: 'pending' | 'online' | 'busy' | 'offline';
  reputation_score: number;
  total_jobs: number;
  total_earnings: number;
  uptime_percent: number;
  last_heartbeat: string | null;
  created_at: string;
}

export interface ProviderStats {
  total_earnings: number;
  earnings_today: number;
  earnings_week: number;
  earnings_month: number;
  active_hours: number;
  jobs_completed: number;
  vram_shared: number;
  payout_balance: number;
}

// Hardware types
export interface HardwareInfo {
  gpu: {
    vendor: string;
    name: string;
    vram_total_gb: number;
    vram_available_gb: number;
    driver?: string;
    cuda_version?: string;
  };
}

// API Response types
export interface ApiError {
  detail: string;
}
