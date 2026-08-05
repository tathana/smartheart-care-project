import React from 'react';

// Small ⓘ marker that reveals a plain-language explanation on hover/focus.
// Keeps the technical label in place; adds a doctor-friendly note on demand.
export default function InfoTip({ text }) {
  if (!text) return null;
  return (
    <span className="dx-info" tabIndex={0} role="note" aria-label={text}>
      i
      <span className="dx-info-pop">{text}</span>
    </span>
  );
}
