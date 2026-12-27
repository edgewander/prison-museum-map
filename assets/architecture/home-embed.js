/* Fit the same-origin map to its real content on desktop, mobile and period changes. */
(()=>{const frame=document.getElementById('architecture-map');if(!frame)return;
 const measure=()=>frame.contentWindow?.postMessage({type:'prison-architecture-measure'},location.origin);
 window.addEventListener('message',e=>{
  if(e.origin!==location.origin||e.source!==frame.contentWindow)return;
  if(e.data?.type==='prison-architecture-fullscreen'){
   const on=!!e.data.active;
   frame.classList.toggle('architecture-iframe-fullscreen',on);
   document.documentElement.classList.toggle('architecture-iframe-fullscreen',on);
   if(!on)measure();
   return;
  }
  if(e.data?.type!=='prison-architecture-height')return;
  if(frame.classList.contains('architecture-iframe-fullscreen'))return;
  const h=e.data.height;if(Number.isFinite(h)&&h>=200&&h<=6000)frame.style.height=Math.ceil(h)+'px';
 });
 frame.addEventListener('load',measure);measure();
})();
