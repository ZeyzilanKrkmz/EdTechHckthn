import { StatusMessage } from "../../ui";

/** Always shown above AI output: the AI suggests, the teacher decides. */
export function AiNotice() {
  return (
    <div data-testid="ai-notice">
      <StatusMessage kind="info">
        <p>
          Bu panelde yapay zekâ çıkarımları yalnızca öneridir, kesin karar değildir. Son karar
          öğretmene aittir. Tek bir kanıt yeterlilik anlamına gelmez.
        </p>
      </StatusMessage>
    </div>
  );
}
