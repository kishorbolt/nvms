import axios from 'axios';
import { API_BASE_URL } from '../utils/format';

const TOKEN_STORAGE_KEY = 'vnv_admin_access_token';

export function getStoredToken(): string | null {
  return localStorage.getItem(TOKEN_STORAGE_KEY);
}

export function setStoredToken(token: string): void {
  localStorage.setItem(TOKEN_STORAGE_KEY, token);
}

export function clearStoredToken(): void {
  localStorage.removeItem(TOKEN_STORAGE_KEY);
}

export const apiClient = axios.create({
  baseURL: `${API_BASE_URL}/api/v1`,
  timeout: 30000,
});

apiClient.interceptors.request.use((config) => {
  const token = getStoredToken();
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    if (import.meta.env.DEV && axios.isAxiosError(error)) {
      const method = (error.config?.method || 'GET').toUpperCase();
      const url = `${error.config?.baseURL || ''}${error.config?.url || ''}`;
      const status = error.response?.status ?? 'NETWORK_ERROR';
      console.error(`[API Error] ${method} ${url} -> ${status}`, error.code || error.message);
    }
    if (error.response?.status === 401 && window.location.pathname.startsWith('/admin') && window.location.pathname !== '/admin/login') {
      clearStoredToken();
    }
    return Promise.reject(error);
  }
);
