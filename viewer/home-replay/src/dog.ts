export const DOG_KIND = "Dog";
export const DOG_PX = 46;

const LINE = "#5a2c12";
const CHESTNUT = "#b5562b";
const WHITE = "#fffaf3";
const EAR = "M-11 -15C-18 -18-24 -11-24 -3C-25 3-22 6-24 10C-22 13-24 17-21 20C-19 23-16 21-15 23C-12 23-12 19-11 16C-9 10-11 4-9 -1C-8 -7-7 -12-11 -15Z";
const PATCH = "M-14 -5C-15 -13-9 -18-3 -17C-2 -12-4 -6-8 -2C-11 0-13 -2-14 -5Z";

export function dogMark(x: number, y: number): string {
  const scale = (DOG_PX / 64).toFixed(3);
  const both = (shape: string) => `${shape}<g transform="scale(-1 1)">${shape}</g>`;
  return `<g class="dog" transform="translate(${x} ${y}) scale(${scale})">` +
    `<ellipse cx="0" cy="15" rx="14" ry="8" fill="${WHITE}" stroke="${LINE}" stroke-width="1.4"/>` +
    both(`<ellipse cx="-6" cy="21" rx="4.5" ry="3" fill="${WHITE}" stroke="${LINE}" stroke-width="1.3"/>`) +
    `<ellipse cx="0" cy="-3" rx="15" ry="14" fill="${WHITE}" stroke="${LINE}" stroke-width="1.4"/>` +
    both(`<path d="${PATCH}" fill="${CHESTNUT}"/>`) +
    `<ellipse cx="0" cy="-13.5" rx="2.2" ry="1.7" fill="${CHESTNUT}"/>` +
    both(`<path d="${EAR}" fill="${CHESTNUT}" stroke="${LINE}" stroke-width="1.4" stroke-linejoin="round"/>`) +
    both(`<circle cx="-6" cy="-5" r="3.3" fill="#2b1a12"/><circle cx="-5" cy="-6.2" r="1.1" fill="#fff"/>`) +
    both(`<ellipse cx="-8.5" cy="3" rx="2.2" ry="1.3" fill="#f4a99a" opacity="0.8"/>`) +
    `<ellipse cx="0" cy="3.5" rx="6.5" ry="4.8" fill="${WHITE}"/>` +
    `<ellipse cx="0" cy="1.4" rx="2.7" ry="2" fill="#1d1d1d"/>` +
    `<ellipse cx="0" cy="7.2" rx="1.5" ry="1.3" fill="#ef8080"/>` +
    `<path d="M-3.2 4.8Q-1.6 7 0 4.9Q1.6 7 3.2 4.8" fill="none" stroke="${LINE}" stroke-width="1.1" stroke-linecap="round"/>` +
    "</g>";
}
