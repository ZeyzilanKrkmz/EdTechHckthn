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
      <section className="card" aria-labelledby="student-title">
        <h2 id="student-title">Merhaba {data.name}!</h2>
        <p>Bağımsız skor: {topic.independent_score}</p>
        <p>Yardımlı skor: {topic.assisted_score}</p>
      </section>
      <BarosMap twin={data} />
    </div>
  );
}
