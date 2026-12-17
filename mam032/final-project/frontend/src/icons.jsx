import React from "react";

// Small stroke icons so the UI does not depend on emoji fonts (they render
// differently on every OS and look cheap next to the Playfair headings).
const base = {
  width: 20,
  height: 20,
  viewBox: "0 0 24 24",
  fill: "none",
  stroke: "currentColor",
  strokeWidth: 1.8,
  strokeLinecap: "round",
  strokeLinejoin: "round",
  "aria-hidden": "true",
};

export const InboxIcon = (props) => (
  <svg {...base} {...props}>
    <path d="M3 13h5l2 3h4l2-3h5" />
    <path d="M5 5h14l2 8v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4z" />
  </svg>
);

export const WrenchIcon = (props) => (
  <svg {...base} {...props}>
    <path d="M14.7 6.3a4 4 0 1 0 5 5L21 9.9l-2.1-2.1 1.4-1.4-2.8-2.8-1.4 1.4z" />
    <path d="M13 11 4 20l1.5 1.5 9-9" />
  </svg>
);

export const CheckCircleIcon = (props) => (
  <svg {...base} {...props}>
    <circle cx="12" cy="12" r="8.5" />
    <path d="m8.5 12.3 2.4 2.4 4.6-4.9" />
  </svg>
);

export const AlertIcon = (props) => (
  <svg {...base} {...props}>
    <path d="M12 4.5 3 19.5h18z" />
    <path d="M12 10v4" />
    <path d="M12 17h.01" />
  </svg>
);

export const UsersIcon = (props) => (
  <svg {...base} {...props}>
    <circle cx="9" cy="8.5" r="3.2" />
    <path d="M3.5 19c.6-3 2.8-4.6 5.5-4.6S14 16 14.6 19" />
    <path d="M16 6.2a3 3 0 0 1 0 5.6" />
    <path d="M17.5 14.6c1.8.6 2.9 2 3.2 4.4" />
  </svg>
);

export const ClockIcon = (props) => (
  <svg {...base} {...props}>
    <circle cx="12" cy="12" r="8.5" />
    <path d="M12 7.6V12l3 1.8" />
  </svg>
);

export const BellIcon = (props) => (
  <svg {...base} {...props}>
    <path d="M6.5 10a5.5 5.5 0 0 1 11 0c0 4 1.2 5.4 1.7 6H4.8c.5-.6 1.7-2 1.7-6z" />
    <path d="M10 19a2 2 0 0 0 4 0" />
  </svg>
);

export const PinIcon = (props) => (
  <svg {...base} width={14} height={14} {...props}>
    <path d="M12 21s6-5.3 6-10a6 6 0 1 0-12 0c0 4.7 6 10 6 10z" />
    <circle cx="12" cy="10.6" r="2.1" />
  </svg>
);

export const CalendarIcon = (props) => (
  <svg {...base} width={14} height={14} {...props}>
    <rect x="4" y="6" width="16" height="14" rx="2.5" />
    <path d="M8 3.5V7M16 3.5V7M4 10.5h16" />
  </svg>
);

export const PlusIcon = (props) => (
  <svg {...base} width={16} height={16} strokeWidth={2.2} {...props}>
    <path d="M12 5v14M5 12h14" />
  </svg>
);
