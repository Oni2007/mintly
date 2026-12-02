// A small set of line icons, drawn inline so the app needs no icon library
// and no network. Decorative by default (hidden from screen readers).

const PATHS: Record<string, string> = {
  home: "M3 11.5 12 4l9 7.5M5.5 10v9.5h13V10",
  book: "M5 4.5h11a3 3 0 0 1 3 3v12H8a3 3 0 0 1-3-3v-12Zm0 12a3 3 0 0 1 3-3h11",
  chat: "M4.5 5.5h15v10h-8l-4.5 4v-4h-2.5v-10Z",
  wallet: "M4 7.5h14.5A1.5 1.5 0 0 1 20 9v9.5H5.5A1.5 1.5 0 0 1 4 17V7.5Zm0 0V6a1.5 1.5 0 0 1 1.5-1.5H17M16 13.5h.5",
  list: "M8 6.5h12M8 12h12M8 17.5h12M4 6.5h.01M4 12h.01M4 17.5h.01",
  lock: "M6.5 11h11v8.5h-11V11Zm2.5 0V8a3 3 0 0 1 6 0v3",
  check: "m5 12.5 4.5 4.5L19 7.5",
  clock: "M12 7.5V12l3 2m6-2a9 9 0 1 1-18 0 9 9 0 0 1 18 0Z",
  flame: "M12 3.5c.5 3.5 4.5 5 4.5 9.5a4.5 4.5 0 0 1-9 0c0-1.7.8-3 1.8-4 .2 1.6 1 2.3 1.7 2.5-.4-3.2.2-6 1-8Z",
  left: "m14.5 6-6 6 6 6",
  right: "m9.5 6 6 6-6 6",
  close: "M6 6l12 12M18 6 6 18",
  plus: "M12 5v14M5 12h14",
  logout: "M14 7V5H5v14h9v-2M10 12h10m0 0-3-3m3 3-3 3",
  external: "M13 5h6v6m0-6-8.5 8.5M10 6H5v13h13v-5",
};

interface Props {
  name: keyof typeof PATHS;
  size?: number;
}

export default function Icon({ name, size = 20 }: Props) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.8"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
      focusable="false"
    >
      <path d={PATHS[name]} />
    </svg>
  );
}
