/** Text input that only fires onChange on blur or Enter — avoids per-keystroke API calls. */

import { useCallback, useEffect, useRef, useState } from "react";

export function DebouncedInput({
  label,
  value: initialValue,
  onCommit,
  type = "text",
  required = false,
}: {
  label: string;
  value: string;
  onCommit: (val: string) => void;
  type?: "text" | "number";
  /** An empty field goes back to the value it had. */
  required?: boolean;
}) {
  const [val, setVal] = useState(initialValue);
  const committed = useRef(false);

  useEffect(() => {
    setVal(initialValue);
    committed.current = false;
  }, [initialValue]);

  const commit = useCallback(() => {
    if (required && val.trim() === "") {
      setVal(initialValue);
      return;
    }
    if (!committed.current && val !== initialValue) {
      committed.current = true;
      onCommit(val);
    }
  }, [val, initialValue, onCommit, required]);

  return (
    <div className="property-row">
      <div className="property-group">
        <span className="property-label">{label}</span>
        <input
          className="property-input"
          type={type}
          step={type === "number" ? "any" : undefined}
          aria-label={label}
          value={val}
          onChange={(e) => {
            setVal(e.target.value);
            committed.current = false;
          }}
          onBlur={commit}
          onKeyDown={(e) => {
            if (e.key === "Enter") commit();
          }}
        />
      </div>
    </div>
  );
}
