import React from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { AuthProvider } from './context/AuthContext';
import { ProtectedRoute } from './components/common/ProtectedRoute';
import { PublicLayout } from './layouts/PublicLayout';
import { AdminLayout } from './layouts/AdminLayout';
import { HomePage } from './pages/public/HomePage';
import { AboutPage } from './pages/public/AboutPage';
import { AcademicsPage } from './pages/public/AcademicsPage';
import { InfrastructurePage } from './pages/public/InfrastructurePage';
import { FacultyPage } from './pages/public/FacultyPage';
import { GalleryPage } from './pages/public/GalleryPage';
import { AchievementsPage } from './pages/public/AchievementsPage';
import { NoticeBoardPage } from './pages/public/NoticeBoardPage';
import { NoticeDetailPage } from './pages/public/NoticeDetailPage';
import { ContactPage } from './pages/public/ContactPage';
import { AdminLoginPage } from './pages/admin/AdminLoginPage';
import { AdminDashboardPage } from './pages/admin/AdminDashboardPage';
import { AdminNoticesPage } from './pages/admin/AdminNoticesPage';
import { AdminNoticeEditorPage } from './pages/admin/AdminNoticeEditorPage';
import { AdminMediaPage } from './pages/admin/AdminMediaPage';

export const App: React.FC = () => {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          {/* Public School Portfolio & Notice Board */}
          <Route element={<PublicLayout />}>
            <Route path="/" element={<HomePage />} />
            <Route path="/about" element={<AboutPage />} />
            <Route path="/academics" element={<AcademicsPage />} />
            <Route path="/infrastructure" element={<InfrastructurePage />} />
            <Route path="/faculty" element={<FacultyPage />} />
            <Route path="/gallery" element={<GalleryPage />} />
            <Route path="/achievements" element={<AchievementsPage />} />
            <Route path="/notices" element={<NoticeBoardPage />} />
            <Route path="/notices/:id" element={<NoticeDetailPage />} />
            <Route path="/contact" element={<ContactPage />} />
          </Route>

          {/* Separate Administrator Interface */}
          <Route path="/admin/login" element={<AdminLoginPage />} />
          <Route element={<ProtectedRoute />}>
            <Route element={<AdminLayout />}>
              <Route path="/admin" element={<Navigate to="/admin/dashboard" replace />} />
              <Route path="/admin/dashboard" element={<AdminDashboardPage />} />
              <Route path="/admin/notices" element={<AdminNoticesPage />} />
              <Route path="/admin/notices/create" element={<AdminNoticeEditorPage />} />
              <Route path="/admin/notices/edit/:id" element={<AdminNoticeEditorPage />} />
              <Route path="/admin/media" element={<AdminMediaPage />} />
            </Route>
          </Route>

          {/* Fallback */}
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
};

export default App;
