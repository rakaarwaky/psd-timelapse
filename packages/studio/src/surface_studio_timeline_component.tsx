import type { JSX } from "react";

/**
 * Passive surface sub-component (role: component). Renders the timeline scrub
 * control: play/pause button, timecode readout, speed and quality pills, and
 * a static progress track. All values are hardcoded design copy; the progress
 * region exposes ARIA slider attributes for accessibility. Styled from shared
 * `--pt-*` tokens / `.pt-*` classes; no architectural imports (AES406).
 */
export interface TimelineScrubControlProps {
  className?: string;
}

export function TimelineScrubControl({
  className,
}: TimelineScrubControlProps): JSX.Element {
  return (
    <div
      className={className ?? "pt-timeline-scrub"}
      aria-label="Timeline scrub control"
      data-testid="timeline-scrub-control"
    >
      <div className="pt-timeline-controls">
        <button
          type="button"
          className="pt-timeline-play-button"
          aria-label="Play preview"
        >
          <svg
            width="16"
            height="16"
            viewBox="0 0 24 24"
            fill="currentColor"
            aria-hidden="true"
          >
            <path d="M8 5.5v13l11-6.5-11-6.5Z" />
          </svg>
        </button>

        <span className="pt-timeline-timecode" aria-hidden="true">
          00:14.28&thinsp;/&thinsp;00:22.00
        </span>

        <span className="pt-timeline-pill">1.0X</span>
        <span className="pt-timeline-pill">HIGH</span>
      </div>

      <div
        className="pt-timeline-track"
        role="slider"
        aria-label="Timeline position"
        aria-valuemin={0}
        aria-valuemax={22}
        aria-valuenow={14.28}
        aria-valuetext="00:14.28 of 00:22.00"
      >
        <div className="pt-timeline-progress" />
      </div>
    </div>
  );
}
