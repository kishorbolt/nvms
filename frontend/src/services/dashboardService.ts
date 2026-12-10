import { DashboardSummary } from '../types/api';
import { apiClient } from './apiClient';

export const dashboardService = {
  async getSummary(recentLimit = 5): Promise<DashboardSummary> {
    const { data } = await apiClient.get<DashboardSummary>('/admin/dashboard', {
      params: { recent_limit: recentLimit },
    });
    return data;
  },
};
