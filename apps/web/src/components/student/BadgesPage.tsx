import type { StudentTwin } from "../../api/types";
import { PREVIEW_BADGES, deriveBadges } from "../../features/baros/badges";
import { AchievementBadge, PageHeader } from "../../ui";
import "./BadgesPage.css";

export function BadgesPage({ twin }: { twin: StudentTwin }) {
  const real = deriveBadges(twin);
  const earned = real.filter((b) => b.state === "earned").length;
  return (
    <div className="stack">
      <PageHeader
        id="badges-title"
        eyebrow="Koleksiyonun"
        title="Rozetlerim"
        subtitle={`${real.length} rozetten ${earned} tanesini kazandın.`}
      />
      <section aria-labelledby="zone-badges" className="stack stack--tight">
        <h2 id="zone-badges">Bölge rozetleri</h2>
        <ul className="badge-grid">
          {real.map((b) => (
            <AchievementBadge key={b.id} {...b} testId={`badge-${b.id}`} />
          ))}
        </ul>
      </section>
      <section aria-labelledby="soon-badges" className="stack stack--tight">
        <h2 id="soon-badges">Yakında gelecek rozetler</h2>
        <ul className="badge-grid">
          {PREVIEW_BADGES.map((b) => (
            <AchievementBadge key={b.id} {...b} testId={`badge-${b.id}`} />
          ))}
        </ul>
      </section>
    </div>
  );
}
