import { MediaAsset, MediaType, MessageResponse, PaginatedResponse } from '../types/api';
import { apiClient } from './apiClient';

export const mediaService = {
  async listMedia(params: { page?: number; page_size?: number; media_type?: MediaType | ''; search?: string } = {}): Promise<PaginatedResponse<MediaAsset>> {
    const cleanParams = Object.fromEntries(
      Object.entries(params).filter(([, v]) => v !== undefined && v !== '')
    );
    const { data } = await apiClient.get<PaginatedResponse<MediaAsset>>('/admin/media', {
      params: cleanParams,
    });
    return data;
  },

  async uploadMedia(file: File, mediaType?: MediaType): Promise<MediaAsset> {
    const formData = new FormData();
    formData.append('file', file);
    const { data } = await apiClient.post<MediaAsset>('/admin/media/upload', formData, {
      params: mediaType ? { media_type: mediaType } : undefined,
    });
    return data;
  },

  async deleteMedia(mediaId: string): Promise<MessageResponse> {
    const { data } = await apiClient.delete<MessageResponse>(`/admin/media/${mediaId}`);
    return data;
  },
};
