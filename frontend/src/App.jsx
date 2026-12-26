import { useEffect } from "react";
import { BrowserRouter, Routes, Route, useLocation, Navigate } from "react-router-dom";
import Home from "./pages/Home";
import LoginPage from "./pages/Login";
import Dashboard from "./pages/Dashboard";
import RepositoriesPage from "./pages/Repositories";
import AnalysisPage from "./pages/Analysis";
import FindingsPage from "./pages/Findings";
import ReportsPage from "./pages/Reports";
import SettingsPage from "./pages/Settings";
import SubmitRepositoryPage from "./pages/SubmitRepository";

function ScrollToTop() {
  const { pathname } = useLocation();

  useEffect(() => {
    window.scrollTo(0, 0);
  }, [pathname]);

  return null;
}

export default function App() {
  return (
    <BrowserRouter>
      <ScrollToTop />
      <Routes>
        <Route path="/" element={<Home />} />
        <Route path="/login" element={<LoginPage />} />
        <Route path="/dashboard" element={<Dashboard />} />
        <Route path="/repositories" element={<RepositoriesPage />} />
        <Route path="/repositories/new" element={<SubmitRepositoryPage/>} />
        <Route path="/analysis/:id" element={<AnalysisPage />} />
        <Route path="/findings" element={<FindingsPage />} />
        <Route path="/reports" element={<ReportsPage />} />
        <Route path="/reports/:id" element={<ReportsPage />} />
        <Route path="/settings" element={<SettingsPage />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </BrowserRouter>
  );
}
