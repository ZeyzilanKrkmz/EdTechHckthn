import { useId, useRef, type KeyboardEventHandler, type ReactNode, type Ref } from "react";
import { Button } from "./Button";
import "./fields.css";

interface FieldShellProps {
  label: string;
  hint?: string;
  error?: string;
  /** Keeps the label for assistive tech but does not draw it (a search box says what it is by its placeholder). */
  hideLabel?: boolean;
  children: (ids: { inputId: string; labelId: string; describedBy: string | undefined; invalid: boolean }) => ReactNode;
}

/** Label + hint + error wiring in one place, so every field is accessible the same way. */
function FieldShell({ label, hint, error, hideLabel, children }: FieldShellProps) {
  const base = useId();
  const inputId = `${base}-input`;
  const hintId = hint ? `${base}-hint` : undefined;
  const errorId = error ? `${base}-error` : undefined;
  const describedBy = [hintId, errorId].filter(Boolean).join(" ") || undefined;
  return (
    <div className="ui-field">
      <label className={hideLabel ? "sr-only" : "ui-field__label"} htmlFor={inputId} id={`${base}-label`}>
        {label}
      </label>
      {hint && (
        <p className="ui-field__hint" id={hintId}>
          {hint}
        </p>
      )}
      {children({ inputId, labelId: `${base}-label`, describedBy, invalid: Boolean(error) })}
      {error && (
        <p className="ui-field__error" id={errorId} role="alert">
          {error}
        </p>
      )}
    </div>
  );
}

interface TextFieldProps {
  label: string;
  value: string;
  onChange: (value: string) => void;
  hint?: string;
  error?: string;
  maxLength?: number;
  testId?: string;
}

export function TextField({ label, value, onChange, hint, error, maxLength, testId }: TextFieldProps) {
  return (
    <FieldShell label={label} hint={hint} error={error}>
      {({ inputId, describedBy, invalid }) => (
        <input
          id={inputId}
          className="ui-input"
          type="text"
          value={value}
          maxLength={maxLength}
          aria-describedby={describedBy}
          aria-invalid={invalid || undefined}
          data-testid={testId}
          onChange={(e) => onChange(e.target.value)}
        />
      )}
    </FieldShell>
  );
}

interface NumberFieldProps {
  label: string;
  value: string;
  onChange: (value: string) => void;
  min: number;
  max: number;
  unit?: string;
  hint?: string;
  error?: string;
}

export function NumberField({ label, value, onChange, min, max, unit, hint, error }: NumberFieldProps) {
  return (
    <FieldShell label={unit ? `${label} (${unit})` : label} hint={hint} error={error}>
      {({ inputId, describedBy, invalid }) => (
        <input
          id={inputId}
          className="ui-input"
          type="number"
          inputMode="numeric"
          min={min}
          max={max}
          value={value}
          aria-describedby={describedBy}
          aria-invalid={invalid || undefined}
          onChange={(e) => onChange(e.target.value)}
        />
      )}
    </FieldShell>
  );
}

interface SelectFieldProps {
  label: string;
  value: string;
  onChange: (value: string) => void;
  options: readonly { value: string; label: string }[];
  hint?: string;
  error?: string;
}

export function SelectField({ label, value, onChange, options, hint, error }: SelectFieldProps) {
  return (
    <FieldShell label={label} hint={hint} error={error}>
      {({ inputId, describedBy, invalid }) => (
        <select
          id={inputId}
          className="ui-input"
          value={value}
          aria-describedby={describedBy}
          aria-invalid={invalid || undefined}
          onChange={(e) => onChange(e.target.value)}
        >
          {options.map((o) => (
            <option key={o.value} value={o.value}>
              {o.label}
            </option>
          ))}
        </select>
      )}
    </FieldShell>
  );
}

interface ChipGroupProps {
  legend: string;
  options: readonly { value: string; label: string }[];
  selected: readonly string[];
  onChange: (next: string[]) => void;
  hint?: string;
  error?: string;
}

/** Multi-select as a fieldset of checkboxes drawn as chips (keyboard + screen reader friendly). */
export function ChipGroup({ legend, options, selected, onChange, hint, error }: ChipGroupProps) {
  const base = useId();
  const toggle = (value: string) =>
    onChange(selected.includes(value) ? selected.filter((v) => v !== value) : [...selected, value]);
  return (
    <fieldset className="ui-chipgroup" aria-describedby={error ? `${base}-error` : undefined}>
      <legend className="ui-field__label">{legend}</legend>
      {hint && <p className="ui-field__hint">{hint}</p>}
      <div className="ui-chipgroup__list">
        {options.map((o) => (
          <label key={o.value} className="ui-chip">
            <input
              type="checkbox"
              checked={selected.includes(o.value)}
              onChange={() => toggle(o.value)}
            />
            <span>{o.label}</span>
          </label>
        ))}
      </div>
      {error && (
        <p className="ui-field__error" id={`${base}-error`} role="alert">
          {error}
        </p>
      )}
    </fieldset>
  );
}

interface FileFieldProps {
  label: string;
  /** Comma separated extensions or media types, as in the `accept` attribute. */
  accept: string;
  onChange: (files: File[]) => void;
  multiple?: boolean;
  disabled?: boolean;
  hint?: string;
  error?: string;
  /** Text of the picker button. */
  buttonLabel?: string;
}

/**
 * File picker. The native control is hidden and the platform `Button` opens it, so it looks and behaves
 * like every other button. The input stays in the page (labelled, reachable by assistive tech, and
 * driveable in tests). Cancelling the dialog keeps the current selection (it only reports a real pick).
 */
export function FileField({
  label,
  accept,
  onChange,
  multiple = false,
  disabled,
  hint,
  error,
  buttonLabel = "Dosya seç",
}: FileFieldProps) {
  const input = useRef<HTMLInputElement>(null);
  return (
    <FieldShell label={label} hint={hint} error={error}>
      {({ inputId, labelId, describedBy, invalid }) => (
        <>
          <input
            ref={input}
            id={inputId}
            className="sr-only"
            type="file"
            tabIndex={-1}
            accept={accept}
            multiple={multiple}
            disabled={disabled}
            aria-describedby={describedBy}
            aria-invalid={invalid || undefined}
            onChange={(e) => {
              const files = Array.from(e.target.files ?? []);
              if (files.length > 0) onChange(files);
            }}
          />
          <div>
            <Button
              icon="doc"
              disabled={disabled}
              aria-describedby={[labelId, describedBy].filter(Boolean).join(" ")}
              onClick={() => input.current?.click()}
            >
              {buttonLabel}
            </Button>
          </div>
        </>
      )}
    </FieldShell>
  );
}

/** Search box: a text field of type `search`, with a visually hidden label. */
export function SearchField({
  label,
  value,
  onChange,
  placeholder,
}: {
  label: string;
  value: string;
  onChange: (value: string) => void;
  placeholder?: string;
}) {
  return (
    <FieldShell label={label} hideLabel>
      {({ inputId }) => (
        <input
          id={inputId}
          className="ui-input"
          type="search"
          value={value}
          placeholder={placeholder}
          onChange={(e) => onChange(e.target.value)}
        />
      )}
    </FieldShell>
  );
}

/** Multi-line text with the same label, hint and error wiring as every other field. */
export function TextAreaField({
  label,
  value,
  onChange,
  rows = 3,
  maxLength,
  readOnly,
  busy,
  hint,
  error,
  describedBy: extraDescribedBy,
  textareaRef,
  onFocus,
  onBlur,
  onKeyDown,
}: {
  label: string;
  value: string;
  onChange: (value: string) => void;
  rows?: number;
  maxLength?: number;
  readOnly?: boolean;
  busy?: boolean;
  hint?: string;
  error?: string;
  /** Id of a note outside the field that should also describe it. */
  describedBy?: string;
  textareaRef?: Ref<HTMLTextAreaElement>;
  onFocus?: () => void;
  onBlur?: () => void;
  onKeyDown?: KeyboardEventHandler<HTMLTextAreaElement>;
}) {
  return (
    <FieldShell label={label} hint={hint} error={error}>
      {({ inputId, describedBy, invalid }) => (
        <textarea
          id={inputId}
          ref={textareaRef}
          className="ui-input"
          value={value}
          rows={rows}
          maxLength={maxLength}
          readOnly={readOnly}
          aria-busy={busy || undefined}
          aria-invalid={invalid || undefined}
          aria-describedby={[describedBy, extraDescribedBy].filter(Boolean).join(" ") || undefined}
          onChange={(e) => onChange(e.target.value)}
          onFocus={onFocus}
          onBlur={onBlur}
          onKeyDown={onKeyDown}
        />
      )}
    </FieldShell>
  );
}

/** Single choice as a fieldset of radio buttons drawn as full-width options. */
export function RadioGroup({
  legend,
  name,
  options,
  value,
  onChange,
}: {
  legend: string;
  name: string;
  options: readonly { value: string; label: string }[];
  value: string | null;
  onChange: (value: string) => void;
}) {
  return (
    <fieldset className="ui-radiogroup">
      <legend className="ui-field__label">{legend}</legend>
      {options.map((o) => (
        <label key={o.value} className="ui-radio">
          <input type="radio" name={name} value={o.value} checked={value === o.value} onChange={() => onChange(o.value)} />
          <span>{o.label}</span>
        </label>
      ))}
    </fieldset>
  );
}
