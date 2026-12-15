import { describe, expect, it } from 'vitest';
import { formatCurrency, formatNumber, formatPercent } from './format';

describe('format utilities', () => {
  it('formats currency across scales', () => {
    expect(formatCurrency(2297200.86)).toBe('$2.30M');
    expect(formatCurrency(12500)).toBe('$12.5K');
    expect(formatCurrency(-450.5)).toBe('-$450.50');
    expect(formatCurrency(null)).toBe('N/A');
  });

  it('formats numbers and percentages', () => {
    expect(formatNumber(5009)).toBe('5,009');
    expect(formatPercent(12.468, 2)).toBe('12.47%');
    expect(formatPercent(undefined)).toBe('N/A');
  });
});
