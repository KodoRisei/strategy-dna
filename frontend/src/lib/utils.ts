import { type ClassValue, clsx } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export function formatPercent(value: number | null, decimals = 1): string {
  if (value === null || value === undefined) return "—";
  return `${(value * 100).toFixed(decimals)}%`;
}

export function formatNumber(value: number | null, decimals = 2): string {
  if (value === null || value === undefined) return "—";
  return value.toFixed(decimals);
}

export function confidenceLabel(confidence: number): string {
  if (confidence >= 0.8) return "High";
  if (confidence >= 0.5) return "Medium";
  if (confidence >= 0.3) return "Low";
  return "Very Low";
}

export function confidenceColor(confidence: number): string {
  if (confidence >= 0.8) return "text-green-700 bg-green-50";
  if (confidence >= 0.5) return "text-yellow-700 bg-yellow-50";
  if (confidence >= 0.3) return "text-orange-700 bg-orange-50";
  return "text-red-700 bg-red-50";
}
