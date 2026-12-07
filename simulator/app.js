'use strict';
const $ = id => document.getElementById(id);
const canvas = $('scene'), ctx = canvas.getContext('2d');
let map, layout, nodes, qrs, result, walker, animation, lastTime, progress=0;
let running=false, requestVersion=0, angle=-0.28, elevation=0.92, zoom=1, flat=false;
let width=800, height=560, faces=[], labels=[];
const occupied=new Set(['B2-A-01','B2-A-03','B2-B-02']);
const occupancyInputs=new Map();
const colors=['#d09064','#e4d6a5','#4d7c81','#9aada1','#c1b3c9','#7e96b1','#d2ae79','#b47d76'];
async function api(url,options){const controller=new AbortController(),timeout=setTimeout(()=>controller.abort(),8000);try{const response=await fetch(url,{...options,signal:controller.signal,cache:'no-store'});let data;try{data=await response.json();}catch{throw Error('서버 응답 형식을 확인할 수 없습니다. 다시 시도해주세요.');}if(!response.ok)throw Error(data.error?.message||'요청에 실패했습니다.');return data;}catch(error){if(error.name==='AbortError')throw Error('서버 응답 시간이 초과됐습니다. 연결을 확인하고 다시 시도해주세요.');throw error;}finally{clearTimeout(timeout);}}
const post=(url,data)=>api(url,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)});
const flash=new Map();let entriesKey='',polling=false;
let adminToken='';try{adminToken=sessionStorage.getItem('spasibaAdmin')||'';}catch{}
const plateBySlot=new Map();
let demoEnabled=false,vehicleApiEnabled=false,sharedBackend=false,operatorBusy=false;
function status(text,error=false){$('status').textContent=text;$('status').className=error?'error':'';}
function project(x,y,z){
  const b=layout.board, dx=x-(b.x+b.width/2),dy=y-(b.y+b.depth/2);
  const rx=dx*Math.cos(angle)-dy*Math.sin(angle), ry=dx*Math.sin(angle)+dy*Math.cos(angle);
  const depth=ry*Math.cos(elevation)-z*Math.sin(elevation);
  const perspective=flat?1:35/(35+depth);
  const scale=Math.min(width/(b.width*1.3),height/(b.depth+9))*zoom;
  return {x:width/2+rx*scale*perspective,y:height/2+(ry*Math.sin(elevation)-z*Math.cos(elevation))*scale*perspective,depth};
}
function polygon(points,color,stroke=null){const projected=points.map(p=>project(...p));faces.push({points:projected,color,stroke,depth:projected.reduce((v,p)=>v+p.depth,0)/projected.length});}
function plane(x,y,w,d,z,color,stroke){polygon([[x,y,z],[x+w,y,z],[x+w,y+d,z],[x,y+d,z]],color,stroke);}
function box(x,y,w,d,z,h,color){
  polygon([[x,y,z],[x+w,y,z],[x+w,y,z+h],[x,y,z+h]],'#9da394');
  polygon([[x+w,y,z],[x+w,y+d,z],[x+w,y+d,z+h],[x+w,y,z+h]],'#8d9589');
  polygon([[x+w,y+d,z],[x,y+d,z],[x,y+d,z+h],[x+w,y+d,z+h]],color);
  polygon([[x,y+d,z],[x,y,z],[x,y,z+h],[x,y+d,z+h]],color);
  plane(x,y,w,d,z+h,color);
}
function text(value,x,y,z,color='#2e4739',size=11){labels.push({value,p:project(x,y,z),color,size});}
function segment(a,b,color,r=.09){const dx=b.x-a.x,dy=b.y-a.y,l=Math.hypot(dx,dy);if(!l)return;const nx=-dy/l*r,ny=dx/l*r;polygon([[a.x+nx,a.y+ny,.09],[b.x+nx,b.y+ny,.09],[b.x-nx,b.y-ny,.09],[a.x-nx,a.y-ny,.09]],color);}
function draw(){
  if(!layout)return;
  faces=[];labels=[];ctx.clearRect(0,0,width,height);
  const b=layout.board;
  box(b.x,b.y,b.width,b.depth,-.35,.35,'#dedac9');
  for(const s of layout.sidewalks||[])plane(s.x,s.y,s.width,s.depth,.01,'#cfe3ef');
  for(const a of layout.aisles||[layout.aisle]){plane(a.x,a.y,a.width,a.depth,.015,'#c9cebf');
    if(a.width>=a.depth)for(let x=a.x+.4;x<a.x+a.width;x+=1.2)plane(x,a.y+a.depth/2-.025,.55,.05,.025,'#edf0e5');
    else for(let y=a.y+.4;y<a.y+a.depth;y+=1.2)plane(a.x+a.width/2-.025,y,.05,.55,.025,'#edf0e5');}
  for(const c of layout.crosswalks||[]){if(c.width<c.depth)for(let y=c.y+.15;y<c.y+c.depth-.1;y+=.45)plane(c.x,y,c.width,.22,.03,'#f7f7f2');
    else for(let x=c.x+.15;x<c.x+c.width-.1;x+=.45)plane(x,c.y,.22,c.depth,.03,'#f7f7f2');}
  for(const g of layout.gates||[])text(g.label,g.x,g.y,.3,'#9a3b2b',14);
  for(const wall of layout.walls)box(wall.x,wall.y,wall.width,wall.depth,0,wall.height,'#e4e0d2');
  map.slots.forEach((slot,i)=>{
    const p=slot.polygon, xs=p.map(v=>v[0]),ys=p.map(v=>v[1]);
    const x=Math.min(...xs),y=Math.min(...ys),w=Math.max(...xs)-x,d=Math.max(...ys)-y;
    const selected=slot.slot_id===$('destination').value;
    if(flash.has(slot.slot_id))plane(x-.18,y-.18,w+.36,d+.36,.025,'#3ccf7f');
    plane(x,y,w,d,.03,selected?'#f3dbb9':'#e2e6da','#fdfbf1');
    const [main,...rest]=String(slot.name).split(' '),labelColor=selected?'#a65c21':'#4f6453';
    text(main,x+w/2,y+d*(rest.length?.42:.5),.15,labelColor,12);if(rest.length)text(rest.join(' '),x+w/2,y+d*.72,.15,labelColor,10);
    if(occupied.has(slot.slot_id)){
      const cx=x+w/2,cy=y+d/2;
      box(cx-w*.31,cy-d*.34,w*.62,d*.68,.06,.38,colors[i]);
      box(cx-w*.25,cy-d*.19,w*.5,d*.34,.44,.25,'#d3e2df');
      plane(cx-w*.2,cy-d*.10,w*.4,d*.20,.70,colors[i]);
      for(const wx of [cx-w*.33,cx+w*.23])for(const wy of [cy-d*.23,cy+d*.15])box(wx,wy,w*.10,d*.12,.04,.18,'#434c44');
      if(plateBySlot.has(slot.slot_id))text(plateBySlot.get(slot.slot_id),cx,cy,1.15,'#14352a',12);
    }
  });
  for(const qr of qrs){const n=nodes[qr.node_id];box(n.x-.18,n.y-.18,.36,.36,0,.7,'#38755d');text('QR',n.x,n.y,.9,'#205640',13);}
  const entryCam=layout.entry_camera;if(entryCam&&$('showCameras').checked){box(entryCam.x-.05,entryCam.y-.05,.1,.1,0,entryCam.height,'#748b96');box(entryCam.x-.22,entryCam.y-.14,.44,.28,entryCam.height,.2,'#8a6fb0');text(entryCam.label,entryCam.x,entryCam.y,entryCam.height+.5,'#5d4787',10);}
  if($('showCameras').checked)for(const camera of layout.camera_mounts){
    box(camera.x-.05,camera.y-.05,.1,.1,0,camera.height,'#748b96');
    box(camera.x-.25,camera.y-.16,.5,.32,camera.height,.23,'#4e82ab');
    text(camera.label,camera.x,camera.y,camera.height+.5,'#35648a',10);
  }
  if(result)for(let i=1;i<result.path.length;i++)segment(result.path[i-1],result.path[i],'#df843e');
  if(walker){box(walker.x-.12,walker.y-.12,.24,.24,.12,.5,'#2b8a61');text('●',walker.x,walker.y,.85,'#2b8a61',17);}
  faces.sort((a,b)=>b.depth-a.depth);
  for(const face of faces){ctx.beginPath();face.points.forEach((p,i)=>i?ctx.lineTo(p.x,p.y):ctx.moveTo(p.x,p.y));ctx.closePath();ctx.fillStyle=face.color;ctx.fill();if(face.stroke){ctx.strokeStyle=face.stroke;ctx.lineWidth=1.5;ctx.stroke();}}
  for(const label of labels){ctx.font=`600 ${label.size}px system-ui`;ctx.textAlign='center';ctx.fillStyle=label.color;ctx.fillText(label.value,label.p.x,label.p.y);}
}
function resize(){const rect=canvas.getBoundingClientRect();width=rect.width;height=rect.height;const ratio=window.devicePixelRatio||1;canvas.width=Math.round(width*ratio);canvas.height=Math.round(height*ratio);ctx.setTransform(ratio,0,0,ratio,0,0);draw();}
function stop(){running=false;cancelAnimationFrame(animation);lastTime=null;$('pause').disabled=true;}
function clearRoute(){requestVersion++;stop();result=null;progress=0;walker=null;$('play').disabled=true;$('response').textContent='';$('vehicleInfo').textContent='';$('steps').replaceChildren();$('metrics').textContent='경로를 다시 계산해주세요.';draw();}
async function calculate(){
  if(operatorBusy)return;
  const origin=$('origin').value,destination=$('destination').value;clearRoute();const version=requestVersion;
  $('calculate').disabled=true;status('경로를 계산하고 있습니다.');const start=performance.now();
  try{await api('/qr/'+encodeURIComponent(origin));const data=await api('/route?'+new URLSearchParams({from:origin,to:destination}));if(version!==requestVersion)return;
    if(!data||data.from!==origin||data.to_slot!==destination||!Number.isFinite(data.distance_m)||data.distance_m<0||!Array.isArray(data.path)||!data.path.length||data.path.some(p=>!p||!Number.isFinite(p.x)||!Number.isFinite(p.y)||!nodes[p.node])||!Array.isArray(data.steps)||data.steps.some(s=>typeof s!=='string'))throw Error('경로 응답이 올바르지 않습니다. 다시 검색해주세요.');
    result=data;walker=data.path[0];$('metrics').textContent=`${data.distance_m}m · API 요청 ${(performance.now()-start).toFixed(1)}ms`;
    $('steps').replaceChildren(...data.steps.map(text=>{const li=document.createElement('li');li.textContent=text;return li;}));
    $('response').textContent=JSON.stringify(data,null,2);$('play').disabled=false;$('play').textContent='이동 재생';status('경로가 준비되었습니다.');draw();
  }catch(error){if(version===requestVersion)status(error.message,true);}finally{$('calculate').disabled=operatorBusy;}
}
function tick(time){if(!running||!result)return;if(lastTime!==null)progress+=(time-lastTime)/1000*2;lastTime=time;
  let remaining=progress,done=true;walker=result.path.at(-1);
  for(let i=1;i<result.path.length;i++){const a=result.path[i-1],b=result.path[i],length=Math.hypot(b.x-a.x,b.y-a.y);if(remaining<length){const t=length?remaining/length:0;walker={x:a.x+(b.x-a.x)*t,y:a.y+(b.y-a.y)*t};done=false;break;}remaining-=length;}
  draw();if(done){stop();progress=0;$('play').textContent='다시 재생';status('도착했습니다.');}else animation=requestAnimationFrame(tick);
}
function showVehicle(vehicle){const checked=new Date(vehicle.last_seen_at||vehicle.confirmed_at);const time=Number.isNaN(checked.getTime())?'확인 시각 없음':checked.toLocaleString('ko-KR',{timeZone:'Asia/Seoul'});$('vehicleInfo').textContent=`${vehicle.plate_number||$('searchPlate').value} · ${vehicle.floor||map.floor} · ${vehicle.slot_name||vehicle.slot_id} · 마지막 확인 ${time}`;}
function dimensions(){const cm=Number($('boardWidth').value);if(!Number.isFinite(cm)||cm<22||cm>500){$('dimensions').textContent='가로 크기를 22~500cm 사이로 입력해주세요.';$('export').disabled=true;return null;}
  $('export').disabled=false;const ratio=cm/layout.board.width;const p=map.slots[0].polygon,slotW=Math.abs(p[1][0]-p[0][0]),slotD=Math.abs(p[2][1]-p[1][1]);
  $('dimensions').textContent=`보드 ${cm.toFixed(1)} × ${(layout.board.depth*ratio).toFixed(1)}cm / 주차칸 ${ (slotW*ratio).toFixed(1)} × ${(slotD*ratio).toFixed(1)}cm / 가운데 통로 ${(layout.aisle.depth*ratio).toFixed(1)}cm`;
  return ratio;
}
function escapeXml(value){return String(value).replace(/[<>&"']/g,c=>({'<':'&lt;','>':'&gt;','&':'&amp;','"':'&quot;',"'":'&apos;'}[c]));}
function exportPlan(){const ratio=dimensions();if(ratio===null)return;const b=layout.board;
  const pieces=[`<svg xmlns="http://www.w3.org/2000/svg" width="${b.width*ratio}cm" height="${b.depth*ratio}cm" viewBox="${b.x} ${b.y} ${b.width} ${b.depth}">`,`<rect x="${b.x}" y="${b.y}" width="${b.width}" height="${b.depth}" fill="#f3f1e5"/>`];
  for(const edge of map.edges){const a=nodes[edge.from_node],c=nodes[edge.to_node];pieces.push(`<line x1="${a.x}" y1="${a.y}" x2="${c.x}" y2="${c.y}" stroke="#8eab98" stroke-width=".06"/>`);}
  for(const slot of map.slots){const p=slot.polygon;pieces.push(`<polygon points="${p.map(v=>v.join(',')).join(' ')}" fill="white" stroke="#4c6652" stroke-width=".04"/><text x="${(p[0][0]+p[1][0])/2}" y="${(p[0][1]+p[2][1])/2}" text-anchor="middle" font-size=".3">${escapeXml(slot.name)}</text>`);}
  for(const qr of qrs){const n=nodes[qr.node_id];pieces.push(`<circle cx="${n.x}" cy="${n.y}" r=".2" fill="#2b8a61"/><text x="${n.x}" y="${n.y-.4}" text-anchor="middle" font-size=".25">${escapeXml(qr.location_id)}</text>`);}
  for(const camera of layout.camera_mounts)pieces.push(`<circle cx="${camera.x}" cy="${camera.y}" r=".12" fill="#4e82ab"/><text x="${camera.x}" y="${camera.y+.4}" text-anchor="middle" font-size=".2">${escapeXml(camera.camera_id)}</text>`);
  pieces.push(`<text x="${b.x+.2}" y="${b.y+.4}" font-size=".22">PROTOTYPE / ${(b.width*ratio).toFixed(1)} x ${(b.depth*ratio).toFixed(1)} cm / CAMERA POSITIONS UNVERIFIED</text></svg>`);
  const url=URL.createObjectURL(new Blob(pieces,{type:'image/svg+xml;charset=utf-8'}));const anchor=document.createElement('a');anchor.href=url;anchor.download='SPASIBA-model-layout.svg';anchor.click();setTimeout(()=>URL.revokeObjectURL(url),1000);status('제작 검토용 평면도를 저장했습니다. 출력 시 실제 크기 설정을 확인하세요.');
}
function setView(top){flat=top;angle=top?0:-.28;elevation=top?Math.PI/2:.92;zoom=1;$('view3d').setAttribute('aria-pressed',String(!top));$('view2d').setAttribute('aria-pressed',String(top));draw();}
let drag;
canvas.addEventListener('pointerdown',e=>{drag={x:e.clientX,y:e.clientY};canvas.setPointerCapture(e.pointerId);});
canvas.addEventListener('pointermove',e=>{if(!drag||flat)return;angle+=(e.clientX-drag.x)*.008;elevation=Math.max(.25,Math.min(1.48,elevation+(e.clientY-drag.y)*.006));drag={x:e.clientX,y:e.clientY};draw();});
for(const event of ['pointerup','pointercancel'])canvas.addEventListener(event,()=>drag=null);
canvas.addEventListener('wheel',e=>{e.preventDefault();zoom=Math.max(.5,Math.min(2.3,zoom*Math.exp(-e.deltaY*.001)));draw();},{passive:false});
canvas.addEventListener('keydown',e=>{if(!['ArrowLeft','ArrowRight','ArrowUp','ArrowDown','+','-'].includes(e.key))return;e.preventDefault();if(e.key==='+')zoom=Math.min(2.3,zoom+.1);else if(e.key==='-')zoom=Math.max(.5,zoom-.1);else if(!flat){if(e.key==='ArrowLeft')angle-=.1;if(e.key==='ArrowRight')angle+=.1;if(e.key==='ArrowUp')elevation=Math.min(1.48,elevation+.1);if(e.key==='ArrowDown')elevation=Math.max(.25,elevation-.1);}draw();});
$('view3d').onclick=()=>setView(false);$('view2d').onclick=()=>setView(true);$('reset').onclick=()=>setView(flat);
$('calculate').onclick=calculate;$('play').onclick=()=>{if(!result||running)return;running=true;lastTime=null;$('pause').disabled=false;$('play').textContent='재생 중';animation=requestAnimationFrame(tick);};
$('pause').onclick=()=>{stop();$('play').textContent='이어서 재생';status('이동을 일시정지했습니다.');};
for(const id of ['origin','destination'])$(id).onchange=()=>{clearRoute();updateQrLink();status('선택한 위치로 경로를 계산해주세요.');};
$('searchPlate').oninput=()=>{clearRoute();status('차량번호가 변경되었습니다. 다시 검색해주세요.');};
function updateQrLink(){$('qrLink').href='/simulator?'+new URLSearchParams({location_id:$('origin').value});}
const slotName=id=>map?.slots.find(s=>s.slot_id===id)?.name||id;
const hhmm=t=>t?new Date(t).toLocaleTimeString('ko-KR',{hour:'2-digit',minute:'2-digit',second:'2-digit',hour12:false}):'';
function node(tag,text,cls){const e=document.createElement(tag);if(text!=null)e.textContent=text;if(cls)e.className=cls;return e;}
const METHOD={EXACT:'정확 일치',EDIT1:'한 글자 보정 · 검토',ADMIN:'관리자 지정'};
function setAdminUi(){$('adminLogin').textContent=adminToken?'해제':'연결';$('adminKey').hidden=!!adminToken;}
function renderAdmin(data){
  $('adminBody').hidden=!data;
  if(!data){$('adminStatus').textContent=adminToken?$('adminStatus').textContent:'관리자 키를 넣으면 차량번호와 매칭 상태가 보입니다. (지금은 차 위치만 표시)';return;}
  $('adminStatus').textContent='연결됨 · 2초마다 갱신';
  $('cntParked').textContent=data.parked.length+'대';
  $('parkedRows').replaceChildren(...data.parked.map(p=>{const tr=node('tr',null,flash.has(p.slot_id)?'new':'');tr.append(node('td',slotName(p.slot_id)),node('td',p.plate_number));const td=node('td');td.append(node('span',METHOD[p.method]||p.method,'tag '+p.method));tr.append(td,node('td',hhmm(p.assigned_at)));return tr;}));
  if(!data.parked.length)$('parkedRows').append(Object.assign(node('tr'),{innerHTML:'<td colspan="4" class="muted">주차 확정된 차가 없습니다.</td>'}));
  $('cntWaiting').textContent=data.waiting.length+'대';
  $('waitingList').replaceChildren(...(data.waiting.length?data.waiting.map(w=>node('li',w.plate_number+' · 입차 '+hhmm(w.entered_at))):[node('li','없음','muted')]));
  const hold=[...data.pending.map(p=>node('li',slotName(p.slot_id)+' · 읽은 번호 '+p.read_plates.join(', ')+' · 보류 '+hhmm(p.first_event_at))),
              ...data.reviews.map(r=>node('li',slotName(r.slot_id)+' · 관리자 확인 필요 · 읽은 번호 '+r.read_plates.join(', ')+(r.candidates.length?' · 후보 '+r.candidates.join(', '):'')+(r.has_crop?' · 사진 있음':'')))];
  $('cntHold').textContent=hold.length+'건';
  $('holdList').replaceChildren(...(hold.length?hold:[node('li','없음','muted')]));
  $('exitList').replaceChildren(...(data.exits.length?data.exits.map(x=>node('li',x.plate_number+' · '+(x.last_slot_id?slotName(x.last_slot_id):'칸 미확정')+' · '+hhmm(x.entered_at)+' → '+hhmm(x.exited_at))):[node('li','없음','muted')]));
}
async function refreshEntries(fromPoll=false){
  if(!demoEnabled&&!sharedBackend)return;
  let data=null;
  if(adminToken){try{data=await api('/admin/overview',{headers:{Authorization:'Bearer '+adminToken}});}catch(error){if(/인증/.test(error.message)){adminToken='';try{sessionStorage.removeItem('spasibaAdmin');}catch{}setAdminUi();}$('adminStatus').textContent=error.message;}}
  const parked=data?data.parked.map(p=>({slot_id:p.slot_id,plate:p.plate_number})):(await api('/occupancy')).map(o=>({slot_id:o.slot_id,plate:null}));
  const key=JSON.stringify([parked,data&&[data.waiting,data.pending,data.reviews,data.exits[0]]]);
  if(fromPoll&&key===entriesKey)return;
  const before=new Set(occupied);entriesKey=key;
  if(fromPoll)for(const p of parked)if(!before.has(p.slot_id)){flash.set(p.slot_id,Date.now());$('operatorStatus').textContent='매칭 완료 · '+(p.plate||'차량')+' → '+slotName(p.slot_id);setTimeout(()=>{flash.delete(p.slot_id);draw();},5000);}
  occupied.clear();plateBySlot.clear();for(const p of parked){occupied.add(p.slot_id);if(p.plate)plateBySlot.set(p.slot_id,p.plate);}
  for(const [slotId,input] of occupancyInputs)input.checked=occupied.has(slotId);
  renderAdmin(data);draw();
}
$('adminForm').onsubmit=async event=>{event.preventDefault();if(adminToken){adminToken='';try{sessionStorage.removeItem('spasibaAdmin');}catch{}}else{adminToken=$('adminKey').value.trim();$('adminKey').value='';if(adminToken)try{sessionStorage.setItem('spasibaAdmin',adminToken);}catch{}}setAdminUi();entriesKey='';try{await refreshEntries();}catch(error){$('adminStatus').textContent=error.message;}};
async function operatorAction(button,action){if(operatorBusy)return;operatorBusy=true;for(const id of ['enterVehicle','parkVehicle','vacateSlot','exitVehicle','searchVehicle','calculate'])$(id).disabled=true;try{clearRoute();const message=await action();await refreshEntries();$('operatorStatus').textContent=message;}catch(error){$('operatorStatus').textContent=error.message;}finally{clearRoute();operatorBusy=false;for(const id of ['enterVehicle','parkVehicle','vacateSlot','exitVehicle'])$(id).disabled=!demoEnabled;$('searchVehicle').disabled=!vehicleApiEnabled;$('calculate').disabled=false;status('차량 상태를 다시 검색해주세요. 요청 결과가 불확실하면 입차 목록을 확인하세요.');}}
$('enterVehicle').onclick=()=>operatorAction($('enterVehicle'),async()=>{const entry=await post('/entries',{plate_number:$('entryPlate').value});$('observedPlate').value=entry.plate_number;$('searchPlate').value=entry.plate_number;return entry.plate_number+' 입차 기록을 저장했습니다.';});
$('parkVehicle').onclick=()=>operatorAction($('parkVehicle'),async()=>{const slot=map.slots.find(s=>s.slot_id===$('destination').value);const event=await post('/simulator/events',{event_id:crypto.randomUUID(),plate_number:$('observedPlate').value,camera_id:slot.camera_id,slot_id:slot.slot_id,recognized_at:new Date().toISOString(),votes:5,frames:7,kind:'confirm'});return ['CONFIRMED','assigned','refreshed'].includes(event.status)?'주차 위치 확정 · '+slot.name+(event.review_recommended?' / 한 글자 보정, 검토 권장':''):'관측 처리: '+event.status;});
$('vacateSlot').onclick=()=>operatorAction($('vacateSlot'),async()=>{const slot=map.slots.find(s=>s.slot_id===$('destination').value);const event=await post('/simulator/events',{event_id:crypto.randomUUID(),camera_id:slot.camera_id,slot_id:slot.slot_id,recognized_at:new Date().toISOString(),kind:'vacant'});return {vacated:slot.name+' 칸을 비웠습니다. 차는 위치 확인 중으로 돌아갑니다.',already_empty:slot.name+'은 이미 빈 칸입니다.',stale:'더 최근 관측이 있어 무시했습니다.',ignored:'다른 차가 있는 칸이라 무시했습니다.'}[event.status]||'처리 결과: '+event.status;});
$('exitVehicle').onclick=()=>operatorAction($('exitVehicle'),async()=>{await post('/exits',{plate_number:$('entryPlate').value});return '출차 처리했습니다. 이후 검색은 기록 없음으로 표시됩니다.';});
$('searchVehicle').onclick=async()=>{if(operatorBusy)return;clearRoute();const version=requestVersion;$('searchVehicle').disabled=true;status('차량 위치를 검색하고 있습니다.');try{const vehicle=await api('/vehicles/'+encodeURIComponent($('searchPlate').value)+'/last-location');if(version!==requestVersion)return;if(vehicle.status==='PENDING'){status(vehicle.message||'주차 위치를 확인하고 있습니다.');$('metrics').textContent='위치 확인 중';return;}if(vehicle.status!=='CONFIRMED'||!map.slots.some(s=>s.slot_id===vehicle.slot_id))throw Error('안내 가능한 주차면이 없습니다.');$('destination').value=vehicle.slot_id;await calculate();if(result?.to_slot===vehicle.slot_id)showVehicle(vehicle);}catch(error){if(version===requestVersion){status(error.message,true);$('metrics').textContent='경로 안내 대기';}}finally{$('searchVehicle').disabled=operatorBusy;}};
function startPolling(){if(polling)return;polling=true;setInterval(async()=>{if(operatorBusy||document.hidden)return;try{await refreshEntries(true);}catch{}},2000);}
$('boardWidth').oninput=()=>{if(layout)dimensions();};$('showCameras').onchange=draw;$('export').onclick=exportPlan;
new ResizeObserver(resize).observe(canvas);
setAdminUi();
(async()=>{try{const [data,meta]=await Promise.all([api('/map?floor=B2'),api('/simulator/layout')]);map=data;layout=meta.layout;if(layout.title)$('layoutTitle').textContent=layout.title;qrs=meta.qr_locations;demoEnabled=!!meta.demo_enabled;vehicleApiEnabled=demoEnabled||!!meta.vehicle_api_enabled;sharedBackend=meta.matching_backend==='shared';nodes=Object.fromEntries(map.nodes.map(n=>[n.node_id,n]));
  for(const qr of qrs){const option=new Option(qr.name,qr.location_id);$('origin').add(option);}
  for(const slot of map.slots){$('destination').add(new Option(slot.name,slot.slot_id));const label=document.createElement('label');label.className='check';const input=document.createElement('input');input.type='checkbox';input.checked=occupied.has(slot.slot_id);input.disabled=demoEnabled;occupancyInputs.set(slot.slot_id,input);input.onchange=()=>{input.checked?occupied.add(slot.slot_id):occupied.delete(slot.slot_id);draw();};label.append(input,document.createTextNode(slot.name));$('occupancy').append(label);}
  $('destination').value='B2-A-03';const locationId=new URLSearchParams(window.location.search).get('location_id');if(locationId&&!qrs.some(q=>q.location_id===locationId))throw Error('QR 위치가 없습니다. QR을 다시 스캔해주세요.');if(locationId)$('origin').value=locationId;updateQrLink();dimensions();resize();$('calculate').disabled=false;
  $('searchVehicle').disabled=!vehicleApiEnabled;for(const id of ['enterVehicle','parkVehicle','vacateSlot','exitVehicle'])$(id).disabled=!demoEnabled;
  if(demoEnabled){$('demoNotice').textContent=sharedBackend?'관리자 화면 · 실제 매칭 서버 연결 · 파이 전송 자동 반영':'로컬 전체 시연 · 카메라 인식 결과를 수동 입력';await refreshEntries();status('입차 기록을 저장한 뒤 주차 관측을 전송하고, 차량번호로 검색하세요.');startPolling();}else if(sharedBackend){$('demoNotice').textContent='통합 서버 · 실제 차량 조회 · 수동 관측 입력 비활성화';await refreshEntries();startPolling();status('QR 출발 위치를 확인하고 차량번호를 검색하세요.');}else{status('지도 실험 모드입니다. 전체 흐름은 demo_app으로 실행하세요.');await calculate();}
}catch(error){status('지도를 불러오지 못했습니다: '+error.message,true);}})();
