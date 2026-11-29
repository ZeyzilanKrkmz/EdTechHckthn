/// <reference types="node" />
import { readFileSync, readdirSync, statSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it } from "vitest";

const tokens = readFileSync(join(process.cwd(), "src", "styles", "tokens.css"), "utf-8");

describe("Kiko Kum Atlası tokens", () => {
  it("has exactly one root token set", () => {
    expect(tokens.match(/^:root\s*\{/gm)).toHaveLength(1);
    expect(tokens).not.toMatch(/data-theme/);
  });

  it("defines the required semantic tokens", () => {
    for (const name of ([
      "--color-bg", "--color-bg-raised", "--color-surface", "--color-surface-elevated",
      "--color-border", "--color-border-strong", "--color-text", "--color-text-muted", "--color-text-subtle",
      "--color-accent", "--color-accent-strong", "--color-on-accent",
      "--color-success", "--color-warning", "--color-danger", "--color-info",
      "--space-1", "--space-2", "--space-3", "--space-4", "--space-6", "--space-8",
      "--radius-sm", "--radius-md", "--radius-lg", "--shadow-card", "--shadow-raised",
      "--motion-fast", "--motion-normal",
    ] as string[])) {
      expect(tokens, name).toMatch(new RegExp(`${name}:`));
    }
  });

  it("writes every color token in OKLCH (aliases may point to another token)", () => {
    const colorLines = tokens
      .split("\n")
      .filter((l: string) => /^\s*--(color|space-(sky|star|ink-soft)|water|graticule)[\w-]*:/.test(l));
    expect(colorLines.length).toBeGreaterThan(30);
    for (const raw of colorLines) {
      // the original hex may stay in a trailing comment; only the value itself is checked
      const line = raw.replace(/\/\*.*?\*\//g, "");
      expect(line, raw).toMatch(/oklch\(|var\(--|color-mix\(/);
      expect(line, raw).not.toMatch(/#[0-9a-fA-F]{3,8}\b|rgb\(|hsl\(/);
    }
  });

  it("has no old parallel token groups", () => {
    for (const old of ["--atlas-", "--bg:", "--panel:", "--green:", "--glass"]) {
      expect(tokens).not.toContain(old);
    }
  });

  it("has a reduced-motion rule", () => {
    expect(tokens).toMatch(/prefers-reduced-motion: reduce/);
  });
});

function walk(dir: string): string[] {
  return readdirSync(dir).flatMap((name) => {
    const full = join(dir, name);
    return statSync(full).isDirectory() ? walk(full) : [full];
  });
}

describe("no raw colors outside the token file", () => {
  const SRC = join(process.cwd(), "src");
  const files = walk(SRC).filter(
    (f) => {
      const p = f.replaceAll("\\", "/");
      return (
        /\.(css|tsx?)$/.test(p) &&
        !/(tokens\.css|\.test\.tsx?|\.d\.ts)$/.test(p) &&
        !p.includes("/mocks/") &&
        !p.includes("/types/")
      );
    },
  );

  it("scans a real set of files, css included", () => {
    expect(files.length).toBeGreaterThan(50);
    expect(files.some((f) => f.endsWith(".css") && readFileSync(f, "utf-8").includes("var(--color-"))).toBe(true);
  });

  it("components and styles use tokens, not hex colors", () => {
    const hex = /#[0-9a-fA-F]{6}(?![\w-])|#[0-9a-fA-F]{3}(?![\w-])/;
    const offenders = files.filter((f) => hex.test(readFileSync(f, "utf-8")));
    expect(offenders.map((f) => f.replace(SRC, ""))).toEqual([]);
  });
});

describe("learning-stage rules (no dashboard look)", () => {
  const SRC = join(process.cwd(), "src");
  const all = walk(SRC)
    .map((f) => f.replaceAll("\\", "/"))
    .filter((f) => /\.(css|tsx?)$/.test(f) && !/\.test\.tsx?$/.test(f) && !f.includes("/mocks/") && !f.includes("/types/"));
  const css = all.filter((f) => f.endsWith(".css"));
  const read = (f: string) => readFileSync(f, "utf-8");
  const rel = (fs: string[]) => fs.map((f) => f.replace(SRC.replaceAll("\\", "/"), ""));

  it("uses no color gradients outside planets and seals (css or svg)", () => {
    const gradient = /(linear|radial|conic)-gradient\(|<linearGradient|<radialGradient/;
    // gradients: planets and seal medals draw their own; every other gradient is a token (tokens.css) or the shared border mask (interactions.css)
    const allowed = ["PlanetArtwork.tsx", "SealMedal.tsx", "tokens.css", "interactions.css"];
    expect(rel(all.filter((f) => !allowed.some((a) => f.endsWith(a)) && gradient.test(read(f))))).toEqual([]);
  });

  it("draws no dashed borders", () => {
    const dashed = /border[\w-]*:[^;]*dashed|border-style:\s*dashed|stroke-dasharray/;
    // the galaxy map route and rings are drawn lines of a map, not borders
    const offenders = css.filter((f) => !f.endsWith("GalaxyMap.css") && !f.endsWith("SealMedal.css") && !f.endsWith("PlanetArtwork.css") && dashed.test(read(f)));
    expect(rel(offenders)).toEqual([]);
  });

  it("keeps the radius scale between 8 and 16px", () => {
    const tokens = read(join(SRC, "styles", "tokens.css"));
    const radii = [...tokens.matchAll(/--radius-(?:sm|md|lg):\s*(\d+)px/g)].map((m) => Number(m[1]));
    expect(radii).toHaveLength(3);
    for (const r of radii) {
      expect(r).toBeGreaterThanOrEqual(8);
      expect(r).toBeLessThanOrEqual(16);
    }
    const literal = css.filter((f) =>
      [...read(f).matchAll(/border-radius:\s*(\d+)px/g)].some((m) => Number(m[1]) > 16 && Number(m[1]) < 999),
    );
    expect(rel(literal)).toEqual([]);
  });

  it("has no heavy static shadows: box-shadow only on raised or focused things", () => {
    const allowed = ["TactileButton.css", "Stepper.css", "base.css", "fields.css", "ConfirmDialog.css", "ProfileMenu.css", "Sheet.css", "Toast.css", "interactions.css", "KikoPresence.css", "KikoTwin.css", "KikoWelcome.css", "SealMedal.css", "SectionCard.css", "GalaxyMap.css"];
    const offenders = css.filter(
      (f) => !allowed.some((a) => f.endsWith(a)) && /box-shadow:\s*(?!none)/.test(read(f)),
    );
    expect(rel(offenders)).toEqual([]);
  });

  it("uses no handwriting or bubble fonts", () => {
    const tokens = read(join(SRC, "styles", "tokens.css"));
    expect(tokens).not.toMatch(/Baloo|Virgil|Segoe Print|Comic/);
    expect(walk(join(SRC, "assets", "fonts")).some((f) => /baloo|virgil/i.test(f))).toBe(false);
  });
});

describe("sand atlas rules (no wireframe look)", () => {
  const SRC = join(process.cwd(), "src");
  const css = walk(SRC)
    .map((f) => f.replaceAll("\\", "/"))
    .filter((f) => f.endsWith(".css") && !f.endsWith("tokens.css"));
  const read = (f: string) => readFileSync(f, "utf-8");
  const rel = (fs: string[]) => fs.map((f) => f.replace(SRC.replaceAll("\\", "/"), ""));

  it("has no hard offset shadows (a shadow with a blur radius of 0)", () => {
    const hard = /box-shadow:\s*-?\d+px\s+\d+px\s+0(?:px)?\s/;
    expect(rel(css.filter((f) => hard.test(read(f))))).toEqual([]);
  });

  it("has no decorative corner markers or hand-drawn borders", () => {
    expect(rel(css.filter((f) => /corner-mark|corner-marker|wobbly/.test(read(f))))).toEqual([]);
  });

  it("layers canvas, shell and surface as three different sand tones", () => {
    const tokens = readFileSync(join(SRC, "styles", "tokens.css"), "utf-8");
    const lightness = (name: string) =>
      Number(tokens.split(`--color-${name}:`)[1]?.match(/oklch\(([\d.]+)/)?.[1]);
    expect(lightness("canvas")).toBeLessThan(lightness("shell"));
    expect(lightness("shell")).toBeLessThan(lightness("surface"));
    expect(lightness("surface")).toBeLessThan(lightness("surface-raised"));
  });
});
