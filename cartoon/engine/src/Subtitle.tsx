import React from 'react';
import {activeWordIndex, splitSubtitleWords, wordState} from './pure';

/**
 * Bottom safe-area karaoke subtitle. Compact pill centred in the lower
 * safe margin (max 76% width, ~2.2% bottom margin) so it never covers a
 * small character's face; the active word is highlighted as dialogue
 * progress advances. Font size scales with stage width.
 */
export const Subtitle: React.FC<{
  text: string;
  /** 0..1 through the dialogue line */
  progress: number;
  width?: number;
  height?: number;
}> = ({text, progress, width = 1280, height = 720}) => {
  const words = splitSubtitleWords(text);
  const active = activeWordIndex(progress, words.length);
  const scale = width >= height ? width / 1280 : width / 720; // vertical: readable karaoke
  return (
    <div
      style={{
        position: 'absolute',
        left: 0,
        right: 0,
        bottom: Math.max(14, height * 0.022),
        display: 'flex',
        justifyContent: 'center',
        pointerEvents: 'none',
      }}
    >
      <div
        style={{
          maxWidth: width * 0.76,
          background: 'rgba(43,26,14,0.82)',
          borderRadius: 16 * scale,
          padding: `${7 * scale}px ${22 * scale}px`,
          fontFamily: 'NotoSansBengali',
          fontWeight: 700,
          fontSize: 31 * scale,
          lineHeight: 1.3,
          textAlign: 'center',
          boxShadow: '0 3px 10px rgba(0,0,0,0.35)',
        }}
      >
        {words.map((w, i) => (
          <span
            key={i}
            style={{color: wordState(i, active) === 'active' ? '#ffd23e' : wordState(i, active) === 'done' ? '#ffe9a8' : '#ffffff'}}
          >
            {w}
            {i < words.length - 1 ? ' ' : ''}
          </span>
        ))}
      </div>
    </div>
  );
};
