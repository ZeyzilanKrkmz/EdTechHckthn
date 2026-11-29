import { useId } from "react";

/** Excel picker (one or many files). A new pick replaces the previous one. */
export function ExcelUpload({
  label,
  disabled,
  onSelect,
}: {
  label: string;
  disabled?: boolean;
  onSelect: (files: File[]) => void;
}) {
  const id = useId();
  return (
    <div className="excel-upload">
      <label htmlFor={id}>{label}</label>
      <input
        id={id}
        type="file"
        multiple
        accept=".xlsx,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        disabled={disabled}
        onChange={(event) => {
          const files = Array.from(event.target.files ?? []);
          // Cancelling the dialog keeps the current selection.
          if (files.length > 0) onSelect(files);
        }}
      />
    </div>
  );
}
