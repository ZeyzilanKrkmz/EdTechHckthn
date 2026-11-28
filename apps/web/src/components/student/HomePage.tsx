import type { StudentTwin } from "../../api/types";
import { Button, Card, MarginNote, PageHeader, PreviewCard, ProgressBar } from "../../ui";
import { KikoSpeech } from "./KikoSpeech";
import "./HomePage.css";

function Greeting({ twin, done }: { twin: StudentTwin; done: boolean }) {
  return (
    <>
      <PageHeader
        id="home-title"
        eyebrow="Keşif Günlüğü · Bugünün sayfası"
        title={`Merhaba ${twin.name}!`}
        subtitle="Bugün yeni bir keşfe çıkmaya ne dersin?"
      />
      <KikoSpeech>
        <p>
          {done
            ? "Derin Deniz Üssü'nün sisi dağıldı, harikasın! Gezegeninde yeni yollar açıldı."
            : "Derin Deniz Üssü'nde seni bekleyen bir görev var. Düşünmeyi seven kaşifler buraya!"}
        </p>
      </KikoSpeech>
    </>
  );
}

function ScoreBoard({ twin }: { twin: StudentTwin }) {
  const topic = twin.topic_mastery.sivi_basinci;
  return (
    <Card labelledBy="scores-title">
      <h2 id="scores-title">Keşif puanların</h2>
      <div className="home__bars">
        <ProgressBar
          label="Tek başına keşif puanın"
          value={topic.independent_score}
          tone="brand"
          testId="bar-independent"
        />
        <ProgressBar
          label="Destekle keşif puanın"
          value={topic.assisted_score}
          tone="accent"
          testId="bar-assisted"
        />
        <ProgressBar
          label="Kiko'nun enerjisi"
          value={twin.kiko_state.energy_level}
          tone="success"
          testId="bar-energy"
        />
      </div>
      <p className="home__note">
        Tek başına puanın, görevi kimsenin yardımı olmadan yaptığında artar.
      </p>
    </Card>
  );
}

function NextMission({ done }: { done: boolean }) {
  return (
    <Card tone="brand" labelledBy="next-title">
      <h2 id="next-title">{done ? "Görevi tamamladın" : "Sıradaki görevin"}</h2>
      <p>
        {done
          ? "Derin Deniz görevini kendi başına tamamladın. Gezegeninde sis kalktı!"
          : "Derin Deniz Üssü: Baraj duvarı en altta neden daha kalın yapılır? Kiko ile birlikte keşfet."}
      </p>
      <div className="home__cta">
        {!done && <MarginNote doodle="arrow">Buradan başla!</MarginNote>}
        <Button
          href={done ? "#/ogrenci/gezegenim" : "#/ogrenci/gorevlerim"}
          icon={done ? "planet" : "play"}
        >
          {done ? "Gezegenime git" : "Göreve başla"}
        </Button>
      </div>
    </Card>
  );
}

/** Kiko explains his own rule in his own handwriting: he guides, he does not answer for you. */
function KikoNote() {
  return (
    <Card tone="note" labelledBy="kiko-note-title">
      <h2 id="kiko-note-title" className="home__note-title">
        Kiko'nun notu
      </h2>
      <p className="home__note-text">
        Cevabı sana söylemem. Sorular sorarım, sen düşünürsün. Takılırsan birlikte bakarız!
      </p>
    </Card>
  );
}

/** Vision: designed now, wired to real data later. Clearly labelled as preview. */
function ComingSoon() {
  return (
    <section aria-labelledby="soon-title" className="stack stack--tight">
      <h2 id="soon-title">Yakında Baros'ta</h2>
      <div className="grid">
        <PreviewCard title="Günlük seri" headingId="preview-streak">
          <p>Her gün göreve katıl, serini büyüt.</p>
          <ol className="home__streak" aria-label="Örnek seri">
            {[1, 2, 3, 4, 5, 6, 7].map((d) => (
              <li key={d}>{d}</li>
            ))}
          </ol>
        </PreviewCard>
        <PreviewCard title="Kiko kostümleri" headingId="preview-costume">
          <p>Rozet topladıkça Kiko için yeni aksesuarlar açılır.</p>
        </PreviewCard>
      </div>
    </section>
  );
}

export function HomePage({ twin }: { twin: StudentTwin }) {
  const done = twin.topic_mastery.sivi_basinci.status === "mastered";
  return (
    <div className="stack">
      <div className="stack stack--tight">
        <Greeting twin={twin} done={done} />
      </div>
      <div className="grid home__main">
        <ScoreBoard twin={twin} />
        <div className="stack">
          <NextMission done={done} />
          <KikoNote />
        </div>
      </div>
      <ComingSoon />
    </div>
  );
}
