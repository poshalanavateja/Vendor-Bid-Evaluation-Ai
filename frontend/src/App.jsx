import { Routes, Route, Navigate } from 'react-router-dom';
import { LoginPage } from './pages/LoginPage';
import { DashboardPage } from './pages/DashboardPage';
import { RfpUploadPage } from './pages/RfpUploadPage';
import { ClauseViewPage } from './pages/ClauseViewPage';
import { VendorUploadPage } from './pages/VendorUploadPage';
import { EvaluationMatrixPage } from './pages/EvaluationMatrixPage';
import { ScoringPage } from './pages/ScoringPage';
import { AuditPage } from './pages/AuditPage';

function App() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route path="/dashboard" element={<DashboardPage />} />
      <Route path="/" element={<Navigate to="/login" replace />} />

      <Route path="/rfp" element={<RfpUploadPage />} />
      <Route path="/rfp/:rfpId/clauses" element={<ClauseViewPage />} />
      <Route path="/rfp/:rfpId/vendors" element={<VendorUploadPage />} />
      <Route path="/rfp/:rfpId/matrix" element={<EvaluationMatrixPage />} />
      <Route path="/rfp/:rfpId/scores" element={<ScoringPage />} />
      <Route path="/rfp/:rfpId/audit" element={<AuditPage />} />

      <Route path="/vendors" element={<VendorUploadPage />} />
      <Route path="/evaluation" element={<EvaluationMatrixPage />} />
      <Route path="/scoring" element={<ScoringPage />} />
      <Route path="/audit" element={<AuditPage />} />

      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}

export default App;
