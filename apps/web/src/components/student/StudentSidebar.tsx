import type { KikoMood, StudentTwin } from "../../api/types";
import { STUDENT_NAV } from "../../features/navigation/studentNav";
import { explorerLevel, initialsOf } from "../../features/twin/level";
import { ProfileMenu, ProgressBar, useToast } from "../../ui";
import { reopenKikoWelcome } from "../../features/kiko/welcome";
import { profileItems } from "../layout/profileItems";
import { Sidebar } from "../layout/Sidebar";
import { KikoMascot } from "../KikoMascot";
import { MENU_LABEL, NOTEBOOK_NAME, PORTAL_NAME, TEACHER_ENTRY } from "./studentConstants";

/** Student navigation: Kiko stays here on every page; the profile shows the explorer title and progress. */
export function StudentSidebar({
  currentPath,
  kikoMood,
  twin,
}: {
  currentPath: string;
  kikoMood: KikoMood | null;
  twin: StudentTwin | undefined;
}) {
  const toast = useToast();
  const level = twin ? explorerLevel(twin) : null;
  return (
    <Sidebar
      portalName={PORTAL_NAME}
      atlasName={NOTEBOOK_NAME}
      menuLabel={MENU_LABEL}
      items={STUDENT_NAV}
      currentPath={currentPath}
      companion={kikoMood && <KikoMascot mood={kikoMood} />}
      profile={
        twin && level ? (
          <ProfileMenu
            triggerLabel={`${twin.name} profil menüsü`}
            avatar={<span aria-hidden="true">{initialsOf(twin.name)}</span>}
            name={twin.name}
            subtitle={`Seviye ${level.level} · ${level.title}`}
            extra={
              <ProgressBar label="Keşif ilerlemen" value={level.progress} max={100} tone="brand" />
            }
            items={profileItems("student", (m) => toast.show("info", m), [
              { id: "meet-kiko", label: "Kiko'yu tanı", icon: "star", onSelect: () => reopenKikoWelcome(twin.student_id) },
            ])}
          />
        ) : null
      }
      switchLink={TEACHER_ENTRY}
    />
  );
}
