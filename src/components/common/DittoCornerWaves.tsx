import React from 'react';

export const DittoCornerWaves: React.FC = () => {
  return (
    <div className="pointer-events-none fixed inset-0 z-0 overflow-hidden" aria-hidden="true">
      {/* Top-Right Sweeping Crimson Wave + Mecha Gold Ribbon */}
      <svg
        className="ditto-wave-tr absolute right-0 top-0 h-[340px] w-[340px] sm:h-[440px] sm:w-[440px]"
        viewBox="0 0 400 400"
        fill="none"
      >
        <path
          d="M110 0C160 88 228 130 315 162C358 178 382 204 400 245V0H110Z"
          fill="#B51F3A"
          fillOpacity="0.88"
        />
        <path
          d="M84 0C138 98 212 146 306 180C352 197 378 224 400 268"
          stroke="#D8B83F"
          strokeWidth="4"
          strokeLinecap="round"
        />
        <path
          d="M150 0C194 72 252 108 332 136C366 148 384 166 400 192"
          stroke="#5551A6"
          strokeOpacity="0.45"
          strokeWidth="2"
        />
      </svg>

      {/* Bottom-Left Sweeping Crimson Wave + Mecha Gold Ribbon */}
      <svg
        className="ditto-wave-bl absolute bottom-0 left-0 h-[320px] w-[320px] sm:h-[420px] sm:w-[420px]"
        viewBox="0 0 400 400"
        fill="none"
      >
        <path
          d="M0 155C48 192 92 214 148 232C228 258 282 308 318 400H0V155Z"
          fill="#B51F3A"
          fillOpacity="0.88"
        />
        <path
          d="M0 132C54 174 102 198 162 218C246 246 302 300 340 400"
          stroke="#D8B83F"
          strokeWidth="4"
          strokeLinecap="round"
        />
        <path
          d="M0 192C38 220 76 238 124 254C194 277 242 320 274 400"
          stroke="#187D83"
          strokeOpacity="0.45"
          strokeWidth="2"
        />
      </svg>
    </div>
  );
};
