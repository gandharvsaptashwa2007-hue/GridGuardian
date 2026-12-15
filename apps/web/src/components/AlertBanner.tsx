import React, { useEffect, useState } from 'react';
import { soundManager } from '../utils/soundManager';

export interface AlertNotificationItem {
  id: string;
  level: 'watch' | 'high'; // watch = yellow alert, high = red alert
  title: string;
  message: string;
  counties: string[];
  timestamp: string;
  probability?: number;
}

interface AlertBannerProps {
  currentAlert: AlertNotificationItem | null;
  onDismiss: () => void;
  isMuted: boolean;
  onToggleMute: () => void;
}

export const AlertBanner: React.FC<AlertBannerProps> = ({
  currentAlert,
  onDismiss,
  isMuted,
  onToggleMute,
}) => {
  if (!currentAlert) return null;

  const isHigh = currentAlert.level === 'high';

  return (
    <div
      className={`fixed top-24 sm:top-20 left-3 right-3 sm:left-auto sm:right-6 z-50 sm:max-w-md sm:w-full animate-in slide-in-from-top-4 duration-300 rounded-xl shadow-2xl border backdrop-blur-xl p-3.5 sm:p-4 flex flex-col gap-2.5 ${
        isHigh
          ? 'bg-rose-950/90 border-rose-500/80 shadow-rose-950/60 ring-2 ring-rose-500/40 text-rose-100'
          : 'bg-amber-950/90 border-amber-500/70 shadow-amber-950/50 ring-1 ring-amber-500/40 text-amber-100'
      }`}
      role="alert"
    >
      <div className="flex items-start justify-between gap-3">
        <div className="flex items-center gap-2.5">
          <div
            className={`w-9 h-9 rounded-lg flex items-center justify-center flex-shrink-0 ${
              isHigh ? 'bg-rose-500/30 text-rose-300 animate-pulse' : 'bg-amber-500/30 text-amber-300'
            }`}
          >
            {isHigh ? (
              <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
                <path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z" />
                <line x1="12" y1="9" x2="12" y2="13" />
                <line x1="12" y1="17" x2="12.01" y2="17" />
              </svg>
            ) : (
              <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
                <circle cx="12" cy="12" r="10" />
                <line x1="12" y1="8" x2="12" y2="12" />
                <line x1="12" y1="16" x2="12.01" y2="16" />
              </svg>
            )}
          </div>
          <div>
            <div className="flex items-center gap-2">
              <span
                className={`text-[10px] font-extrabold uppercase px-2 py-0.5 rounded tracking-wider ${
                  isHigh ? 'bg-rose-500 text-white animate-bounce' : 'bg-amber-500 text-slate-950 font-bold'
                }`}
              >
                {isHigh ? 'CRITICAL RED ALERT' : 'WATCH ELEVATED ALERT'}
              </span>
              <span className="text-[11px] text-slate-400 font-mono">
                {new Date(currentAlert.timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
              </span>
            </div>
            <h4 className="text-sm font-bold text-white mt-1 leading-tight">{currentAlert.title}</h4>
          </div>
        </div>

        <div className="flex items-center gap-1.5 flex-shrink-0">
          <button
            onClick={onToggleMute}
            className="p-1.5 rounded-lg bg-black/30 hover:bg-black/50 text-slate-300 transition-colors"
            title={isMuted ? 'Unmute Audio Alarms' : 'Mute Audio Alarms'}
          >
            {isMuted ? (
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                <line x1="1" y1="1" x2="23" y2="23" />
                <path d="M9 9v3a3 3 0 0 0 5.12 2.12M15 9.34V4a3 3 0 0 0-5.94-.6" />
                <path d="M17 16.95A7 7 0 0 1 5 12v-2m14 0v2a7 7 0 0 1-.11 1.23" />
                <line x1="12" y1="19" x2="12" y2="23" />
                <line x1="8" y1="23" x2="16" y2="23" />
              </svg>
            ) : (
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                <polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5" />
                <path d="M19.07 4.93a10 10 0 0 1 0 14.14M15.54 8.46a5 5 0 0 1 0 7.07" />
              </svg>
            )}
          </button>
          <button
            onClick={onDismiss}
            className="p-1.5 rounded-lg bg-black/30 hover:bg-black/50 text-slate-300 transition-colors"
            title="Dismiss Alert"
          >
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <line x1="18" y1="6" x2="6" y2="18" />
              <line x1="6" y1="6" x2="18" y2="18" />
            </svg>
          </button>
        </div>
      </div>

      <p className="text-xs text-slate-300 leading-relaxed">{currentAlert.message}</p>

      {currentAlert.counties.length > 0 && (
        <div className="flex flex-wrap items-center gap-1.5 pt-1 border-t border-white/10">
          <span className="text-[11px] font-medium text-slate-400">Affected:</span>
          {currentAlert.counties.slice(0, 4).map((c, i) => (
            <span
              key={i}
              className={`text-[10px] font-mono px-1.5 py-0.5 rounded font-semibold ${
                isHigh ? 'bg-rose-500/20 text-rose-300 border border-rose-500/30' : 'bg-amber-500/20 text-amber-300 border border-amber-500/30'
              }`}
            >
              {c}
            </span>
          ))}
          {currentAlert.counties.length > 4 && (
            <span className="text-[10px] text-slate-400 font-mono">+{currentAlert.counties.length - 4} more</span>
          )}
        </div>
      )}
    </div>
  );
};
