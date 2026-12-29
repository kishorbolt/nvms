# Database Schema — V Nalini Vidyalaya School CMS

Database Engine: **PostgreSQL 16**  
ORM: **SQLAlchemy 2.0** | Migrations: **Alembic** (`0001_initial_schema` → `0002_notice_expiry_duration` → `0003_admin_token_version`)

---

## Entity-Relationship Overview

```mermaid
erDiagram
    admins ||--o{ notices : "creates / updates"
    admins ||--o{ media : "uploads"
    admins ||--o{ gallery : "uploads"
    notice_categories ||--o{ notices : "categorizes"
    media ||--o{ notices : "featured_image / pdf_attachment"
    media ||--o{ gallery : "gallery image"

    admins {
        uuid id PK
        string email UK
        string username UK
        string full_name
        string password_hash
        string role
        boolean is_active
        int token_version
        timestamptz last_login_at
        timestamptz created_at
        timestamptz updated_at
    }

    notice_categories {
        uuid id PK
        string name UK
        string slug UK
        string description
        int display_order
        boolean is_active
        timestamptz created_at
        timestamptz updated_at
    }

    media {
        uuid id PK
        string original_filename
        string stored_filename
        string mime_type
        bigint file_size
        enum media_type
        string storage_provider
        string storage_key UK
        string public_url
        int width
        int height
        uuid uploaded_by_id FK
        timestamptz created_at
        timestamptz updated_at
    }

    notices {
        uuid id PK
        string title
        string slug UK
        text description
        uuid category_id FK
        uuid featured_image_id FK
        uuid pdf_attachment_id FK
        string video_url
        timestamptz published_at
        int visibility_duration_days
        timestamptz expires_at
        enum status
        boolean is_pinned
        boolean is_featured
        uuid created_by_id FK
        uuid updated_by_id FK
        timestamptz created_at
        timestamptz updated_at
    }

    school_profiles {
        uuid id PK
        string school_name
        string tagline
        string location
        text introduction
        text vision
        text mission
        string principal_name
        text principal_message
        string contact_email
        string contact_phone
        text address
        string office_hours
        json social_links
        json cms_sections
        timestamptz created_at
        timestamptz updated_at
    }

    gallery {
        uuid id PK
        string title
        text description
        string category
        uuid media_id FK
        int display_order
        boolean is_published
        uuid uploaded_by_id FK
        timestamptz created_at
        timestamptz updated_at
    }

    revoked_tokens {
        uuid id PK
        string jti UK
        timestamptz expires_at
        timestamptz created_at
        timestamptz updated_at
    }
```

---

## Tables & Constraints

1. **`admins`**: Stores authorized school administrators with `bcrypt` hashes (`password_hash`), unique `email` and `username` indexes, role, and `last_login_at`.
2. **`notice_categories`**: Normalized categories (`General Announcements`, `Examination`, `Holidays`, `Events`, `Admissions`, `Academic Updates`, `Circulars`, `Important Notices`) with unique `name` and indexed unique `slug`.
3. **`media`**: Stores file metadata and storage references (`storage_provider`, unique `storage_key`, `public_url`, `mime_type`, `file_size`, `media_type_enum` (`IMAGE` | `PDF`), optional `width`/`height`). Binaries are stored outside PostgreSQL via `BaseStorageProvider`.
4. **`notices`**: Core Digital Notice Board table with `notice_status_enum` (`DRAFT` | `PUBLISHED` | `EXPIRED` | `ARCHIVED`), optional `visibility_duration_days` (integer days for preset/custom visibility), `RESTRICT` FK to `notice_categories.id`, `SET NULL` FKs to `media.id` and `admins.id`, composite indexes `ix_notices_public_listing(status, is_pinned, published_at)` and `ix_notices_status_expires(status, expires_at)`.
5. **`school_profiles`**: Institutional metadata and JSON `cms_sections` for future Portfolio CMS expansion.
6. **`gallery`**: Campus/event gallery records referencing `media.id` (`ON DELETE CASCADE`).
7. **`revoked_tokens`**: Stores revoked JWT `jti` values until token expiration.
