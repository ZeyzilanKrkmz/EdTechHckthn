/**
 * Sentence starters for the answer box. They only fill the text area:
 * the student finishes the sentence and sends it. Kiko never receives a ready-made answer.
 */
export const SENTENCE_STARTERS: readonly string[] = [
  "Bence ... çünkü ...",
];

export const STARTERS_NOTE =
  "Başlatıcılar yalnızca metin alanını doldurur; yanıt sen göndermeden paylaşılmaz.";

/**
 * K-026 b: starters that carry content ("Bence toplam su miktarından çok ...") are not free. They are
 * an explicit help the student asks for, and a message sent with them makes the task "assisted".
 */
export const HELP_STARTERS: readonly string[] = [
  "Bence toplam su miktarından çok ...",
  "Suyun yoğunluğu arttığında basınç ...",
];

export const HELP_LABEL = "Cümle başlatıcı iste";
export const HELP_NOTE = "Bu yardımı kullanırsan görev destekli sayılır.";

/**
 * The help needs the backend to accept a one-way downgrade (independent to assisted) on a chat message;
 * until it does, asking for it would end in a 409. Off by default: set VITE_STARTER_HELP=true to enable.
 */
export function starterHelpEnabled(): boolean {
  return import.meta.env.VITE_STARTER_HELP === "true";
}
