import { useKikoChat } from "../../features/chat/useKikoChat";
import { computeKikoMood } from "../../features/kiko/mood";
import { deriveMission } from "../../features/mission/fsm";
import { resolveStudentRoute } from "../../features/navigation/studentRoutes";
import { useRecommendations } from "../../features/content/useRecommendations";
import { masteryOf } from "../../features/twin/mastery";
import { DEMO_STUDENT_ID, useTwin } from "../../features/twin/useTwin";
import { LoadingSkeleton, PageTransition, StatusMessage } from "../../ui";
import { AppShell } from "../layout/AppShell";
import { MISSION_TOPIC } from "./studentConstants";
import { KikoWelcome } from "./KikoWelcome";
import { StudentSidebar } from "./StudentSidebar";
import type { RecommendationsState } from "./studentTypes";
import { CollectionPage } from "./pages/CollectionPage";
import { GuidedPathPage } from "./pages/GuidedPathPage";
import { HomePage } from "./pages/HomePage";
import { MissionPage } from "./pages/MissionPage";
import { PlanetPage } from "./pages/PlanetPage";
import { StudentProfilePage } from "./pages/StudentProfilePage";
import { RecommendationsPage } from "./pages/RecommendationsPage";
import { UniversePage } from "./pages/UniversePage";

/**
 * Orchestration only: loads the data (twin, recommendations, chat), maps the backend state to the
 * mission FSM, picks the page and hands everything down. Pages render, they never fetch.
 */
export function StudentExperience({ path }: { path: string }) {
  const twinQuery = useTwin();
  const recsQuery = useRecommendations(DEMO_STUDENT_ID, MISSION_TOPIC);
  const chat = useKikoChat(DEMO_STUDENT_ID);
  const { page: route, navPath } = resolveStudentRoute(path);
  const twin = twinQuery.data;

  // an independent evidence already exists (mastered): the task is done, whatever this tab remembers (K-027 a)
  const taskDone = twin ? masteryOf(twin).status === "mastered" : false;

  const evaluation = chat.evaluation.isSuccess || taskDone
    ? "success"
    : chat.evaluation.isPending
      ? "pending"
      : chat.evaluation.isError
        ? "error"
        : "idle";
  const mission = deriveMission(chat.state, evaluation);
  const kikoMood = computeKikoMood({
    evidence: mission.completed && chat.resolved !== false,
    busy: chat.isSending || chat.evaluation.isPending,
    simulationError: chat.failure !== null || chat.evaluation.isError,
    twinMood: twin?.kiko_state.mood,
  });

  const recs: RecommendationsState = {
    recommendations: recsQuery.data?.recommendations ?? [],
    isPending: recsQuery.isPending,
    isError: recsQuery.isError,
    isFetching: recsQuery.isFetching,
    refetch: () => void recsQuery.refetch(),
  };

  let page;
  if (twinQuery.isPending) {
    page = <LoadingSkeleton label="Öğrenci deneyimi yükleniyor" />;
  } else if (twinQuery.isError || !twin) {
    page = (
      <StatusMessage kind="error" onRetry={() => void twinQuery.refetch()}>
        Veriler alınamadı.
      </StatusMessage>
    );
  } else {
    switch (route.kind) {
      case "universe":
        page = <UniversePage twin={twin} />;
        break;
      case "planet":
        page = <PlanetPage twin={twin} planetId={route.planetId} />;
        break;
      case "guide":
        page = <GuidedPathPage planetId={route.planetId} recs={recs} />;
        break;
      case "mission":
        page = <MissionPage chat={chat} mission={mission} kikoMood={kikoMood} />;
        break;
      case "collection":
        page = <CollectionPage twin={twin} />;
        break;
      case "profile":
        page = <StudentProfilePage twin={twin} />;
        break;
      case "recommended":
        page = <RecommendationsPage recs={recs} />;
        break;
      default:
        page = <HomePage twin={twin} resume={chat.messages.length > 1 && !mission.completed} />;
    }
  }

  return (
    <>
      <AppShell
        theme="student"
        sidebar={<StudentSidebar currentPath={navPath} kikoMood={twin ? kikoMood : null} twin={twin} />}
      >
        <PageTransition routeKey={path}>{page}</PageTransition>
      </AppShell>
      {twin && <KikoWelcome studentId={twin.student_id} />}
    </>
  );
}
