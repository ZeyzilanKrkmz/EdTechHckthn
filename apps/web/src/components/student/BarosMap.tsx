import { AnimatePresence, motion } from "motion/react";
import type { StudentTwin } from "../../api/types";
import { deriveZones, type ZoneStatus, type ZoneView } from "../../features/baros/zones";
import { Tag, type IconName, type TagTone } from "../../ui";
import { KikoToken } from "./KikoToken";
import "./BarosMap.css";

const BADGE: Record<ZoneStatus, { icon: IconName; tone: TagTone; label: string; hint: string }> = {
  mastered: { icon: "check", tone: "success", label: "Tamamlandı", hint: "Bu bölge aydınlık." },
  needs_simulation: {
    icon: "warning",
    tone: "warning",
    label: "Görev aktif",
    hint: "Simülasyonu tamamla, sis kalksın.",
  },
  locked_foggy: {
    icon: "lock",
    tone: "neutral",
    label: "Kilitli, sisli",
    hint: "Önceki bölgeyi bitirince açılır.",
  },
  available: { icon: "arrow", tone: "info", label: "Açık", hint: "Sis kalktı, yola çıkabilirsin." },
};

function ZoneFog({ zone }: { zone: ZoneView }) {
  return (
    <AnimatePresence>
      {zone.fog !== "none" && (
        <motion.div
          key="fog"
          className={`zone-fog zone-fog--${zone.fog}`}
          data-testid={`fog-${zone.id}`}
          aria-hidden="true"
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0 }}
          transition={{ duration: 0.6 }}
        />
      )}
    </AnimatePresence>
  );
}

/** One stop on the journey. Everything it shows comes from the derived ZoneView. */
function ZoneStation({ zone, index }: { zone: ZoneView; index: number }) {
  const badge = BADGE[zone.status];
  return (
    <li
      className="station"
      data-testid={`zone-${zone.id}`}
      data-status={zone.status}
      aria-current={zone.isCurrent ? "location" : undefined}
    >
      <div className={`station__card station__card--${zone.status}`}>
        <span className="station__number" aria-hidden="true">
          {index + 1}
        </span>
        <h2 className="station__name">{zone.name}</h2>
        <Tag tone={badge.tone} icon={badge.icon}>
          {badge.label}
        </Tag>
        <p className="station__hint">{badge.hint}</p>
        {zone.isCurrent && (
          <p className="station__here">
            <KikoToken size={28} /> Kiko burada
          </p>
        )}
        <ZoneFog zone={zone} />
      </div>
    </li>
  );
}

export function BarosMap({ twin }: { twin: StudentTwin }) {
  const zones = deriveZones(twin);
  return (
    <ol className="journey" aria-label="Baros Gezegeni yolculuk haritası">
      {zones.map((z, i) => (
        <ZoneStation key={z.id} zone={z} index={i} />
      ))}
    </ol>
  );
}
