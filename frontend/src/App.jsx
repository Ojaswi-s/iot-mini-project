import { BrowserRouter, Route, Routes } from "react-router-dom";
import Navbar from "./components/Navbar";
import { NoteProvider } from "./hooks/useNote";
import { UserProfileProvider } from "./hooks/useUserProfile";
import HistoryPage from "./pages/HistoryPage";
import NoteView from "./pages/NoteView";
import SettingsPage from "./pages/SettingsPage";
import UploadPage from "./pages/UploadPage";

export default function App() {
  return (
    <UserProfileProvider>
      <NoteProvider>
        <BrowserRouter>
          <div className="app-shell">
            <Navbar />
            <main className="main-container">
              <Routes>
                <Route path="/" element={<UploadPage />} />
                <Route path="/notes/:noteId" element={<NoteView />} />
                <Route path="/history" element={<HistoryPage />} />
                <Route path="/settings" element={<SettingsPage />} />
              </Routes>
            </main>
          </div>
        </BrowserRouter>
      </NoteProvider>
    </UserProfileProvider>
  );
}
