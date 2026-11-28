import { StudentPortal } from "./components/student/StudentPortal";
import { TeacherPortal } from "./components/teacher/TeacherPortal";
import { portalOf, useHashRoute } from "./features/navigation/useHashRoute";

export default function App() {
  const path = useHashRoute();
  return portalOf(path) === "teacher" ? (
    <TeacherPortal path={path} />
  ) : (
    <StudentPortal path={path} />
  );
}
