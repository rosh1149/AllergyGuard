/* Handcrafted botanical & culinary SVG illustrations for AllergyGuard 3.0.
   Consistent 1.8px stroke weight, botanical green + saffron + terracotta palette. */

export function SpiceBowlIllustration({ size = 84 }: { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 96 96" fill="none" aria-hidden="true">
      <circle cx="48" cy="48" r="44" fill="#F3EFE8" stroke="#E2DDD3" strokeWidth="1.5" />
      <path d="M22 50c0 14 11.6 24 26 24s26-10 26-24H22z" fill="#E8DFCE" stroke="#124E3F" strokeWidth="2" strokeLinejoin="round" />
      <path d="M18 50h60" stroke="#124E3F" strokeWidth="2" strokeLinecap="round" />
      <circle cx="38" cy="42" r="5" fill="#C98A1D" opacity="0.85" />
      <circle cx="52" cy="40" r="6" fill="#C26D3A" opacity="0.85" />
      <path d="M58 26c4 4 4 10 0 14-4-4-4-10 0-14z" fill="#5D6D34" stroke="#124E3F" strokeWidth="1.6" />
      <path d="M34 30c3 3 3 7 0 10-3-3-3-7 0-10z" fill="#124E3F" opacity="0.75" />
    </svg>
  );
}

export function ThaliIllustration({ size = 84 }: { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 96 96" fill="none" aria-hidden="true">
      <circle cx="48" cy="48" r="44" fill="#F3EFE8" stroke="#E2DDD3" strokeWidth="1.5" />
      <circle cx="48" cy="48" r="30" fill="#FFFFFF" stroke="#124E3F" strokeWidth="2" />
      <circle cx="36" cy="36" r="7" fill="#FDF3EC" stroke="#C26D3A" strokeWidth="1.8" />
      <circle cx="58" cy="36" r="7" fill="#FCF6E8" stroke="#C98A1D" strokeWidth="1.8" />
      <circle cx="62" cy="56" r="6" fill="#E6F2EE" stroke="#124E3F" strokeWidth="1.8" />
      <ellipse cx="38" cy="58" rx="11" ry="8" fill="#F2F5EA" stroke="#5D6D34" strokeWidth="1.8" />
    </svg>
  );
}

export function LabelScanIllustration({ size = 84 }: { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 96 96" fill="none" aria-hidden="true">
      <circle cx="48" cy="48" r="44" fill="#E6F2EE" stroke="#A7D3C5" strokeWidth="1.5" />
      <rect x="26" y="22" width="44" height="52" rx="6" fill="#FFFFFF" stroke="#124E3F" strokeWidth="2" />
      <line x1="34" y1="34" x2="62" y2="34" stroke="#124E3F" strokeWidth="2.2" strokeLinecap="round" />
      <line x1="34" y1="44" x2="58" y2="44" stroke="#5C6963" strokeWidth="2" strokeLinecap="round" />
      <line x1="34" y1="52" x2="54" y2="52" stroke="#C26D3A" strokeWidth="2" strokeLinecap="round" />
      <line x1="34" y1="60" x2="48" y2="60" stroke="#5C6963" strokeWidth="2" strokeLinecap="round" />
      <path d="M22 48h52" stroke="#C98A1D" strokeWidth="2" strokeDasharray="4 3" />
    </svg>
  );
}

export function PassportShieldIllustration({ size = 84 }: { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 96 96" fill="none" aria-hidden="true">
      <circle cx="48" cy="48" r="44" fill="#E6F2EE" stroke="#A7D3C5" strokeWidth="1.5" />
      <path d="M48 18l22 8v20c0 16-9.5 28-22 33-12.5-5-22-17-22-33V26l22-8z" fill="#FFFFFF" stroke="#124E3F" strokeWidth="2" strokeLinejoin="round" />
      <path d="M39 47l6 6 13-14" stroke="#124E3F" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

export function EmptyPlateIllustration({ size = 84 }: { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 96 96" fill="none" aria-hidden="true">
      <circle cx="48" cy="48" r="36" fill="#F3EFE8" stroke="#E2DDD3" strokeWidth="2" />
      <circle cx="48" cy="48" r="22" fill="#FFFFFF" stroke="#C8C0B2" strokeWidth="1.5" strokeDasharray="4 4" />
      <path d="M40 44c2-4 14-4 16 0" stroke="#5C6963" strokeWidth="1.8" strokeLinecap="round" />
      <circle cx="42" cy="52" r="2" fill="#C98A1D" />
      <circle cx="54" cy="52" r="2" fill="#5D6D34" />
    </svg>
  );
}


export function HeaderBotanicalMotif() {
  return (
    <div className="topbar-botanical" aria-hidden="true">
      <svg viewBox="0 0 520 62" fill="none" preserveAspectRatio="xMidYMid meet">
        {/* Lemon slice */}
        <g transform="translate(24, 11)" stroke="#124E3F" strokeWidth="1.4" strokeLinecap="round" strokeLinejoin="round">
          <circle cx="20" cy="20" r="16" />
          <circle cx="20" cy="20" r="12.5" />
          <line x1="20" y1="8" x2="20" y2="32" />
          <line x1="8" y1="20" x2="32" y2="20" />
          <line x1="11.5" y1="11.5" x2="28.5" y2="28.5" />
          <line x1="28.5" y1="11.5" x2="11.5" y2="28.5" />
        </g>
        {/* Basil leaf sprig */}
        <g transform="translate(115, 10)" stroke="#124E3F" strokeWidth="1.4" strokeLinecap="round" strokeLinejoin="round">
          <path d="M6 34C14 26 26 16 40 12" />
          <path d="M18 24c-2-9 4-16 14-16 0 10-5 16-14 16z" />
          <path d="M26 19c8 2 13 8 11 16-8-1-13-7-11-16z" />
        </g>
        {/* Cherry tomato */}
        <g transform="translate(225, 13)" stroke="#124E3F" strokeWidth="1.4" strokeLinecap="round" strokeLinejoin="round">
          <circle cx="18" cy="21" r="13" />
          <path d="M18 8c-2-3-5-4-8-3M18 8c2-3 5-4 8-3M18 8v-5" />
          <path d="M12 16c-1.5 2-2 4.5-1.5 7" />
        </g>
        {/* Herb bowl */}
        <g transform="translate(320, 12)" stroke="#124E3F" strokeWidth="1.4" strokeLinecap="round" strokeLinejoin="round">
          <path d="M6 22c0 9 7.5 16 17 16s17-7 17-16H6z" />
          <path d="M4 22h38" />
          <path d="M17 22c-2-6 1-12 6-14 2 5 1 10-3 14" />
          <path d="M26 22c1-5 5-9 10-10-1 5-4 8-8 10" />
        </g>
        {/* Olive / herb branch */}
        <g transform="translate(422, 12)" stroke="#124E3F" strokeWidth="1.4" strokeLinecap="round" strokeLinejoin="round">
          <path d="M4 30c18-10 38-14 62-14" />
          <path d="M20 22c-2-6 2-11 8-12 0 6-3 10-8 12z" />
          <path d="M36 18c4 5 10 6 15 3-3-5-9-6-15-3z" />
          <path d="M52 16c-1-6 3-10 9-10 0 5-4 9-9 10z" />
        </g>
      </svg>
    </div>
  );
}
