import type { ShinchanEmote } from '../types/world';

export function HouseSticker() {
  return (
    <svg viewBox="0 0 72 68" aria-hidden="true" className="house-art" stroke="#432d25" strokeWidth="3" strokeLinejoin="round" strokeLinecap="round">
      <circle cx="35" cy="34" r="32" fill="#ffd656" stroke="none" />
      <path d="M49 21V9h9v20M13 31v24h45V31L35 14Z" fill="#ffefbd" />
      <path d="M5 31 33 9q2-2 5 0l28 22-5 6L35 17 10 37Z" fill="#ff624d" />
      <path d="M30 55V37q6-4 12 0v18" fill="#df9156" />
      <path d="M17 35h8v9h-8zM47 35h7v9h-7z" strokeWidth="2" fill="#92dce9" />
      <path fill="#88c85a" d="M5 55q-4-12 6-11 7-8 11 3 6 0 5 8Zm41 0q-1-8 6-8 3-12 11-4 8 2 4 12Z" />
    </svg>
  );
}

export function ActionSticker({ action }: { action: ShinchanEmote }) {
  return (
    <svg aria-hidden="true" viewBox="0 0 48 48" stroke="#442c26" strokeWidth="2.6" strokeLinejoin="round" strokeLinecap="round">
      {action === 'beam' && <>
        <path fill="#ffac35" d="M23 4h16L27 19l10-1-23 26 5-18-12 1Z" />
        <path fill="#ffeb56" stroke="none" d="M24 6h10L22 22l9-1-13 16 4-14-11 2Z" />
        <path d="m10 15-4-3m10-3-1-5m20 28 5 3m-9 2 1 5" />
      </>}
      {action === 'butt' && <>
        <path d="M21 14Q7 13 7 4q11-1 14 10ZM23 14Q27 2 39 5q-3 10-16 9Z" fill="#8ec957" />
        <path d="M23 14C3 6-6 33 25 43 53 32 45 7 23 14Z" fill="#ff9490"/>
        <path d="M23 14q9 8 3 19" fill="none"/>
        <path d="M11 25q0-4 4-6" stroke="white" fill="none" />
      </>}
      {action === 'chocobi' && <g transform="rotate(11 24 24)">
        <path fill="#63c687" d="M7 6h34l-2 36H9Z" />
        <path d="M8 12h32M9 37h30" strokeWidth="2" />
        <path fill="#ffed69" d="m24 14 3 7 8 1-6 6 1 6-6-3-7 3 2-7-6-5 8-1Z" strokeWidth="2" />
        <path d="M15 8v2m8-2v2m8-2v2" strokeWidth="1.6" />
      </g>}
      {action === 'callShiro' && <>
        <g fill="#fff">
          <path d="M8 34c0-4 5-7 8-10 5-7 11-7 16 0 3 3 8 6 8 10 0 10-11 5-16 5S8 44 8 34Z" />
          <ellipse cx="8" cy="19" rx="4" ry="6" transform="rotate(-28 8 19)" />
          <ellipse cx="18" cy="11" rx="4.5" ry="6.2" />
          <ellipse cx="30" cy="11" rx="4.5" ry="6.2" />
          <ellipse cx="40" cy="19" rx="4" ry="6" transform="rotate(28 40 19)" />
        </g>
        <path d="M24 35q-10-6-5-8 3-2 5 1 3-3 5-1 5 3-5 8" fill="#ff908f" stroke="none" />
      </>}
    </svg>
  );
}
