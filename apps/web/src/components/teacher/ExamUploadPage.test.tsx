import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { oyssApi } from "../../api/oyss";
import type { ExamPreviewResponse, ExamPreviewRow } from "../../api/types";
import { checkExamFiles, MAX_FILE_BYTES } from "../../features/teacher/examFiles";
import { ExamUploadPage } from "./ExamUploadPage";

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
});

const xlsx = (name: string) => new File(["PK"], name);
const row = (name: string, patch: Partial<ExamPreviewRow> = {}): ExamPreviewRow => ({
  file_name: `${name}.xlsx`,
  sha256: name.charAt(0).toLowerCase().repeat(64),
  status: "ready",
  full_name: name,
  ...patch,
});
const previewOf = (rows: ExamPreviewRow[]): ExamPreviewResponse => ({
  class_id: "cls_8a",
  rows,
  ready_count: rows.filter((r) => r.status === "ready").length,
});

function renderPage() {
  const client = new QueryClient({ defaultOptions: { mutations: { retry: false } } });
  render(
    <QueryClientProvider client={client}>
      <ExamUploadPage />
    </QueryClientProvider>,
  );
}

function pick(...files: File[]) {
  fireEvent.change(screen.getByLabelText(/OYS öğrenci raporları/), { target: { files } });
}

const button = (name: RegExp) => screen.getByRole("button", { name }) as HTMLButtonElement;

describe("checkExamFiles", () => {
  it("rejects other types, empty and oversized files, and too many files", () => {
    const big = new File([new Uint8Array(MAX_FILE_BYTES + 1)], "big.xlsx");
    const result = checkExamFiles([xlsx("ok.XLSX"), xlsx("a.csv"), new File([], "bos.xlsx"), big]);
    expect(result.accepted.map((f) => f.name)).toEqual(["ok.XLSX"]);
    expect(result.problems).toHaveLength(3);
    expect(checkExamFiles(Array.from({ length: 61 }, (_, i) => xlsx(`${i}.xlsx`))).accepted).toEqual([]);
  });
});

describe("ExamUploadPage", () => {
  it("explains a non-Excel file and keeps preview disabled", () => {
    renderPage();
    expect(button(/Önizle/).disabled).toBe(true);
    pick(xlsx("notlar.pdf"));
    expect(screen.getByRole("alert").textContent).toContain("Yalnızca Excel (.xlsx) yükleyebilirsiniz");
    expect(button(/Önizle/).disabled).toBe(true);
  });

  it("confirms only ready rows that were not removed, with their hashes in order", async () => {
    vi.spyOn(oyssApi, "preview").mockResolvedValue(
      previewOf([
        row("Ali"),
        row("Banu", { status: "unmatched", message: "Bu ad sınıfta yok; dosya atlanacak." }),
        row("Can"),
        row("Defne"),
      ]),
    );
    const confirm = vi.spyOn(oyssApi, "confirm").mockResolvedValue({
      class_id: "cls_8a",
      saved_count: 2,
      rows: [
        { file_name: "Ali.xlsx", status: "saved" },
        { file_name: "Defne.xlsx", status: "saved" },
      ],
    });
    renderPage();
    const files = ["Ali", "Banu", "Can", "Defne"].map((n) => xlsx(`${n}.xlsx`));
    pick(...files);
    fireEvent.click(button(/Önizle/));
    await screen.findByText("Bu ad sınıfta yok; dosya atlanacak.");

    fireEvent.click(button(/Can: listeden çıkar/));
    fireEvent.click(button(/Onayla ve kaydet \(2\)/));

    await screen.findByText(/2 sonuç kaydedildi/);
    expect(confirm).toHaveBeenCalledWith("cls_8a", [
      { file: files[0], sha256: "a".repeat(64) },
      { file: files[3], sha256: "d".repeat(64) },
    ]);
  });

  it("sends one request on repeated clicks and shows no success before the server answers", async () => {
    vi.spyOn(oyssApi, "preview").mockResolvedValue(previewOf([row("Ali")]));
    const confirm = vi.spyOn(oyssApi, "confirm").mockReturnValue(new Promise(() => {}));
    renderPage();
    pick(xlsx("Ali.xlsx"));
    fireEvent.click(button(/Önizle/));
    const save = await screen.findByRole("button", { name: /Onayla ve kaydet/ });
    fireEvent.click(save);
    await waitFor(() => expect(save.getAttribute("aria-busy")).toBe("true"));
    fireEvent.click(save);
    expect(confirm).toHaveBeenCalledTimes(1);
    expect(screen.queryByText(/sonuç kaydedildi/)).toBeNull();
  });

  it("has nothing to save when every file was already imported", async () => {
    vi.spyOn(oyssApi, "preview").mockResolvedValue(
      previewOf([
        row("Ali", { status: "already_imported", message: "Bu dosya daha önce yüklendi, yeni sonuç eklenmedi." }),
      ]),
    );
    renderPage();
    pick(xlsx("Ali.xlsx"));
    fireEvent.click(button(/Önizle/));
    await screen.findByText(/dosya daha önce yüklendi/);
    expect(button(/Onayla ve kaydet \(0\)/).disabled).toBe(true);
  });

  it("shows the server message, keeps the files and can retry", async () => {
    const fetchMock = vi
      .fn()
      .mockResolvedValueOnce(
        new Response(JSON.stringify({ error: { code: "not_found", message: "Sınıf bulunamadı.", request_id: "r" } }), {
          status: 404,
        }),
      )
      .mockResolvedValueOnce(new Response(JSON.stringify(previewOf([row("Ali")])), { status: 200 }));
    vi.stubGlobal("fetch", fetchMock);
    renderPage();
    pick(xlsx("Ali.xlsx"));
    fireEvent.click(button(/Önizle/));
    expect((await screen.findByRole("alert")).textContent).toContain("Sınıf bulunamadı.");
    expect(screen.getByText("1 dosya seçildi.")).toBeTruthy();

    fireEvent.click(button(/Tekrar dene/));
    await screen.findByRole("button", { name: /Onayla ve kaydet \(1\)/ });
    const body = fetchMock.mock.calls[1][1].body as FormData;
    expect(body.get("class_id")).toBe("cls_8a");
    expect(body.getAll("files")).toHaveLength(1);
  });
});
