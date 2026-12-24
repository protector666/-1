import type {Character} from "../types";

// Same number and guest marker in WebGL and in the canvas fallback.
export function paintSeat(c: CanvasRenderingContext2D, seat: number, character?: Character) {
  const guest = character?.tag === "特邀嘉宾";
  c.fillStyle = "#29264b";
  c.beginPath(); c.roundRect(2,2,92,48,17); c.fill();
  if (guest) {
    c.fillStyle = "#ffda73";
    c.beginPath(); c.roundRect(6,6,84,40,13); c.fill();
    c.fillStyle = "#29264b";
    c.beginPath();
    for (let i=0; i<10; i++) {
      const angle = i*Math.PI/5, r = i%2 ? 6.5 : 14;
      c.lineTo(23+r*Math.sin(angle),26-r*Math.cos(angle));
    }
    c.fill();
  } else {
    c.fillStyle = character?.color || "#c2acf0";
    c.fillRect(10,16,9,20);
    c.fillStyle = "white";
  }
  c.font = "bold 32px monospace";
  c.textAlign = "center";
  c.fillText(String(seat+1).padStart(2,"0"), guest ? 60 : 54, 37);
}
