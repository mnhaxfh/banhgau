import { createRoot } from 'react-dom/client'
import { BrowserRouter, Outlet, Route, Routes } from 'react-router-dom'
import '@fontsource-variable/nunito'
import { AuthGate } from './auth'
import { HomePage, ReviewHub } from './home'
import { DictionaryPage, NotebookPage, StagePage } from './library'
import { PrivacyPage, TermsPage } from './policies'
import { SettingsPage, StatsPage } from './progress'
import { AppProvider, Shell } from './shell'
import { StudyPage } from './study'
import { NotFound } from './ui'
import './styles.css'

function LearningApp() {
  return <AuthGate><AppProvider><Outlet /></AppProvider></AuthGate>
}

createRoot(document.getElementById('root')!).render(
  <BrowserRouter>
    <Routes>
      <Route path="quyen-rieng-tu" element={<PrivacyPage />} />
      <Route path="dieu-khoan" element={<TermsPage />} />
      <Route element={<LearningApp />}>
        <Route element={<Shell />}>
          <Route index element={<HomePage />} />
          <Route path="tu-dien" element={<DictionaryPage />} />
          <Route path="so-tay" element={<NotebookPage />} />
          <Route path="moc/:stage" element={<StagePage />} />
          <Route path="on-tap" element={<ReviewHub />} />
          <Route path="on-tap/phien/:id" element={<StudyPage />} />
          <Route path="thong-ke" element={<StatsPage />} />
          <Route path="cai-dat" element={<SettingsPage />} />
          <Route path="*" element={<NotFound />} />
        </Route>
      </Route>
    </Routes>
  </BrowserRouter>,
)
