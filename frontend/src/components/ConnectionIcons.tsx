"use client";

import type { ReactNode } from "react";

/**
 * Brand marks for external providers. Inline SVGs reproduce the recognizable
 * official/product iconography at small sizes with the correct brand colors.
 * The Emmet cloud is the workspace's own anchor mark.
 */

export function EmmetCloud({ size = 64, active = true }: { size?: number; active?: boolean }) {
  return (
    <svg width={size} height={size} viewBox="0 0 64 64" fill="none" aria-label="Emmet">
      <path
        d="M20 44c-6.6 0-12-5.4-12-12 0-5.8 4.1-10.7 9.6-11.8C19.4 13.6 25.9 9 33.5 9c8.6 0 15.9 6 17.7 14.1C57.1 24.4 62 29.9 62 36.5 62 40.6 60 44 56 44"
        stroke={active ? "var(--terracotta)" : "var(--line)"}
        strokeWidth="3"
        strokeLinecap="round"
      />
      <circle cx="32" cy="34" r="3.5" fill={active ? "var(--terracotta)" : "var(--line)"} />
      <path d="M32 22v6M32 40v6M22 34h6M36 34h6" stroke={active ? "var(--terracotta)" : "var(--line)"} strokeWidth="2" strokeLinecap="round" opacity="0.55" />
    </svg>
  );
}

function IconShell({ size, children, label }: { size: number; children: ReactNode; label: string }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" role="img" aria-label={label}>
      {children}
    </svg>
  );
}

export function GmailIcon({ size = 24 }: { size?: number }) {
  return (
    <IconShell size={size} label="Gmail">
      <path fill="#EA4335" d="M5 6.5 12 12l7-5.5V6a2 2 0 0 0-2-2H7a2 2 0 0 0-2 2v.5Z" />
      <path fill="#4285F4" d="M3 7.8V18a2 2 0 0 0 2 2h1.5v-8.7L3 7.8Z" />
      <path fill="#34A853" d="M19 20h1.5A2 2 0 0 0 22 20a2 2 0 0 0 0-2V7.8l-3.5 3.5V20Z" />
      <path fill="#FBBC04" d="M5 6.5V20h2.5v-8.7L12 15l4.5-3.7V20H19V6.5L12 12 5 6.5Z" />
    </IconShell>
  );
}

export function OutlookIcon({ size = 24 }: { size?: number }) {
  return (
    <IconShell size={size} label="Outlook">
      <rect x="2" y="5" width="12" height="14" rx="1.5" fill="#0F6CBD" />
      <ellipse cx="8" cy="12" rx="3.2" ry="3.6" fill="none" stroke="#fff" strokeWidth="1.6" />
      <path fill="#28A8EA" d="M14 9h8v10.5a1.5 1.5 0 0 1-1.5 1.5H14V9Z" />
      <path fill="#0364B8" d="M14 5h6.5A1.5 1.5 0 0 1 22 6.5V9h-8V5Z" />
      <path fill="#14447D" d="M14 14.5 22 19v1.5a1.5 1.5 0 0 1-1.5 1.5H14v-7.5Z" opacity="0.65" />
    </IconShell>
  );
}

export function ExcelIcon({ size = 24 }: { size?: number }) {
  return (
    <IconShell size={size} label="Excel">
      <rect x="3" y="3" width="18" height="18" rx="2" fill="#107C41" />
      <path fill="#fff" d="M7.2 7h2.2l1.7 3.4L12.8 7H15l-2.8 5 2.9 5h-2.3l-1.7-3.5L9.4 17H7.1l2.9-5L7.2 7Z" />
    </IconShell>
  );
}

export function GoogleDriveIcon({ size = 24 }: { size?: number }) {
  return (
    <IconShell size={size} label="Google Drive">
      <path fill="#FFC107" d="m8.6 3 6.8 12H22L15.4 3H8.6Z" />
      <path fill="#1E88E5" d="M8.6 3 2 15l3.3 6L12 9 8.6 3Z" />
      <path fill="#4CAF50" d="M5.3 21h13.4l3.3-6H8.6l-3.3 6Z" />
    </IconShell>
  );
}

export function OneDriveIcon({ size = 24 }: { size?: number }) {
  return (
    <IconShell size={size} label="OneDrive">
      <path fill="#0364B8" d="M9.5 7.5a4.5 4.5 0 0 1 8.6 1.2A3.7 3.7 0 0 1 19.6 16H7a4 4 0 0 1-.8-7.9 4.6 4.6 0 0 1 3.3-.6Z" />
      <path fill="#28A8EA" d="M9.5 7.5A4.5 4.5 0 0 1 18.1 8.7c-.4-.1-.9-.2-1.3-.2a4.4 4.4 0 0 0-4.2 3H6.2a4.6 4.6 0 0 1 3.3-4Z" opacity="0.8" />
    </IconShell>
  );
}

export function SlackIcon({ size = 24 }: { size?: number }) {
  return (
    <IconShell size={size} label="Slack">
      <path fill="#36C5F0" d="M9.5 2.5a2 2 0 0 0 0 4h2v-2a2 2 0 0 0-2-2ZM9.5 8h-5a2 2 0 1 0 0 4h5a2 2 0 1 0 0-4Z" />
      <path fill="#2EB67D" d="M21.5 9.5a2 2 0 0 0-4 0v2h2a2 2 0 0 0 2-2ZM16 9.5v-5a2 2 0 1 0-4 0v5a2 2 0 1 0 4 0Z" />
      <path fill="#ECB22E" d="M14.5 21.5a2 2 0 0 0 0-4h-2v2a2 2 0 0 0 2 2ZM14.5 16h5a2 2 0 1 0 0-4h-5a2 2 0 1 0 0 4Z" />
      <path fill="#E01E5A" d="M2.5 14.5a2 2 0 0 0 4 0v-2h-2a2 2 0 0 0-2 2ZM8 14.5v5a2 2 0 1 0 4 0v-5a2 2 0 1 0-4 0Z" />
    </IconShell>
  );
}

export function TeamsIcon({ size = 24 }: { size?: number }) {
  return (
    <IconShell size={size} label="Microsoft Teams">
      <circle cx="16.5" cy="7.5" r="2.5" fill="#7B83EB" />
      <circle cx="9" cy="6.5" r="3" fill="#5059C9" />
      <rect x="3" y="10" width="12" height="9" rx="1.8" fill="#4B53BC" />
      <path fill="#7B83EB" d="M15 11h6.5a.5.5 0 0 1 .5.5V16a4 4 0 0 1-4 4h-.5a4.4 4.4 0 0 1-2.5-.8V11Z" />
      <path fill="#fff" d="M6.5 13h1.3l1.2 3.4L10.2 13h1.3l-1.9 5H8.4l-1.9-5Z" />
    </IconShell>
  );
}

export function GoogleCalendarIcon({ size = 24 }: { size?: number }) {
  return (
    <IconShell size={size} label="Google Calendar">
      <rect x="3" y="4" width="18" height="17" rx="1.5" fill="#fff" stroke="#B0B0B0" strokeWidth="0.5" />
      <rect x="3" y="4" width="18" height="4" fill="#1E88E5" />
      <path fill="#4CAF50" d="M3 17h4v4l-4-4Z" />
      <path fill="#4285F4" d="M3 8h4v9H3V8Z" opacity="0.35" />
      <path fill="#FBBC04" d="M17 17h4l-4 4v-4Z" />
      <path fill="#EA4335" d="M7 17h10v4H7v-4Z" opacity="0.85" />
      <text x="12" y="15.6" textAnchor="middle" fontSize="8" fontWeight="700" fill="#1E88E5" fontFamily="monospace">31</text>
    </IconShell>
  );
}

export function MicrosoftCalendarIcon({ size = 24 }: { size?: number }) {
  return (
    <IconShell size={size} label="Microsoft Calendar">
      <rect x="3" y="4" width="18" height="17" rx="1.5" fill="#0F6CBD" />
      <rect x="3" y="4" width="18" height="4" fill="#0F6CBD" opacity="0.7" />
      <text x="12" y="16.4" textAnchor="middle" fontSize="8.5" fontWeight="700" fill="#fff" fontFamily="monospace">14</text>
    </IconShell>
  );
}

const ICONS: Record<string, (props: { size?: number }) => ReactNode> = {
  gmail: GmailIcon,
  outlook: OutlookIcon,
  excel: ExcelIcon,
  google_drive: GoogleDriveIcon,
  onedrive: OneDriveIcon,
  slack: SlackIcon,
  teams: TeamsIcon,
  gcal: GoogleCalendarIcon,
  mcal: MicrosoftCalendarIcon,
};

export function ProviderIcon({ providerKey, size = 24 }: { providerKey: string; size?: number }) {
  const Icon = ICONS[providerKey];
  if (!Icon) return <IconShell size={size} label="Integration"> <rect x="4" y="4" width="16" height="16" rx="3" fill="var(--line)" /></IconShell>;
  return <Icon size={size} />;
}
