import { KikoMascot } from "../KikoMascot";
import { BarosMap } from "./BarosMap";
import { useTwin } from "../../features/twin/useTwin";

export function StudentView() {
  const { data, isPending, isError, refetch } = useTwin();

  if (isPending) return <p className="status" role="status">Yükleniyor...</p>;

  if (isError) {
    return (
      <div className="status status--error" role="alert">
        <p>Veriler alınamadı.</p>
        <button className="btn" onClick={() => refetch()}>
          Tekrar dene
        </button>
      </div>
    );
  }

  const topic = data.topic_mastery.sivi_basinci;

  return (
    <div className="stack">
      <section className="card student-hero" aria-labelledby="student-title">
        <KikoMascot mood={data.kiko_state.mood} />
        <div>
          <h2 id="student-title">Merhaba {data.name}!</h2>
          <p>Bağımsız skor: {topic.independent_score}</p>
          <p>Yardımlı skor: {topic.assisted_score}</p>
        </div>
      </section>
      <BarosMap twin={data} />
    </div>
  );
}
