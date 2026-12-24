import type { Character, Frame, Palette, Replay } from "../types";
import {paintSeat} from "./seatBadge";
import {sample,wideCamera} from "./timeline.mjs";
type Ctx = CanvasRenderingContext2D;
const cells: [number, number][] = [];
for (let q = -5; q <= 5; q++)
  for (let r = -5; r <= 5; r++) if (Math.abs(q + r) <= 5) cells.push([q, r]);
const faces = [
  ["#ff80b0", "#d9538e", "#a63875"],
  ["#ffd079", "#e1a04b", "#ba783b"],
  ["#77eee1", "#39bcb9", "#319aa8"],
];
const point = (q: number, r: number, size: number) => [
  (q + r * 0.5) * 1.73205 * size,
  r * 1.5 * size * 0.61,
];
function poly(c: Ctx, points: number[][], fill: string) {
  c.beginPath();
  points.forEach(([x, y], i) => (i ? c.lineTo(x, y) : c.moveTo(x, y)));
  c.closePath();
  c.fillStyle = fill;
  c.fill();
}
function ellipse(
  c: Ctx,
  x: number,
  y: number,
  rx: number,
  ry: number,
  color: string,
) {
  c.fillStyle = color;
  c.beginPath();
  c.ellipse(x, y, rx, ry, 0, 0, Math.PI * 2);
  c.fill();
}
function space(c: Ctx) {
  const sky = c.createLinearGradient(0, 0, 810, 510);
  sky.addColorStop(0, "#25244e");
  sky.addColorStop(0.5, "#373165");
  sky.addColorStop(1, "#443874");
  c.fillStyle = sky;
  c.fillRect(0, 0, 960, 540);
  const glow = c.createRadialGradient(475, 300, 15, 475, 300, 330);
  glow.addColorStop(0, "#7763a790");
  glow.addColorStop(1, "#52457a00");
  c.fillStyle = glow;
  c.fillRect(0, 0, 960, 540);
  for (let i = 0; i < 102; i++) {
    const x = (i * 3917 + 31) % 971,
      y = (i * i * 17 + i * 853) % 557,
      s = i % 13 === 0 ? 2 : 1;
    c.fillStyle = i % 3 === 0 ? "#ccbef5a8" : "#c8bde860";
    c.fillRect(x, y, s, s);
    if (i % 19 === 0) {
      c.fillRect(x - 3, y + 1, 8, 1);
      c.fillRect(x + 1, y - 3, 1, 8);
    }
  }
  // Orbital scenery sits behind the board and never encodes game state.
  c.save();
  c.translate(836, 107);
  c.rotate(-0.32);
  const planet = c.createLinearGradient(0, -26, 0, 25);
  planet.addColorStop(0, "#b3a5ea");
  planet.addColorStop(0.5, "#8174b8");
  planet.addColorStop(1, "#595085");
  c.fillStyle = planet;
  c.beginPath();
  c.arc(0, 0, 23, 0, Math.PI * 2);
  c.fill();
  c.strokeStyle = "#b8a6e1";
  c.lineWidth = 3.5;
  c.beginPath();
  c.ellipse(0, 0, 39, 8, 0, -0.27, Math.PI * 1.11);
  c.stroke();
  c.restore();
  for (const [x, y, s] of [
    [115, 220, 12],
    [811, 355, 9],
    [178, 413, 7],
    [727, 139, 5],
  ]) {
    poly(
      c,
      [
        [x, y - s],
        [x + s, y - 2],
        [x, y + 4],
        [x - s, y - 2],
      ],
      "#7469a5",
    );
    poly(
      c,
      [
        [x - s, y - 2],
        [x, y + 4],
        [x, y + s * 1.3],
      ],
      "#544976",
    );
    poly(
      c,
      [
        [x + s, y - 2],
        [x, y + 4],
        [x, y + s * 1.3],
      ],
      "#62568c",
    );
  }
  for (let i = 0; i < 3; i++) {
    c.strokeStyle = ["#a794dc28", "#a794dc19", "#a794dc10"][i];
    c.lineWidth = 1;
    c.beginPath();
    c.ellipse(480, 426, 250 + i * 59, 49 + i * 15, 0, 0, Math.PI * 2);
    c.stroke();
  }
}
function tile(
  c: Ctx,
  x: number,
  y: number,
  s: number,
  layer: number,
  ttl: number,
  t: number,
  idx: number,
) {
  const palette = faces[layer],
    rad = s * 0.963;
  const p = Array.from({ length: 6 }, (_, i) => {
    const a = ((i * 60 - 90) * Math.PI) / 180;
    return [x + rad * Math.cos(a), y + rad * 0.61 * Math.sin(a)];
  });
  const depth = s * 0.32;
  for (let i = 1; i <= 3; i++) {
    const a = p[i],
      b = p[i + 1];
    poly(
      c,
      [a, b, [b[0], b[1] + depth], [a[0], a[1] + depth]],
      i < 3 ? palette[2] : palette[1],
    );
  }
  const fill = ttl < 3 ? (ttl === 1 ? "#fff3c4" : "#b3f2dc") : palette[0];
  poly(c, p, fill);
  if (ttl === 3) {
    const shade = ["#ffffff19","#ffffff09","#334a7708","#ffffff00"][(idx * 17 + layer) % 4];
    poly(c, p, shade);
    if (idx % 7 === 2) {
      ellipse(c, x - s * .30, y - s * .10, s * .12, s * .035, "#ffffff65");
      ellipse(c, x - s * .10, y - s * .16, s * .045, s * .03, "#ffffff50");
    }
  }
  c.strokeStyle = "#ffffff59";
  c.lineWidth = 0.8;
  c.beginPath();
  c.moveTo(p[5][0], p[5][1]);
  c.lineTo(p[0][0], p[0][1]);
  c.lineTo(p[1][0], p[1][1]);
  c.stroke();
  if (ttl < 3) {
    c.strokeStyle = ttl === 1 ? "#af5c70" : "#549886";
    c.lineWidth = 1.5 + Math.sin(t * 4) * 0.35;
    c.beginPath();
    c.moveTo(x - s * 0.59, y - s * 0.22);
    c.lineTo(x - s * 0.04, y);
    c.lineTo(x - s * 0.18, y + s * 0.18);
    c.lineTo(x + s * 0.33, y + s * 0.36);
    c.stroke();
  }
}
function bean(
  c: Ctx,
  x: number,
  y: number,
  character: Character | undefined,
  seat: number,
  cd: number,
  s: number,
  leg = 0,
  arm = 0,
) {
  const color = character?.color ?? "#b7a2f4";
  c.save();
  c.translate(x, y);
  c.scale(s, s);
  ellipse(c, 0, 2, 14, 4, "#30245855");
  if (cd) {
    c.strokeStyle = "#ffffff99";
    c.lineWidth = 1.8;
    c.beginPath();
    c.ellipse(0, 1, 14, 4, 0, 0, (Math.PI * 2 * (4 - cd + 0.3)) / 4);
    c.stroke();
  }
  ellipse(c, -5 - 2*leg, -2*leg, 4, 3, "#3d3855");
  ellipse(c, 5 + 2*leg, 2*leg, 4, 3, "#3d3855");
  const body = c.createLinearGradient(-12, -15, 12, -7);
  body.addColorStop(0, "#fff");
  body.addColorStop(0.19, color);
  body.addColorStop(0.8, color);
  body.addColorStop(1, "#5e5881");
  c.fillStyle = body;
  c.strokeStyle = "#463855";
  c.lineWidth = 1.25;
  c.beginPath();
  c.roundRect(-11, -28, 22, 29, 10);
  c.fill();
  c.stroke();
  ellipse(c, -10 + 3*arm, -9 + 7*arm + 2*leg, 3.5, 6, color);
  ellipse(c, 10 - 3*arm, -9 + 7*arm - 2*leg, 3.5, 6, color);
  ellipse(c, 1, -18, 8.2, 6.4, "#fff9ee");
  ellipse(c, -2, -18, 1.25, 2.5, "#28253e");
  ellipse(c, 4, -18, 1.25, 2.5, "#28253e");
  c.translate(-12, -45);
  c.scale(.25, .25);
  paintSeat(c,seat,character);
  c.restore();
}
export function drawSampled(c:Ctx,replay:Replay,time:number,focus:number,palette:Palette,auto:boolean){
  const state=sample(replay,time);
  const camera=auto && focus<0 ? state.camera : wideCamera(state.drum,focus);
  const scale=960/camera.width;
  function project(x:number,y:number,z:number){
    x-=camera.target[0];y-=camera.target[1];z-=camera.target[2];
    if(replay.sideView)return [480+x*scale,270+(z*2-y*15)/Math.sqrt(229)*scale,(z*15+y*2)/Math.sqrt(229)];
    const near=x*.293+z*.956;
    return [480+(x*.956-z*.293)*scale,270+(near*.623-y*.782)*scale,near*.782+y*.623];
  }
  type Item={depth:number;paint:()=>void};
  const items:Item[]=[];
  space(c);
  for(const t of state.tiles){
    if(focus>=0 && t.layer!==focus)continue;
    const [x,y,depth]=project(t.x,t.y,t.z);
    const paint=()=>{
      c.globalAlpha=t.opacity;
      const top=Array.from({length:6},(_,i)=>{
        const angle=(i+.5)*Math.PI/3, radius=.97*t.scale, side=Math.sin(angle)*radius;
        return project(t.x+Math.cos(angle)*radius,t.y-side*Math.sin(t.tilt),t.z+side*Math.cos(t.tilt));
      });
      const colors=t.ice?["#9bdff7","#64afc9","#5296bc"]:faces[t.layer];
      const drop=.19*t.scale*scale;
      for(let i=0;i<6;i++){
        const a=top[i],b=top[(i+1)%6];
        if(b[0]>a[0])continue;
        poly(c,[a,b,[b[0],b[1]+drop],[a[0],a[1]+drop]],colors[1+i%2]);
      }
      poly(c,top,t.state===1?"#ffe5ab":t.state===2?"#c6efd7":colors[0]);
      if(t.state<3){
        c.strokeStyle="#71688b";c.lineWidth=Math.max(1,scale*.035);
        c.beginPath();c.moveTo(top[3][0],top[3][1]);c.lineTo(x+.1*scale,y);
        c.lineTo(x-.12*scale,y+.08*scale);c.lineTo(top[1][0],top[1][1]);c.stroke();
      }
      c.globalAlpha=1;
    };
    items.push({depth,paint});
  }
  for(const a of state.actors){
    if(!a.visible || (focus>=0 && a.layer!==focus && !(a.falling&&a.source===focus)))continue;
    const [x,y,depth]=project(a.x,a.y,a.z);
    if(a.landing){
      const [lx,ly,ld]=project(a.landing[0],a.landing[1],a.landing[2]);
      items.push({depth:ld+.02,paint:()=>{
        c.strokeStyle="#fff177";c.lineWidth=2.5;c.beginPath();
        c.ellipse(lx,ly,scale*.52,scale*.29,0,0,Math.PI*2);c.stroke();
      }});
    }
    if(a.shadowVisible??!a.falling){
      const [sx,sy,sd]=project(a.shadow[0],a.shadow[1],a.shadow[2]);
      items.push({depth:sd+.02,paint:()=>ellipse(c,sx,sy,scale*.36,scale*.16,"#36314b55")});
    }
    items.push({depth:depth+.2,paint:()=>{
      c.save();c.translate(x,y);
      if(a.hip)c.rotate(replay.sideView?-(a.roll||0):-(a.roll||0)*.956-a.tilt*.293);
      else c.rotate(a.pitch*.83*Math.sin(a.yaw+.35)+.2*Math.sin(a.tilt));
      const cd=replay.frames[Math.floor(state.time)].players[a.seat].cd*(replay.stepHz?4/54:1);
      c.scale(1,a.squash);bean(c,0,0,palette[a.bot],a.seat,cd,scale*.036,a.leg,a.arm);c.restore();
    }});
  }
  items.sort((a,b)=>a.depth-b.depth).forEach(item=>item.paint());
}
export function drawHex(
  c: Ctx,
  frame: Frame,
  prev: Frame,
  progress: number,
  focus: number,
  palette: Palette,
  mini = false,
) {
  c.clearRect(0, 0, 960, 540);
  if (!mini) space(c);
  const layers = focus < 0 ? [0, 1, 2] : [focus];
  const size = mini ? 46 : focus < 0 ? 29.5 : 36;
  const center = mini ? 270 : focus < 0 ? 352 : 284;
  for (const z of layers) {
    const cy = center - (focus < 0 ? z * 62 : 0),
      order = cells
        .map(([q, r], i) => ({ q, r, i }))
        .sort((a, b) => a.r - b.r || a.q - b.q);
    for (const { q, r, i } of order) {
      const value = Number(frame.tiles[z][i]);
      if (!value) continue;
      const [dx, dy] = point(q, r, size);
      tile(c, 480 + dx, cy + dy, size, z, value, frame.tick + progress, i);
    }
    const occupied = frame.players
      .filter((p) => p.alive && p.layer === z)
      .sort((a, b) => a.r - b.r || a.seat - b.seat);
    for (const p of occupied) {
      const old = prev.players[p.seat],
        f = progress;
      const [dx, dy] = point(
        old.q + (p.q - old.q) * f,
        old.r + (p.r - old.r) * f,
        size,
      );
      const hop =
        frame.actions?.[p.seat]?.type === "JUMP"
          ? Math.sin(f * Math.PI) * 19
          : 0;
      const fall = focus < 0 ? (old.layer - z) * 62 * (1 - f) : 0;
      const x = 480 + dx,
        y = cy + dy - fall - hop;
      if (mini) {
        ellipse(c, x, y, 14, 14, "#2a2446");
        ellipse(c, x, y, 9, 9, palette[p.bot]?.color ?? "#b7a2f4");
      } else bean(c, x, y, palette[p.bot], p.seat, p.cd, focus < 0 ? 1 : 1.12);
    }
  }
}
