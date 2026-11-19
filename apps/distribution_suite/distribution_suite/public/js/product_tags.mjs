export const tagHue = index => (210 + index * 137.50776405003785) % 360;

export function productTagHues(tags) {
  return new Map([...new Set((tags || '').split(',').filter(Boolean))].sort()
    .map((tag, index) => [tag, tagHue(index)]));
}
