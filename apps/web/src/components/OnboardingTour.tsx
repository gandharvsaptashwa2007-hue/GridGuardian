import React, { useEffect, useState, useCallback } from 'react';

export interface TourStep {
  targetSelector: string;
  title: string;
  description: string;
  placement?: 'top' | 'bottom' | 'left' | 'right';
  actionBefore?: () => void;
}

interface OnboardingTourProps {
  isOpen: boolean;
  onClose: () => void;
  steps: TourStep[];
}

export const OnboardingTour: React.FC<OnboardingTourProps> = ({
  isOpen,
  onClose,
  steps,
}) => {
  const [currentStepIndex, setCurrentStepIndex] = useState(0);
  const [targetRect, setTargetRect] = useState<DOMRect | null>(null);

  const step = steps[currentStepIndex];

  const updateTargetRect = useCallback(() => {
    if (!isOpen || !step) return;

    if (step.actionBefore) {
      step.actionBefore();
    }

    const element = document.querySelector(step.targetSelector);
    if (element) {
      // Smoothly scroll target into view if needed
      element.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
      const rect = element.getBoundingClientRect();
      setTargetRect(rect);
    } else {
      setTargetRect(null);
    }
  }, [isOpen, step]);

  useEffect(() => {
    if (!isOpen) {
      setCurrentStepIndex(0);
      return;
    }

    // Small delay to allow any tab switching/rendering
    const timer = setTimeout(() => {
      updateTargetRect();
    }, 100);

    const handleResizeOrScroll = () => {
      updateTargetRect();
    };

    window.addEventListener('resize', handleResizeOrScroll);
    window.addEventListener('scroll', handleResizeOrScroll);

    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        onClose();
      } else if (e.key === 'ArrowRight') {
        handleNext();
      } else if (e.key === 'ArrowLeft') {
        handlePrev();
      }
    };

    window.addEventListener('keydown', handleKeyDown);

    return () => {
      clearTimeout(timer);
      window.removeEventListener('resize', handleResizeOrScroll);
      window.removeEventListener('scroll', handleResizeOrScroll);
      window.removeEventListener('keydown', handleKeyDown);
    };
  }, [isOpen, currentStepIndex, updateTargetRect]);

  if (!isOpen || !step) return null;

  const handleNext = () => {
    if (currentStepIndex < steps.length - 1) {
      setCurrentStepIndex((prev) => prev + 1);
    } else {
      onClose();
    }
  };

  const handlePrev = () => {
    if (currentStepIndex > 0) {
      setCurrentStepIndex((prev) => prev - 1);
    }
  };

  // Tooltip positioning calculations
  const padding = 8;
  const spotlightTop = targetRect ? Math.max(0, targetRect.top - padding) : 0;
  const spotlightLeft = targetRect ? Math.max(0, targetRect.left - padding) : 0;
  const spotlightWidth = targetRect ? targetRect.width + padding * 2 : 0;
  const spotlightHeight = targetRect ? targetRect.height + padding * 2 : 0;

  // Tooltip placement logic
  const preferredPlacement = step.placement || 'bottom';
  const windowWidth = typeof window !== 'undefined' ? window.innerWidth : 1200;
  const windowHeight = typeof window !== 'undefined' ? window.innerHeight : 800;
  const isMobile = windowWidth < 640;
  const tooltipWidth = Math.min(360, windowWidth - 24);

  let tooltipStyle: React.CSSProperties = {
    position: 'fixed',
    zIndex: 9999,
  };

  if (isMobile) {
    // On mobile, pin cleanly above bottom edge (or top if spotlight is near bottom)
    tooltipStyle.left = '12px';
    tooltipStyle.right = '12px';
    if (targetRect && targetRect.top > windowHeight * 0.52) {
      tooltipStyle.top = '16px';
    } else {
      tooltipStyle.bottom = '16px';
    }
  } else if (targetRect) {
    if (preferredPlacement === 'bottom' && spotlightTop + spotlightHeight + 220 < windowHeight) {
      tooltipStyle.top = `${spotlightTop + spotlightHeight + 16}px`;
      tooltipStyle.left = `${Math.min(Math.max(16, spotlightLeft + (spotlightWidth - tooltipWidth) / 2), windowWidth - tooltipWidth - 20)}px`;
    } else if (preferredPlacement === 'top' && spotlightTop > 240) {
      tooltipStyle.bottom = `${windowHeight - spotlightTop + 16}px`;
      tooltipStyle.left = `${Math.min(Math.max(16, spotlightLeft + (spotlightWidth - tooltipWidth) / 2), windowWidth - tooltipWidth - 20)}px`;
    } else if (preferredPlacement === 'left' && spotlightLeft > tooltipWidth + 30) {
      tooltipStyle.top = `${Math.min(Math.max(20, spotlightTop), windowHeight - 260)}px`;
      tooltipStyle.right = `${windowWidth - spotlightLeft + 16}px`;
    } else if (preferredPlacement === 'right' && spotlightLeft + spotlightWidth + tooltipWidth + 30 < windowWidth) {
      tooltipStyle.top = `${Math.min(Math.max(20, spotlightTop), windowHeight - 260)}px`;
      tooltipStyle.left = `${spotlightLeft + spotlightWidth + 16}px`;
    } else {
      // Fallback: center in viewport or place below
      tooltipStyle.top = `${Math.min(spotlightTop + spotlightHeight + 16, windowHeight - 260)}px`;
      tooltipStyle.left = `${Math.min(Math.max(16, (windowWidth - tooltipWidth) / 2), windowWidth - tooltipWidth - 20)}px`;
    }
  } else {
    // If element not found, center modal
    tooltipStyle.top = '50%';
    tooltipStyle.left = '50%';
    tooltipStyle.transform = 'translate(-50%, -50%)';
  }

  return (
    <div className="fixed inset-0 z-[9990] overflow-hidden pointer-events-auto">
      {/* Semi-transparent dark overlay with spotlight cutout */}
      <svg className="absolute inset-0 w-full h-full pointer-events-none" style={{ filter: 'drop-shadow(0 0 10px rgba(0,0,0,0.5))' }}>
        <defs>
          <mask id="spotlight-mask">
            {/* White covers entire screen (opaque) */}
            <rect x="0" y="0" width="100%" height="100%" fill="white" />
            {/* Black cutout reveals the element underneath */}
            {targetRect && (
              <rect
                x={spotlightTop ? spotlightLeft : 0}
                y={spotlightTop}
                width={spotlightWidth}
                height={spotlightHeight}
                rx="12"
                ry="12"
                fill="black"
              />
            )}
          </mask>
        </defs>
        {/* Full overlay with mask */}
        <rect
          x="0"
          y="0"
          width="100%"
          height="100%"
          fill="rgba(5, 10, 20, 0.78)"
          mask="url(#spotlight-mask)"
        />
      </svg>

      {/* Spotlight Ring Border with subtle pulsing glow */}
      {targetRect && (
        <div
          className="fixed pointer-events-none transition-all duration-300 ease-out rounded-xl ring-2 ring-sky-400 ring-offset-2 ring-offset-transparent shadow-[0_0_35px_rgba(56,189,248,0.45)]"
          style={{
            top: `${spotlightTop}px`,
            left: `${spotlightLeft}px`,
            width: `${spotlightWidth}px`,
            height: `${spotlightHeight}px`,
            zIndex: 9995,
          }}
        />
      )}

      {/* Floating Tooltip Dialog Box */}
      <div
        style={tooltipStyle}
        className="w-[calc(100vw-24px)] sm:w-[360px] bg-slate-900/95 backdrop-blur-xl border border-sky-500/40 rounded-2xl shadow-2xl p-4 sm:p-5 text-slate-100 flex flex-col gap-3 sm:gap-3.5 transition-all duration-300 ease-out animate-in fade-in zoom-in-95"
      >
        {/* Header: Step counter & close button */}
        <div className="flex items-center justify-between border-b border-white/[0.08] pb-2.5">
          <div className="flex items-center gap-2">
            <span className="w-2 h-2 rounded-full bg-sky-400 animate-pulse" />
            <span className="text-[11px] font-mono uppercase tracking-wider text-sky-400 font-bold bg-sky-950/80 px-2 py-0.5 rounded border border-sky-800/60">
              Step {currentStepIndex + 1} of {steps.length}
            </span>
          </div>
          <button
            onClick={onClose}
            className="text-slate-400 hover:text-white p-1 rounded-lg hover:bg-slate-800 transition-colors"
            title="Close Tour (Esc)"
          >
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
              <line x1="18" y1="6" x2="6" y2="18"></line>
              <line x1="6" y1="6" x2="18" y2="18"></line>
            </svg>
          </button>
        </div>

        {/* Content */}
        <div className="flex flex-col gap-1.5">
          <h4 className="text-base font-bold text-white tracking-tight flex items-center gap-2">
            {step.title}
          </h4>
          <p className="text-xs text-slate-300 leading-relaxed font-sans">
            {step.description}
          </p>
        </div>

        {/* Footer Navigation Buttons */}
        <div className="flex items-center justify-between pt-2 border-t border-white/[0.08]">
          <button
            onClick={onClose}
            className="text-xs text-slate-400 hover:text-slate-200 font-medium px-2 py-1 rounded transition-colors"
          >
            Skip Tour
          </button>

          <div className="flex items-center gap-2">
            {currentStepIndex > 0 && (
              <button
                onClick={handlePrev}
                className="px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-200 border border-white/[0.08] text-xs font-semibold transition-all"
              >
                Previous
              </button>
            )}
            <button
              onClick={handleNext}
              className="px-3.5 py-1.5 rounded-lg bg-gradient-to-r from-sky-500 to-emerald-500 hover:from-sky-400 hover:to-emerald-400 text-slate-950 text-xs font-bold shadow-md shadow-sky-500/20 transition-all flex items-center gap-1.5"
            >
              <span>{currentStepIndex === steps.length - 1 ? 'Finish Tour' : 'Next'}</span>
              <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="3">
                <polyline points="9 18 15 12 9 6"></polyline>
              </svg>
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};
