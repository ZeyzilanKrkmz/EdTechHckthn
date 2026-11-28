import type { Seal } from "../../../features/universe/state";
import { Icon } from "../../../ui";
import { SealMedal } from "./SealMedal";
import "./SealBadge.css";

const TEXT: Record<Seal, string> = {
  none: "Mühür yok",
  silver: "Gümüş mühür",
  gold: "Altın mühür",
};

const HINT: Record<Seal, string> = {
  none: "Kapı henüz kapalı.",
  silver: "Rehberle açtın.",
  gold: "Kendi başına açtın.",
};

const HOW: Record<Seal, string> = {
  none: "Kapıyı açınca mührün burada görünür.",
  silver: "Rehberle açıldı: Kiko ile içeriği tamamladın.",
  gold: "Bağımsız tamamlandı: simülasyonu kendi başına çözdün.",
};

const RULE: Record<Seal, string> = {
  none: "Açma koşulu: rehber anahtarı veya kanıt anahtarı.",
  silver: "Kazanım: rehber anahtarı.",
  gold: "Kazanım: kanıt anahtarı (bağımsız puanını artırır).",
};

/** How the door was opened. Text is always shown: color alone never says it. */
export function SealBadge({ seal, showHint = false }: { seal: Seal; showHint?: boolean }) {
  return (
    <span className={`seal seal--${seal}`} data-testid="seal" data-seal={seal}>
      <SealMedal seal={seal} size={32} />
      <span>
        {TEXT[seal]}
        {showHint && <span className="seal__hint"> · {HINT[seal]}</span>}
      </span>
    </span>
  );
}

/** The seal as its own achievement card: medal, name, how it was earned and the rule that opens it. */
export function SealCard({
  seal,
  heading,
  testId,
  legend = false,
}: {
  seal: Seal;
  heading?: string;
  testId?: string;
  /** Explains how a seal is earned (not a claim that it is earned). */
  legend?: boolean;
}) {
  return (
    <div className={`seal-card seal-card--${seal} fx-soft ${seal === "gold" ? "fx-tone-gold" : seal === "none" ? "fx-tone-locked" : ""}`} data-testid={testId} data-seal={seal}>
      <SealMedal seal={seal} size={64} />
      <div>
        {heading && <p className="seal-card__rule">{heading}</p>}
        <h3 className="seal-card__title">{TEXT[seal]}</h3>
        <p className="seal-card__how">{HOW[seal]}</p>
        <p className="seal-card__rule">{RULE[seal]}</p>
        <span className="seal-card__state">
          <Icon name={legend ? "info" : seal === "none" ? "lock" : "check"} />
          {legend ? (seal === "silver" ? "Rehberle kazanılır" : "Bağımsız kazanılır") : seal === "none" ? "Kilitli" : "Kazanıldı"}
        </span>
      </div>
    </div>
  );
}
