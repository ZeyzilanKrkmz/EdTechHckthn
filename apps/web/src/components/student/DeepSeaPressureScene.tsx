import { motion, useReducedMotion } from "motion/react";
import { useId } from "react";
import type { MissionStage, MissionView } from "../../features/mission/fsm";
import {
  DENSITY,
  DEPTH_M,
  WATER_LABEL,
  compare,
  formatDensity,
  formatUnits,
  type Fill,
} from "../../features/mission/pressureModel";
import "./DeepSeaPressureScene.css";

// arrows are equal on purpose: the difference between the tanks is read from the numbers, not from the drawing
const ARROW_PX = 40;
const PX_PER_M = 40; // one scale for both tanks: both hold water 5 m high
const TOP = 96;
const WIDE = { x: 90, w: 320 };
const NARROW = { x: 500, w: 110 };
const NARROW_BOTTOM = TOP + DEPTH_M.narrow * PX_PER_M;
const WIDE_BOTTOM = TOP + DEPTH_M.wide * PX_PER_M;

const FOG_DESC = "Sahne sisle kaplı. Önce tahminini Kiko'ya anlat; sonra tanklar görünecek.";

const STAGE_DESC: Record<MissionStage, string> = {
  misconception_present: "Geniş ve dar iki tank yan yana; ikisinde de su 5 metre. Henüz ölçüm gösterilmiyor.",
  depth_probe: "İki tankta da su 5 metre yüksekliğinde. Derinlik cetveli gösteriliyor.",
  density_transfer: "Aynı derinlikte biri tatlı, biri tuzlu su dolu iki tank. Dipteki basınç okları gösteriliyor.",
  ready_to_evaluate: "Göreli basınç çubukları iki tankı karşılaştırıyor.",
  completed: "Kanıt gönderildi. Sahne sakin duruma geçti.",
};

/** Deterministic pseudo-random dots: the same scene always draws the same particles. */
function particles(count: number, x: number, w: number, top: number, bottom: number, seed: number) {
  let s = seed;
  const next = () => {
    s = (s * 1664525 + 1013904223) % 4294967296;
    return s / 4294967296;
  };
  return Array.from({ length: count }, () => ({
    cx: x + 8 + next() * (w - 16),
    cy: top + 8 + next() * (bottom - top - 16),
  }));
}

/** Water in three flat bands (shallow to deep): depth reads from the bands, no gradient is used. */
function Water({ x, y, w, h }: { x: number; y: number; w: number; h: number }) {
  const bands = [
    { cls: "scene__band-1", from: 0, to: 0.35 },
    { cls: "scene__band-2", from: 0.35, to: 0.7 },
    { cls: "scene__band-3", from: 0.7, to: 1 },
  ];
  return (
    <g aria-hidden="true">
      {bands.map((b) => (
        <rect key={b.cls} className={b.cls} x={x} y={y + h * b.from} width={w} height={Math.ceil(h * (b.to - b.from)) + 1} />
      ))}
      <rect className="scene__water-edge" x={x} y={y} width={w} height={h} />
    </g>
  );
}

function Arrows({
  show,
  x,
  bottom,
  count,
  length,
  delayBase,
  fast,
}: {
  show: boolean;
  x: number;
  bottom: number;
  count: number;
  length: number;
  delayBase: number;
  fast: boolean;
}) {
  if (!show) return null;
  return (
    <g className="scene__arrows" aria-hidden="true">
      {Array.from({ length: count }, (_, i) => {
        const y = bottom - 14 - i * 16;
        return (
          <motion.path
            key={i}
            d={`M${x - length} ${y} L${x} ${y} m-7 -5 l7 5 l-7 5`}
            initial={fast ? false : { opacity: 0, x: -10 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ duration: fast ? 0 : 0.35, delay: fast ? 0 : delayBase + i * 0.12 }}
          />
        );
      })}
    </g>
  );
}

function Submarine({ x, y }: { x: number; y: number }) {
  return (
    <g className="scene__sub" transform={`translate(${x} ${y})`} aria-hidden="true">
      <ellipse cx="0" cy="0" rx="22" ry="9" />
      <rect x="-5" y="-16" width="10" height="8" rx="2" />
      <circle cx="9" cy="0" r="2.6" className="scene__sub-window" />
    </g>
  );
}

/**
 * The experiment drawing. It has no frame of its own: the page puts it in an ExperimentStage.
 * Depth, density and relative pressure are written on the drawing, next to the things they measure.
 */
export function DeepSeaPressureScene({
  stage,
  scene,
  fill,
  fogged = false,
}: {
  stage: MissionStage;
  scene: MissionView["scene"];
  fill: Fill;
  /** Until the student's first answer: only fog and the question, no tank, no measure (guess first, then observe). */
  fogged?: boolean;
}) {
  const reduced = useReducedMotion() ?? false;
  const titleId = useId();
  const descId = useId();
  const result = compare(fill);

  const narrowDots = particles(26, NARROW.x, NARROW.w, TOP, NARROW_BOTTOM, 11);
  const wideDots = particles(26, WIDE.x, WIDE.w, TOP, WIDE_BOTTOM, 23);
  const narrowSalt = particles(fill.narrow === "salt" ? 16 : 0, NARROW.x, NARROW.w, TOP, NARROW_BOTTOM, 31);
  const wideSalt = particles(fill.wide === "salt" ? 16 : 0, WIDE.x, WIDE.w, TOP, WIDE_BOTTOM, 47);

  return (
    <div className={`scene${scene.calm ? " scene--calm" : ""}`} data-testid="deep-sea-scene" data-stage={stage} data-fogged={fogged}>
      <svg className="scene__svg" viewBox="0 0 700 450" role="img" aria-labelledby={`${titleId} ${descId}`}>
        <title id={titleId}>Derin Deniz ve basınç: geniş tank ile dar tank karşılaştırması</title>
        <desc id={descId}>{fogged ? FOG_DESC : STAGE_DESC[stage]}</desc>

        <rect className="scene__sky" x="0" y="0" width="700" height={TOP} aria-hidden="true" />
        <rect className="scene__ground" x="0" y={TOP} width="700" height={450 - TOP} aria-hidden="true" />
        <line className="scene__surface" x1="0" y1={TOP} x2="700" y2={TOP} aria-hidden="true" />

        {fogged ? (
          <g aria-hidden="true">
            <rect className="scene__fog" x="0" y={TOP} width="700" height={450 - TOP} />
            <text className="scene__question" x="350" y="270" textAnchor="middle">
              Önce senin tahminin: dipteki basınçlar sence nasıl?
            </text>
          </g>
        ) : (
          <>
        <Water x={NARROW.x} y={TOP} w={NARROW.w} h={NARROW_BOTTOM - TOP} />
        <Water x={WIDE.x} y={TOP} w={WIDE.w} h={WIDE_BOTTOM - TOP} />

        <g aria-hidden="true">
          {narrowDots.map((p, i) => (
            <circle key={`wd${i}`} className="scene__dot" cx={p.cx} cy={p.cy} r="2" />
          ))}
          {wideDots.map((p, i) => (
            <circle key={`ld${i}`} className="scene__dot" cx={p.cx} cy={p.cy} r="2" />
          ))}
          {narrowSalt.map((p, i) => (
            <circle key={`ws${i}`} className="scene__salt" cx={p.cx} cy={p.cy} r="2.6" />
          ))}
          {wideSalt.map((p, i) => (
            <circle key={`ls${i}`} className="scene__salt" cx={p.cx} cy={p.cy} r="2.6" />
          ))}
        </g>

        <Submarine x={NARROW.x + NARROW.w / 2} y={NARROW_BOTTOM - 18} />
        <Submarine x={WIDE.x + WIDE.w / 2} y={WIDE_BOTTOM - 18} />

        <text className="scene__label" x={NARROW.x + NARROW.w / 2} y={TOP - 38} textAnchor="middle">
          Dar tank
        </text>
        <text className="scene__label" x={WIDE.x + WIDE.w / 2} y={TOP - 38} textAnchor="middle">
          Geniş tank
        </text>
        <text className="scene__hint" x={NARROW.x + NARROW.w / 2} y={TOP - 14} textAnchor="middle">
          dar
        </text>
        <text className="scene__hint" x={WIDE.x + WIDE.w / 2} y={TOP - 14} textAnchor="middle">
          geniş
        </text>

        {stage === "misconception_present" && (
          <text className="scene__question" x="440" y="270" textAnchor="middle">
            Dipteki basınçlar sence nasıl?
          </text>
        )}

        {/* depth ruler: stage 1 and later */}
        {scene.showDepthMarks && (
          <g aria-hidden="true" className="scene__marks">
            <motion.path
              d={`M${NARROW.x + NARROW.w + 22} ${TOP} V${NARROW_BOTTOM} m-5 -9 l5 9 l5 -9 M${NARROW.x + NARROW.w + 16} ${TOP} h12 M${NARROW.x + NARROW.w + 16} ${NARROW_BOTTOM} h12`}
              initial={reduced ? false : { pathLength: 0 }}
              animate={{ pathLength: 1 }}
              transition={{ duration: reduced ? 0 : 0.7 }}
            />
            <text x={NARROW.x + NARROW.w + 32} y={(TOP + NARROW_BOTTOM) / 2 + 5} textAnchor="start">
              {DEPTH_M.narrow} m
            </text>
            <motion.path
              d={`M${WIDE.x - 26} ${TOP} V${WIDE_BOTTOM} m-5 -9 l5 9 l5 -9 M${WIDE.x - 32} ${TOP} h12 M${WIDE.x - 32} ${WIDE_BOTTOM} h12`}
              initial={reduced ? false : { pathLength: 0 }}
              animate={{ pathLength: 1 }}
              transition={{ duration: reduced ? 0 : 0.7, delay: reduced ? 0 : 0.2 }}
            />
            <text x={WIDE.x - 36} y={(TOP + WIDE_BOTTOM) / 2 + 5} textAnchor="end">
              {DEPTH_M.wide} m
            </text>
          </g>
        )}

        {/* pressure arrows: the narrow tank first, the wide one follows; same length for both */}
        <Arrows
          show={scene.showPressureVectors}
          x={NARROW.x + NARROW.w / 2 - 28}
          bottom={NARROW_BOTTOM}
          count={3}
          length={ARROW_PX}
          delayBase={0.3}
          fast={reduced}
        />
        <Arrows
          show={scene.showPressureVectors}
          x={WIDE.x + WIDE.w / 2 - 28}
          bottom={WIDE_BOTTOM}
          count={3}
          length={ARROW_PX}
          delayBase={1}
          fast={reduced}
        />

        {/* what fills each tank (density step), then the numbers one step later */}
        {scene.showDensity && (
          <g aria-hidden="true" className="scene__readout">
            {(
              [
                { tank: NARROW, bottom: NARROW_BOTTOM, water: fill.narrow, value: result.narrow },
                { tank: WIDE, bottom: WIDE_BOTTOM, water: fill.wide, value: result.wide },
              ] as const
            ).map(({ tank, bottom, water, value }) => (
              <g key={tank.x}>
                {scene.showNumbers && (
                  <text x={tank.x + tank.w / 2} y={bottom + 28} textAnchor="middle">
                    {formatUnits(value)} birim
                  </text>
                )}
                <text className="scene__density" x={tank.x + tank.w / 2} y={bottom + 56} textAnchor="middle">
                  {WATER_LABEL[water]} ({formatDensity(DENSITY[water])})
                </text>
              </g>
            ))}
          </g>
        )}
          </>
        )}
      </svg>
    </div>
  );
}
