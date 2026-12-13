import type { ReactNode } from "react";

/** Small inline SVG icons (no icon library): 20px grid, 1.8 stroke, they take the text colour. */
function Svg({ children, size = 16, label }: { children: ReactNode; size?: number; label?: string }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={1.8} strokeLinecap="round" strokeLinejoin="round"
      aria-hidden={label ? undefined : true} role={label ? "img" : undefined} aria-label={label} className="ic">{children}</svg>
  );
}
type P = { size?: number };
export const IconSend = ({ size }: P) => <Svg size={size}><path d="M22 2 11 13" /><path d="M22 2 15 22l-4-9-9-4 20-7Z" /></Svg>;
export const IconStop = ({ size }: P) => <Svg size={size}><rect x="6" y="6" width="12" height="12" rx="2" fill="currentColor" /></Svg>;
export const IconCopy = ({ size }: P) => <Svg size={size}><rect x="9" y="9" width="12" height="12" rx="2" /><path d="M5 15V5a2 2 0 0 1 2-2h10" /></Svg>;
export const IconCheck = ({ size }: P) => <Svg size={size}><path d="m5 12 5 5 9-10" /></Svg>;
export const IconRetry = ({ size }: P) => <Svg size={size}><path d="M3 12a9 9 0 1 0 3-6.7" /><path d="M3 4v5h5" /></Svg>;
export const IconSearch = ({ size }: P) => <Svg size={size}><circle cx="11" cy="11" r="7" /><path d="m21 21-4.3-4.3" /></Svg>;
export const IconUser = ({ size }: P) => <Svg size={size}><circle cx="12" cy="8" r="4" /><path d="M4 21a8 8 0 0 1 16 0" /></Svg>;
export const IconBot = ({ size }: P) => <Svg size={size}><rect x="4" y="8" width="16" height="12" rx="3" /><path d="M12 8V4" /><circle cx="12" cy="3" r="1" /><path d="M9 14h.01M15 14h.01" /></Svg>;
export const IconBook = ({ size }: P) => <Svg size={size}><path d="M4 5a2 2 0 0 1 2-2h13v16H6a2 2 0 0 0-2 2V5Z" /><path d="M4 19a2 2 0 0 1 2-2h13" /></Svg>;
export const IconBeaker = ({ size }: P) => <Svg size={size}><path d="M9 3h6M10 3v6L4.5 19a1.5 1.5 0 0 0 1.3 2h12.4a1.5 1.5 0 0 0 1.3-2L14 9V3" /><path d="M7.5 14h9" /></Svg>;
export const IconShield = ({ size }: P) => <Svg size={size}><path d="M12 3 4 6v6c0 5 3.4 8 8 9 4.6-1 8-4 8-9V6l-8-3Z" /><path d="m9 12 2 2 4-4" /></Svg>;
export const IconInfo = ({ size }: P) => <Svg size={size}><circle cx="12" cy="12" r="9" /><path d="M12 11v5M12 8h.01" /></Svg>;
export const IconAlert = ({ size }: P) => <Svg size={size}><path d="M12 3 2 20h20L12 3Z" /><path d="M12 10v4M12 17h.01" /></Svg>;
export const IconBack = ({ size }: P) => <Svg size={size}><path d="m15 18-6-6 6-6" /></Svg>;
/** One icon per source file type shown in the list: markdown/text, PDF, table, database. */
export const IconFile = ({ size }: P) => <Svg size={size}><path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8l-5-5Z" /><path d="M14 3v5h5M9 13h6M9 17h6" /></Svg>;
export const IconPdf = ({ size }: P) => <Svg size={size}><path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8l-5-5Z" /><path d="M14 3v5h5" /><path d="M8 17v-4h1.5a1.2 1.2 0 0 1 0 2.4H8M13 17v-4h1a2 2 0 0 1 0 4h-1" /></Svg>;
export const IconTable = ({ size }: P) => <Svg size={size}><rect x="3" y="4" width="18" height="16" rx="2" /><path d="M3 10h18M3 15h18M9 4v16" /></Svg>;
export const IconDatabase = ({ size }: P) => <Svg size={size}><ellipse cx="12" cy="6" rx="8" ry="3" /><path d="M4 6v6c0 1.7 3.6 3 8 3s8-1.3 8-3V6M4 12v6c0 1.7 3.6 3 8 3s8-1.3 8-3v-6" /></Svg>;

export const fileIcon = (type: string, size?: number) =>
  type === "pdf" ? <IconPdf size={size} /> : type === "tbl" ? <IconTable size={size} /> : type === "db" ? <IconDatabase size={size} /> : <IconFile size={size} />;
export const fileLabel = (type: string) => ({ md: "Văn bản", pdf: "PDF", tbl: "Bảng", db: "Cơ sở dữ liệu" })[type] ?? type;
