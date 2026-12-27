/* The embedded atlas is non-interactive until requested, so scrolling never gets trapped. */
const preview = document.getElementById('map-preview');
const toggle = document.getElementById('map-toggle');
const tip = document.getElementById('map-tip');
const englishHome = document.documentElement.lang === 'en';
function setMapActive(active) {
  preview.classList.toggle('active',active);
  preview.tabIndex = active ? 0 : -1;
  preview.inert = !active;
  toggle.setAttribute('aria-pressed',String(active));
  toggle.textContent = englishHome ? (active ? 'Stop interacting' : 'Interact with map') : (active ? '结束地图操作' : '操作地图');
  tip.textContent = englishHome ? (active ? 'Pan, zoom and explore places.' : 'Map preview · Scroll the page freely') : (active ? '可拖动、缩放并查看地点。' : '地图预览 · 可以正常向下滚动页面');
}
toggle.addEventListener('click',()=>setMapActive(toggle.getAttribute('aria-pressed')!=='true'));
window.addEventListener('pageshow',()=>setMapActive(false));


/* Hero slideshow: three real photographs, with manual controls and reduced-motion support. */
(function(){
  var box=document.getElementById('hero-slider');
  if(!box) return;
  var imgs=Array.from(box.querySelectorAll('img'));
  var dots=Array.from(document.querySelectorAll('.slider-dots button'));
  var place=document.getElementById('slide-place');
  var en=document.documentElement.lang==='en';
  var captions=en?[
    ['Louisiana, USA | Angola Prison Rodeo','/en/places/angola-prison-rodeo.html'],
    ['Cebu, Philippines | Inmate dance festival','/essays/cebu-prison-dancing.html'],
    ['Chiang Mai, Thailand | Women’s prison massage','/en/places/chiang-mai-women-s-correctional-massage-programme.html']
  ]:[
    ['美国 · 路易斯安那｜安哥拉监狱牛仔竞技','/places/angola-prison-rodeo.html'],
    ['菲律宾 · 宿务｜囚犯舞蹈节','/essays/cebu-prison-dancing.html'],
    ['泰国 · 清迈｜女子监狱按摩','/places/chiang-mai-women-s-correctional-massage-programme.html']
  ];
  var link=document.getElementById('hero-link');
  var i=0, timer=null;
  function warm(el){
    if(!el) return;
    if(el.loading==='lazy') el.loading='eager';
    if(el.decode) el.decode().catch(function(){});
  }
  function show(n){
    i=(n+imgs.length)%imgs.length;
    warm(imgs[i]);
    warm(imgs[(i+1)%imgs.length]);
    imgs.forEach(function(el,k){el.classList.toggle('on',k===i)});
    dots.forEach(function(el,k){el.classList.toggle('on',k===i)});
    if(place) place.textContent=captions[i][0];
    if(link){link.href=captions[i][1];link.setAttribute('aria-label',captions[i][0]);}
  }
  function restart(){
    clearInterval(timer);
    if(!window.matchMedia('(prefers-reduced-motion: reduce)').matches)
      timer=setInterval(function(){show(i+1)},4500);
  }
  var dotsBox=box.querySelector('.slider-dots');
  if(dotsBox) dotsBox.addEventListener('click',function(e){e.preventDefault();e.stopPropagation()});
  dots.forEach(function(b,k){b.addEventListener('click',function(e){e.preventDefault();e.stopPropagation();show(k);restart()})});
  box.addEventListener('mouseenter',function(){clearInterval(timer)});
  box.addEventListener('mouseleave',restart);
  restart();
})();

/* PRISON ART merchandise: open category panel, then enlarge thumbnails. */
(function(){
  var open=document.getElementById('merch-open'), panel=document.getElementById('merch-panel');
  if(!open||!panel) return;
  var closeBtn=panel.querySelector('.merch-panel-close');
  var lb=document.createElement('div');
  lb.className='merch-lightbox';
  lb.hidden=true;
  var big=document.createElement('img');
  big.alt='';
  lb.appendChild(big);
  document.body.appendChild(lb);
  function closeLightbox(){lb.hidden=true;big.removeAttribute('src');}
  function openPanel(){panel.hidden=false;document.body.style.overflow='hidden';if(closeBtn)closeBtn.focus();}
  function closePanel(){closeLightbox();panel.hidden=true;document.body.style.overflow='';open.focus();}
  open.addEventListener('click',openPanel);
  if(closeBtn) closeBtn.addEventListener('click',closePanel);
  panel.addEventListener('click',function(e){
    if(e.target===panel){closePanel();return;}
    var b=e.target.closest('.merch-thumb');
    if(!b) return;
    var im=b.querySelector('img');
    if(!im) return;
    big.src=im.getAttribute('src');
    big.alt=im.alt;
    lb.hidden=false;
  });
  lb.addEventListener('click',closeLightbox);
  document.addEventListener('keydown',function(e){
    if(e.key!=='Escape') return;
    if(!lb.hidden) closeLightbox();
    else if(!panel.hidden) closePanel();
  });
})();

/* Hero slogan: fit its width to the headline's second line. */
(function(){
  var measure=document.querySelector('.hero h1 .hero-measure'), slogan=document.querySelector('.hero-slogan');
  if(!measure||!slogan) return;
  function fit(){
    var target=measure.getBoundingClientRect().width;
    if(!target) return;
    var size=16;
    slogan.style.fontSize=size+'px';
    for(var k=0;k<3;k++){
      var w=slogan.getBoundingClientRect().width;
      if(!w) break;
      size=size*target/w;
      slogan.style.fontSize=size.toFixed(2)+'px';
    }
  }
  fit();
  window.addEventListener('resize',fit);
  if(document.fonts&&document.fonts.ready) document.fonts.ready.then(fit);
})();


/* Vanished prisons: draggable before/after comparison. */
(function(){
  document.querySelectorAll('[data-gone-compare]').forEach(function(root){
    var frame=root.querySelector('.gone-frame'), range=root.querySelector('.gone-range');
    if(!frame||!range) return;
    function sync(){ frame.style.setProperty('--gone', range.value + '%'); }
    range.addEventListener('input', sync);
    sync();
  });
})();

/* V4 directory band -> deep-green sticky anchor bar with scrollspy. */
(function(){
  var band=document.getElementById('catalog-band'), bar=document.getElementById('anchor-bar');
  var header=document.querySelector('.site-header');
  if(!band||!bar||!header) return;
  var links=[].slice.call(bar.querySelectorAll('a'));
  var headerH=header.offsetHeight;
  function sync(){
    headerH=header.offsetHeight;
    bar.style.top=headerH+'px';
    bar.classList.toggle('show',band.getBoundingClientRect().bottom<headerH);
  }
  sync();
  addEventListener('resize',sync);
  addEventListener('scroll',sync,{passive:true});
  if('IntersectionObserver' in window){
    var io=new IntersectionObserver(function(es){
      es.forEach(function(e){
        if(e.isIntersecting) links.forEach(function(a){
          a.classList.toggle('on',a.getAttribute('href')==='#'+e.target.id);
        });
      });
    },{rootMargin:'-15% 0px -75% 0px'});
    document.querySelectorAll('main section[id]').forEach(function(s){io.observe(s)});
  }
})();

/* Architecture fullscreen button (native Fullscreen API, iframe keeps its controls). */
(function(){
  var btn=document.getElementById('architecture-fs'), frame=document.getElementById('architecture-map');
  if(!btn||!frame) return;
  btn.addEventListener('click',function(){
    if(document.fullscreenElement){document.exitFullscreen();return;}
    var req=frame.requestFullscreen||frame.webkitRequestFullscreen;
    if(req) req.call(frame);
  });
  document.addEventListener('fullscreenchange',function(){
    btn.textContent=document.fullscreenElement?'✕ Exit':(document.documentElement.lang==='en'?'⛶ Fullscreen':'⛶ 全屏');
  });
})();
