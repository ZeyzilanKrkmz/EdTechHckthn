import { AnimatePresence, motion } from "motion/react";
import type { StudentTwin } from "../../api/types";
import { Icon, type IconName } from "../Icon";
import { deriveZones, type ZoneStatus, type ZoneView } from "../../features/baros/zones";
import "./BarosMap.css";

const BADGE: Record<ZoneStatus, { icon: IconName; label: string; hint: string }> = {
  mastered: { icon: "check", label: "Tamamlandı", hint: "Bu bölge aydınlık." },
  needs_simulation: { icon: "warning", label: "Görev aktif", hint: "Simülasyonu tamamla, sis kalksın." },
  locked_foggy: { icon: "lock", label: "Kilitli, sisli", hint: "Önceki bölgeyi bitirince açılır." },
  available: { icon: "arrow", label: "Açık", hint: "Sis kalktı, yola çıkabilirsin." },
};

function Zone({ zone }: { zone: ZoneView }) {
  const badge = BADGE[zone.status];
  return (
    <li
      className={`zone zone--${zone.status}`}
      data-testid={`zone-${zone.id}`}
      data-status={zone.status}
      aria-current={zone.isCurrent ? "location" : undefined}
    >
      <h2 className="zone__name">{zone.name}</h2>
      <p className="zone__badge">
        <Icon name={badge.icon} /> {badge.label}
      </p>
      <p className="zone__hint">{badge.hint}</p>
      {zone.isCurrent && <p className="zone__here">Kiko burada</p>}
      <AnimatePresence>
        {zone.fog !== "none" && (
          <motion.div
            key="fog"
            className={`zone__fog zone__fog--${zone.fog}`}
            data-testid={`fog-${zone.id}`}
            aria-hidden="true"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            transition={{ duration: 0.6 }}
          />
        )}
      </AnimatePresence>
    </li>
  );
}

export function BarosMap({ twin }: { twin: StudentTwin }) {
  const zones = deriveZones(twin);
  return (
    <section className="baros" aria-labelledby="baros-title">
      <h1 id="baros-title">Baros Gezegeni</h1>
      <ol className="baros__zones">
        {zones.map((z) => (
          <Zone key={z.id} zone={z} />
        ))}
      </ol>
    </section>
  );
}
