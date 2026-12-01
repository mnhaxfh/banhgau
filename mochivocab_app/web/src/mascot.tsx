import { useId } from 'react'

type Mood = 'happy' | 'waiting' | 'thinking' | 'sad' | 'celebrate'

export function Bear({ mood = 'happy', className = '' }: { mood?: Mood; className?: string }) {
  const card = useId()
  return (
    <svg className={className} viewBox="0 0 330 284" fill="none" aria-hidden="true">
      <defs>
        <linearGradient id={card} x1="170" y1="151" x2="258" y2="254" gradientUnits="userSpaceOnUse">
          <stop stopColor="#fff5b0"/><stop offset="1" stopColor="#ffdd70"/>
        </linearGradient>
      </defs>
      <ellipse cx="165" cy="262" rx="105" ry="14" fill="#184b9b" opacity=".12"/>
      <path d="M61 115c8-11 24-9 29 2 9-17 34-13 36 2 16-6 22 15 7 17H62c-14 0-14-19-1-21ZM247 79c6-14 25-15 33 1 12-6 25 7 17 16-3 4-8 4-12 4h-44c-13-3-10-21 6-21Z" fill="#fff" opacity=".76"/>
      <path d="M52 70v20m-10-10h20M282 116v22m-11-11h22M224 39v14m-7-7h14" stroke="#fffae8" strokeWidth="4" strokeLinecap="round"/>
      <g stroke="#9b592c" strokeWidth="4" strokeLinejoin="round">
        <path d="M94 226c-5-30 21-55 67-55s77 26 69 55c-7 21-29 28-67 28-38 0-65-8-69-28Z" fill="#d99a5b"/>
        <ellipse cx="104" cy="239" rx="26" ry="18" transform="rotate(-19 104 239)" fill="#e9ad6b"/>
        <ellipse cx="223" cy="239" rx="26" ry="18" transform="rotate(19 223 239)" fill="#e9ad6b"/>
        <path d="M67 101c-18-18-13-40 6-50 20-10 41-1 49 21m141 29c18-18 13-40-6-50-20-10-41-1-49 21" fill="#e4a264"/>
        <path d="M75 85a17 17 0 0 1 29-14m151 14a17 17 0 0 0-29-14" stroke="#b87342" strokeWidth="8" strokeLinecap="round"/>
        <path d="M64 126c0-40 39-66 100-66 65 0 100 27 100 66 0 43-40 66-101 66-64 0-99-25-99-66Z" fill="#efb776"/>
        <path d="M108 154c0-22 21-33 56-33 33 0 55 11 55 33 0 16-20 28-55 28-34 0-56-11-56-28Z" fill="#ffe4b8" stroke="none"/>
      </g>
      <path d="M95 143h10m118 0h10" stroke="#d37c5c" strokeWidth="6" opacity=".59" strokeLinecap="round"/>
      {mood === 'celebrate' ? (
        <path d="M116 123q7-12 14 0m68 0q7-12 14 0" stroke="#61341f" strokeWidth="4" strokeLinecap="round"/>
      ) : (
        <g fill="#61341f"><ellipse cx="122" cy="123" rx="5" ry={mood === 'waiting' ? 4 : 7}/><ellipse cx="205" cy="123" rx="5" ry={mood === 'waiting' ? 4 : 7}/></g>
      )}
      <path d="M154 135c0-6 20-6 20 0 0 4-6 9-10 9s-10-5-10-9Z" fill="#804528"/>
      <path d={mood === 'sad' ? 'M152 155q12-12 24 0' : mood === 'thinking' ? 'M161 152q10 5 16 0' : 'M152 149q12 15 24 0'} stroke="#804528" strokeWidth="3.5" strokeLinecap="round"/>
      <path d="M153 182c-23-16-35-11-31 8 3 14 10 15 31 3 20 12 30 11 33-3 4-19-8-24-30-8Z" fill="#fb7758" stroke="#a95637" strokeWidth="3"/>
      <rect x="149" y="179" width="13" height="17" rx="5" fill="#ff9b72" stroke="#a95637" strokeWidth="3"/>
      {mood === 'happy' && <g transform="rotate(12 231 215)">
        <rect x="201" y="174" width="63" height="82" rx="11" fill="#e3a843" stroke="#a97238" strokeWidth="3"/>
        <rect x="194" y="169" width="63" height="80" rx="10" fill={`url(#${card})`} stroke="#a97238" strokeWidth="3"/>
        <path d="M214 210 225 184l10 26m-18-8h15" stroke="#8054bc" strokeWidth="4" strokeLinecap="round" strokeLinejoin="round"/>
        <path d="M210 224h30m-30 8h19" stroke="#c08e50" strokeWidth="3" strokeLinecap="round"/>
        <ellipse cx="254" cy="222" rx="13" ry="11" fill="#efb776" stroke="#9b592c" strokeWidth="3"/>
      </g>}
    </svg>
  )
}
