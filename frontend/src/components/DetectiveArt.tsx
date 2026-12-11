/** Decorative, original SVG art. No external assets or animation libraries. */
export function DetectiveArt({ small = false }: { small?: boolean }) {
  return <svg className={small ? "ss-detective ss-detective-small" : "ss-detective"} viewBox="0 0 290 230" fill="none" aria-hidden="true" focusable="false">
    <path d="M27 191c29 13 67 19 119 19s99-8 122-20" stroke="#93C5FD" strokeWidth="2" strokeDasharray="5 8" opacity=".7"/>
    <g className="ss-art-spark"><path d="M246 43v24m-12-12h24M44 74v16m-8-8h16" stroke="#FCD34D" strokeWidth="3" strokeLinecap="round"/><circle cx="235" cy="112" r="3" fill="#FCD34D"/></g>
    <g className="ss-art-book">
      <rect x="65" y="46" width="147" height="149" rx="18" fill="#172554" transform="rotate(6 65 46)"/>
      <rect x="58" y="36" width="147" height="149" rx="18" fill="#FEF3C7" stroke="#172554" strokeWidth="3" transform="rotate(-5 58 36)"/>
      <path d="M82 42v137" stroke="#FCA5A5" strokeWidth="2"/>
      <path d="M94 65h91m-91 21h91m-91 21h91m-91 21h91m-91 21h91" stroke="#CBD5E1" strokeWidth="2" strokeLinecap="round"/>
      <path d="M85 49h-17m17 27h-17m17 27h-17m17 27h-17m17 27h-17" stroke="#64748B" strokeWidth="4" strokeLinecap="round"/>
      <path d="m105 91 8 8 15-18m-23 47 8 8 15-18" stroke="#0F766E" strokeWidth="4" strokeLinecap="round" strokeLinejoin="round"/>
      <path d="M145 91h30m-30 37h30" stroke="#334155" strokeWidth="4" strokeLinecap="round"/>
      <path d="M110 161q26 10 56-5" stroke="#334155" strokeWidth="3" strokeLinecap="round"/>
    </g>
    <g className="ss-art-glass"><path d="m199 145 37 39" stroke="#172554" strokeWidth="18" strokeLinecap="round"/><path d="m199 145 37 39" stroke="#F59E0B" strokeWidth="11" strokeLinecap="round"/><circle cx="173" cy="116" r="41" fill="#DBEAFE" fillOpacity=".88" stroke="#172554" strokeWidth="9"/><path d="M148 107q4-13 16-17" stroke="white" strokeWidth="6" strokeLinecap="round"/><circle cx="162" cy="117" r="3.5" fill="#172554"/><circle cx="182" cy="117" r="3.5" fill="#172554"/><path d="M166 128q6 5 12 0" stroke="#172554" strokeWidth="2.5" strokeLinecap="round"/></g>
    <path className="ss-art-loop" pathLength="1" d="M30 120Q10 163 45 180Q72 194 82 165" stroke="#FCA5A5" strokeWidth="3" strokeLinecap="round" strokeDasharray="1"/>
  </svg>;
}
