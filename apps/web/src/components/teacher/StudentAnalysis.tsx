import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { oyssApi } from "../../api/oyss";
import type { OutcomeScore, StudentExamOutcomes } from "../../api/types";
import { TOPIC_LABEL } from "../../features/teacher/evidence";
import { LoadingSkeleton, SectionCard, SelectField, StatusMessage } from "../../ui";
import { percent } from "../../features/teacher/resultLevel";
import { LevelTag, ResultBar } from "./ResultBar";
import "./StudentAnalysis.css";

/** The demo has one class (K-021). */
const CLASS_ID = "cls_8a";
/** Same default as the class summary, so both screens read the same way. */
const THRESHOLD = 50;

export interface StudentOption {
  student_id: string;
  name: string;
}

const title = (o: OutcomeScore) => (o.topic ? (TOPIC_LABEL[o.topic] ?? o.topic) : o.outcome);

/** Saved results of the given students, one at a time, with the class average where known. */
export function StudentAnalysis({ students }: { students: readonly StudentOption[] }) {
  const [picked, setPicked] = useState<string>();
  const studentId = picked ?? students[0]?.student_id;

  // Only for the class average marks; the chart works without them.
  const classSummary = useQuery({
    queryKey: ["class-outcomes", CLASS_ID, THRESHOLD],
    queryFn: () => oyssApi.classOutcomes(CLASS_ID, THRESHOLD),
    retry: false,
  });
  const result = useQuery({
    queryKey: ["student-outcomes", studentId],
    queryFn: () => oyssApi.studentOutcomes(studentId!),
    enabled: Boolean(studentId),
    retry: false,
  });

  if (!studentId) return null;
  const classAverage = new Map(classSummary.data?.outcomes.map((o) => [o.outcome, o.average_ratio]));

  return (
    <SectionCard
      id="student-analysis"
      title="Öğrenci analizi"
      description="Excel raporunu açmadan: kazanım kazanım sonuç ve sınıf ortalaması."
    >
      <SelectField
        label="Öğrenci"
        value={studentId}
        onChange={setPicked}
        options={students.map((s) => ({ value: s.student_id, label: s.name }))}
      />
      {result.isPending && <LoadingSkeleton label="Öğrenci sonucu yükleniyor" />}
      {result.isError && (
        <StatusMessage kind="error" onRetry={() => result.refetch()} retryDisabled={result.isFetching}>
          Öğrenci sonucu alınamadı. {result.error.message}
        </StatusMessage>
      )}
      {result.data && result.data.exams.length === 0 && (
        <StatusMessage kind="empty">Bu öğrenci için kaydedilmiş sınav sonucu yok.</StatusMessage>
      )}
      {result.data?.exams.map((exam) => (
        <ExamChart key={exam.exam_id} exam={exam} classAverage={classAverage} />
      ))}
      {result.data && result.data.exams.length > 0 && <p>{result.data.disclaimer}</p>}
    </SectionCard>
  );
}

/** One exam as a picture, so the teacher need not open the Excel report. */
export function ExamChart({
  exam,
  classAverage = new Map(),
}: {
  exam: Pick<StudentExamOutcomes, "exam" | "total_points" | "max_total" | "outcomes">;
  classAverage?: ReadonlyMap<string, number>;
}) {
  const sorted = [...exam.outcomes].sort((a, b) => a.ratio - b.ratio);
  const total = exam.max_total > 0 ? exam.total_points / exam.max_total : 0;
  const weakest = sorted[0];
  const strongest = sorted[sorted.length - 1];
  return (
    <div className="student-chart">
      <p>
        <strong>
          {exam.exam.course} · {exam.exam.exam_name}
        </strong>
      </p>
      <p className="student-chart__total">
        <span>
          {exam.total_points} / {exam.max_total}
        </span>{" "}
        puan · %{percent(total)}
      </p>
      {sorted.length > 1 && (
        <p>
          En çok desteklenmesi gereken: <strong>{title(weakest)}</strong> · En güçlü:{" "}
          <strong>{title(strongest)}</strong>
        </p>
      )}
      <ul className="student-chart__list">
        {sorted.map((o) => {
          const average = classAverage.get(o.outcome);
          return (
            <li key={o.outcome}>
              <div className="student-chart__head">
                <strong title={o.outcome}>{title(o)}</strong>
                <LevelTag ratio={o.ratio} />
              </div>
              <ResultBar ratio={o.ratio} average={average} />
              <p>
                {o.points} / {o.max_points} puan · %{percent(o.ratio)} · {o.question_count} soru
                {average !== undefined ? ` · sınıf ortalaması %${percent(average)}` : ""}
              </p>
            </li>
          );
        })}
      </ul>
      <p className="student-chart__legend">
        Çubuk öğrencinin başarısıdır{classAverage.size > 0 ? "; dikey çizgi sınıf ortalaması." : "."}
      </p>
    </div>
  );
}
