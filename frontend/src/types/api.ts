export type NoticeStatus = 'DRAFT' | 'PUBLISHED' | 'EXPIRED' | 'ARCHIVED';
export type MediaType = 'IMAGE' | 'PDF';

export interface PaginationMeta {
  page: number;
  page_size: number;
  total_items: number;
  total_pages: number;
  has_next: boolean;
  has_prev: boolean;
}

export interface PaginatedResponse<T> {
  items: T[];
  meta: PaginationMeta;
}

export interface MessageResponse {
  message: string;
  detail?: string | null;
}

export interface NoticeCategory {
  id: string;
  name: string;
  slug: string;
  description?: string | null;
  display_order: number;
  is_active: boolean;
  published_notice_count?: number;
}

export interface MediaAsset {
  id: string;
  original_filename: string;
  mime_type: string;
  file_size: number;
  media_type: MediaType;
  storage_provider: string;
  public_url: string;
  width?: number | null;
  height?: number | null;
  created_at: string;
}

export interface NoticePublic {
  id: string;
  title: string;
  slug: string;
  description: string;
  category: NoticeCategory;
  featured_image?: MediaAsset | null;
  pdf_attachment?: MediaAsset | null;
  video_url?: string | null;
  published_at?: string | null;
  visibility_duration_days?: number | null;
  expires_at?: string | null;
  is_pinned: boolean;
  is_featured: boolean;
  created_at: string;
  updated_at: string;
}

export interface NoticeAdmin extends NoticePublic {
  status: NoticeStatus;
  is_expired?: boolean;
  created_by_id?: string | null;
  updated_by_id?: string | null;
}

export interface AdminProfile {
  id: string;
  email: string;
  username: string;
  full_name: string;
  role: string;
  is_active: boolean;
  last_login_at?: string | null;
  created_at: string;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
  expires_in: number;
  admin: AdminProfile;
}

export interface CategoryNoticeCount {
  category_id: string;
  category_name: string;
  category_slug: string;
  total_count: number;
  published_count: number;
}

export interface DashboardSummary {
  total_notices: number;
  published_notices: number;
  draft_notices: number;
  archived_notices: number;
  pinned_notices: number;
  expired_notices: number;
  total_media_files: number;
  recent_notices: NoticeAdmin[];
  category_breakdown: CategoryNoticeCount[];
}

export interface SchoolProfile {
  id: string;
  school_name: string;
  tagline?: string | null;
  location?: string | null;
  introduction?: string | null;
  vision?: string | null;
  mission?: string | null;
  principal_name?: string | null;
  principal_message?: string | null;
  contact_email?: string | null;
  contact_phone?: string | null;
  address?: string | null;
  office_hours?: string | null;
  social_links?: Record<string, string> | null;
  cms_sections?: Record<string, unknown> | null;
  updated_at: string;
}

export interface GalleryItem {
  id: string;
  title: string;
  description?: string | null;
  category: string;
  display_order: number;
  is_published: boolean;
  media: MediaAsset;
  created_at: string;
}
