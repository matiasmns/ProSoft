import { useEffect, useState } from "react";

import { HomePage } from "./pages/HomePage";
import { LoginPage } from "./pages/LoginPage";
import { StudyPage } from "./pages/StudyPage";
import { fetchHealth, fetchStudies, fetchValidationSummary } from "./lib/api";
import type { StudyCalibrationRecord, StudyRecord, ValidationSummaryRecord } from "./types";

type View = "login" | "home" | { page: "study"; studyId: string };

function App() {
  const [view, setView] = useState<View>("login");
  const [health, setHealth] = useState<string>("checking");
  const [studies, setStudies] = useState<StudyRecord[]>([]);
  const [validationSummary, setValidationSummary] = useState<ValidationSummaryRecord | null>(null);

  useEffect(() => {
    async function loadInitialState() {
      try {
        const [healthResponse, studyResponse, validationResponse] = await Promise.all([
          fetchHealth(),
          fetchStudies(),
          fetchValidationSummary(),
        ]);
        setHealth(healthResponse.status);
        setStudies(studyResponse);
        setValidationSummary(validationResponse);
      } catch {
        setHealth("error");
      }
    }
    void loadInitialState();
  }, []);

  async function refreshValidationSummary() {
    try {
      const summary = await fetchValidationSummary();
      setValidationSummary(summary);
    } catch {
      return;
    }
  }

  function handleStudyCreated(study: StudyRecord) {
    setStudies((current) => [study, ...current]);
    void refreshValidationSummary();
  }

  async function handleCalibrationSaved(studyId: string, calibration: StudyCalibrationRecord) {
    setStudies((current) =>
      current.map((study) => (study.id === studyId ? { ...study, calibration } : study)),
    );
    await refreshValidationSummary();
  }

  if (view === "login") {
    return <LoginPage onLogin={() => setView("home")} />;
  }

  if (view === "home") {
    return (
      <HomePage
        health={health}
        studies={studies}
        validationSummary={validationSummary}
        onStudyCreated={handleStudyCreated}
        onSelectStudy={(studyId) => setView({ page: "study", studyId })}
      />
    );
  }

  const selectedStudy = studies.find((s) => s.id === view.studyId);
  if (!selectedStudy) return null;

  return (
    <StudyPage
      study={selectedStudy}
      validationSummary={validationSummary}
      onCalibrationSaved={handleCalibrationSaved}
      onStudyCreated={handleStudyCreated}
      onBack={() => setView("home")}
    />
  );
}

export default App;
