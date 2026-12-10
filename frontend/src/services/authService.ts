import { AdminProfile, MessageResponse, TokenResponse } from '../types/api';
import { apiClient, clearStoredToken, setStoredToken } from './apiClient';

export const authService = {
  async login(identifier: string, password: string): Promise<TokenResponse> {
    const { data } = await apiClient.post<TokenResponse>('/admin/auth/login', {
      identifier,
      password,
    });
    setStoredToken(data.access_token);
    return data;
  },

  async logout(): Promise<void> {
    try {
      await apiClient.post<MessageResponse>('/admin/auth/logout');
    } finally {
      clearStoredToken();
    }
  },

  async getCurrentAdmin(): Promise<AdminProfile> {
    const { data } = await apiClient.get<AdminProfile>('/admin/auth/me');
    return data;
  },
};
