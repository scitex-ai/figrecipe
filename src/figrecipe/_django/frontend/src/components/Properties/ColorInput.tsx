/** Colour picker that sends one colour, when the person has chosen it.
 *
 * React's onChange follows the browser's "input" event, which comes for every
 * shade the pointer passes. The browser's "change" event comes once, when the
 * picker is closed.
 */

import { useEffect, useRef, useState } from "react";
import { pickerColor, withOpacityOf } from "../../utils/styleRows";

export function ColorInput({
  label,
  value,
  onCommit,
}: {
  label: string;
  value: string;
  onCommit: (value: string) => void;
}) {
  const input = useRef<HTMLInputElement>(null);
  const [shown, setShown] = useState(pickerColor(value));

  useEffect(() => setShown(pickerColor(value)), [value]);

  useEffect(() => {
    const element = input.current;
    if (!element) return;
    const commit = () => onCommit(withOpacityOf(value, element.value));
    element.addEventListener("change", commit);
    return () => element.removeEventListener("change", commit);
  }, [onCommit, value]);

  return (
    <div className="property-row">
      <div className="property-group">
        <span className="property-label">{label}</span>
        <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
          <input
            ref={input}
            className="property-color"
            type="color"
            aria-label={label}
            value={shown}
            onChange={(e) => setShown(e.target.value)}
          />
          <span style={{ fontSize: 11, color: "var(--vis-text-muted)" }}>
            {shown}
          </span>
        </div>
      </div>
    </div>
  );
}
