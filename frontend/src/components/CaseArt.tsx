/** Original vector art. The two witnesses are always styled by seat, never by answer. */
export function Detective() {
  return (
    <svg
      aria-hidden="true"
      viewBox="0 0 300 265"
      className="sleuth"
      stroke="#121c38"
      strokeWidth="4.5"
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      <ellipse cx="153" cy="254" rx="127" ry="8" fill="#131b36" opacity=".5" stroke="none" />
      <path d="M56 244Q46 197 96 183L180 177Q225 189 230 247Z" fill="#ba6935" />
      <path d="M66 240L45 202L105 174L168 249L199 185L218 222L193 248" fill="#ffbd55" />
      <path d="M101 179L140 247L173 190" fill="#fff2cd" />
      <path d="M111 188L120 210L107 244L135 249L133 214L150 189" fill="#f05642" />
      <g className="sleuth-head">
        <path
          d="M54 92L56 35Q59 24 110 62Q137 48 181 61Q225 19 228 40L230 104C269 172 199 201 134 198C65 198 18 152 54 92Z"
          fill="#ffae4b"
        />
        <path d="M68 80L67 50L95 70M192 71L218 49L217 84" stroke="none" fill="#fa7050" />
        <path
          d="M51 96Q66 108 79 105L55 84M46 111L73 118L47 124M232 107L206 118L238 121M239 133L209 137L233 147"
          stroke="none"
          fill="#cb6237"
        />
        <path
          d="M53 156C55 139 88 139 101 134C128 120 143 141 157 145Q195 149 210 178C166 206 85 201 53 156"
          fill="#fff2cd"
          stroke="none"
        />
        <path d="M109 147L125 148L117 155Z" fill="#141d35" />
        <path d="M117 155Q106 169 97 157M117 155Q126 169 136 157" fill="none" strokeWidth="3" />
        <g fill="none" strokeWidth="3.2">
          <path d="M66 144L27 134M65 154L25 158M207 154L254 147M205 164L244 176" />
        </g>
        <g className="blink">
          <ellipse cx="162" cy="127" rx="7" ry="12" fill="#111934" />
          <circle cx="164" cy="123" r="3" stroke="none" fill="#fff" />
        </g>
        <ellipse cx="179" cy="146" rx="10" ry="5" fill="#f67d58" stroke="none" />
        <path d="M148 107Q159 100 170 106" fill="none" strokeWidth="4" />
        <g transform="rotate(8 140 67)">
          <path d="M58 76C63 5 177 -16 207 64L205 81Z" fill="#ffc65c" />
          <path d="M144 15Q179 26 180 70L206 71Q195 19 144 15" fill="#dc833c" stroke="none" />
          <path d="M64 54Q141 27 204 53L208 76L58 76Z" fill="#b35e34" />
          <path
            d="M119 12Q95 21 90 46M146 13Q175 30 171 46"
            fill="none"
            stroke="#ab6032"
            strokeDasharray="4 6"
            strokeWidth="2"
          />
          <path d="M51 69Q120 48 203 65Q226 72 215 82Q181 100 61 89Q-2 83 51 69" fill="#ffcc68" />
          <path d="M140 61Q114 57 137 37L157 25L161 52L181 37Q197 25 204 49L206 65Z" fill="#ffbd51" />
          <path d="M47 74L84 66" stroke="#fff2b1" />
        </g>
      </g>
      <g className="lens">
        <path d="M54 165L24 223" strokeWidth="22" />
        <path d="M54 165L24 223" stroke="#c26836" strokeWidth="12" />
        <circle cx="78" cy="129" r="47" fill="#f8b952" strokeWidth="6" />
        <circle cx="78" cy="129" r="37" fill="#abebf6" strokeWidth="4" />
        <ellipse cx="76" cy="130" rx="15" ry="21" fill="#192343" />
        <circle cx="82" cy="121" r="6" fill="white" stroke="none" />
        <path d="M49 126Q51 108 68 102M99 143L105 133" fill="none" stroke="white" strokeWidth="6" />
        <path d="M32 193C10 179 8 218 34 221Q67 227 63 202Q55 182 32 193" fill="#ffebc4" />
        <path d="M34 194L29 202M46 194L41 206" strokeWidth="3" />
      </g>
      <g transform="rotate(-5 184 225)">
        <path d="M115 249L89 194L147 194L159 204H270L251 256Z" fill="#d88038" />
        <path d="M138 235L134 196L256 190L244 228Z" fill="#fff6d3" />
        <path d="M115 249L146 209H280L251 256Z" fill="#ffd875" />
        <path d="M190 220L205 246M209 220L183 244" stroke="#e06139" strokeWidth="6" />
        <path d="M234 248Q224 231 247 225Q267 218 274 237Q278 259 253 259Q240 259 234 248" fill="#fff2d0" />
        <path d="M248 257L246 249M261 257L259 248" strokeWidth="3" />
      </g>
    </svg>
  );
}

export function Skyline() {
  return (
    <div className="nightscape" aria-hidden="true">
      <svg viewBox="0 0 550 300" className="sky" fill="none">
        <circle cx="351" cy="139" r="133" fill="#ffdb86" opacity=".06" />
        <circle cx="351" cy="139" r="118" fill="#ffdb86" opacity=".09" />
        <circle cx="351" cy="139" r="105" fill="#ffe5a3" />
        <path fill="#ffd079" d="M265 162h181q-18 78-95 82t-100-82" />
        <path
          d="M20 297v-51h58v-56h46v48h42v-87h13v-14h7v-17h4v17h10v14h10v94h66v-27h68v-45h39v30h39v-72h12v-9h16v9h12v38h36v-66h42v88h33v120"
          fill="#374b80"
        />
        <path
          d="M0 300l87-28h28v-35h75v26h56v-27h143v-19h64v-35h20v-23h8v-23h4v23h10v23h22v71h44v52"
          fill="#111d3c"
        />
        {[84, 100, 173, 198, 431, 451, 467, 487, 509, 526].map((x, i) => (
          <path
            key={x}
            d={`M${x} ${[204, 224, 163, 166, 145, 155, 201, 194, 114, 145][i]}v54`}
            stroke={i % 3 ? "#ffc963" : "#8fa5ed"}
            strokeDasharray="7 11"
            strokeWidth="5"
          />
        ))}
        <path
          d="M8 197Q57 204 88 147T155 75Q175 73 170 93T145 98T208 36"
          stroke="#acbcea"
          strokeWidth="2"
          strokeDasharray="5 7"
        />
        <g transform="translate(57 100) rotate(-14)">
          <rect x="2" y="6" width="68" height="80" fill="#101d38" rx="4" />
          <rect width="68" height="80" rx="4" fill="#fff6de" />
          <path d="M9 10H59V61H9Z" fill="#9ec8dd" />
          <circle cx="34" cy="29" r="12" fill="#273758" />
          <path d="M14 61Q17 28 51 46L56 61" fill="#273758" />
          <text x="34" y="53" textAnchor="middle" fontSize="21" fontWeight="800" fill="white">
            ?
          </text>
          <circle cx="38" cy="4" r="7" fill="#e45545" stroke="#1b233d" strokeWidth="2" />
        </g>
        {[
          [36, 62],
          [204, 106],
          [245, 20],
          [482, 71],
          [142, 179],
          [521, 40],
          [190, 35],
        ].map(([x, y], i) => (
          <path
            key={x}
            className="twinkle"
            style={{ animationDelay: `${i * 0.31}s` }}
            transform={`translate(${x} ${y}) scale(${i % 2 ? 1.1 : 0.6})`}
            d="M0-12Q1-1 11 0Q1 1 0 12Q-1 1-11 0Q-1-1 0-12"
            fill="#ffdb79"
          />
        ))}
      </svg>
      <Detective />
    </div>
  );
}

export function Witness({ seat }: { seat: "A" | "B" }) {
  const blue = seat === "A";
  return (
    <svg
      className="witness"
      aria-hidden="true"
      viewBox="0 0 90 90"
      fill="none"
      stroke="#17213a"
      strokeWidth="3.4"
      strokeLinejoin="round"
      strokeLinecap="round"
    >
      <rect x="2" y="2" width="86" height="86" rx="43" fill={blue ? "#b5d6ff" : "#ffe19d"} />
      <path d="M16 76Q44 38 74 76Q45 100 16 76" fill={blue ? "#5287e4" : "#f58258"} />
      <path d="M17 46Q8 13 40 14Q74 9 72 47Q75 71 45 71Q15 71 17 46" fill={blue ? "#fff6e4" : "#bd775b"} />
      {blue ? (
        <g>
          <path d="M16 44Q10 31 19 21Q33 1 63 17Q76 22 73 42L65 38L30 32L19 45Z" fill="#445b84" />
          <path d="M13 39Q14 30 44 30Q75 30 76 38V44Q44 36 13 45Z" fill="#9abfff" />
          <path d="M34 18L32 26M47 15L47 25M59 19L62 26" />
        </g>
      ) : (
        <path
          d="M19 45Q6 43 14 31Q8 18 25 19Q30 5 45 15Q59 5 65 21Q80 19 74 34Q81 44 69 46Q66 32 56 35Q50 39 43 32Q34 40 28 35Q22 35 19 45"
          fill="#47324b"
        />
      )}
      <g className="blink" fill="#17213a">
        <ellipse cx="33" cy="50" rx="1.6" ry="3" />
        <ellipse cx="56" cy="50" rx="1.6" ry="3" />
      </g>
      {blue && (
        <g strokeWidth="2.5">
          <circle cx="33" cy="50" r="10" />
          <circle cx="56" cy="50" r="10" />
          <path d="M43 49H46" />
        </g>
      )}
      <path d="M41 60Q45 63 49 60" strokeWidth="2.6" />
      <path d="M23 59H27M62 59H66" stroke="#ee8568" />
    </svg>
  );
}
