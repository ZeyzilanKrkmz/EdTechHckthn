import { useState } from "react";
import type { KikoMood } from "../../api/types";
import { useTwin } from "../../features/twin/useTwin";
import { KikoMascot } from "../KikoMascot";
import { BarosMap } from "./BarosMap";
import { ContentCards } from "./ContentCards";
import { KikoChat } from "./KikoChat";

export function StudentView() {
  const { data, isPending, isError, refetch } = useTwin();
  const [chatMood, setChatMood] = useState<KikoMood | null>(null);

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
        <KikoMascot mood={chatMood ?? data.kiko_state.mood} />
        <div>
          <h2 id="student-title">Merhaba {data.name}!</h2>
          <p>Bağımsız skor: {topic.independent_score}</p>
          <p>Yardımlı skor: {topic.assisted_score}</p>
        </div>
      </section>
      <BarosMap twin={data} />
      <ContentCards studentId={data.student_id} topic="sivi_basinci" />
      <KikoChat studentId={data.student_id} onMoodChange={setChatMood} />
    </div>
  );
}
