// Audio Alert Manager with strict dismissal lock and HTML5 Web Audio fallback
class SoundManager {
  private softAudio: HTMLAudioElement | null = null;
  private seriousAudio: HTMLAudioElement | null = null;
  private isMuted: boolean = false;
  private audioCtx: AudioContext | null = null;
  private userDismissedCount: number = 0;
  private isPermanentlySilenced: boolean = false;

  constructor() {
    if (typeof window !== 'undefined') {
      try {
        this.softAudio = new Audio('/audio/soft-alarm.mp3');
        this.softAudio.preload = 'auto';
        this.softAudio.volume = 0.75;
      } catch (e) {
        console.warn('Soft audio could not be initialized:', e);
      }

      try {
        this.seriousAudio = new Audio('/audio/serious-alarm.wav');
        this.seriousAudio.preload = 'auto';
        this.seriousAudio.volume = 0.9;
      } catch (e) {
        console.warn('Serious audio could not be initialized:', e);
      }

      const savedMute = localStorage.getItem('gridguardian_muted');
      if (savedMute !== null) {
        this.isMuted = savedMute === 'true';
      }
    }
  }

  public getMuted(): boolean {
    return this.isMuted || this.isPermanentlySilenced;
  }

  public setMuted(muted: boolean) {
    this.isMuted = muted;
    try {
      localStorage.setItem('gridguardian_muted', String(muted));
      if (muted) {
        this.stopAll();
      }
    } catch (e) {
      // ignore storage error
    }
  }

  // Called when user clicks dismiss (x) or stop button
  public registerDismissal(): number {
    this.userDismissedCount += 1;
    this.stopAll();
    if (this.userDismissedCount >= 2) {
      // Enforce permanent silence and global banner suppress after two turn-off attempts
      this.isPermanentlySilenced = true;
      this.setMuted(true);
    }
    return this.userDismissedCount;
  }

  public isSilenced(): boolean {
    return this.isPermanentlySilenced;
  }

  public resetDismissals() {
    this.userDismissedCount = 0;
    this.isPermanentlySilenced = false;
  }

  public stopAll() {
    try {
      if (this.softAudio) {
        this.softAudio.pause();
        this.softAudio.currentTime = 0;
      }
      if (this.seriousAudio) {
        this.seriousAudio.pause();
        this.seriousAudio.currentTime = 0;
      }
      if (this.audioCtx && this.audioCtx.state === 'running') {
        this.audioCtx.suspend();
      }
    } catch (e) {
      // ignore
    }
  }

  // Synthesize a reliable tone in case browser audio element policies block the file
  private playFallbackTone(type: 'soft' | 'serious') {
    if (this.isMuted || this.isPermanentlySilenced) return;
    try {
      const AudioContextClass = window.AudioContext || (window as any).webkitAudioContext;
      if (!AudioContextClass) return;
      if (!this.audioCtx) {
        this.audioCtx = new AudioContextClass();
      }
      if (this.audioCtx.state === 'suspended') {
        this.audioCtx.resume();
      }

      const osc = this.audioCtx.createOscillator();
      const gain = this.audioCtx.createGain();
      osc.connect(gain);
      gain.connect(this.audioCtx.destination);

      if (type === 'soft') {
        osc.type = 'sine';
        osc.frequency.setValueAtTime(440, this.audioCtx.currentTime);
        osc.frequency.exponentialRampToValueAtTime(554.37, this.audioCtx.currentTime + 0.15);
        gain.gain.setValueAtTime(0.2, this.audioCtx.currentTime);
        gain.gain.exponentialRampToValueAtTime(0.001, this.audioCtx.currentTime + 0.4);
        osc.start();
        osc.stop(this.audioCtx.currentTime + 0.45);
      } else {
        osc.type = 'sawtooth';
        osc.frequency.setValueAtTime(880, this.audioCtx.currentTime);
        osc.frequency.linearRampToValueAtTime(440, this.audioCtx.currentTime + 0.3);
        osc.frequency.linearRampToValueAtTime(880, this.audioCtx.currentTime + 0.6);
        gain.gain.setValueAtTime(0.3, this.audioCtx.currentTime);
        gain.gain.exponentialRampToValueAtTime(0.01, this.audioCtx.currentTime + 0.8);
        osc.start();
        osc.stop(this.audioCtx.currentTime + 0.85);
      }
    } catch (e) {
      console.warn('Fallback tone failed:', e);
    }
  }

  public playSoftAlarm() {
    if (this.isMuted || this.isPermanentlySilenced) return;
    try {
      if (this.softAudio) {
        this.softAudio.currentTime = 0;
        const playPromise = this.softAudio.play();
        if (playPromise !== undefined) {
          playPromise.catch((err) => {
            console.warn('Audio element play interrupted, using fallback synthesizer:', err);
            this.playFallbackTone('soft');
          });
        }
      } else {
        this.playFallbackTone('soft');
      }
    } catch (e) {
      this.playFallbackTone('soft');
    }
  }

  public playSeriousAlarm() {
    if (this.isMuted || this.isPermanentlySilenced) return;
    try {
      if (this.seriousAudio) {
        this.seriousAudio.currentTime = 0;
        const playPromise = this.seriousAudio.play();
        if (playPromise !== undefined) {
          playPromise.catch((err) => {
            console.warn('Serious audio element play interrupted, using fallback synthesizer:', err);
            this.playFallbackTone('serious');
          });
        }
      } else {
        this.playFallbackTone('serious');
      }
    } catch (e) {
      this.playFallbackTone('serious');
    }
  }
}

export const soundManager = new SoundManager();
