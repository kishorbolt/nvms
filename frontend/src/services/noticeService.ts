import {
  GalleryItem,
  MessageResponse,
  NoticeAdmin,
  NoticeCategory,
  NoticePublic,
  NoticeStatus,
  PaginatedResponse,
  SchoolProfile,
} from '../types/api';
import { apiClient } from './apiClient';

export interface PublicNoticeQuery {
  page?: number;
  page_size?: number;
  category_slug?: string;
  search?: string;
  pinned_only?: boolean;
}

export interface AdminNoticeQuery {
  page?: number;
  page_size?: number;
  status?: NoticeStatus | '';
  category_id?: string;
  search?: string;
}

export interface NoticeFormPayload {
  title: string;
  description: string;
  category_id: string;
  status: NoticeStatus;
  video_url?: string;
  published_at?: string;
  expires_at?: string;
  visibility_duration_days?: number | null;
  no_expiry?: boolean;
  is_pinned: boolean;
  is_featured: boolean;
  featured_image?: File | null;
  pdf_attachment?: File | null;
  remove_featured_image?: boolean;
  remove_pdf_attachment?: boolean;
}

function buildNoticeFormData(payload: NoticeFormPayload, isUpdate = false): FormData {
  const formData = new FormData();
  formData.append('title', payload.title);
  formData.append('description', payload.description);
  formData.append('category_id', payload.category_id);
  formData.append('status', payload.status);
  formData.append('is_pinned', String(payload.is_pinned));
  formData.append('is_featured', String(payload.is_featured));

  if (payload.video_url !== undefined) {
    if (payload.video_url.trim() === '') {
      if (isUpdate) {
        formData.append('remove_video_url', 'true');
      }
    } else {
      formData.append('video_url', payload.video_url);
    }
  }
  if (payload.published_at) {
    formData.append('published_at', new Date(payload.published_at).toISOString());
  }
  if (payload.no_expiry) {
    formData.append('no_expiry', 'true');
  } else {
    if (payload.visibility_duration_days !== undefined && payload.visibility_duration_days !== null) {
      formData.append('visibility_duration_days', String(payload.visibility_duration_days));
    }
    if (payload.expires_at) {
      formData.append('expires_at', new Date(payload.expires_at).toISOString());
    }
  }
  if (payload.remove_featured_image) {
    formData.append('remove_featured_image', 'true');
  }
  if (payload.remove_pdf_attachment) {
    formData.append('remove_pdf_attachment', 'true');
  }
  if (payload.featured_image) {
    formData.append('featured_image', payload.featured_image);
  }
  if (payload.pdf_attachment) {
    formData.append('pdf_attachment', payload.pdf_attachment);
  }
  return formData;
}

export const noticeService = {
  // Public Notice & Portfolio APIs (no authentication required)
  async getPublicNotices(params: PublicNoticeQuery = {}): Promise<PaginatedResponse<NoticePublic>> {
    const cleanParams = Object.fromEntries(
      Object.entries(params).filter(([, v]) => v !== undefined && v !== '' && v !== false)
    );
    const { data } = await apiClient.get<PaginatedResponse<NoticePublic>>('/public/notices', {
      params: cleanParams,
    });
    return data;
  },

  async getFeaturedNotices(limit = 4): Promise<NoticePublic[]> {
    const { data } = await apiClient.get<NoticePublic[]>('/public/notices/featured', {
      params: { limit },
    });
    return data;
  },

  async getPublicCategories(): Promise<NoticeCategory[]> {
    const { data } = await apiClient.get<NoticeCategory[]>('/public/notices/categories');
    return data;
  },

  async getPublicNoticeById(noticeId: string): Promise<NoticePublic> {
    const { data } = await apiClient.get<NoticePublic>(`/public/notices/${noticeId}`);
    return data;
  },

  async getSchoolProfile(): Promise<SchoolProfile> {
    const { data } = await apiClient.get<SchoolProfile>('/public/school-profile');
    return data;
  },

  async getPublicGallery(category?: string): Promise<GalleryItem[]> {
    const { data } = await apiClient.get<GalleryItem[]>('/public/gallery', {
      params: category ? { category } : undefined,
    });
    return data;
  },

  // Protected Administrator APIs
  async getAdminCategories(): Promise<NoticeCategory[]> {
    const { data } = await apiClient.get<NoticeCategory[]>('/admin/notices/categories');
    return data;
  },

  async getAdminNotices(params: AdminNoticeQuery = {}): Promise<PaginatedResponse<NoticeAdmin>> {
    const cleanParams = Object.fromEntries(
      Object.entries(params).filter(([, v]) => v !== undefined && v !== '')
    );
    const { data } = await apiClient.get<PaginatedResponse<NoticeAdmin>>('/admin/notices', {
      params: cleanParams,
    });
    return data;
  },

  async getAdminNoticeById(noticeId: string): Promise<NoticeAdmin> {
    const { data } = await apiClient.get<NoticeAdmin>(`/admin/notices/${noticeId}`);
    return data;
  },

  async createNotice(
    payload: NoticeFormPayload,
    onUploadProgress?: (percent: number) => void
  ): Promise<NoticeAdmin> {
    const formData = buildNoticeFormData(payload);
    const { data } = await apiClient.post<NoticeAdmin>('/admin/notices', formData, {
      onUploadProgress: (evt) => {
        if (onUploadProgress && evt.total) {
          onUploadProgress(Math.round((evt.loaded * 100) / evt.total));
        }
      },
    });
    return data;
  },

  async updateNotice(
    noticeId: string,
    payload: NoticeFormPayload,
    onUploadProgress?: (percent: number) => void
  ): Promise<NoticeAdmin> {
    const formData = buildNoticeFormData(payload, true);
    const { data } = await apiClient.put<NoticeAdmin>(`/admin/notices/${noticeId}`, formData, {
      onUploadProgress: (evt) => {
        if (onUploadProgress && evt.total) {
          onUploadProgress(Math.round((evt.loaded * 100) / evt.total));
        }
      },
    });
    return data;
  },

  async publishNotice(noticeId: string): Promise<NoticeAdmin> {
    const { data } = await apiClient.patch<NoticeAdmin>(`/admin/notices/${noticeId}/publish`);
    return data;
  },

  async archiveNotice(noticeId: string): Promise<NoticeAdmin> {
    const { data } = await apiClient.patch<NoticeAdmin>(`/admin/notices/${noticeId}/archive`);
    return data;
  },

  async deleteNotice(noticeId: string): Promise<MessageResponse> {
    const { data } = await apiClient.delete<MessageResponse>(`/admin/notices/${noticeId}`);
    return data;
  },
};
