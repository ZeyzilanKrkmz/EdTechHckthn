import { useEffect, useRef, useState, type CSSProperties, type KeyboardEvent } from "react";
import { ROUTES, planetPath } from "../../features/navigation/studentRoutes";
import type { PlanetView } from "../../features/universe/state";
import { Icon, Tag, useMediaQuery, type IconName, type TagTone } from "../../ui";
import kikoImage from "../../assets/mascot/kiko.jpeg";
import { PlanetArtwork, PlanetShapes, type PlanetBadge } from "./PlanetArtwork";
import { catalogPlanet } from "./planetCatalog";
import { KikoTwin } from "./KikoTwin";
import { SealBadge } from "./universe/SealBadge";
import { TactileButton } from "./TactileButton";
import "./GalaxyMap.css";

const W = 960;
const H = 330;
const NODE = 76;

/** Fixed star positions: the same sky every time (no random layout shift). */
const STARS = Array.from({ length: 46 }, (_, i) => ({
  x: (i * 211 + 37) % W,
  y: (i * 97 + 19) % H,
  r: i % 5 === 0 ? 1.8 : 1.1,
}));

/** Node centers on one winding route. The route is symbolic: order matters, distances do not. */
function positions(count: number): { x: number; y: number }[] {
  const ys = [190, 110, 200, 100, 195, 115, 185];
  return Array.from({ length: count }, (_, i) => ({
    x: 80 + (i * (W - 160)) / (count - 1),
    y: ys[i % ys.length],
  }));
}

function routePath(points: readonly { x: number; y: number }[]): string {
  return points
    .map((p, i) => {
      if (i === 0) return `M${p.x} ${p.y}`;
      const prev = points[i - 1];
      const mid = (prev.x + p.x) / 2;
      return `C${mid} ${prev.y} ${mid} ${p.y} ${p.x} ${p.y}`;
    })
    .join(" ");
}

const STATUS: Record<PlanetView["status"], { tone: TagTone; icon: IconName; label: string }> = {
  current: { tone: "warning", icon: "lock", label: "Kapı kilitli · aktif rota" },
  cleared: { tone: "success", icon: "check", label: "Kapı açık" },
  next: { tone: "info", icon: "arrow", label: "Yolu açıldı · yakında" },
  locked: { tone: "neutral", icon: "lock", label: "Kilitli · yakında" },
};

/** The short state written under the planet in the drawing. */
function nodeState(view: PlanetView, kikoAt: string): string {
  if (view.def.id === kikoAt && view.status === "current") return "Aktif rota";
  if (view.status === "locked") return "Kilitli";
  return STATUS[view.status].label.split(" · ")[0];
}

/** Starts with the visible text (name + state) so the accessible name contains it, then adds the unit. */
function nodeLabel(view: PlanetView, kikoAt: string): string {
  return `${view.def.name} ${nodeState(view, kikoAt)}. ${view.def.unit}, ${STATUS[view.status].label}`;
}

/** Lock for locked planets, check for cleared ones; nothing for open routes. */
function badgeOf(status: PlanetView["status"]): PlanetBadge {
  return status === "locked" ? "lock" : status === "cleared" ? "check" : "none";
}

/** Phones get a vertical route: one planet per row, no sideways scrolling at all. */
function VerticalRoute({
  views,
  kikoAt,
  selectedId,
  onSelect,
}: {
  views: readonly PlanetView[];
  kikoAt: string;
  selectedId: string;
  onSelect: (id: string) => void;
}) {
  return (
    <ol className="vroute" aria-label="Yedi gezegenli rota">
      {views.map((v) => {
        const info = catalogPlanet(v.def.id);
        const vars = info
          ? ({
              "--p-base": info.style.base,
              "--p-light": info.style.light,
              "--p-dark": info.style.dark,
              "--p-glow": info.style.glow,
            } as CSSProperties)
          : undefined;
        const isSelected = v.def.id === selectedId;
        return (
          <li key={v.def.id} className={`vroute__item vroute__item--${v.status}`}>
            <button
              type="button"
              className="vroute__btn"
              style={vars}
              data-testid={`gnode-${v.def.id}`}
              data-status={v.status}
              aria-pressed={isSelected}
              onClick={() => onSelect(v.def.id)}
            >
              <PlanetArtwork
                id={v.def.id}
                locked={v.status === "locked"}
                badge={badgeOf(v.status)}
                active={v.status === "current"}
                size={56}
              />
              <span className="vroute__text">
                <span className="vroute__name">{v.def.name}</span>
                <span className="vroute__state">{nodeState(v, kikoAt)}</span>
                <span className="sr-only">
                  {v.def.unit}, {STATUS[v.status].label}
                </span>
              </span>
              {v.def.id === kikoAt && <img className="vroute__kiko" src={kikoImage} alt="" width={28} height={28} />}
            </button>
          </li>
        );
      })}
    </ol>
  );
}

function PlanetInfo({ view, kikoHere }: { view: PlanetView; kikoHere: boolean }) {
  const info = catalogPlanet(view.def.id);
  const status = STATUS[view.status];
  return (
    <div
      className={view.status === "current" ? "galaxy__info fx-soft fx-border" : "galaxy__info fx-soft"}
      data-testid="galaxy-info" data-planet={view.def.id}>
      <div className="galaxy__col">
        <h2 className="galaxy__info-name">{view.def.name}</h2>
        <p className="galaxy__status">
          <Tag tone={status.tone} icon={status.icon}>
            {status.label}
          </Tag>
        </p>
        {view.seal !== "none" && <SealBadge seal={view.seal} />}
        {kikoHere && <p className="galaxy__here">Kiko burada</p>}
      </div>
      <dl className="galaxy__facts galaxy__col">
        <div>
          <dt>Alan (ünite)</dt>
          <dd>{view.def.unit}</dd>
        </div>
        <div>
          <dt>İmza hareketi</dt>
          <dd>{info?.signature}</dd>
        </div>
      </dl>
      <div className="galaxy__col">
        <p className="galaxy__desc">{info?.description}</p>
        {view.def.playable ? (
          <div className="galaxy__actions">
            <TactileButton href={`#${ROUTES.mission}`} icon="arrow">
              Rotaya gir
            </TactileButton>
            <TactileButton href={`#${planetPath(view.def.id)}`} variant="secondary" icon="planet">
              Rotayı incele
            </TactileButton>
          </div>
        ) : (
          <p className="galaxy__locked">
            <Icon name="lock" /> Kilitli: önceki gezegenin kapısı açılınca rotası görünür. Şimdilik yalnızca
            Baros'u ziyaret edebilirsin.
          </p>
        )}
      </div>
    </div>
  );
}

export function GalaxyMap({ views, kikoAt, greeting }: { views: readonly PlanetView[]; kikoAt: string; greeting?: string }) {
  const [selectedId, setSelectedId] = useState(views[0]?.def.id ?? "baros");
  const phone = useMediaQuery("(max-width: 640px)");

  // A planet opening while the student watches: Kiko cheers for a moment.
  const openCount = views.filter((v) => v.status !== "locked").length;
  const previousOpen = useRef(openCount);
  const [cheer, setCheer] = useState(false);
  useEffect(() => {
    if (openCount > previousOpen.current) {
      setCheer(true);
      const t = window.setTimeout(() => setCheer(false), 3400);
      previousOpen.current = openCount;
      return () => window.clearTimeout(t);
    }
    previousOpen.current = openCount;
  }, [openCount]);
  const points = positions(views.length);
  const selected = views.find((v) => v.def.id === selectedId) ?? views[0];
  const kikoIndex = views.findIndex((v) => v.def.id === kikoAt);

  const onKey = (e: KeyboardEvent, id: string) => {
    if (e.key === "Enter" || e.key === " ") {
      e.preventDefault();
      setSelectedId(id);
    }
  };

  return (
    <section className="galaxy" aria-labelledby="galaxy-title">
      <h2 id="galaxy-title" className="sr-only">
        Galaksi haritası
      </h2>
      {phone ? (
        <div className="galaxy__vertical">
          <VerticalRoute views={views} kikoAt={kikoAt} selectedId={selectedId} onSelect={setSelectedId} />
        </div>
      ) : (
      <div className="galaxy__scroll" tabIndex={0} role="region" aria-label="Galaksi haritası, yatay kaydırılabilir">
        <div className="galaxy__stage">
        {kikoIndex >= 0 && (
          <KikoTwin
            left={(points[kikoIndex].x / W) * 100}
            top={((points[kikoIndex].y - NODE / 2 - 30) / H) * 100}
            planetName={views[kikoIndex].def.name}
            greeting={greeting}
            celebrate={cheer}
            onPoint={() => setSelectedId(views[kikoIndex].def.id)}
          />
        )}
        <svg className="galaxy__svg" viewBox={`0 0 ${W} ${H}`} role="group" aria-label="Yedi gezegenli rota">
          <title>Kiko Evreni rota haritası</title>
          <desc>
            Baros, Kimara, Mekano, Enerya, Voltara, Klimya ve Genya gezegenleri tek bir rota çizgisiyle
            bağlıdır. Baros aktif rotadır, diğerleri kilitlidir.
          </desc>
          <g aria-hidden="true" className="galaxy__stars">
            {STARS.map((s, i) => (
              <circle key={i} cx={s.x} cy={s.y} r={s.r} />
            ))}
          </g>
          <path className="galaxy__route" d={routePath(points)} aria-hidden="true" />
          <path
            className="galaxy__route galaxy__route--active"
            d={routePath(points.slice(0, 2))}
            aria-hidden="true"
          />
          {views.map((v, i) => {
            const p = points[i];
            const info = catalogPlanet(v.def.id);
            const locked = v.status === "locked";
            const isSelected = v.def.id === selectedId;
            const vars = info
              ? ({
                  "--p-base": info.style.base,
                  "--p-light": info.style.light,
                  "--p-dark": info.style.dark,
                  "--p-glow": info.style.glow,
                } as CSSProperties)
              : undefined;
            return (
              <g
                key={v.def.id}
                className={`gnode gnode--${v.status}${isSelected ? " gnode--selected" : ""}`}
                data-testid={`gnode-${v.def.id}`}
                data-status={v.status}
                role="button"
                tabIndex={0}
                aria-pressed={isSelected}
                onClick={() => setSelectedId(v.def.id)}
                onFocus={() => setSelectedId(v.def.id)}
                onKeyDown={(e) => onKey(e, v.def.id)}
              >
                <title>{nodeLabel(v, kikoAt)}</title>
                {/* invisible hit area: planet + labels, so the whole node is easy to click or tap */}
                <rect
                  className="gnode__hit"
                  x={p.x - 62}
                  y={p.y - NODE / 2 - 14}
                  width={124}
                  height={NODE + 84}
                  rx={16}
                />
                <circle className="gnode__halo" cx={p.x} cy={p.y} r={NODE / 2 + 12} />
                <g style={vars} transform={`translate(${p.x - NODE / 2} ${p.y - NODE / 2}) scale(${NODE / 120})`}>
                  <PlanetShapes id={v.def.id} locked={locked} badge={badgeOf(v.status)} active={v.status === "current"} />
                </g>
                <text className="gnode__name" x={p.x} y={p.y + NODE / 2 + 34} textAnchor="middle">
                  {v.def.name}
                </text>
                <text className="gnode__state" x={p.x} y={p.y + NODE / 2 + 54} textAnchor="middle">
                  {nodeState(v, kikoAt)}
                </text>
              </g>
            );
          })}
        </svg>
        </div>
      </div>
      )}
      <div aria-live="polite">{selected && <PlanetInfo view={selected} kikoHere={selected.def.id === kikoAt} />}</div>
    </section>
  );
}
