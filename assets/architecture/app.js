

const embedded=document.documentElement.classList.contains('architecture-embed');
const $=id=>document.getElementById(id), E=(tag,txt,cls)=>{let e=document.createElement(tag);if(txt!==undefined)e.textContent=txt;if(cls)e.className=cls;return e}, S=(tag,attrs={})=>{let e=document.createElementNS('http://www.w3.org/2000/svg',tag);for(let [k,v] of Object.entries(attrs))e.setAttribute(k,v);return e};
let en=document.documentElement.lang==='en', selected=null, form=new Set, idea=new Set, mode='decade', year=1900, archive=false, filtered=[], scale=1,center=[0,5], running=null, drag=null,fresh=new Set,shown=48,detailOpen=false,lastLabel=null;
let geo={w:900,h:440,f:1,ox:0,oy:0};
let fsActive=false,rotateDismissed=false,rotateHint=null;
const fsRoot=$('fsRoot'),fsBtn=$('fullscreen');
function fsLabel(){
 fsBtn.textContent=fsActive?L('退出全屏','Exit fullscreen'):L('全屏','Fullscreen');
 fsBtn.setAttribute('aria-pressed',fsActive?'true':'false');
 fsBtn.setAttribute('aria-label',fsActive?L('退出全屏','Exit fullscreen'):L('全屏显示地图','Fullscreen map'));
 fsBtn.title=fsBtn.textContent;
}
function fsHint(){
 if(!rotateHint){
  rotateHint=E('div',undefined,'rotate-hint');rotateHint.id='rotateHint';
  rotateHint.append(E('span',undefined,'rotate-icon'),E('span',undefined,'rotate-msg'));
  let close=E('button',undefined,'rotate-close');close.onclick=()=>{rotateDismissed=true;rotateHint.hidden=true};
  rotateHint.append(close);fsRoot.append(rotateHint);
 }
 rotateHint.querySelector('.rotate-msg').textContent=L('横屏观看效果更佳 · 请旋转手机','Rotate your phone to landscape');
 rotateHint.querySelector('.rotate-close').textContent='×';
 rotateHint.querySelector('.rotate-close').setAttribute('aria-label',L('关闭提示','Dismiss hint'));
 rotateHint.hidden=!fsActive||rotateDismissed||!matchMedia('(orientation: portrait)').matches||!(innerWidth<=720||matchMedia('(pointer: coarse)').matches);
}
function fsPost(active){if(embedded&&window.parent!==window)window.parent.postMessage({type:'prison-architecture-fullscreen',active},location.origin)}
function fsRedraw(){requestAnimationFrame(()=>{updateMap();fsHint();if(embedded&&!fsActive)reportHeight(true)})}
function lockLandscape(){try{let o=screen.orientation;if(o&&typeof o.lock==='function')Promise.resolve(o.lock('landscape')).catch(()=>{})}catch(_){}}
function unlockOrientation(){try{let o=screen.orientation;if(o&&typeof o.unlock==='function')o.unlock()}catch(_){}}
function setFs(active){
 fsActive=active;
 document.documentElement.classList.toggle('architecture-fullscreen',active);
 fsLabel();fsHint();fsPost(active);
 if(active)lockLandscape();else unlockOrientation();
 fsRedraw();
}
function enterFs(){
 if(fsActive)return;
 setFs(true);
 let req=fsRoot.requestFullscreen||fsRoot.webkitRequestFullscreen;
 if(req){try{let p=req.call(fsRoot);if(p&&p.catch)p.catch(()=>{})}catch(_){}}
 lockLandscape();
}
function exitFs(){
 if(!fsActive)return;
 let ex=document.exitFullscreen||document.webkitExitFullscreen;
 if(document.fullscreenElement||document.webkitFullscreenElement){try{let p=ex.call(document);if(p&&p.catch)p.catch(()=>{})}catch(_){}}
 setFs(false);
}
fsBtn.onclick=()=>fsActive?exitFs():enterFs();
function onFullscreenChange(){let isFull=!!(document.fullscreenElement||document.webkitFullscreenElement);if(isFull!==fsActive)setFs(isFull);else fsRedraw()}
document.addEventListener('fullscreenchange',onFullscreenChange);
document.addEventListener('webkitfullscreenchange',onFullscreenChange);
window.addEventListener('orientationchange',()=>setTimeout(fsRedraw,180));
window.addEventListener('resize',fsRedraw);
if(window.visualViewport)window.visualViewport.addEventListener('resize',fsRedraw);
let portraitQuery=matchMedia('(orientation: portrait)');if(portraitQuery.addEventListener)portraitQuery.addEventListener('change',fsHint);
let L=(zh,enText)=>en?enText:zh, name=d=>en?d.en:d.zh, place=d=>en?d.cityen:d.city, typeLabel=t=>T[t][en?1:0],
 stateLabel=s=>({heritage:L('历史建筑／旧址','Heritage / former site'),lost:L('已消失','Demolished'),concept:L('未建成方案','Unbuilt concept'),active:L('现役案例','Operational example'),historic:L('历史监区','Historic cell block')})[s],
 mediaLabel=m=>({plan:L('历史图纸','Historic drawing'),photo:L('真实摄影','Photograph'),engraving:L('历史版画','Historic engraving')})[m.type];
function append(p,...els){p.append(...els);return p}
function link(text,url){let a=E('a',text);a.href=url;a.target='_blank';a.rel='noopener noreferrer';return a}
function decadeStart(y){return Math.max(1000,Math.floor((y-1)/10)*10+1)}
function bounds(){let a=mode==='decade'?decadeStart(year):year;return [a,mode==='decade'?Math.min(a===1000?1000:a+9,2027):a]}
function inTime(d){if(archive)return d.year===null;let [a,b]=bounds();return d.year!==null&&d.year>=a&&d.year<=b}
function globalMatch(d){let q=$('search').value.trim().toLowerCase();return (!$('verified').checked||d.evidence==='external')&&(!$('imagesOnly').checked||d.media)&&(!q||[d.zh,d.en,d.city,d.cityen,String(d.repoId||'')].some(v=>String(v||'').toLowerCase().includes(q)))}
function baseMatch(d){return inTime(d)&&globalMatch(d)}
function typeMatch(d){return (!form.size||d.tags.some(t=>form.has(t)))&&(!idea.size||d.tags.some(t=>idea.has(t)))}
function matches(d){return baseMatch(d)&&typeMatch(d)}
function primary(d){return d.tags.find(t=>T[t]?.[3]==='form'&&t!=='unknown')||'unknown'}
function formIcon(t){
 let svg=S('svg',{viewBox:'0 0 40 40',role:'img','aria-label':typeLabel(t),fill:'none'});let c=T[t]?.[2]||'#81867c';let g=S('g',{stroke:c,'stroke-width':1.8,'stroke-linecap':'round','stroke-linejoin':'round'});
 const rect=(x,y,w,h,fill='none',rx=0)=>S('rect',{x,y,width:w,height:h,rx,fill});const line=(x1,y1,x2,y2)=>S('line',{x1,y1,x2,y2});const circle=(cx,cy,r,fill='none')=>S('circle',{cx,cy,r,fill});const path=d=>S('path',{d});
 switch(t){
 case 'radial': for(let a of [0,72,144,216,288]){let w=rect(17,4,6,12,c,1);w.setAttribute('transform','rotate('+a+' 20 20)');g.append(w)}g.append(circle(20,20,5));break;
 case 'round':g.append(circle(20,20,15),circle(20,20,9),circle(20,20,2,c));for(let a=0;a<8;a++){let q=a*Math.PI/4;g.append(line(20+9*Math.cos(q),20+9*Math.sin(q),20+15*Math.cos(q),20+15*Math.sin(q)))}break;
 case 'rotary':g.append(circle(20,20,14),circle(20,20,3));for(let a=0;a<8;a++){let q=a*Math.PI/4;g.append(line(20+3*Math.cos(q),20+3*Math.sin(q),20+14*Math.cos(q),20+14*Math.sin(q)))}g.append(path('M29 3 Q39 9 36 18 M32 15 L36 18 L39 13'));break;
 case 'polygon':g.append(path('M20 3 L33 12 L33 28 L20 37 L7 28 L7 12 Z M20 11 L27 16 L27 24 L20 29 L13 24 L13 16 Z'));break;
 case 'castle':g.append(path('M7 34 V12 H13 V6 H18 V12 H22 V6 H27 V12 H33 V34 Z M15 34 V25 Q20 19 25 25 V34'));break;
 case 'fort':g.append(path('M20 3 L25 12 L36 10 L31 20 L36 30 L25 28 L20 37 L15 28 L4 30 L9 20 L4 10 L15 12 Z'),rect(14,14,12,12));break;
 case 'parallel':for(let x of [6,17,28])g.append(rect(x,5,6,30,c,1));g.append(line(6,20,34,20));break;
 case 'gallery':g.append(rect(7,4,26,32),line(15,4,15,36),line(25,4,25,36));for(let y of [12,20,28])g.append(line(7,y,15,y),line(25,y,33,y));break;
 case 'courtyard':g.append(rect(5,5,30,30),rect(12,12,16,16));break;
 case 'tower':g.append(rect(12,3,16,34));for(let y of [9,15,21,27,33])g.append(line(12,y,28,y));break;
 case 'campus':for(let [x,y,w,h] of [[5,5,10,9],[24,4,11,7],[20,18,14,9],[6,22,10,13],[25,32,8,4]])g.append(rect(x,y,w,h,c,1));break;
 case 'camp':for(let y of [6,17,28])g.append(rect(5,y,30,6));break;
 case 'reused':g.append(rect(6,8,21,25),path('M5 8 L16 3 L28 8 M22 22 H36 M31 17 L36 22 L31 27'));break;
 default:g.append(rect(6,6,28,28,'none',2));let q=S('text',{x:20,y:28,'text-anchor':'middle','font-size':23,fill:c,stroke:'none'});q.textContent='?';g.append(q)
 }svg.append(g);return svg
}
function textUI(){
 document.documentElement.lang=en?'en':'zh-CN';$('homeLink').href=en?'/en/':'/';document.title=L('世界监狱建筑演变史 | 狱望','The Evolution of Prison Architecture | PRISON ART');document.querySelector('link[rel=canonical]').href='https://map.prison-art.cn'+(en?'/en/architecture.html':'/architecture.html');$('lang').textContent=L('English','中文');$('lang').setAttribute('aria-label',L('切换到英文','Switch to Chinese'));$('kicker').textContent=L('狱望 · 建筑档案','PRISON ART · ARCHITECTURAL ARCHIVE');$('title').textContent=L('世界监狱建筑演变史','The Evolution of Prison Architecture');$('intro').textContent=L('拖动时间，观察不同年代出现的监狱建筑与空间形制。','Move through time to explore the buildings and architectural forms of each period.');
 $('advancedLabel').textContent=L('资料筛选与搜索','Source filters and search');$('tagNote').textContent=L('建筑形态与监视／惩教理念分开；同组多选取并集，两组交叉取交集。','Forms and penal principles are separate; OR within a group, AND between groups.');$('verifiedLabel').textContent=L('仅有外部依据','External sources only');$('imagesLabel').textContent=L('仅有真实影像','With licensed images');$('search').placeholder=L('搜索监狱、国家或 ID','Search prisons, countries or ID');
 $('mapTitle').textContent=archive?L('年代待考档案','Undated archive'):L('当期建筑分布','Buildings of this period');$('world').textContent=L('全球','World');$('timeLabel').textContent=L('当前建筑年代','Current period');$('decadeMode').textContent=L('十年','Decade');$('yearMode').textContent=L('单年','Year');$('decadeMode').setAttribute('aria-pressed',mode==='decade'&&!archive);$('yearMode').setAttribute('aria-pressed',mode==='year'&&!archive);$('directLabel').textContent=L('年份','Year');$('toLabel').textContent=L('拖动时间轴','Drag the timeline');$('dateNote').textContent=L('十年按 1—0 划分（如 1881—1890），仅显示所选时期的案例。年份为始建、建成、启用、设计或改造等档案锚点，不代表存续时间；播放跳过无案例的时段。','Decades run from years ending in 1 through 0 (e.g. 1881–1890). Only cases anchored in the selected period appear. Dates refer to construction, opening, design or adaptation, not survival. Playback skips empty periods.');
 $('detailTitle').textContent=L('建筑档案','Building record');$('closeDetail').setAttribute('aria-label',L('关闭档案','Close record'));$('galleryTitle').textContent=archive?L('尚无可靠建筑年代','Dates not established'):L('当期建筑档案','Buildings of this period');$('archiveToggle').textContent=archive?L('返回年代地图','Return to timeline'):L('查看年代待考档案','Undated archive');$('archiveToggle').setAttribute('aria-pressed',archive);$('sortLabel').textContent=L('排序','Order');$('sort').options[0].text=L('年代升序','Oldest first');$('sort').options[1].text=L('年代降序','Newest first');$('reset').textContent=L('重置','Reset');$('play').textContent=running?L('暂停','Pause'):L('播放演变','Play evolution');$('footer').textContent=L('狱望 · 建筑演变档案。现有图鉴导入项为研究线索，尚非独立核查的建筑史结论。真实图纸与影像逐项注明来源和权利；建筑形制符号仅作分类指示，不是具体建筑的平面图。','PRISON ART · Architectural archive. Imported atlas records are research leads, not independently verified architectural findings. Image rights and sources are credited. Type symbols are generic, not measured building plans.');
 fsLabel();fsHint();
 let p=$('mapNote');p.replaceChildren();let legend=E('div',undefined,'legendline');let a=E('span',undefined,'legend-symbol');a.append(formIcon('radial'),E('span',L('形制符号 · 非实测平面图','Type symbol · not a measured plan')));let b=E('span',undefined,'legend-symbol');b.append(formIcon('unknown'),E('span',L('形制待考','Form not established')));let c=E('span',L('金色光环＝当期新出现 · 虚线＝城市／区域级位置','Gold halo = newly displayed · dashed = approximate location'));legend.append(a,b,c);p.append(legend,E('div',L('底图 Natural Earth；现有图鉴坐标及年代仍需逐点核实。部分标签使用真实图纸或建筑影像；原图与版权在档案中查看。','Base map: Natural Earth. Atlas dates and coordinates need individual verification. Some labels use real plans or photographs; original images and rights are in the records.'),'tiny'));
}
function chips(){for(let [group,id,label,sel] of [['form','formFilters',L('建筑形态','Architectural form'),form],['idea','ideaFilters',L('制度与理念','Penal principles'),idea]]){let p=$(id);p.replaceChildren(E('span',label,'filterlabel'));for(let [k,v] of Object.entries(T).filter(([k,v])=>v[3]===group)){let b=E('button',undefined,'chip'+(sel.has(k)?' on':''));b.setAttribute('aria-pressed',sel.has(k));b.dataset.type=k;let dot=E('i',undefined,'dot');dot.style.background=v[2];b.append(dot,E('span',typeLabel(k)));b.onclick=()=>{stop();sel.has(k)?sel.delete(k):sel.add(k);scale=1;center=[0,5];shown=48;hideDetail();render(true)};p.append(b)}}}
function screen(lat,lon){return [geo.ox+geo.f*(450+(lon-center[0])*2.4*scale),geo.oy+geo.f*(220-(lat-center[1])*2.4*scale)]}
function makeLabel(d,width){let t=primary(d),b=E('button',undefined,'maplabel'+(t==='unknown'?' unknown':'')+(selected===d.key&&detailOpen?' selected':'')+(fresh.has(d.key)?' fresh':''));b.dataset.key=d.key;b.style.width=width+'px';b.setAttribute('aria-label',name(d)+' · '+yearLabel(d)+' · '+typeLabel(t));let v=E('span',undefined,'labelvisual');if(d.media?.type==='plan'||d.media?.type==='engraving'||d.key==='nara'&&d.media){let im=E('img');im.src=MEDIA[d.media.file];im.alt=L(d.media.zh,d.media.en);v.append(im)}else v.append(formIcon(t));let text=E('span',undefined,'labeltext');text.append(E('span',name(d),'labeltitle'),E('span',yearLabel(d)+' · '+typeLabel(t),'labelmeta'));b.append(v,text);b.onclick=()=>choose(d.key,false,b);return b}
function overlaps(a,b,p=5){return a.x<b.x+b.w+p&&a.x+a.w+p>b.x&&a.y<b.y+b.h+p&&a.y+a.h+p>b.y}
function updateMap(){
 let stage=$('stage'),svg=$('map'),layer=$('mapLabels'),land=$('land'),leaders=$('leaders'),pins=$('pins');layer.replaceChildren();land.replaceChildren();leaders.replaceChildren();pins.replaceChildren();let w=stage.clientWidth||900,mobile=w<650;stage.style.height='';let defaultH=stage.clientHeight||500;
 let plotted=archive?[]:filtered.filter(d=>d.coords);let lw=mobile?Math.floor((w-25)/2):Math.min(en?200:176,Math.floor(w/4.5));lw=Math.max(124,lw);let records=plotted.map(d=>({d,b:makeLabel(d,lw),w:lw}));for(let r of records){r.b.style.left='-10000px';layer.append(r.b);r.h=Math.ceil(r.b.offsetHeight)||49}
 let f=w/900,ox=0,oy=0,h=defaultH;
 if(mobile){let topN=Math.ceil(records.length/2),topRows=Math.ceil(topN/2),botRows=Math.ceil((records.length-topN)/2),rowH=Math.max(47,...records.map(r=>r.h))+7;let cap=records.length?8:0;let topH=topRows*rowH+cap,botH=botRows*rowH+cap;h=Math.max(270,topH+440*f+botH+16);oy=topH+(h-topH-botH-440*f)/2;stage.style.height=h+'px';geo={w,h,f,ox,oy};for(let r of records)r.a=screen(...r.d.coords);let visible=records.filter(r=>r.a[0]>=0&&r.a[0]<=w&&r.a[1]>=oy&&r.a[1]<=oy+440*f);for(let r of records.filter(r=>!visible.includes(r)))r.b.remove();records=visible;
 let sorted=[...records].sort((a,b)=>a.a[1]-b.a[1]);let upper=sorted.slice(0,Math.ceil(sorted.length/2)),lower=sorted.slice(Math.ceil(sorted.length/2));let assign=(list,top)=>{list.sort((a,b)=>a.a[0]-b.a[0]);let rows=Math.ceil(list.length/2);for(let i=0;i<list.length;i++){let r=list[i],col=Math.floor(i/rows),row=i%rows;r.x=col===0?8:w-lw-8;r.y=top?Math.max(4,oy-(rows-row)*rowH):oy+440*f+8+row*rowH}};assign(upper,true);assign(lower,false);
 }else{
 f=fsActive?Math.min(w/900,(h-12)/440):Math.min(w/900,(h-12)/350);ox=(w-900*f)/2;oy=(h-440*f)/2;geo={w,h,f,ox,oy};for(let r of records)r.a=screen(...r.d.coords);let visible=records.filter(r=>r.a[0]>=4&&r.a[0]<=w-4&&r.a[1]>=4&&r.a[1]<=h-4);for(let r of records.filter(r=>!visible.includes(r)))r.b.remove();records=visible;let used=[];
 // Prioritise crowded locations and then test hundreds of candidate label positions.
 records.sort((a,b)=>records.filter(r=>Math.hypot(r.a[0]-b.a[0],r.a[1]-b.a[1])<120).length-records.filter(r=>Math.hypot(r.a[0]-a.a[0],r.a[1]-a.a[1])<120).length);
 for(let r of records){let [ax,ay]=r.a;let candidates=[];let push=(x,y)=>{x=Math.max(5,Math.min(w-r.w-5,x));y=Math.max(5,Math.min(h-r.h-5,y));let v={x,y,w:r.w,h:r.h};if(used.some(u=>overlaps(u,v,6)))return;let px=Math.max(x,Math.min(ax,x+r.w)),py=Math.max(y,Math.min(ay,y+r.h));let score=Math.hypot(ax-px,ay-py)+Math.hypot(ax-x-r.w/2,ay-y-r.h/2)*.14;for(let other of records){if(other===r)continue;let [xx,yy]=other.a;if(xx>x-5&&xx<x+r.w+5&&yy>y-5&&yy<y+r.h+5)score+=210}if(ax>x&&ax<x+r.w&&ay>y&&ay<y+r.h)score+=300;candidates.push({...v,score})};
 for(let rad of [14,29,55,85,120,165,220,300,410])for(let a=0;a<16;a++){let q=a*Math.PI/8,dx=Math.cos(q),dy=Math.sin(q);push(ax+dx*(rad+r.w/2)-r.w/2,ay+dy*(rad+r.h/2)-r.h/2)}
 // A grid fallback ensures dense regions still get individual labels.
 for(let y=5;y<h-r.h;y+=Math.max(18,r.h/2))for(let x=5;x<w-r.w;x+=Math.max(30,r.w/3))push(x,y);
 let best=candidates.sort((a,b)=>a.score-b.score)[0];if(!best){best={x:Math.max(5,Math.min(w-r.w-5,ax+10)),y:Math.max(5,Math.min(h-r.h-5,ay+10)),w:r.w,h:r.h}}Object.assign(r,best);used.push(best)
 }
 }
 geo={w,h,f,ox,oy};$('stage').style.setProperty('--stage-h',h+'px');$('floatingDetail').style.setProperty('--stage-h',h+'px');svg.setAttribute('viewBox','0 0 '+w+' '+h);svg.classList.toggle('zoomed',scale>1);
 let clip=S('clipPath',{id:'mapClip'});clip.append(S('rect',{x:0,y:mobile?oy:0,width:w,height:mobile?440*f:h}));land.append(clip);let container=S('g',{'clip-path':'url(#mapClip)'});let g=S('g',{transform:'translate('+ox+' '+oy+') scale('+f+') translate(450 220) scale('+scale+') translate('+(-450-center[0]*2.4)+' '+(-220+center[1]*2.4)+')'});g.append(S('path',{d:LAND,fill:'#f7f2e7','fill-rule':'evenodd',stroke:'#c2cbbf','stroke-width':.55/scale}));for(let lat of [-60,-30,0,30,60])g.append(S('line',{x1:18,y1:220-lat*2.4,x2:882,y2:220-lat*2.4,stroke:'#b8c5bb','stroke-width':.5/scale,'stroke-dasharray':'3 5'}));container.append(g);land.append(container);
 for(let r of records){let [ax,ay]=r.a,tx=Math.max(r.x,Math.min(ax,r.x+r.w)),ty=Math.max(r.y,Math.min(ay,r.y+r.h));let color=T[primary(r.d)][2];leaders.append(S('path',{d:'M'+ax+' '+ay+' L'+tx+' '+ty,fill:'none',stroke:'#677c70','stroke-width':.85,'stroke-opacity':.8,'stroke-dasharray':r.d.approx?'3 3':'none'}));if(fresh.has(r.d.key))pins.append(S('circle',{cx:ax,cy:ay,r:10,fill:'none',stroke:'#bb8b40','stroke-width':2,class:'pinpulse'}));let dot=S('circle',{cx:ax,cy:ay,r:5.5,fill:color,stroke:'#fffdf6','stroke-width':1.3,class:'pinpoint',tabindex:'0',role:'button','aria-label':name(r.d)});dot.addEventListener('pointerdown',e=>e.stopPropagation());dot.onclick=e=>{e.stopPropagation();choose(r.d.key,false,r.b)};dot.onkeydown=e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();choose(r.d.key,false,r.b)}};pins.append(dot);r.b.style.left=r.x+'px';r.b.style.top=r.y+'px'}
 let empty=$('mapEmpty');empty.hidden=records.length>0;empty.textContent=archive?L('年代待考案例列在下方，不混入历史时间轴。','Undated cases are listed below, outside the timeline.'):filtered.length===0?L('这个时段没有符合条件的建筑档案。','No matching buildings in this period.'):L('当前地图视野内暂无地点。','No mapped sites in the current view.');
 let c=$('concepts'),unmapped=archive?[]:filtered.filter(d=>!d.coords);c.hidden=!unmapped.length;c.replaceChildren();if(unmapped.length){c.append(E('b',L('无地理落点的建筑方案／档案','Unmapped designs / records')));for(let d of unmapped){let b=E('button',name(d)+' · '+yearLabel(d),'action');b.onclick=()=>choose(d.key,false,b);c.append(b)}}
}

function choose(key,focus=false,trigger=null){stop();selected=key;detailOpen=true;lastLabel=trigger;updateMap();details();gallery();$('play').textContent=L('播放演变','Play evolution');let d=D.find(x=>x.key===key);let p=$('floatingDetail');p.classList.toggle('left',!!d?.coords&&screen(...d.coords)[0]>geo.w/2);p.hidden=false;if(!embedded&&innerWidth<=720)p.scrollIntoView({block:'nearest',behavior:'smooth'});else if(!embedded&&focus)$('stage').scrollIntoView({behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'auto':'smooth',block:'center'});$('closeDetail').focus({preventScroll:true})}
function hideDetail(restore=false){detailOpen=false;$('floatingDetail').hidden=true;document.querySelectorAll('.maplabel.selected').forEach(e=>e.classList.remove('selected'));if(restore){let e=[...document.querySelectorAll('.maplabel')].find(x=>x.dataset.key===selected);if(e)e.focus({preventScroll:true})}}
function yearLabel(d){return d.year===null?L('年代待考','Undated'):String(d.year)}
function ev(d){return E('div',d.evidence==='external'?L('有外部资料依据','External source available'):L('图鉴资料 · 待独立核查','Atlas lead · independent review pending'),'evidence '+d.evidence)}
function tags(d){let p=E('div',undefined,'tags');for(let t of d.tags)p.append(E('span',typeLabel(t),'tag'));return p}
function credit(m){let p=E('div',undefined,'credit');append(p,E('span',L(m.zh,m.en)+' · '+m.credit+' · '+L('原件缩略图展示，未重绘','Thumbnail display, no redraw')+' · '),link(m.license,m.licenseurl||m.page),E('span',' · '),link(L('原始档案','Source file'),m.page));return p}
function media(d,large){let p=E('div',undefined,'media'+(d.media?.type==='photo'?' photo':''));if(d.media){let img=E('img');img.src=MEDIA[d.media.file];img.alt=L(d.media.zh,d.media.en);p.append(img);if(large){let b=E('button',L('查看大图','Enlarge'));b.onclick=()=>{let m=d.media;$('dialogTitle').textContent=name(d);$('dialogImage').src=MEDIA[m.file];$('dialogImage').alt=L(m.zh,m.en);$('dialogCredit').replaceChildren(credit(m));$('viewdialog').showModal()};p.append(b)}}else if(!large){p.classList.add('gallery-icon');let g=E('div',undefined,'gallerysymbol');g.append(formIcon(primary(d)),E('span',primary(d)==='unknown'?L('形制待考','Form unknown'):L('形制符号 · 非实测图','Type symbol · not a plan')));p.append(g)}else p.append(E('div',L('图纸与可授权影像待补','Drawing / licensed image pending'),'empty'));return p}
function details(){let p=$('detail');p.replaceChildren();let d=filtered.find(x=>x.key===selected);$('selectedId').textContent=d?.repoId?'ID '+d.repoId:d?L('独立历史案例','Supplementary case'):'';if(!d){p.append(E('div',L('没有符合条件的建筑','No matching cases'),'no-results'));return}append(p, E('div',yearLabel(d)+' · '+stateLabel(d.state),'state'),E('h2',name(d)),E('div',en?d.zh:d.en,'subline'),E('div',place(d)+(d.approx?L(' · 城市级位置',' · City-level marker'):''),'meta'),tags(d),ev(d));
 let box=E('div');box.append(media(d,true));if(d.media)box.append(credit(d.media));p.append(box,E('p',L(d.period,d.perioden),'note'),E('p',L(d.desc,d.descen),'note'));let sources=E('div',undefined,'tiny');append(sources,E('span',d.evidence==='external'?L('建筑史依据：','Historical source: '):L('现有图鉴依据：','Existing atlas source: ')),link(d.source,d.url));if(d.key==='cuba')append(sources,E('span',' · '),link(L('建造区间补充','Construction range'),'https://www.lonelyplanet.com/points-of-interest/presidio-modelo/1334038'));if(d.key==='halden')append(sources,E('span',' · '),link('Statsbygg 2010','https://dok.statsbygg.no/wp-content/uploads/2020/09/aarsrapport2010.pdf'));if(d.coordSource?.startsWith('https://'))append(sources,E('span',' · '),link(L('位置依据','Location source'),d.coordSource));if(d.repoId&&pathMap[d.repoId])append(sources,E('span',' · '),link(L('玩转监狱详情','Atlas entry'),'https://map.prison-art.cn'+(en?'/en':'')+pathMap[d.repoId]));p.append(sources)}
function gallery(){if(embedded)return;let p=$('cards');p.replaceChildren();let ds=[...filtered].sort((a,b)=>(a.year===null)-(b.year===null)||($('sort').value==='new'?b.year-a.year:a.year-b.year));$('more').hidden=ds.length<=shown;$('more').textContent=L('显示更多档案','Show more records')+' · '+Math.min(shown,ds.length)+' / '+ds.length;if(!ds.length){p.append(E('div',L('没有符合当前条件的案例，请扩大年代范围或清除类型筛选。','No cases match. Extend the range or clear filters.'),'no-results'));return}for(let d of ds.slice(0,shown)){let c=E('article',undefined,'card'+(d.key===selected?' selected':'')+(!d.media?' noimage':''));c.tabIndex=0;c.dataset.key=d.key;c.setAttribute('role','button');c.setAttribute('aria-label',name(d));let top=E('div',undefined,'rowline');append(top,E('span',yearLabel(d),'yearsmall'),E('span',stateLabel(d.state),'state'));append(c,top,media(d,false),E('h3',name(d)),E('div',place(d),'meta'),tags(d));let small=E('div',d.media?mediaLabel(d.media)+' · '+d.media.license:L('影像待补','Image pending'),'credit');c.append(ev(d),small);c.onclick=()=>{choose(d.key,true)};c.onkeydown=e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();c.click()}};p.append(c)}}
function render(mark=false){let old=new Set(filtered.map(d=>d.key));filtered=D.filter(matches);if(mark)fresh=new Set(filtered.filter(d=>!old.has(d.key)).map(d=>d.key));if(!filtered.some(x=>x.key===selected)){selected=null;hideDetail()}
 textUI();let [a,b]=bounds();$('yearDisplay').textContent=archive?L('年代待考','Undated'):a===b?String(a):a+' — '+b;$('count').textContent=archive?L('独立档案清单','Separate archive'):L('仅呈现本期建筑','Only this period');$('to').step='1';$('to').max='2027';$('to').classList.toggle('decade',mode==='decade');$('to').style.setProperty('--window',((a-1000)/1027*100)+'%');$('to').style.setProperty('--span',(Math.min(2027-a,b-a+1)/1027*100)+'%');$('to').value=year;$('directYear').value=year;$('rangeControls').hidden=archive;
 let tick=$('ticks');tick.replaceChildren();for(let d of D.filter(d=>d.year!==null&&globalMatch(d)&&typeMatch(d))){let e=E('span',undefined,'tick'+(matches(d)?' live':''));e.style.left=(Math.min(1,(d.year-1000)/1027)*100)+'%';e.title=name(d)+' '+d.year;tick.append(e)}chips();updateMap();if(detailOpen)details();gallery();
}
function yearsWithCases(){return [...new Set(D.filter(d=>d.year!==null&&globalMatch(d)&&typeMatch(d)).map(d=>mode==='decade'?decadeStart(d.year):d.year))].sort((a,b)=>a-b)}
function setYear(y){if(!Number.isFinite(y))return;year=Math.max(1000,Math.min(2027,Math.round(y)));archive=false;scale=1;center=[0,5];shown=48;hideDetail();selected=null;render(true)}
function stop(){if(running){clearInterval(running);running=null}}
function movePeriod(dir){let list=yearsWithCases(),y=bounds()[0],target=dir>0?list.find(x=>x>y):[...list].reverse().find(x=>x<y);if(target!==undefined)setYear(target);return target!==undefined}
function setMode(m){stop();mode=m;archive=false;scale=1;center=[0,5];hideDetail();selected=null;render(true)}
$('decadeMode').onclick=()=>setMode('decade');$('yearMode').onclick=()=>setMode('year');$('to').oninput=e=>{stop();setYear(+e.target.value)};$('to').addEventListener('keydown',e=>{if(mode!=='decade'||!['ArrowLeft','ArrowRight','ArrowUp','ArrowDown'].includes(e.key))return;e.preventDefault();stop();let [a,b]=bounds();setYear(['ArrowRight','ArrowUp'].includes(e.key)?Math.min(2027,b+1):Math.max(1000,a-1))});$('directYear').onchange=e=>{const next=+e.target.value;if(e.target.value!==''&&Number.isFinite(next)&&next!==year){stop();setYear(next)}else e.target.value=year};$('prev').onclick=()=>{stop();if(!movePeriod(-1))render()};$('next').onclick=()=>{stop();if(!movePeriod(1))render()};
$('lang').onclick=()=>{en=!en;history.replaceState(null,'',en?'/en/architecture.html':'/architecture.html');render()};$('sort').onchange=()=>{shown=48;gallery()};$('more').onclick=()=>{shown+=48;gallery()};
for(let id of ['verified','imagesOnly','search'])$(id).oninput=()=>{stop();shown=48;scale=1;center=[0,5];hideDetail();render(true)};
$('archiveToggle').onclick=()=>{stop();archive=!archive;scale=1;center=[0,5];shown=48;hideDetail();render(true);if(!archive)$('stage').scrollIntoView({block:'center',behavior:'smooth'})};
$('reset').onclick=()=>{stop();mode='decade';year=1900;archive=false;form.clear();idea.clear();for(let id of ['verified','imagesOnly'])$(id).checked=false;$('search').value='';shown=48;scale=1;center=[0,5];hideDetail();selected=null;render(true)};
$('play').onclick=()=>{if(running){stop();render();return}let list=yearsWithCases();if(!list.length)return;if(archive||year>=list.at(-1))setYear(list[0]);running=setInterval(()=>{if(!movePeriod(1)){stop();render()}},2100);render()};
$('plus').onclick=()=>{scale=Math.min(10,scale*1.6);updateMap()};$('minus').onclick=()=>{scale=Math.max(1,scale/1.6);if(scale===1)center=[0,5];updateMap()};$('world').onclick=()=>{scale=1;center=[0,5];updateMap()};$('closeDialog').onclick=()=>$('viewdialog').close();$('closeDetail').onclick=()=>hideDetail(true);document.addEventListener('keydown',e=>{if(e.key==='Escape'&&fsActive&&!document.fullscreenElement&&!document.webkitFullscreenElement){exitFs();return}if(e.key==='Escape'&&detailOpen&&!$('viewdialog').open)hideDetail(true)});
let map=$('map');map.addEventListener('pointerdown',e=>{hideDetail();if(scale===1)return;map.setPointerCapture(e.pointerId);drag=[e.clientX,e.clientY,...center]});map.addEventListener('pointermove',e=>{if(!drag)return;center=[Math.max(-180,Math.min(180,drag[2]-(e.clientX-drag[0])/(geo.f*2.4*scale))),Math.max(-85,Math.min(85,drag[3]+(e.clientY-drag[1])/(geo.f*2.4*scale)))];updateMap()});map.addEventListener('pointerup',()=>drag=null);map.addEventListener('pointercancel',()=>drag=null);map.addEventListener('wheel',e=>{if(!e.ctrlKey)return;e.preventDefault();scale=Math.max(1,Math.min(10,scale*(e.deltaY<0?1.18:.85)));if(scale===1)center=[0,5];updateMap()},{passive:false});
let lastWidth=0,lastHeight=0;new ResizeObserver(()=>{let w=$('stage').clientWidth,h=$('stage').clientHeight;if(w!==lastWidth||h!==lastHeight){lastWidth=w;lastHeight=h;updateMap()}}).observe($('stage'));render(true);


if(embedded){
 let lastHeight=0, raf=0;
 function reportHeight(force=false){
  cancelAnimationFrame(raf);
  raf=requestAnimationFrame(()=>{
   const h=Math.ceil(document.querySelector('main').getBoundingClientRect().height);
   if(h>0&&(force||h!==lastHeight)){lastHeight=h;if(!fsActive)window.parent.postMessage({type:'prison-architecture-height',height:h},location.origin)}
  });
 }
 new ResizeObserver(()=>reportHeight()).observe(document.querySelector('main'));
 window.addEventListener('load',()=>reportHeight(true));
 window.addEventListener('message',e=>{if(e.origin===location.origin&&e.source===window.parent&&e.data?.type==='prison-architecture-measure')reportHeight(true)});
 reportHeight(true);
}
