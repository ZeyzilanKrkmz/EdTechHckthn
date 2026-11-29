import type { StudentTwin } from "../../../api/types";
import { PREVIEW_BADGES, deriveBadges } from "../../../features/baros/badges";
import { ROUTES } from "../../../features/navigation/studentRoutes";
import { isGuideDone, useGuideProgress } from "../../../features/universe/guideProgress";
import { derivePlanets } from "../../../features/universe/state";
import { deriveTreasures } from "../../../features/universe/treasures";
import {
  AtlasEmpty,
  Catalog,
  CollectionShelf,
  LearningCanvas,
  SpecimenSlot,
  type SlotState,
} from "../../../ui";
import { PageHeading } from "../PageHeading";
import { TactileButton } from "../TactileButton";
import { SealCard } from "../universe/SealBadge";
import "./CollectionPage.css";

/** Everything the student has collected, shown like a museum case: shelf, numbered slots, an atlas of cards. */
export function CollectionPage({ twin }: { twin: StudentTwin }) {
  const badges = deriveBadges(twin);
  const earned = badges.filter((b) => b.state === "earned").length;
  const firstLocked = badges.findIndex((b) => b.state !== "earned");
  const planets = derivePlanets(twin, isGuideDone(useGuideProgress())).filter((p) => p.def.playable);
  const cards = deriveTreasures(twin).filter((t) => t.state === "opened");

  const slotState = (i: number): SlotState =>
    badges[i].state === "earned" ? "earned" : i === firstLocked ? "active" : "locked";

  return (
    <LearningCanvas>
      <PageHeading
        id="badges-title"
        eyebrow="Keşif çantan"
        title="Koleksiyonum"
        subtitle="Rozetlerin, kapı mühürlerin ve sandıklardan çıkan keşif kartların burada."
      />

      <CollectionShelf
        id="zone-badges"
        title={`Bölge rozetleri (${earned}/${badges.length})`}
        note="Her rozet, ilgili bölgenin görevini kendi başına çözdüğünde yuvasına yerleşir."
        progress={badges.length === 0 ? 0 : earned / badges.length}
      >
        {badges.map((b, i) => (
          <SpecimenSlot
            key={b.id}
            number={i + 1}
            name={b.title}
            state={slotState(i)}
            icon={b.icon}
            condition={slotState(i) === "earned" ? b.description : b.unlock}
            testId={`badge-${b.id}`}
          >
            {slotState(i) === "active" && (
              <TactileButton href={`#${ROUTES.mission}`} icon="play">
                Göreve devam et
              </TactileButton>
            )}
          </SpecimenSlot>
        ))}
      </CollectionShelf>

      <section className="coll-section" aria-labelledby="cards-title">
        <h2 id="cards-title">Keşif kartları</h2>
        {cards.length === 0 ? (
          <AtlasEmpty>
            <h3>İlk keşif kartın için yer hazır</h3>
            <p>İlk keşif kartın, Derin Deniz görevini tamamladığında burada açılacak.</p>
            <TactileButton href={`#${ROUTES.mission}`} variant="secondary" icon="arrow">
              Koleksiyon görevine devam et
            </TactileButton>
          </AtlasEmpty>
        ) : (
          <ul className="atlas-list">
            {cards.map((t) => (
              <li key={t.def.id} data-testid={`discovery-${t.def.id}`}>
                <h3>{t.def.card.title}</h3>
                <p>{t.def.card.text}</p>
                <p className="atlas-list__from">Kaynak: {t.def.title}</p>
              </li>
            ))}
          </ul>
        )}
      </section>

      <section className="coll-section" aria-labelledby="seals-title">
        <h2 id="seals-title">Kapı mühürleri</h2>
        <p className="coll-section__note">Kapıyı rehberle açarsan gümüş, kendi başına açarsan altın mühür kazanırsın.</p>
        <div className="seal-cards">
          {planets.map((p) => (
            <SealCard key={p.def.id} seal={p.seal} heading={`${p.def.name} kapısı`} testId={`seal-${p.def.id}`} />
          ))}
        </div>
      </section>

      <section className="coll-section" aria-labelledby="soon-badges">
        <h2 id="soon-badges">Yaklaşan rozetler</h2>
        <Catalog
          items={PREVIEW_BADGES.map((b, i) => ({
            number: badges.length + i + 1,
            name: b.title,
            rule: b.description,
            testId: `badge-${b.id}`,
          }))}
        />
      </section>
    </LearningCanvas>
  );
}
