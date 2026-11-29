// Kanıta dayalı öğretmen asistanı. Her cümlenin yanında kaynağı (atıf çipi) görünür;
// kanıt çipine tıklayınca "Öğrenme Kanıtları" sayfasına gider. Şablon cevapta rozet görünür.
import { type FormEvent, useState } from "react";
import type { AssistantAnswer } from "../../api/types";
import {
  CITATION_LABEL,
  SUGGESTED_QUESTIONS,
  citationKind,
  useAskAssistant,
} from "../../features/teacher/classAi";
import { Button, RowItem, RowList, SectionCard, StatusMessage, Tag, TextField } from "../../ui";

const MAX_QUESTION = 500;

export function AssistantPanel({ classId, isSample }: { classId: string; isSample: boolean }) {
  const [question, setQuestion] = useState("");
  const ask = useAskAssistant();

  function submit(text: string) {
    const q = text.trim();
    if (!q || ask.isPending) return;
    setQuestion(q);
    ask.mutate({ class_id: classId, question: q });
  }

  function onSubmit(e: FormEvent) {
    e.preventDefault();
    submit(question);
  }

  return (
    <SectionCard
      id="class-ai-assistant"
      title="Sınıf asistanı"
      description="Yalnız bu sınıfın kanıtlarından ve sınav sonuçlarından cevap verir; her cümlenin kaynağı yanında yazar."
      tone="accent"
    >
      <form className="assistant__form" onSubmit={onSubmit}>
        <TextField
          label="Sorunuz"
          value={question}
          onChange={setQuestion}
          maxLength={MAX_QUESTION}
          hint="Örn. Yoğunluk sorusunda kimler takıldı?"
          testId="assistant-input"
        />
        <Button type="submit" icon="send" loading={ask.isPending} disabled={!question.trim()}>
          Sor
        </Button>
      </form>
      <div className="assistant__suggestions" aria-label="Önerilen sorular">
        {SUGGESTED_QUESTIONS.map((q) => (
          <Button key={q} variant="ghost" icon="help" onClick={() => submit(q)}>
            {q}
          </Button>
        ))}
      </div>

      {ask.isPending && (
        <StatusMessage kind="loading">Asistan kanıtları okuyor... (birkaç saniye sürebilir)</StatusMessage>
      )}
      {ask.isError && (
        <StatusMessage kind="error" onRetry={() => submit(question)}>
          Asistan şu an cevap veremedi.
        </StatusMessage>
      )}
      {ask.data && <AnswerView answer={ask.data} isSample={isSample} />}
    </SectionCard>
  );
}

export function AnswerView({ answer, isSample }: { answer: AssistantAnswer; isSample: boolean }) {
  if (answer.refusal) {
    return (
      <StatusMessage kind="info" testId="assistant-refusal">
        {answer.refusal}
      </StatusMessage>
    );
  }
  return (
    <div className="assistant__answer" data-testid="assistant-answer" aria-live="polite">
      <div className="assistant__badges">
        <Tag tone="neutral" icon="info">
          Kural tabanlı veriden, yapay zekâ anlatımı (öneri)
        </Tag>
        {answer.fallback_used && (
          <Tag tone="warning" icon="warning" testId="assistant-template">
            Şablon cevap
          </Tag>
        )}
        {isSample && <Tag tone="info">Örnek veri</Tag>}
      </div>
      <RowList ordered label="Asistanın cümleleri">
        {answer.sentences.map((s, i) => (
          <RowItem
            key={i}
            title={s.text}
            meta={
              <span className="assistant__cites">
                {s.citations.map((c) => {
                  const kind = citationKind(c);
                  return kind === "evidence" ? (
                    <a key={c} href="#/ogretmen/kanitlar" className="assistant__cite" title={c}>
                      {CITATION_LABEL[kind]}
                    </a>
                  ) : (
                    <span key={c} className="assistant__cite" title={c}>
                      {CITATION_LABEL[kind]}
                    </span>
                  );
                })}
              </span>
            }
          />
        ))}
      </RowList>
    </div>
  );
}
