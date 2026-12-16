import { Toaster } from "@/components/ui/toaster";
import { Toaster as Sonner } from "@/components/ui/sonner";
import { TooltipProvider } from "@/components/ui/tooltip";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { BrowserRouter, Routes, Route, useOutletContext } from "react-router-dom";
import Index from "./pages/Index";
import { TeacherAccess } from "./auth/TeacherAccess";
import Home from "./pages/Home";
import NotFound from "./pages/NotFound";
import RevisionGames from "./pages/RevisionGames";
import CreateActivity from "./pages/CreateActivity";
import GamePage from "./pages/GamePage";
import HealthData from "./pages/HealthData";
import VisualSearch from "./pages/VisualSearch";
import LessonPlaneHome from "./pages/LessonPlaneHome";
import CreateLesson from "./pages/CreateLesson";
import EditLesson from "./pages/EditLesson";
import PlayLesson from "./pages/PlayLesson";
import ReinforcedLearning from "./pages/ReinforcedLearning";
import PhoneticDashboard from "./pages/PhoneticDashboard";

import TeacherDashboard from "./pages/TeacherDashboard";
import LessonsPage from "./pages/LessonsPage";
import SpeechReportsPage from "./pages/SpeechReportsPage";
import HealthDataPage from "./pages/HealthDataPage";
import RemindersPage from "./pages/RemindersPage";
import CalendarPage from "./pages/CalendarPage";
import StudentsPage from "./pages/StudentsPage";
import TimetablePage from "./pages/TimetablePage";

const queryClient = new QueryClient();

function DataPage({ page }: { page: "health" | "speech" }) {
  const { readOnly } = useOutletContext<{ readOnly: boolean }>();
  if (page === "health") return readOnly ? <HealthData /> : <HealthDataPage />;
  return readOnly ? <PhoneticDashboard /> : <SpeechReportsPage />;
}

const App = () => (
  <QueryClientProvider client={queryClient}>
    <TooltipProvider>
      <Toaster />
      <Sonner />
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<Index />} />
          <Route path="/login" element={<Index />} />
          <Route element={<TeacherAccess />}>
            <Route path="/home" element={<Home />} />

            <Route path="/revision-games" element={<RevisionGames />} />
            <Route path="/create-activity" element={<CreateActivity />} />
            <Route path="/game/:categoryId" element={<GamePage />} />

            <Route path="/dashboard" element={<TeacherDashboard />} />
            <Route path="/lessons" element={<LessonsPage />} />
            <Route path="/activities" element={<RevisionGames />} />
            <Route path="/speech-reports" element={<DataPage page="speech" />} />
            <Route path="/health" element={<DataPage page="health" />} />
            <Route path="/reminders" element={<RemindersPage />} />
            <Route path="/calendar" element={<CalendarPage />} />
            <Route path="/students" element={<StudentsPage />} />
            <Route path="/timetable" element={<TimetablePage />} />

            <Route path="/health-data" element={<HealthData />} />
            <Route path="/visual-search" element={<VisualSearch/>} />
            <Route path="/LessonPlaneHome" element={<LessonPlaneHome />} />
            <Route path="/CreateLesson" element={<CreateLesson />} />
            <Route path="/EditLesson/:id" element={<EditLesson />} />
            <Route path="/PlayLesson/:id" element={<PlayLesson />} />
            <Route path="/reinforced-learning" element={<ReinforcedLearning />} />
            <Route path="/phonetic-dashboard" element={<PhoneticDashboard />} />
          </Route>
          <Route path="*" element={<NotFound />} />
        </Routes>
      </BrowserRouter>
    </TooltipProvider>
  </QueryClientProvider>
);

export default App;
