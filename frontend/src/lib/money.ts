import type { Metric } from "./types";

const DECIMAL_MONEY = /^(-?)(\d+)(?:\.(\d{1,2}))?$/;

function parts(value: string) {
  const match = DECIMAL_MONEY.exec(value.trim());
  if (!match) throw new Error(`Invalid decimal money value: ${value}`);
  const [, sign, integer, fraction = ""] = match;
  return {
    sign,
    integer: integer.replace(/^0+(?=\d)/, ""),
    fraction: fraction.padEnd(2, "0"),
  };
}

export function formatMoney(value: string | null | undefined) {
  try {
    const { sign, integer, fraction } = parts(value ?? "0.00");
    const grouped = integer.replace(/\B(?=(\d{3})+(?!\d))/g, ".");
    return `${sign ? "-" : ""}R$\u00a0${grouped},${fraction}`;
  } catch {
    return "—";
  }
}

export function sumMoney(values: string[]) {
  const cents = values.reduce((total, value) => {
    const { sign, integer, fraction } = parts(value);
    const amount = BigInt(integer) * 100n + BigInt(fraction);
    return total + (sign ? -amount : amount);
  }, 0n);
  const negative = cents < 0n;
  const absolute = negative ? -cents : cents;
  return `${negative ? "-" : ""}${absolute / 100n}.${String(absolute % 100n).padStart(2, "0")}`;
}

export interface ChartMetric {
  label: string;
  value: number;
  exactValue: string;
}

export function chartMetrics(metrics: Metric[]): ChartMetric[] {
  return metrics.map((metric) => {
    const value = Number(metric.value);
    if (!Number.isFinite(value))
      throw new Error("Chart metric is outside the finite range.");
    return { label: metric.label, value, exactValue: metric.value };
  });
}
