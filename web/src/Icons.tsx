const paths: Record<string, React.ReactNode> = {
  play: <path d="m8 4 12 8-12 8z" fill="currentColor" strokeWidth="0" />,
  pause: <path d="M7 5v14m10-14v14" strokeWidth="4" />,
  prev: (
    <>
      <path d="m17 5-10 7 10 7z" fill="currentColor" strokeWidth="0" />
      <path d="M5 5v14" />
    </>
  ),
  next: (
    <>
      <path d="m7 5 10 7-10 7z" fill="currentColor" strokeWidth="0" />
      <path d="M19 5v14" />
    </>
  ),
  expand: <path d="M8 3H3v5m13-5h5v5M3 16v5h5m13-5v5h-5" />,
  layers: (
    <>
      <path d="m2 8 10-5 10 5-10 5z" />
      <path d="m2 12 10 5 10-5M2 16l10 5 10-5" />
    </>
  ),
  trophy: (
    <>
      <path d="M7 3h10v5c0 5-2 7-5 7s-5-2-5-7zM12 15v5m-4 1h8M7 5H3v3c0 3 2 4 5 4m9-7h4v3c0 3-2 4-5 4" />
    </>
  ),
  film: (
    <>
      <rect x="3" y="4" width="18" height="16" rx="2" />
      <path d="M7 4v16m10-16v16M3 9h4m-4 6h4m10-6h4m-4 6h4" />
    </>
  ),
  book: (
    <>
      <path d="M3 4q5-2 9 2 4-4 9-2v15q-5-2-9 1-4-3-9-1zM12 6v14" />
    </>
  ),
  screen: (
    <>
      <rect x="2" y="5" width="20" height="14" rx="3" />
      <path d="m9 2 3 3 3-3m-4 8 4 2-4 2z" />
    </>
  ),
  search: (
    <>
      <circle cx="10" cy="10" r="6" />
      <path d="m15 15 5 5" />
    </>
  ),
  arrow: <path d="M4 12h15m-6-6 6 6-6 6" />,
  close: <path d="m5 5 14 14M19 5 5 19" />,
  users: (
    <>
      <circle cx="10" cy="8" r="3" />
      <path d="M3 20v-3a7 7 0 0 1 14 0v3m-2-16a4 4 0 0 1 0 8m3 1a5 5 0 0 1 3 5" />
    </>
  ),
  grid: (
    <>
      <rect x="3" y="3" width="7" height="7" rx="1" />
      <rect x="14" y="3" width="7" height="7" rx="1" />
      <rect x="3" y="14" width="7" height="7" rx="1" />
      <rect x="14" y="14" width="7" height="7" rx="1" />
    </>
  ),
  flag: (
    <>
      <path d="M5 21V3m0 1c5-3 9 3 15 0l-2 8c-5 3-8-3-13 0" />
    </>
  ),
  pulse: <path d="M2 12h5l3-8 4 16 3-8h5" />,
  left: <path d="m15 5-7 7 7 7" />,
  right: <path d="m9 5 7 7-7 7" />,
};
export function Icon({ name, size = 18 }: { name: string; size?: number }) {
  return (
    <svg
      aria-hidden="true"
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.75"
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      {paths[name]}
    </svg>
  );
}
export function Bean({ color = "#7654ec" }: { color?: string }) {
  return (
    <span
      className="bean"
      aria-hidden="true"
      style={{ "--bean": color } as React.CSSProperties}
    >
      <i />
    </span>
  );
}
