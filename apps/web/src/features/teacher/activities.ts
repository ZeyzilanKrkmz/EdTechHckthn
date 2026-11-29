// Ready-made activity ideas for the class page. The links are the verified entries of
// data/seeds/content_twins.json (plus the Kahoot and Wooclap home pages); all of them answered
// on LINKS_CHECKED_ON. The quiz questions are fixed texts the teacher can paste into a tool.
import type { Topic } from "../../api/types";

export const LINKS_CHECKED_ON = "29.11.2026";

export interface ActivityLink {
  label: string;
  href: string;
}

export interface Question {
  question: string;
  answer: string;
}

export const TOPIC_LINKS: Record<Topic, readonly ActivityLink[]> = {
  sivi_basinci: [
    { label: "PhET: Basınç Altında simülasyonu", href: "https://phet.colorado.edu/sims/html/under-pressure/latest/under-pressure_all.html?locale=tr" },
    { label: "YouTube: Sıvı basıncı ve yoğunluk deneyi", href: "https://www.youtube.com/watch?v=lBCXHK98Pro" },
    { label: "Wordwall: Basınç testi", href: "https://wordwall.net/tr/resource/9062771/8s%C4%B1n%C4%B1f-fen-basin%C3%A7-" },
  ],
  kati_basinci: [
    { label: "TÜBİTAK Bilim Genç: Biraz kayak biraz fizik", href: "https://bilimgenc.tubitak.gov.tr/makale/biraz-kayak-biraz-fizik-i" },
    { label: "Bilim Şenliği: Katı basıncı öğrenci projesi", href: "https://www.bilimsenligi.com/kati-basinci-ogrenci-projesi.html" },
    { label: "Wordwall: Katı basıncı etkinlikleri", href: "https://wordwall.net/tr-tr/community/kat%C4%B1-bas%C4%B1nc%C4%B1" },
  ],
  gaz_basinci: [
    { label: "TÜBİTAK Bilim Genç: Fıskiye yapalım", href: "https://bilimgenc.tubitak.gov.tr/makale/fiskiye-yapalim" },
    { label: "TÜBİTAK Bilim Genç: Açık hava basıncının etkileri", href: "https://bilimgenc.tubitak.gov.tr/makale/acik-hava-basincinin-etkilerini-gozlemleyelim" },
    { label: "Wordwall: Gaz basıncı etkinlikleri", href: "https://wordwall.net/tr-tr/community/gaz-bas%C4%B1nc%C4%B1" },
  ],
};

export const QUIZ_TOOLS: readonly ActivityLink[] = [
  { label: "Kahoot", href: "https://kahoot.com/" },
  { label: "Wooclap", href: "https://www.wooclap.com/tr/" },
];

export const TOPIC_QUESTIONS: Record<Topic, readonly Question[]> = {
  sivi_basinci: [
    { question: "Aynı sıvıda derinlik artarsa dipteki sıvı basıncı nasıl değişir?", answer: "Artar." },
    { question: "Aynı sıvıdan, aynı yükseklikte doldurulmuş dar ve geniş kabın taban basınçları nasıldır?", answer: "Eşittir." },
  ],
  kati_basinci: [
    { question: "Ağırlık aynı kalıp temas yüzeyi küçülürse katı basıncı nasıl değişir?", answer: "Artar." },
    { question: "Kar ayakkabısının geniş olması karda batmayı neden azaltır?", answer: "Temas yüzeyi büyür, basınç azalır." },
  ],
  gaz_basinci: [
    { question: "Yükseklere çıkıldıkça açık hava basıncı nasıl değişir?", answer: "Azalır." },
    { question: "Pipetle içerken sıvıyı pipetin içine iten nedir?", answer: "Açık hava basıncı." },
  ],
};
