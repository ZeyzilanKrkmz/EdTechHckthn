import { StudentExperience } from "./components/student/StudentExperience";
import { TeacherPortal } from "./components/teacher/TeacherPortal";
import { portalOf, useHashRoute } from "./features/navigation/useHashRoute";

export default function App() {
  const path = useHashRoute();
  return portalOf(path) === "teacher" ? (
    <TeacherPortal path={path} />
  ) : (
    <StudentExperience path={path} />
  );
}
