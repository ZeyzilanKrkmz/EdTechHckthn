// Client-side file checks. They only spare a round trip: the server validates every file again.
export const MAX_FILES = 60;
export const MAX_FILE_BYTES = 2 * 1024 * 1024;

export interface FileSelection {
  accepted: File[];
  problems: string[];
}

export function checkExamFiles(files: readonly File[]): FileSelection {
  if (files.length > MAX_FILES) {
    return { accepted: [], problems: [`En fazla ${MAX_FILES} dosya yüklenebilir.`] };
  }
  const accepted: File[] = [];
  const problems: string[] = [];
  for (const file of files) {
    if (!file.name.toLowerCase().endsWith(".xlsx")) {
      problems.push(`${file.name}: Yalnızca Excel (.xlsx) yükleyebilirsiniz.`);
    } else if (file.size === 0) {
      problems.push(`${file.name}: Dosya boş.`);
    } else if (file.size > MAX_FILE_BYTES) {
      problems.push(`${file.name}: Dosya 2 MB'den büyük.`);
    } else {
      accepted.push(file);
    }
  }
  return { accepted, problems };
}
