import * as THREE from 'three';
import {OrbitControls} from './vendor/controls/OrbitControls.js';
import {GLTFLoader} from './vendor/loaders/GLTFLoader.js';
const $=id=>document.getElementById(id),host=$('stage');
let renderer;
try {renderer=new THREE.WebGLRenderer({antialias:true,alpha:false,preserveDrawingBuffer:true});}
catch(e){$('loadtitle').textContent='当前设备无法启动三维画面';$('progress').textContent='请尝试使用其他浏览器。';throw e;}
renderer.setPixelRatio(Math.min(devicePixelRatio||1,1.7));renderer.outputColorSpace=THREE.SRGBColorSpace;renderer.toneMapping=THREE.ACESFilmicToneMapping;renderer.toneMappingExposure=1.0;renderer.shadowMap.enabled=true;renderer.shadowMap.type=THREE.PCFSoftShadowMap;renderer.shadowMap.autoUpdate=false;host.appendChild(renderer.domElement);
const scene=new THREE.Scene();scene.background=new THREE.Color('#f6f5f0');
let viewportAspect=1,span=18,fitHeight=18,fitWidth=18;const camera=new THREE.OrthographicCamera(-10,10,10,-10,.06,160);function frustum(){camera.left=-span*viewportAspect/2;camera.right=span*viewportAspect/2;camera.top=span/2;camera.bottom=-span/2;camera.updateProjectionMatrix();}
function fitView(height,width){fitHeight=height;fitWidth=width;span=Math.max(height,width/viewportAspect);frustum();}
const controls=new OrbitControls(camera,renderer.domElement);controls.enableDamping=true;controls.dampingFactor=.09;controls.maxPolarAngle=Math.PI*.495;controls.minDistance=2;controls.maxDistance=65;controls.minZoom=.25;controls.maxZoom=6;controls.screenSpacePanning=true;controls.target.set(0,0,0);
scene.add(new THREE.HemisphereLight('#fffef8','#a4ac9c',1.25));scene.add(new THREE.AmbientLight('#ffffff',.2));
const sun=new THREE.DirectionalLight('#fffdf5',2.0);sun.position.set(6,15,8);sun.castShadow=true;sun.shadow.mapSize.set(2048,2048);sun.shadow.camera.left=-11;sun.shadow.camera.right=11;sun.shadow.camera.top=12;sun.shadow.camera.bottom=-12;sun.shadow.normalBias=.035;sun.shadow.bias=-.0001;sun.shadow.radius=3;scene.add(sun);
const fill=new THREE.DirectionalLight('#edf3ff',.55);fill.position.set(-7,9,-6);scene.add(fill);
const detailLight=new THREE.DirectionalLight('#fffaf3',0);
scene.add(detailLight);
const ground=new THREE.Mesh(new THREE.PlaneGeometry(45,45),new THREE.ShadowMaterial({opacity:.13}));ground.rotation.x=-Math.PI/2;ground.position.y=-.205;ground.receiveShadow=true;scene.add(ground);
let cut=false;const vertical=[];
const wallAttachments=new Set(['Doors','Glazing','Proposed_fixed_glass','KitchenDoorParked',
 'KitchenDoorClosed','StudyDoorParked','StudyDoorClosed','ContinuousWallPanels']);
const plan=(x,z,h=0)=>new THREE.Vector3(x-6.425,h,z-7.05);
function resize(){const w=host.clientWidth,h=host.clientHeight;renderer.setSize(w,h,false);viewportAspect=w/h;span=Math.max(fitHeight,fitWidth/viewportAspect);frustum();}
new ResizeObserver(resize).observe(host);resize();
let layout, root, loadRequest=0;
const models=new Map();
const switches=document.querySelectorAll('[data-layout]');
const options=$('view').options;
const params=new URLSearchParams(location.search);

function updateUrl(){
 const url=new URL(location.href);
 url.searchParams.set('layout',layout);
 if($('view').value==='home')url.searchParams.delete('view');
 else url.searchParams.set('view',$('view').value);
 history.replaceState(null,'',url);
 const pair={utility:'store',storage:'store',laundry:'westwall',island:'dining',media:layout==='west'?'westwall':'eastwall'};
 const gallery=new URL('renders.html',location.href);
 gallery.search=url.search;
 gallery.searchParams.set('pair',pair[$('view').value]||'living');

 if(['master','bedside','dressing','northwest','northwestBed','southeast'].includes($('view').value))gallery.hash='private';
 $('gallery').href=gallery;
}
// Unset choices follow view defaults. After a click the user's choice wins, even
// when switching to a layout where that door isn't modelled as an operable part.
const roomDoors=[
 {id:'room-door',name:'UtilityDoorHinge',label:'八百库',defaultView:'utility',show:view=>view!=='storage'},
 {id:'master-door',name:'MasterHiddenDoorHinge',label:'主卧门',show:view=>['media','master','bedside'].includes(view)},
 {id:'northwest-door',name:'NorthwestGuestDoorHinge',label:'次卧门',defaultView:'northwest',show:view=>view==='northwest'}
];
function positionDoor(door){
 const {node,closed,amount}=door;
 if(!node)return;
 const data=node.userData;
 if(data.slideNorthM){
  // Move clear of the wall before sliding. Reverse the path when closing.
  node.position.x=closed.x-data.slideOutM*Math.min(1,amount*4);
  node.position.z=closed.z-data.slideNorthM*Math.max(0,(amount-.25)/.75);
 }else node.rotation.y=amount*THREE.MathUtils.degToRad(data.openAngleDegrees);
 renderer.shadowMap.needsUpdate=true;
}
function setDoor(door,open,animate=false){
 cancelAnimationFrame(door.frame);
 if(!door.node)return;
 const button=$(door.id);
 door.open=open;
 button.textContent=(open?'关上':'打开')+door.label;
 button.setAttribute('aria-pressed',String(open));
 const start=door.amount,end=Number(open),time=performance.now();
 const duration=animate&&!matchMedia('(prefers-reduced-motion: reduce)').matches ? 680*Math.abs(end-start) : 0;
 function step(now){
  const t=duration?THREE.MathUtils.clamp((now-time)/duration,0,1):1;
  door.amount=start+(end-start)*t*t*(3-2*t);
  positionDoor(door);
  if(t<1)door.frame=requestAnimationFrame(step);
 }
 step(time);
}
for(const door of roomDoors){
 $(door.id).onclick=()=>{
  door.choice=!door.open;
  setDoor(door,door.choice,true);
 };
}

let hideFixtures=false;
function syncMeshes(view){
 const section=view==='storage';
 const side=cabinetSide==='north'?/^Utility_(North|refill)/:/^Utility_South/;
 ground.visible=!section;
 root?.traverse(o=>{
  if(!o.isMesh)return;
  const fixture=o.userData.lightFixture||o.geometry?.userData.lightFixture||o.parent?.userData.lightFixture;
  const inSection=o.userData.utilityDisplay&&(cabinetSide==='all'||side.test(o.name));
  o.visible=(!hideFixtures||!fixture)&&(!section||!!inSection);
 });
 renderer.shadowMap.needsUpdate=true;
}
$('lights').onclick=()=>{
 hideFixtures=!hideFixtures;
 $('lights').textContent=hideFixtures?'显示灯具':'隐藏灯具';
 $('lights').title=hideFixtures?'恢复显示灯具':'只隐藏灯具，保持室内亮度';
 $('lights').setAttribute('aria-pressed',String(hideFixtures));
 syncMeshes($('view').value);
};
function setRoomDoors(view){
 const section=view==='storage';
 syncMeshes(view);
 for(const id of ['walls','kitchen-door','study-door'])$(id).hidden=section||(!root&&id!=='walls');
 for(const btn of cabinetButtons)btn.hidden=!section;
 const elevation=section||view==='utility'||(layout==='west'&&['media','laundry'].includes(view));
 detailLight.intensity=elevation ? .82 : 0;
 detailLight.position.set(['storage','utility'].includes(view)?-5:5,2,1);
 for(const door of roomDoors){
  $(door.id).hidden=!door.node||!door.show(view);
  setDoor(door,door.choice??(door.defaultView===view));
 }
}
function home(){cabinetSide='all';setRoomDoors('home');controls.minDistance=2;camera.up.set(0,1,0);camera.zoom=1;fitView(18,18);controls.target.set(0,.25,.45);camera.position.set(4,29,17);camera.lookAt(controls.target);controls.update();}
const focusAreas={
 living:[6.67,9.58,1.7,16,3.1,9.6,.44,7.54],
 north:[4.7,3,2,8,7,8],
 kitchen:[8.03,2.21,-.33,.68,2,4.24,1.12],
 bar:[6.93,4.63,-2.6,5.0,6.5,5.4,1.05],
 bath:[1.72,7.30,1.9,6.1,3.9,3.7,.62],
 wash:[3.34,5.99,2,3.6,-4,3.7,.88],
 northwest:[3.36,5.98,.07,.37,-1.55,2.55,1.18],
 commonBath:[1.78,5.50,1.2,7,3.7,3.45,.52],
 dressing:[1.31,8.49,2.9,5.3,2.1,4.1,.94],
 entry:[9.68,6.27,-3.15,3.5,-4.4,4.8,1.12],
 terrace:[7.22,14.02,4.7,6.8,5.3,7.1,.66],
 utility:[9.78,7.46,-1.27,.018,0,3.47,1.18,2.58],
 media:[9.22,9.18,-3.38,1.18,-.65,8.15,1.16],
 laundry:[4.08,7.30,.92,0,0,3.18,1.14],
 island:[6.60,6.25,-3.6,8.5,9.6,8.4,.62],
 office:[5.49,2.76,1.9,8.3,6.5,4.8,.80],
 master:[2.10,10.55,1.2,5.9,-2.1,5.8,.85],
 northwestBed:[2.52,3.17,.42,5.24,1.21,5.21,.80,4.52],
 southeast:[11.25,10.305,.41,5.04,-1.04,4.84,.66,4.16],
 bedside:[.851,9.54,1.23,.562,-.501,2.88,.901,2.85]
};
const westViews={
 // The last value constrains the width on tall phone screens.
 media:[4.06,9.515,.97,0,0,3.85,1.37,6.58],

 laundry:[3.887,7.3,1.10,.02,.058,3.64,1.267,2.69]
};
// This cutaway uses the cabinet meshes from the current layout. The views through
// the opening and across each return stay independent of the wall-height switch.
const cabinetButtons=document.querySelectorAll('[data-cabinet]');
const cabinetViews={
 all:[10.015,7.43,-2.7,1.98,.52,3.91,1.19,2.54],
 north:[9.796,6.874,.016,.03,.601,3.51,1.185,1.72],
 south:[9.796,7.985,.016,.03,-.601,3.51,1.185,1.72]
};
let cabinetSide='all';
for(const button of cabinetButtons)button.onclick=()=>{
 cabinetSide=button.dataset.cabinet;
 focus('storage');
};
function focus(view){
 if(view==='home'){home();return;}
 setRoomDoors(view);
 if(view!=='storage')cabinetSide='all';
 for(const button of cabinetButtons)button.setAttribute('aria-pressed',String(cabinetSide===button.dataset.cabinet));
 const close=view==='storage'?cabinetViews[cabinetSide]:['utility','bedside'].includes(view)?focusAreas[view]:layout==='west'?westViews[view]:null;
 controls.minDistance=close ? .25 : view==='laundry' ? .75 : 2;
 camera.zoom=1;
 if(view==='top'){
  camera.up.set(0,0,-1);fitView(19.5,16);
  controls.target.set(0,0,0);camera.position.set(0,30,.001);
 }else{
  const [x,z,dx,dy,dz,viewHeight,targetHeight=.4,viewWidth=viewHeight*.8]=close||focusAreas[view];
  camera.up.set(0,1,0);
  controls.target.copy(plan(x,z,targetHeight));
  fitView(viewHeight,viewWidth);
  camera.position.copy(controls.target).add(new THREE.Vector3(dx,dy,dz));
 }
 camera.lookAt(controls.target);controls.update();
}
function setCut(){renderer.shadowMap.needsUpdate=true;for(const item of vertical){item.obj.scale.copy(item.scale);item.obj.position.copy(item.position);if(cut){item.obj.scale.y*=.34;item.obj.position.y*=.34;}}roomDoors.forEach(positionDoor);$('walls').textContent=cut?'恢复完整墙高':'低墙看布置';$('walls').classList.toggle('active',cut);$('walls').setAttribute('aria-pressed',String(cut));}
const paths={
 west:'./models/island-layout/west-layout.glb?v=sleep-3',
 classic:'./models/island-layout/island-layout.glb?v=sleep-3'
};
const doors=[['kitchen-door','Kitchen','厨房门'],['study-door','Study','电竞间门']];
function syncDoors(){
 for(const [id,prefix,label] of doors){
  const parked=root.getObjectByName(prefix+'DoorParked');
  const closed=root.getObjectByName(prefix+'DoorClosed');
  const button=$(id);
  button.hidden=!parked||!closed;
  if(button.hidden)continue;
  const setClosed=visible=>{
   closed.visible=visible;
   parked.visible=!visible;
   button.textContent=(visible?'打开':'关闭')+label;
   button.setAttribute('aria-pressed',String(visible));
   renderer.shadowMap.needsUpdate=true;
  };
  setClosed(button.getAttribute('aria-pressed')==='true');
  button.onclick=()=>setClosed(!closed.visible);
 }
}
function syncLabels(west){
 const label=west?'主卧电视墙':'次卧电视墙';
 $('plan-label').textContent='2-21101 · '+label;
 $('note-title').textContent=(west?'新版':'旧版')+' · '+label;
 $('new-note').hidden=!west;
 $('old-note').hidden=west;
 $('view-media').textContent=west?'电视墙与主卧暗门':'电视墙与弧角玄关';
 $('view-laundry').textContent=west?'餐边柜':'洗烘餐边柜';
 $('view-utility').textContent='八百库移门';
 $('view-storage').textContent='八百库剖视';
 for(const button of switches)button.setAttribute('aria-pressed',String(button.dataset.layout===layout));
}
async function chooseLayout(next){
 const request=++loadRequest;
 if(next===layout&&root){
  $('loading').classList.add('hidden');
  return;
 }
 $('loading').classList.remove('hidden');
 $('loadtitle').textContent='正在载入'+(next==='west'?'新版':'旧版')+'模型';
 $('progress').textContent='请稍候…';
 $('progress').classList.remove('error');
 try{
  if(!models.has(next)){
   const {scene:model}=await new GLTFLoader().loadAsync(paths[next],e=>{
    if(request===loadRequest&&e.total)$('progress').textContent='已载入 '+Math.min(100,Math.round(e.loaded/e.total*100))+'%';
   });
   models.set(next,model);
  }
  if(request!==loadRequest)return;
  const first=!root;
  if(root){
   // Restore unscaled transforms before caching this layout for another visit.
   for(const item of vertical){item.obj.scale.copy(item.scale);item.obj.position.copy(item.position);}
   for(const door of roomDoors){
    cancelAnimationFrame(door.frame);
    if(door.node){
     door.node.position.copy(door.closed);
     door.node.rotation.y=0;
    }
   }
   scene.remove(root);
  }
  root=models.get(next);
  scene.add(root);
  layout=next;
  for(const door of roomDoors){
   door.node=root.getObjectByName(door.name);
   door.closed=door.node?.position.clone();
   door.amount=0;
  }
  vertical.length=0;
  root.traverse(o=>{
   if(o.isMesh){o.castShadow=!o.material.transparent;o.receiveShadow=true;}
   if(o.userData.wall||wallAttachments.has(o.parent?.name))vertical.push({obj:o,scale:o.scale.clone(),position:o.position.clone()});
  });
  syncLabels(layout==='west');
  syncDoors();
  const requested=first?params.get('view'):$('view').value;
  const view=requested;
  $('view').value=Array.from(options).some(o=>o.value===view)?view:'home';
  setCut();
  // Keep the user's orbit, zoom and pan for a direct comparison of the same space.
  if(first||['media','utility','laundry'].includes(requested))focus($('view').value);
  else setRoomDoors($('view').value);
  updateUrl();
  $('loading').classList.add('hidden');
 }catch(e){
  if(request!==loadRequest)return;
  console.error('MODEL_LOAD_FAILED',e);
  $('loadtitle').textContent='这版模型暂时没有载入成功';
  $('progress').classList.add('error');
  $('progress').textContent='点击上方版本按钮重试或切换。';
 }
}
for(const option of options)option.id='view-'+option.value;
for(const button of switches)button.onclick=()=>chooseLayout(button.dataset.layout);
chooseLayout(params.get('layout')==='classic'?'classic':'west');
$('walls').onclick=()=>{cut=!cut;setCut();};
$('view').onchange=e=>{focus(e.target.value);updateUrl();};
$('reset').onclick=()=>{$('view').value='home';home();updateUrl();};
$('plus').onclick=()=>{camera.zoom=Math.min(6,camera.zoom*1.18);camera.updateProjectionMatrix();controls.update();};$('minus').onclick=()=>{camera.zoom=Math.max(.25,camera.zoom/1.18);camera.updateProjectionMatrix();controls.update();};
$('info').onclick=()=>{const show=$('notes').hidden;$('notes').hidden=!show;$('info').setAttribute('aria-expanded',String(show));};
let lastFrame=0;function animate(now=0){requestAnimationFrame(animate);controls.update();if(now-lastFrame>30){renderer.render(scene,camera);lastFrame=now;}}animate();home();
