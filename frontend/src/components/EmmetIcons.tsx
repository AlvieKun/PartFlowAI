/* Emmet icon system.
 *
 * One family: 16×16 viewBox, 1.5 stroke, currentColor, geometric silhouettes.
 * The cloud mark is the brand anchor — it should read as a software mark,
 * not a weather icon. Concept icons derive from the same stroke language.
 */

import type { SVGProps } from "react";

type IconProps = SVGProps<SVGSVGElement> & { size?: number };

function Icon({ size = 16, children, ...props }: IconProps) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 16 16"
      fill="none"
      stroke="currentColor"
      strokeWidth={1.5}
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
      {...props}
    >
      {children}
    </svg>
  );
}

/* ------------------------------------------------------------------ */
/* Brand mark                                                          */
/* ------------------------------------------------------------------ */

/** Emmet cloud — geometric, balanced, recognizable at 16px. */
export function CloudMark(props: IconProps) {
  return (
    <Icon {...props}>
      <path d="M4.9 12.5h6.3a2.9 2.9 0 0 0 .55-5.75A4.1 4.1 0 0 0 4.1 5.4a3.55 3.55 0 0 0 .8 7.1Z" fill="currentColor" stroke="none" />
    </Icon>
  );
}

/** Outlined cloud variant for empty states / large renderings. */
export function CloudMarkOutline(props: IconProps) {
  return (
    <Icon {...props}>
      <path d="M4.9 12.5h6.3a2.9 2.9 0 0 0 .55-5.75A4.1 4.1 0 0 0 4.1 5.4a3.55 3.55 0 0 0 .8 7.1Z" />
    </Icon>
  );
}

/** Cloud + rising clarity lines — "mist → clarity" mark for intake/loading. */
export function CloudClarityMark(props: IconProps) {
  return (
    <Icon {...props}>
      <path d="M4.9 11.5h6.3a2.9 2.9 0 0 0 .55-5.75A4.1 4.1 0 0 0 4.1 4.4a3.55 3.55 0 0 0 .8 7.1Z" />
      <path d="M5.5 14h5" opacity={0.55} />
      <path d="M6.5 15.6h3" opacity={0.3} />
    </Icon>
  );
}

/* ------------------------------------------------------------------ */
/* Workflow object icons                                               */
/* ------------------------------------------------------------------ */

/** BOM / parts — stacked list with index dots. */
export function IconBom(props: IconProps) {
  return (
    <Icon {...props}>
      <path d="M6 3.5h7M6 8h7M6 12.5h7" />
      <circle cx="3" cy="3.5" r="0.75" fill="currentColor" stroke="none" />
      <circle cx="3" cy="8" r="0.75" fill="currentColor" stroke="none" />
      <circle cx="3" cy="12.5" r="0.75" fill="currentColor" stroke="none" />
    </Icon>
  );
}

/** Requirement — document with structured check line. */
export function IconRequirement(props: IconProps) {
  return (
    <Icon {...props}>
      <path d="M4 1.75h5.5L13 5.25V14.25H4z" />
      <path d="M9.5 1.75v3.5H13" />
      <path d="M6 9h5M6 11.5h3" />
    </Icon>
  );
}

/** Drawing — sheet with compass corner. */
export function IconDrawing(props: IconProps) {
  return (
    <Icon {...props}>
      <path d="M3 2h10v12H3z" />
      <path d="M3 12 13 5" />
      <circle cx="5.5" cy="5" r="1.2" />
    </Icon>
  );
}

/** Supplier — node with capability links. */
export function IconSupplier(props: IconProps) {
  return (
    <Icon {...props}>
      <circle cx="8" cy="8" r="2.4" />
      <circle cx="2.4" cy="3.2" r="1.1" />
      <circle cx="13.6" cy="3.2" r="1.1" />
      <circle cx="2.4" cy="12.8" r="1.1" />
      <path d="M4.2 4.2 6 6.4M11.8 4.2 10 6.4M6 9.6 4.2 11.8" opacity={0.6} />
    </Icon>
  );
}

/** RFQ — outbound envelope with dispatch arrow. */
export function IconRfq(props: IconProps) {
  return (
    <Icon {...props}>
      <path d="M2 4.5h9.5v8H2z" />
      <path d="m2 4.5 4.75 4L11.5 4.5" />
      <path d="M12.5 2.5 14.5 4.5 12.5 6.5" strokeWidth={1.25} />
    </Icon>
  );
}

/** Quote — document with price tag. */
export function IconQuote(props: IconProps) {
  return (
    <Icon {...props}>
      <path d="M3.5 2h9v12h-9z" />
      <path d="M5.75 5.5h4.5M5.75 8h4.5M5.75 10.5h2.5" />
      <circle cx="11" cy="11" r="0.75" fill="currentColor" stroke="none" />
    </Icon>
  );
}

/** Matching — two nodes joined by a relationship line. */
export function IconMatch(props: IconProps) {
  return (
    <Icon {...props}>
      <circle cx="3.5" cy="4" r="1.6" />
      <circle cx="3.5" cy="12" r="1.6" />
      <circle cx="12.5" cy="4" r="1.6" />
      <path d="M5.1 4h3.2a1.7 1.7 0 0 1 1.7 1.7v4.6a1.7 1.7 0 0 0 1.7 1.7" />
      <circle cx="12.5" cy="12" r="1.6" opacity={0.4} />
    </Icon>
  );
}

/** Technical review — magnifier over spec sheet. */
export function IconReview(props: IconProps) {
  return (
    <Icon {...props}>
      <path d="M2.5 2.5h8v5" />
      <path d="M2.5 2.5v11h4" />
      <path d="M4.75 5.5h3.5M4.75 8h2" />
      <circle cx="11" cy="10.5" r="2.75" />
      <path d="m13 12.5 1.75 1.75" />
    </Icon>
  );
}

/** Exception — branching deviation from the required path. */
export function IconException(props: IconProps) {
  return (
    <Icon {...props}>
      <path d="M2.5 13.5V8a2 2 0 0 1 2-2h2.75" />
      <path d="M2.5 5.25V3A1.5 1.5 0 0 1 4 1.5h8a1.5 1.5 0 0 1 1.5 1.5v1.75" opacity={0.45} />
      <path d="M5.5 6 10 10.5" />
      <path d="M10 10.5h3v3" />
      <circle cx="10" cy="10.5" r="0.9" fill="currentColor" stroke="none" />
    </Icon>
  );
}

/** Bid leveling — comparison scales. */
export function IconScales(props: IconProps) {
  return (
    <Icon {...props}>
      <path d="M8 3v10M4.75 13h6.5" />
      <path d="M3 5.5h10" />
      <path d="M3 5.5 1.4 9h3.2z" />
      <path d="M13 5.5 11.4 9h3.2z" />
    </Icon>
  );
}

/** Recommendation — compass bearing. */
export function IconCompass(props: IconProps) {
  return (
    <Icon {...props}>
      <circle cx="8" cy="8" r="6.25" />
      <path d="m10.5 5.5-1.6 3.4-3.4 1.6 1.6-3.4z" fill="currentColor" stroke="none" />
    </Icon>
  );
}

/** Award — laurel-star seal, minimal. */
export function IconAward(props: IconProps) {
  return (
    <Icon {...props}>
      <circle cx="8" cy="6.5" r="3.4" />
      <path d="M8 5.1l.62 1.26 1.39.2-1 .98.24 1.38L8 8.26l-1.24.66.24-1.38-1-.98 1.39-.2z" fill="currentColor" stroke="none" strokeWidth={0.5} />
      <path d="M6.1 9.4 5.2 14.5l2.8-1.5 2.8 1.5-.9-5.1" />
    </Icon>
  );
}

/** Purchase order — contractual document with seal. */
export function IconPo(props: IconProps) {
  return (
    <Icon {...props}>
      <path d="M3 1.75h7.5L13 4.25V14.25H3z" />
      <path d="M10.5 1.75v2.5H13" />
      <path d="M5.25 6h5.5M5.25 8.25h5.5M5.25 10.5h3" />
      <circle cx="11" cy="11.5" r="1.4" />
    </Icon>
  );
}

/** Activity / audit — vertical trail with nodes. */
export function IconActivity(props: IconProps) {
  return (
    <Icon {...props}>
      <path d="M5 2.5v11" />
      <circle cx="5" cy="4" r="1.2" fill="currentColor" stroke="none" />
      <circle cx="5" cy="8" r="1.2" opacity={0.55} />
      <circle cx="5" cy="12" r="1.2" opacity={0.3} />
      <path d="M8.5 4h4M8.5 8h4M8.5 12h3" opacity={0.6} />
    </Icon>
  );
}

/** Evidence — document with source pointer. */
export function IconEvidence(props: IconProps) {
  return (
    <Icon {...props}>
      <path d="M3 2.5h7L12.5 5v8.5H3z" />
      <path d="M10 2.5V5h2.5" />
      <path d="M5.25 8.25 7 10l3.25-3.25" />
    </Icon>
  );
}

/** Cost — coins/currency stack. */
export function IconCost(props: IconProps) {
  return (
    <Icon {...props}>
      <ellipse cx="8" cy="4" rx="5" ry="1.9" />
      <path d="M3 4v4c0 1.05 2.24 1.9 5 1.9s5-.85 5-1.9V4" />
      <path d="M3 8v3.5c0 1.05 2.24 1.9 5 1.9s5-.85 5-1.9V8" opacity={0.6} />
    </Icon>
  );
}

/** Lead time — clock. */
export function IconTime(props: IconProps) {
  return (
    <Icon {...props}>
      <circle cx="8" cy="8" r="6" />
      <path d="M8 4.5V8l2.4 1.6" />
    </Icon>
  );
}

/** Risk — warning triangle. */
export function IconRisk(props: IconProps) {
  return (
    <Icon {...props}>
      <path d="M8 2.25 14.25 13h-12.5z" />
      <path d="M8 6.5v3" />
      <circle cx="8" cy="11.25" r="0.75" fill="currentColor" stroke="none" />
    </Icon>
  );
}

/** Approval — check seal. */
export function IconApproval(props: IconProps) {
  return (
    <Icon {...props}>
      <path d="M2.75 8.5 6 11.75 13.25 4.5" />
    </Icon>
  );
}

/** Connections — plug into cloud node. */
export function IconPlug(props: IconProps) {
  return (
    <Icon {...props}>
      <circle cx="8" cy="8" r="2.2" />
      <path d="M8 1.5v3M8 11.5v3M1.5 8h3M11.5 8h3" opacity={0.6} />
    </Icon>
  );
}

/* Semantic aliases used across the app */
export const ConceptIcons = {
  bom: IconBom,
  requirement: IconRequirement,
  drawing: IconDrawing,
  supplier: IconSupplier,
  rfq: IconRfq,
  quote: IconQuote,
  match: IconMatch,
  review: IconReview,
  exception: IconException,
  scales: IconScales,
  compass: IconCompass,
  award: IconAward,
  po: IconPo,
  activity: IconActivity,
  evidence: IconEvidence,
  cost: IconCost,
  time: IconTime,
  risk: IconRisk,
  approval: IconApproval,
  plug: IconPlug,
} as const;

export type ConceptIconKey = keyof typeof ConceptIcons;
