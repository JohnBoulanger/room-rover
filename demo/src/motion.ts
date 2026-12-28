// The part of a gap to close in dt seconds, so a movement looks the same at any frame rate.
export const easing = (dt: number, rate: number): number => 1 - Math.exp(-dt * rate);

// The shortest turn from one heading to another, in radians.
export const turnBetween = (from: number, to: number): number => Math.atan2(Math.sin(to - from), Math.cos(to - from));

export const clamp = (value: number, low: number, high: number): number => Math.min(high, Math.max(low, value));
