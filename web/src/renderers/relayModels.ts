import * as T from "three";
import type {Outfit} from "./s4Cast";

// Original relay uniforms and practice helmets. Units match the stock voxel rigs.
// A box is centred on x/z and starts at y. Batch all blocks of one moving part
// into one geometry, with no material or geometry work in the playback loop.
const unit = .07;
const cube = new T.BoxGeometry().toNonIndexed().getAttribute("position");
const white = "#fffaf3", ink = "#202241", gold = "#ffc236", skin = "#ffdbc0";
const sides = [-1,1];
type Box = (x:number,y:number,z:number,w:number,h:number,d:number,c:string)=>void;

function rig() {
  const root = new T.Group();
  const material = new T.MeshStandardMaterial({vertexColors:true,roughness:.78,flatShading:true});
  function part(name:string, x:number, y:number, z:number, paint:(box:Box)=>void) {
    const positions:number[]=[], colors:number[]=[];
    const tint = new T.Color();
    paint((cx,bottom,cz,w,h,d,color)=>{
      tint.set(color);
      for (let i=0; i<cube.count; i++) {
        positions.push((cx+cube.getX(i)*w)*unit,(bottom+(cube.getY(i)+.5)*h)*unit,(cz+cube.getZ(i)*d)*unit);
        colors.push(tint.r,tint.g,tint.b);
      }
    });
    const geometry = new T.BufferGeometry();
    geometry.setAttribute("position",new T.Float32BufferAttribute(positions,3));
    geometry.setAttribute("color",new T.Float32BufferAttribute(colors,3));
    geometry.computeVertexNormals();
    const mesh = new T.Mesh(geometry,material);
    mesh.name=name;
    mesh.position.set(x*unit,y*unit,z*unit);
    root.add(mesh);
  }
  return {root,part};
}

const uniforms = {
  // hair, lowlight, highlight, jacket, trim, boots, eyes
  pepper:  ["#663e39","#3a2631","#a86a54","#fe6246","#ffd776","#48293d","#542434"],
  bolt:    ["#ffbc29","#d98213","#ffe58a","#282939","#f43f53","#171b32","#1e628a"],
  eclipse: ["#edf3ff","#a1acd5","#ffffff","#25285d","#60dffc","#20214f","#433682"],
  jade:    ["#cdb2f0","#9466d4","#eee1ff","#fcf8ff","#a683e8","#6440b2","#663caf"],
  prism:   ["#ff7c71","#c93881","#ffcc73","#ed4482","#53f0ee","#6c318e","#64306e"],
  aurora:  ["#5354cd","#282676","#899eff","#31499e","#ffce52","#29204e","#322362"],
};
type Runner = keyof typeof uniforms;

function sparkle(b:Box,x:number,y:number,z:number,c:string) {
  b(x,y-.47,z,1.08,.94,.48,c);
  b(x,y-1.08,z,.43,2.16,.46,c);
  b(x,y-.2,z,2.06,.4,.46,c);
}

function runnerHead(b:Box, style:Runner) {
  const [hair,shade,shine,,trim,,eye]=uniforms[style];
  b(0,0,-.18,6.9,5.1,5.8,skin);
  b(0,.15,-2.58,7.8,4.6,1.9,shade);
  b(0,4,-.12,8.1,2.28,6.6,hair);
  b(0,6.28,-.18,6.55,.72,5.03,hair);
  for (const s of sides) {
    b(3.48*s,.16,-.22,1.26,4.2,5.85,hair);
    b(3.07*s,1.1,2.63,.98,3.2,.76,hair);
    b(1.48*s,.99,2.76,.95,1.94,.18,eye);
    b(1.48*s-.17,2.36,2.88,.4,.43,.09,white);
    b(2.22*s,.74,2.76,.85,.41,.12,"#ff989d");
  }
  b(0,.6,2.76,.68,.23,.13,"#9b4753");
  b(-1.78,3.36,2.96,2.14,1.28,.86,hair);
  b(-.26,3.84,2.97,1,1.35,.94,hair);
  b(2.23,3.11,2.95,1.18,1.43,.83,hair);
  b(-1.65,5.46,3.19,1.75,.31,.12,shine);
  b(-.1,5.46,3.19,.62,.31,.12,shine);

  switch(style) {
    case "pepper": {
      // Red running visor with a cream stripe, short cocoa bob and ear pads.
      b(0,4.36,.02,8.36,.88,7.18,"#e13938");
      b(0,4.21,3.74,6.56,.39,1.66,"#ff5947");
      b(0,4.64,3.65,6.8,.21,.14,white);
      for(const s of sides) {
        b(s*3.43,-.75,-1.07,1.43,2.61,4.3,shade);
        b(s*4.22,1.17,.24,.86,2.1,2.18,"#ff7954");
        b(s*4.72,1.64,.24,.2,1.1,1.1,trim);
      }
      b(2,6.88,-1.02,2.14,.95,2.21,shade);
      b(2.6,7.55,-.85,1.1,.29,1.6,shine);
      break;
    }
    case "bolt": {
      // Single high ponytail, lightning yellow streaks and carbon headphones.
      b(0,5,-3.25,2.16,2.56,1.48,ink);
      b(.85,6.32,-4.04,3.4,1.73,1.98,hair);
      b(2.64,4.76,-4.35,2.8,2.85,1.69,hair);
      b(3.8,2.06,-4.22,1.92,3.79,1.71,shade);
      b(3.98,2.91,-3.4,1.1,2.8,.25,hair);
      for(const s of sides){
        b(s*4.08,1.16,0,1.39,2.81,2.88,ink);
        b(s*4.85,1.73,0,.25,1.69,1.46,trim);
        b(s*3.56,3.75,-.1,1.23,2.9,1.27,ink);
      }
      b(0,6.4,-.1,7.67,.97,1.32,ink);
      b(2.71,4.02,3.54,1.84,1.66,.48,ink);
      for(let j=0;j<3;j++) b(2.3+j*.4,4.18+j*.39,3.84,.57,.47,.15,white);
      break;
    }
    case "eclipse": {
      // A diagonal orbit and floating satellite above a two-tone cape.
      b(0,-3.33,-2.94,6.6,4.68,1.25,shade);
      b(0,-2.7,-3.52,5.6,6.79,.52,hair);
      b(0,-3.5,-3.65,4.62,1.18,.73,"#7b8ce7");
      b(0,-2.33,-3.78,5.74,1.28,.42,"#464593");
      for (let j=0;j<4;j++) b(-2.15+j*.79,.37+j*.61,-3.81,.82,.48,.23,shade);
      sparkle(b,.98,2.63,-3.98,"#5063b7");
      b(-3.4,-1.94,.65,1.04,3.98,1.78,hair);
      for(let j=0;j<5;j++)b(-3.85+j*.87,4.8+j*.55,3-j*.69,1.04,.68,1.14,"#373c83");
      b(.38,7.12,-.4,1.35,1.18,1.26,trim);
      b(3.12,2.18,2.93,1.24,2.92,.52,ink);
      sparkle(b,3.14,3.84,3.38,trim);
      break;
    }
    case "jade": {
      // Lavender braid, white relay wings and a silver hairband.
      for(let j=0;j<4;j++){
        b(-.7+j%2,-4.36+1.65*j,-3.48,4+j*.59,1.83,1.53,j%2?hair:shade);
        b(-2+j%2,-4.36+1.65*j,-4.19,1.14,1.67,.4,shine);
      }
      b(-.6,-4.48,-3.49,3.14,.67,1.72,trim);
      b(0,5.13,-.18,8.32,.53,7.04,"#dadde8");
      for(const s of sides) {
        b(s*3.34,-1.79,1.98,1.17,3.7,1.47,hair);
        b(s*3.96,3.75,1.48,1.12,2.55,1.88,white);
        b(s*4.68,5.15,1.46,.78,1.92,1.25,white);
        b(s*4.16,4.17,2.52,.74,1.23,.4,trim);
      }
      b(0,4.77,3.36,1.34,1.17,.49,shade);
      sparkle(b,0,5.59,3.78,"#fbf8ff");
      break;
    }
    case "prism": {
      // Sunrise relay cap, split ribbons and a small tuft.
      const spectrum=["#ff4373","#ff982a","#ffe457","#58d49a","#53b6ff","#a06aff"];
      spectrum.forEach((c,i)=>b((i-2.5)*1.1,5.14,.26,1.1,1.99,6.6,c));
      for (const s of sides){
        b(s*3.92,-1.13,-2.06,1.58,3.31,1.88,s===1?trim:"#ffb633");
        b(s*3.99,-1.6,-2,1.41,.64,1.61,shade);
        b(s*3.98,1.86,-1.95,1.89,.74,2,white);
      }
      b(.45,7.1,-1,.75,.84,.83,hair);
      b(1.12,7.74,-1,1.24,.52,.8,hair);
      b(2.97,3.34,3.18,1.65,1.84,.76,shade);
      sparkle(b,3,4.38,3.76,white);
      break;
    }
    case "aurora": {
      // A spectrum on the cape and a pair of sunset fins visible from above.
      const spectrum=["#e14483","#ff8849","#ffda4c","#3ce0c1","#348bf2","#7342ce"];
      spectrum.forEach((c,i)=>b((i-2.5)*1.1,-3.62+(i%3)*.44,-3.43,1.1,8.35,1.52,c));
      for(const s of sides) {
        b(3.39*s,-2.8,.76,1.24,4,2.46,shade);
        b(3.38*s,-2.94,.76,1.34,1.1,2.52,s>0?"#e14483":"#39d8e8");
        for(let j=0;j<3;j++) b((2.31+.8*j)*s,5.62+j*.68,.33,1.15,1.41,3.1,spectrum[s>0?5-j:j]);
      }
      b(0,5.1,3.27,5.64,.45,.37,gold);
      sparkle(b,0,5.48,3.69,white);
      break;
    }
  }
}

type Helmet = Exclude<Outfit,Runner>;
const shells = {
  frog:"#80dc77",panda:"#e9edfc",bee:"#ffcc46",fox:"#ff8b45",
  bunny:"#ffadd4",axolotl:"#be90fd",penguin:"#409bd3",robot:"#30c5ba",
};

function practiceHead(b:Box, key:Helmet) {
  const shell = shells[key];
  b(0,0,0,7.9,5.5,6.4,shell);
  b(0,5.5,0,6.5,.8,5.12,shell);
  b(0,.53,3.14,6.6,3.93,.77,white);
  b(0,.96,3.49,5.9,3.13,.62,ink);
  for (const s of sides) {
    b(s*1.38,1.69,3.83,.86,1.75,.14,"#a6fffd");
    switch(key) {
      case "frog":
        b(2.29*s,5.81,1.18,2.13,1.83,2.14,shell);
        b(2.29*s,6.18,2.25,1.13,.94,.34,ink);
        break;
      case "panda":
        b(3.02*s,5.01,0,2,2.43,2,ink);
        b(4*s,1.37,0,1,2.38,2.53,ink);
        break;
      case "bee":
        b(1.96*s,6.12,0,.53,1.61,.54,ink);
        b(1.96*s,7.56,0,1,1,1,ink);
        b(1.85*s,4.6,0,.84,1.83,6.56,ink);
        break;
      case "fox":
        b(2.67*s,5.46,0,2,1.83,2,shell);
        b(3.13*s,7.2,0,1.07,.82,2,ink);
        b(2.65*s,5.82,1.05,1.1,1.04,.33,white);
        break;
      case "bunny":
        b(1.82*s,5.67,0,1.53,2.84,1.44,shell);
        b(1.82*s,6.03,.72,.64,1.93,.21,white);
        break;
      case "axolotl":
        for(let j=0;j<3;j++)b(s*(4.03+j%2*.42),1.32+j*1.51,0,1.76,.94,1.65,"#f162ab");
        break;
      case "penguin":
        b(3.98*s,.87,0,1.36,2.37,2.69,"#305097");
        b(.62*s,.37,3.83,1.26,.71,1.12,gold);
        break;
      case "robot":
        b(4*s,1,0,1.14,3.23,2.47,white);
        b(.41*s,6.3,0,.86,1.24,1.1,ink);
        b(.73*s,7.47,0,1.48,.74,1.52,"#ff7c66");
    }
  }
}

export function buildOutfit(key: Outfit): T.Group {
  const {root,part}=rig();
  const small=key==="prism";
  const neck=small?5.3:6.15;
  const isRunner = (id:Outfit):id is Runner=>Object.hasOwn(uniforms,id);
  const [jacket,trim,boots]=isRunner(key)?uniforms[key].slice(3):[shells[key],white,ink];
  part("body",0,0,0,b=>{
    b(0,2.06,0,4.54,neck-2.06,3.44,jacket);
    b(0,2.26,0,4.64,.56,3.52,boots);
    b(0,neck-1.12,0,5.07,1.01,3.94,trim);
    b(0,neck-1.89,1.82,1.12,1.04,.43,trim);
    b(0,neck-1.38,1.99,.66,.54,.3,white);
    if (key==="eclipse" || key==="jade" || key==="aurora") {
      b(0,1.71,-.05,5.73,1.31,3.87,jacket);
      b(0,1.65,-.05,5.84,.41,4,trim);
      b(0,2.71,-.03,4.89,.51,3.94,boots);
    }
    if(key==="pepper" || key==="bolt") {
      b(-.57,2.98,1.74,.29,1.94,.16,white);
      b(.99,3.6,1.74,.85,.55,.14,trim);
    }
  });
  part("head",0,neck,0,b=>isRunner(key)?runnerHead(b,key):practiceHead(b,key));
  for (const s of sides) {
    const suffix=s===1?"A":"B";
    part("arm"+suffix,s*2.8,neck-.71,0,b=>{
      b(0,-1.64,0,1.15,2.14,1.44,jacket);
      b(0,-1.81,0,1.2,.63,1.52,trim);
      b(0,-2.61,.11,1.08,.89,1.18,isRunner(key)?skin:ink);
    });
    part("foot"+suffix,s*1.36,2.16,0,b=>{
      b(0,-1.53,0,1,1.6,1.15,white);
      b(0,-2,.29,1.26,.91,1.97,boots);
      b(0,-2.16,.29,1.32,.28,2,trim);
    });
  }
  root.name=key;
  return root;
}
