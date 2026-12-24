import * as T from "three";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";
import { OrbitControls } from "three/examples/jsm/controls/OrbitControls.js";
import type {Replay,Palette,Character} from "../types";
import {sample,modelNames,wideCamera} from "./timeline.mjs";
import {dressModel} from "./wardrobe";
import {paintSeat} from "./seatBadge";
import {buildOutfit} from "./relayModels";

const assets = new Map<string, Promise<T.Group>>();
function getModel(name:string,outfit?:Character["outfit"]) {
  const key=outfit?"relay:"+outfit:name;
  let model=assets.get(key);
  if(!model){
    model=outfit?Promise.resolve().then(()=>buildOutfit(outfit)):new GLTFLoader().loadAsync(name).then(g=>g.scene);
    assets.set(key,model);
    model.catch(()=>assets.delete(key));
  }
  return model;
}
function badge(seat:number,character?:Character){
  const canvas=document.createElement("canvas");canvas.width=96;canvas.height=52;
  paintSeat(canvas.getContext("2d")!,seat,character);
  const tex=new T.CanvasTexture(canvas);tex.colorSpace=T.SRGBColorSpace;
  const sprite=new T.Sprite(new T.SpriteMaterial({map:tex,transparent:true,depthTest:false}));
  sprite.scale.set(.80,.43,1);sprite.renderOrder=8;return sprite;
}
function tileGeometry(){
  const points:number[]=[],index:number[]=[];
  for(const [r,h] of [[.88,-.3],[.96,-.23],[.96,-.075],[.885,0]]){
    for(let j=0;j<6;j++){const a=Math.PI/2+j*Math.PI/3; points.push(r*Math.cos(a),h,r*Math.sin(a));}
  }
  for(let j=0;j<3;j++)for(let k=0;k<6;k++){const a=j*6+k,b=j*6+(k+1)%6;index.push(a,b,b+6,a,b+6,a+6);}
  for(let j=1;j<5;j++)index.push(18,19+j,18+j,0,j,j+1);
  const g=new T.BufferGeometry();g.setAttribute("position",new T.Float32BufferAttribute(points,3));g.setIndex(index);
  const flat=g.toNonIndexed();flat.computeVertexNormals();g.dispose();return flat;
}
export function stadium(canvas:HTMLCanvasElement,replay:Replay,palette:Palette,onError:(s:string)=>void){
  const renderer=new T.WebGLRenderer({canvas,antialias:true,alpha:true,powerPreference:"high-performance"});
  renderer.setPixelRatio(Math.min(devicePixelRatio||1,1.75));renderer.setClearColor(0,0);
  const scene=new T.Scene();
  scene.fog=new T.FogExp2("#ced5fa",.011);
  const camera=new T.OrthographicCamera(-12,12,6.75,-6.75,.05,180);
  const controls=new OrbitControls(camera,canvas);controls.enablePan=false;controls.enabled=false;
  controls.minZoom=.55;controls.maxZoom=3.5;controls.maxPolarAngle=Math.PI*.49;
  const paint=()=>renderer.render(scene,camera);
  scene.add(new T.HemisphereLight(0xfff8f6,0xa8a0dc,1.8));
  const sun=new T.DirectionalLight(0xfff4de,2.4);sun.position.set(-5,15,7);scene.add(sun);
  const rim=new T.DirectionalLight(0xc1e4ff,1.25);rim.position.set(7,6,-6);scene.add(rim);
  const geometry=tileGeometry(), transform=new T.Object3D(), color=new T.Color();
  const batches=[1,.22].map(opacity=>{
    const mat=new T.MeshStandardMaterial({flatShading:true,roughness:.56,transparent:opacity<1,opacity,depthWrite:opacity===1,side:T.DoubleSide});
    const mesh=new T.InstancedMesh(geometry,mat,273);mesh.frustumCulled=false;mesh.instanceMatrix.setUsage(T.DynamicDrawUsage);scene.add(mesh);return mesh;
  });
  const cracks=new T.BufferGeometry();
  cracks.setAttribute("position",new T.Float32BufferAttribute([-.73,.018,.2,-.05,.018,.01,.15,.018,.08,-.05,.018,.01,-.22,.018,-.17,.15,.018,.08,-.22,.018,-.17,.60,.018,-.30,.15,.018,.08],3));
  const seams=new T.InstancedMesh(cracks,new T.MeshBasicMaterial({color:"#724567",side:T.DoubleSide}),273);
  seams.frustumCulled=false;scene.add(seams);
  const cloudG=new T.IcosahedronGeometry(1,1),cloudM=new T.MeshStandardMaterial({color:"#f4edff",flatShading:true});
  for(let i=0;i<24;i++){
    const a=i*2.39996,r=17+(i%4)*4,cloud=new T.Mesh(cloudG,cloudM);
    cloud.position.set(Math.cos(a)*r,-5-i%3,Math.sin(a)*r);cloud.scale.set(3+i%3,1.2,2+i%2);scene.add(cloud);
  }
  let active=true,free=false, lastTime=0,lastLayer=-1,lastAuto=true;
  const shadowG=new T.CircleGeometry(.49,24), ringG=new T.RingGeometry(.49,.56,32);
  const releaseModels: (()=>void)[] = [];
  const cast=replay.frames[0].players.map(p=>{
    const root=new T.Group(), pivot=new T.Group(), label=badge(p.seat,palette[p.bot]);
    root.add(pivot);scene.add(root,label);
    const ring=new T.Mesh(ringG,new T.MeshBasicMaterial({color:"#fff29a",side:T.DoubleSide,transparent:true,opacity:.95}));
    const cooldown=new T.Mesh(new T.RingGeometry(.57,.63,32),new T.MeshBasicMaterial({color:palette[p.bot]?.color||"#ffffff",side:T.DoubleSide,depthWrite:false}));
    const shadow=new T.Mesh(shadowG,new T.MeshBasicMaterial({color:"#3d3451",transparent:true,opacity:.21,depthWrite:false}));
    shadow.rotation.x=ring.rotation.x=-Math.PI/2;scene.add(shadow,ring,cooldown);
    const nodes:Record<string,T.Object3D>={};
    const ankles:Record<string,number>={};
    const soles=replay.trial||replay.stepHz?[0,1].map(()=>{
      const sole=new T.Mesh(new T.RingGeometry(.095,.13,24),new T.MeshBasicMaterial({color:0xffffff,side:T.DoubleSide,depthTest:false}));
      sole.rotation.x=-Math.PI/2;sole.renderOrder=7;scene.add(sole);return sole;
    }):[];
    const legacy=modelNames[p.bot];
    const url=palette[p.bot]?.modelUrl || (!replay.characters && legacy?"./characters/"+legacy+".glb":null);
    if(!url) queueMicrotask(()=>{if(active)onError("未登记角色模型 · "+p.bot+"，已切换到二维回放。")});
    if(url)getModel(url,palette[p.bot]?.outfit).then(template=>{
      if(!active)return;
      const {model,dispose}=dressModel(template,palette[p.bot],!!replay.stepHz);
      releaseModels.push(dispose);
      model.traverse(n=>{nodes[n.name]=n;if(n.name==="face_tight"||n.name==="face_happy")n.visible=false;});
      // The stock GLBs have different ankle heights. Keep the soles on the recorded feet.
      for(const name of ["footA","footB"])if(nodes[name])ankles[name]=nodes[name].position.y*model.scale.y;
      pivot.add(model);update(lastTime,lastLayer,lastAuto);
    }).catch(()=>{if(active)onError("角色模型读取失败，请刷新重试。")});
    return {root,pivot,label,shadow,ring,cooldown,nodes,soles,ankles};
  });
  let w=0,h=0;
  function update(time:number,focus:number,auto:boolean){
    lastTime=time;lastLayer=focus;lastAuto=auto;
    const width=canvas.clientWidth,height=canvas.clientHeight;
    if(!width||!height)return;
    if(width!==w||height!==h){w=width;h=height;renderer.setSize(width,height,false);}
    const eye=free?camera.position.clone().sub(controls.target).normalize().toArray():undefined;
    const state=sample(replay,time,null,eye);
    const counts=[0,0];let crackCount=0;
    for(const t of state.tiles){
      if(focus>=0&&focus!==t.layer)continue;
      transform.position.set(t.x,t.y,t.z);transform.rotation.set(t.tilt,0,0);transform.scale.setScalar(t.scale);transform.updateMatrix();
      const idx=t.opacity<.72?1:0,b=batches[idx],slot=counts[idx]++;
      b.setMatrixAt(slot,transform.matrix);
      color.set(t.ice?"#8fdfff":["#ee739e","#f4b54e","#50d6bc"][t.layer]);
      color.multiplyScalar(.89+(t.id*7%11)/70);
      if(t.state<3)color.lerp(new T.Color(t.state===1?"#ffe4ad":"#ecffe4"),t.state===1?.58:.32);
      b.setColorAt(slot,color);
      if(t.state<3&&!idx)seams.setMatrixAt(crackCount++,transform.matrix);
    }
    batches.forEach((b,i)=>{b.count=counts[i];b.instanceMatrix.needsUpdate=true;if(b.instanceColor)b.instanceColor.needsUpdate=true});
    seams.count=crackCount;seams.instanceMatrix.needsUpdate=true;
    for(const a of state.actors){
      const {root,pivot,label,shadow,ring,cooldown,nodes,soles,ankles}=cast[a.seat];
      const visible=a.visible&&(focus<0||a.layer===focus||a.falling&&a.source===focus);
      root.visible=label.visible=visible;shadow.visible=visible&&(a.shadowVisible??!a.falling);
      root.position.set(a.x,a.y+(a.hip||0),a.z);
      pivot.position.y=-(a.hip||0);
      root.rotation.set(a.tilt,a.yaw,a.roll||0,a.feet?"XZY":"XYZ");
      pivot.rotation.x=a.pitch;pivot.scale.set(1,a.squash,1);
      for(const [name,angle] of Object.entries({footA:a.leg,footB:-a.leg,armA:-a.leg*.74+a.arm,armB:a.leg*.74+a.arm})){
        if(nodes[name])nodes[name].rotation.x=angle;
      }
      if(a.feet){
        const names=Math.cos(a.yaw)>=0?["footB","footA"]:["footA","footB"];
        a.feet.forEach((foot,i)=>{
          if(soles[i]){
            soles[i].visible=visible && (!!replay.trial || !!replay.frames[Math.floor(state.time)].players[a.seat].stagger);
            soles[i].position.set(foot[0],foot[1]+.035,foot[2]);
            soles[i].material.color.set(a.support?.[i]!==-1?0xc1ff89:0xfa7785);
          }
          const node=nodes[names[i]];
          if(node?.parent){
            const at=new T.Vector3(foot[0],foot[1]+ankles[names[i]]*a.squash,foot[2]);
            node.position.copy(node.parent.worldToLocal(at));
          }
        });
      }
      label.position.set(a.x,a.y+(replay.trial?1.57:1.96),a.z);
      shadow.position.set(a.shadow[0],a.shadow[1],a.shadow[2]);shadow.rotation.x=-Math.PI/2+a.tilt;
      shadow.scale.setScalar(Math.max(.52,1-a.air*.23));
      const cd=replay.frames[Math.floor(state.time)].players[a.seat].cd;
      cooldown.visible=shadow.visible&&cd>0;
      cooldown.position.copy(shadow.position);cooldown.position.y+=.012;
      cooldown.rotation.copy(shadow.rotation);cooldown.geometry.setDrawRange(0,6*Math.ceil(32*cd/(replay.stepHz?54:4)));
      ring.visible=!!a.landing&&visible;
      if(a.landing)ring.position.set(a.landing[0],a.landing[1]+.035,a.landing[2]);
    }
    if(!free){
      const director=auto&&focus<0?state.camera:wideCamera(state.drum,focus);
      controls.target.fromArray(director.target);
      camera.position.copy(controls.target).add(replay.sideView?new T.Vector3(0,2,15):new T.Vector3(4.6,12.5,15));camera.lookAt(controls.target);
      camera.left=-director.width/2;camera.right=director.width/2;
    }
    camera.top=camera.right*h/w;camera.bottom=-camera.top;camera.updateProjectionMatrix();paint();
  }
  const resize=new ResizeObserver(()=>update(lastTime,lastLayer,lastAuto));resize.observe(canvas);
  controls.addEventListener("change",()=>free?update(lastTime,lastLayer,lastAuto):paint());
  return {update,setFree(value:boolean){free=controls.enabled=value;if(!free)camera.zoom=1;controls.update();update(lastTime,lastLayer,lastAuto);},dispose(){
    active=false;resize.disconnect();controls.dispose();
    const geometries=new Set<T.BufferGeometry>(),materials=new Set<T.Material>();
    scene.traverse(o=>{if(o instanceof T.Mesh && !Object.values(cast).some(c=>c.pivot.getObjectById(o.id))){
      geometries.add(o.geometry);for(const m of Array.isArray(o.material)?o.material:[o.material])materials.add(m);
    }});
    for(const g of geometries)g.dispose();for(const m of materials)m.dispose();
    for(const release of releaseModels)release();
    for(const c of cast){c.label.material.map?.dispose();c.label.material.dispose()}
    renderer.dispose();renderer.forceContextLoss();
  }};
}
