import { createRoot } from 'react-dom/client'
import { BrowserRouter, Route, Routes } from 'react-router-dom'
import '@fontsource-variable/nunito'
import { AuthGate } from './auth'
import { HomePage, ReviewHub } from './home'
import { DictionaryPage, NotebookPage, StagePage } from './library'
import { SettingsPage, StatsPage } from './progress'
import { AppProvider, Shell } from './shell'
import { StudyPage } from './study'
import { NotFound } from './ui'
import './styles.css'

createRoot(document.getElementById('root')!).render(
  <BrowserRouter>
    <AuthGate>
    <AppProvider>
      <Routes>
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
      </Routes>
    </AppProvider>
    </AuthGate>
  </BrowserRouter>,
)
