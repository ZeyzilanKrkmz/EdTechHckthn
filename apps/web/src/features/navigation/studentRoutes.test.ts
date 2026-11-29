import { describe, expect, it } from "vitest";
import { STUDENT_NAV } from "./studentNav";
import { guidePath, planetPath, resolveStudentRoute } from "./studentRoutes";

describe("resolveStudentRoute", () => {
  it("maps the sidebar tabs to their pages", () => {
    expect(resolveStudentRoute("/ogrenci/evren").page).toEqual({ kind: "universe" });
    expect(resolveStudentRoute("/ogrenci/gorevlerim").page).toEqual({ kind: "mission" });
    expect(resolveStudentRoute("/ogrenci/koleksiyonum").page).toEqual({ kind: "collection" });
    expect(resolveStudentRoute("/ogrenci/oneriler").page).toEqual({ kind: "recommended" });
  });

  it("opens a playable planet and its guided path, keeping Evren highlighted", () => {
    expect(resolveStudentRoute(planetPath("baros"))).toEqual({
      page: { kind: "planet", planetId: "baros" },
      navPath: "/ogrenci/evren",
    });
    expect(resolveStudentRoute(guidePath("baros")).page).toEqual({ kind: "guide", planetId: "baros" });
  });

  it("sends locked preview planets and unknown planets back to the universe", () => {
    expect(resolveStudentRoute(planetPath("kimara")).page).toEqual({ kind: "universe" });
    expect(resolveStudentRoute(planetPath("yok")).page).toEqual({ kind: "universe" });
  });

  it("opens the profile page without highlighting a sidebar tab", () => {
    expect(resolveStudentRoute("/ogrenci/profil")).toEqual({ page: { kind: "profile" }, navPath: "/ogrenci/profil" });
  });

  it("falls back to home for unknown paths", () => {
    expect(resolveStudentRoute("/ogrenci/yok").page).toEqual({ kind: "home" });
    expect(resolveStudentRoute("").page).toEqual({ kind: "home" });
  });

  it("every sidebar item resolves to a nav path that exists", () => {
    for (const item of STUDENT_NAV) {
      expect(STUDENT_NAV.some((n) => n.path === resolveStudentRoute(item.path).navPath)).toBe(true);
    }
  });
});
