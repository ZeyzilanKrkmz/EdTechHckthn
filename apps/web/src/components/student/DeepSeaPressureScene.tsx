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
  type Water,
} from "../../features/mission/pressureModel";
import "./DeepSeaPressureScene.css";

const PX_PER_M = 6; // one scale for both bodies: 50 m is five times taller than 10 m
const TOP = 96;
const WELL = { x: 110, w: 110 };
const LAKE = { x: 280, w: 320 };
const WELL_BOTTOM = TOP + DEPTH_M.well * PX_PER_M;
const LAKE_BOTTOM = TOP + DEPTH_M.lake * PX_PER_M;

const STAGE_DESC: Record<MissionStage, string> = {
  misconception_present: "Dar A Kuyusu ve geniş B Gölü yan yana. Henüz ölçüm gösterilmiyor.",
  depth_probe: "A Kuyusu 50 metre, B Gölü 10 metre derin. Dipteki basınç okları gösteriliyor.",
  density_transfer: "Su türünü değiştirerek göreli basıncın nasıl değiştiğini görebilirsin.",
  ready_to_evaluate: "Göreli basınç çubukları iki kaynağı karşılaştırıyor.",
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
  water,
}: {
  stage: MissionStage;
  scene: MissionView["scene"];
  water: Water;
}) {
  const reduced = useReducedMotion() ?? false;
  const titleId = useId();
  const descId = useId();
  const result = compare(water);
  const saltDots = water === "salt" ? 16 : 0;

  const wellDots = particles(26, WELL.x, WELL.w, TOP, WELL_BOTTOM, 11);
  const lakeDots = particles(26, LAKE.x, LAKE.w, TOP, LAKE_BOTTOM, 23);
  const wellSalt = particles(saltDots, WELL.x, WELL.w, TOP, WELL_BOTTOM, 31);
  const lakeSalt = particles(saltDots, LAKE.x, LAKE.w, TOP, LAKE_BOTTOM, 47);

  return (
    <div className={`scene${scene.calm ? " scene--calm" : ""}`} data-testid="deep-sea-scene" data-stage={stage}>
      <svg className="scene__svg" viewBox="0 0 700 450" role="img" aria-labelledby={`${titleId} ${descId}`}>
        <title id={titleId}>Derin Deniz ve basınç: A Kuyusu ile B Gölü karşılaştırması</title>
        <desc id={descId}>{STAGE_DESC[stage]}</desc>

        <rect className="scene__sky" x="0" y="0" width="700" height={TOP} aria-hidden="true" />
        <rect className="scene__ground" x="0" y={TOP} width="700" height={450 - TOP} aria-hidden="true" />
        <line className="scene__surface" x1="0" y1={TOP} x2="700" y2={TOP} aria-hidden="true" />

        <Water x={WELL.x} y={TOP} w={WELL.w} h={WELL_BOTTOM - TOP} />
        <Water x={LAKE.x} y={TOP} w={LAKE.w} h={LAKE_BOTTOM - TOP} />

        <g aria-hidden="true">
          {wellDots.map((p, i) => (
            <circle key={`wd${i}`} className="scene__dot" cx={p.cx} cy={p.cy} r="2" />
          ))}
          {lakeDots.map((p, i) => (
            <circle key={`ld${i}`} className="scene__dot" cx={p.cx} cy={p.cy} r="2" />
          ))}
          {wellSalt.map((p, i) => (
            <circle key={`ws${i}`} className="scene__salt" cx={p.cx} cy={p.cy} r="2.6" />
          ))}
          {lakeSalt.map((p, i) => (
            <circle key={`ls${i}`} className="scene__salt" cx={p.cx} cy={p.cy} r="2.6" />
          ))}
        </g>

        <Submarine x={WELL.x + WELL.w / 2} y={WELL_BOTTOM - 18} />
        <Submarine x={LAKE.x + LAKE.w / 2} y={LAKE_BOTTOM - 18} />

        <text className="scene__label" x={WELL.x + WELL.w / 2} y={TOP - 38} textAnchor="middle">
          A Kuyusu
        </text>
        <text className="scene__label" x={LAKE.x + LAKE.w / 2} y={TOP - 38} textAnchor="middle">
          B Gölü
        </text>
        <text className="scene__hint" x={WELL.x + WELL.w / 2} y={TOP - 14} textAnchor="middle">
          dar
        </text>
        <text className="scene__hint" x={LAKE.x + LAKE.w / 2} y={TOP - 14} textAnchor="middle">
          geniş, daha fazla su
        </text>

        {stage === "misconception_present" && (
          <text className="scene__question" x="440" y="270" textAnchor="middle">
            Sence hangisi daha riskli?
          </text>
        )}

        {/* depth ruler: stage 1 and later */}
        {scene.showDepthMarks && (
          <g aria-hidden="true" className="scene__marks">
            <motion.path
              d={`M${WELL.x - 26} ${TOP} V${WELL_BOTTOM} m-5 -9 l5 9 l5 -9 M${WELL.x - 32} ${TOP} h12 M${WELL.x - 32} ${WELL_BOTTOM} h12`}
              initial={reduced ? false : { pathLength: 0 }}
              animate={{ pathLength: 1 }}
              transition={{ duration: reduced ? 0 : 0.7 }}
            />
            <text x={WELL.x - 36} y={(TOP + WELL_BOTTOM) / 2} textAnchor="end">
              {DEPTH_M.well} m
            </text>
            <motion.path
              d={`M${LAKE.x + LAKE.w + 22} ${TOP} V${LAKE_BOTTOM} m-5 -9 l5 9 l5 -9 M${LAKE.x + LAKE.w + 16} ${TOP} h12 M${LAKE.x + LAKE.w + 16} ${LAKE_BOTTOM} h12`}
              initial={reduced ? false : { pathLength: 0 }}
              animate={{ pathLength: 1 }}
              transition={{ duration: reduced ? 0 : 0.7, delay: reduced ? 0 : 0.2 }}
            />
            <text x={LAKE.x + LAKE.w + 32} y={(TOP + LAKE_BOTTOM) / 2 + 5} textAnchor="start">
              {DEPTH_M.lake} m
            </text>
          </g>
        )}

        {/* pressure arrows: A is staggered first, B follows; length follows the relative pressure */}
        <Arrows
          show={scene.showPressureVectors}
          x={WELL.x + WELL.w / 2 - 28}
          bottom={WELL_BOTTOM}
          count={5}
          length={Math.min(44, result.well * 0.8)}
          delayBase={0.3}
          fast={reduced}
        />
        <Arrows
          show={scene.showPressureVectors}
          x={LAKE.x + LAKE.w / 2 - 28}
          bottom={LAKE_BOTTOM}
          count={2}
          length={Math.max(8, result.lake * 0.8)}
          delayBase={1}
          fast={reduced}
        />

        {/* values written on the drawing, next to what they measure */}
        {scene.showDensityControl && (
          <g aria-hidden="true" className="scene__readout">
            <text x={WELL.x + WELL.w / 2} y={WELL_BOTTOM + 28} textAnchor="middle">
              {formatUnits(result.well)} birim
            </text>
            <text x={LAKE.x + LAKE.w / 2} y={LAKE_BOTTOM + 28} textAnchor="middle">
              {formatUnits(result.lake)} birim
            </text>
            <text className="scene__density" x={LAKE.x + LAKE.w / 2} y={LAKE_BOTTOM + 56} textAnchor="middle">
              Yoğunluk: {WATER_LABEL[water].toLowerCase()} ({formatDensity(DENSITY[water])})
            </text>
          </g>
        )}
      </svg>
    </div>
  );
}
