import { Icon } from "./Icon";
import "./Stepper.css";

export interface Step {
  id: string;
  label: string;
  /** Short explanation, shown only while this step is the current one. */
  description?: string;
}

/** Ordered list of steps. State is shown with text + icon, not only color. */
export function Stepper({
  steps,
  currentIndex,
  label,
  allDone = false,
}: {
  steps: readonly Step[];
  currentIndex: number;
  label: string;
  allDone?: boolean;
}) {
  return (
    <ol className="ui-stepper" aria-label={label}>
      {steps.map((step, i) => {
        const state = allDone || i < currentIndex ? "done" : i === currentIndex ? "current" : "todo";
        return (
          <li
            key={step.id}
            className={`ui-step ui-step--${state}`}
            aria-current={state === "current" ? "step" : undefined}
            data-state={state}
          >
            <span className="ui-step__dot" aria-hidden="true">
              {state === "done" ? <Icon name="check" /> : i + 1}
            </span>
            <span className="ui-step__label">
              {step.label}
              {state === "current" && step.description && (
                <span className="ui-step__desc">{step.description}</span>
              )}
              <span className="sr-only">
                {state === "done" ? " (tamamlandı)" : state === "current" ? " (şu an burada)" : " (sırada)"}
              </span>
            </span>
          </li>
        );
      })}
    </ol>
  );
}
