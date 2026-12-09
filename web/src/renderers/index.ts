import { drawHex } from "./hexAGone";
export const renderers: Record<string, typeof drawHex> = {
  "hex-a-gone": drawHex,
};
