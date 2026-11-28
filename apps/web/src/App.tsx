import { useState } from "react";
import { StudentView } from "./components/student/StudentView";
import { TeacherView } from "./components/teacher/TeacherView";

type View = "student" | "teacher";

export default function App() {
  const [view, setView] = useState<View>("student");

  return (
    <div className="app">
      <header className="app__header">
        <h1 className="app__brand">Kiko</h1>
        <nav className="tabs" aria-label="Görünüm">
          <button
            className="tab"
            aria-pressed={view === "student"}
            onClick={() => setView("student")}
          >
            Öğrenci
          </button>
          <button
            className="tab"
            aria-pressed={view === "teacher"}
            onClick={() => setView("teacher")}
          >
            Öğretmen
          </button>
        </nav>
      </header>
      <main className="app__main">
        {view === "student" ? <StudentView /> : <TeacherView />}
      </main>
    </div>
  );
}
