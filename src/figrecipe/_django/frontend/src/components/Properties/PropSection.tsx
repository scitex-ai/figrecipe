/** Collapsible section matching vis_app properties panel style. */

import { useState } from "react";

export function PropSection({
  title,
  defaultOpen = true,
  children,
}: {
  title: string;
  defaultOpen?: boolean;
  children: React.ReactNode;
}) {
  const [open, setOpen] = useState(defaultOpen);
  return (
    <div className="prop-section">
      <button
        className="prop-section__header"
        aria-expanded={open}
        onClick={() => setOpen((previous) => !previous)}
        type="button"
      >
        <span>{title}</span>
        <i className="fas fa-chevron-right prop-section__chevron" aria-hidden="true" />
      </button>
      {open && <div className="prop-section__body">{children}</div>}
    </div>
  );
}
