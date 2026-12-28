/* Article editor: writes only selected existing article files, with GitHub blob SHA protection.
   Keep the original HTML byte-for-byte outside explicitly edited text/image fields. */
(() => {
  'use strict';
  const countries = [
    ['netherlands-prison-travel','荷兰'],['japan-prison-travel','日本'],
    ['canada-prison-travel','加拿大'],['germany-prison-travel','德国'],
    ['italy-15-days','意大利'],['usa-prison-travel','美国'],['russia-prison-travel','俄罗斯'],
    ['france-15-days','法国'],['uk-15-days','英国'],['australia-15-days','澳大利亚']
  ];
  const articles = [['routes.html','透过监狱看世界 · 栏目页'],['merch/santa-fu/index.html','文创 · SANTA FU'],
    ...countries.map(([slug,name])=>['routes/'+slug+'/index.html','透过监狱看'+name])];
  const paths = new Set(articles.flatMap(([p])=>[p,'en/'+p]));
  const tags = {h1:'文章标题',h2:'章节标题',h3:'小标题',h4:'小标题',p:'段落',li:'列表',td:'表格',th:'表头',dt:'名称',dd:'说明',summary:'折叠标题',figcaption:'图片说明 / 来源'};
  const enc = s => String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;').replace(/'/g,'&#39;');
  function decode(s) { const el=document.createElement('textarea'); el.innerHTML=s.replace(/</g,'&lt;'); return el.value; }
  const attrRe = name=>new RegExp('(^|\\s)'+name+'\\s*=\\s*(?:"([^"]*)"|\'([^\']*)\')','i');
  function attr(tag,name) {const m=tag.match(attrRe(name));return m ? decode(m[2]??m[3]) : '';}
  function setAttr(tag,name,value) {
    const re=attrRe(name);
    if(re.test(tag)) return tag.replace(re,(_,space)=>space+name+'="'+enc(value)+'"');
    return tag.replace(/\s*\/?>$/,m=>' '+name+'="'+enc(value)+'"'+m);
  }
  function safeImage(s) {
    if(!s || /[\s\\<>\u0000-\u001f]/.test(s)) return false;
    try {
      const u=new URL(s,'https://map.prison-art.cn/');
      return u.protocol==='https:' && !u.username && !u.password &&
        (/^https:\/\//i.test(s)||(/^\/(?!\/)/.test(s)&&u.origin==='https://map.prison-art.cn'));
    } catch {return false;}
  }
  function blocks(source) {
    const main=/<main\b[^>]*>([\s\S]*?)<\/main\s*>/i.exec(source);
    if(!main) throw Error('未找到文章正文');
    const base=main.index+main[0].indexOf('>')+1, raw=main[1];
    // Existing inline tags/attributes are immutable. Edit only literal text segments.
    const re=/<(h[1-4]|p|li|td|th|dt|dd|summary|figcaption)\b([^>]*)>([\s\S]*?)<\/\1\s*>|<img\b[^>]*>/gi;
    const out=[];
    for(const m of raw.matchAll(re)) {
      const start=base+m.index,end=start+m[0].length;
      if(!m[1]) {
        if(attr(m[0],'src')) out.push({kind:'img',start,end,raw:m[0],src:attr(m[0],'src'),alt:attr(m[0],'alt'),nextSrc:attr(m[0],'src'),nextAlt:attr(m[0],'alt')});
        continue;
      }
      const tag=m[1].toLowerCase(), inner=m[3], open=m[0].slice(0,m[0].indexOf('>')+1), close=m[0].slice(open.length+inner.length);
      // Nested structural elements are intentionally not editable as a single block.
      if(/<(?:h[1-6]|p|ul|ol|li|table|div|section|article|figure|img|script|style|iframe|form|details|button)\b/i.test(inner)) continue;
      const parts=inner.split(/(<[^>]*>)/g).map((raw,i)=>({raw,text:i%2===0&&!!raw.trim(),value:i%2===0?decode(raw):''}));
      if(!parts.some(p=>p.text)) continue;
      out.push({kind:tag,start,end,raw:m[0],open,close,parts,add:'',remove:false,canRemove:tag==='p'&&!/\bid\s*=|<a\b/i.test(m[2]+inner)});
    }
    return out;
  }
  function changed(b) {
    return b.kind==='img'?b.src!==b.nextSrc||b.alt!==b.nextAlt:
      b.remove||!!b.add.trim()||b.parts.some(p=>p.text&&p.value!==decode(p.raw));
  }
  function replacement(b) {
    if(b.kind==='img') {
      let raw=b.raw;
      if(b.nextSrc!==b.src) {
        if(!safeImage(b.nextSrc)) throw Error('图片地址必须是 HTTPS 链接或以 / 开头的网站路径');
        if(/\bsrcset\s*=/i.test(raw)) throw Error('这张响应式图片暂不能在后台更换地址');
        raw=setAttr(raw,'src',b.nextSrc);
      }
      if(b.nextAlt!==b.alt) raw=setAttr(raw,'alt',b.nextAlt);
      return raw;
    }
    if(b.remove&&!b.canRemove) throw Error('不能删除这个结构段落');
    if(b.kind==='h1'&&!b.parts.some(p=>p.text&&p.value.trim())) throw Error('文章标题不能为空');
    const body=b.parts.map(p=>p.text&&p.value!==decode(p.raw)?enc(p.value):p.raw).join('');
    const added=b.add.trim().split(/\n\s*\n/).filter(x=>x.trim()).map(x=>'\n<p>'+enc(x.trim())+'</p>').join('');
    return (b.remove?'':b.open+body+b.close)+added;
  }
  function apply(source,items) {
    for(const b of items.filter(changed).sort((a,b)=>b.start-a.start)) {
      if(source.slice(b.start,b.end)!==b.raw) throw Error('原文位置不匹配，请重新打开文章');
      source=source.slice(0,b.start)+replacement(b)+source.slice(b.end);
    }
    return source;
  }
  function mount({gh,encode,decodeBase64,preview,isBusy}) {
    const $=id=>document.getElementById(id);
    const select=$('article-select'), lang=$('article-language'), panel=$('article-blocks'), msg=$('article-status'), query=$('article-search');
    let current=null, working=false;
    const dirty=()=>!!current&&current.items.some(changed);
    const say=s=>{msg.textContent=s;};
    const path=()=> (lang.value==='en'?'en/':'')+select.value;
    const url=p=>'/'+p.replace(/index\.html$/,'');
    for(const [p,label] of articles) {const o=document.createElement('option');o.value=p;o.textContent=label;select.append(o);}
    function busy(v) {working=v;$('article-load').disabled=v;select.disabled=v;lang.disabled=v;$('article-save').disabled=v||preview||!dirty();$('article-preview').disabled=v||!dirty();panel.inert=v;}
    function refresh() { $('article-save').disabled=working||preview||!dirty();$('article-preview').disabled=working||!dirty();$('article-count').textContent=current?current.items.filter(changed).length+' 处修改，尚未发布':'';}
    function make(tag,cls,txt) {const e=document.createElement(tag);if(cls)e.className=cls;if(txt!==undefined)e.textContent=txt;return e;}
    function field(parent,label,value,onChange,rows=2) {
      const l=make('label','article-field',label),i=make(rows===1?'input':'textarea');
      i.value=value;if(!label)i.setAttribute('aria-label','正文文字');if(rows!==1)i.rows=rows; i.addEventListener('input',()=>{onChange(i.value);refresh();});l.append(i);parent.append(l);return i;
    }
    function render() {
      panel.replaceChildren();
      for(const b of current.items) {
        const card=make('section','article-edit-block'); const original=b.kind==='img'?b.alt+' '+b.src:b.parts.map(p=>p.text?decode(p.raw):'').join('');
        card.dataset.search=original.toLocaleLowerCase();
        card.append(make('strong','article-block-label',b.kind==='img'?'图片':tags[b.kind]));
        if(b.kind==='img') {
          if(safeImage(b.src)){const img=make('img','article-thumb');img.src=b.src;img.alt=b.alt;img.loading='lazy';card.append(img);}
          field(card,'图片地址（站内 /… 或 HTTPS）',b.nextSrc,v=>b.nextSrc=v,1);
          field(card,'图片替代文字',b.nextAlt,v=>b.nextAlt=v,1);
        } else {
          const segments=b.parts.filter(p=>p.text);
          segments.forEach((p,i)=>field(card,segments.length>1?'文字片段 '+(i+1)+'（原有链接和格式保留）':'',p.value,v=>p.value=v,p.value.length>150?5:p.value.length>45?3:1));
          if(b.canRemove) {
            const actions=make('div','article-edit-actions'), remove=make('button','btn small','删除此段'), add=make('button','btn small','下方添加段落');
            remove.type=add.type='button';
            remove.addEventListener('click',()=>{b.remove=!b.remove;remove.textContent=b.remove?'撤销删除':'删除此段';card.classList.toggle('article-removed',b.remove);refresh();});
            let input;
            add.addEventListener('click',()=>{if(!input){input=field(card,'新增正文（空行分隔多个段落）',b.add,v=>b.add=v,4);}input.focus();});
            actions.append(remove,add);card.append(actions);
          }
        }
        panel.append(card);
      }
      filter();refresh();
    }
    function filter(){const q=query.value.trim().toLocaleLowerCase();for(const e of panel.children)e.hidden=!!q&&!e.dataset.search.includes(q);}
    query.addEventListener('input',filter);
    async function read(p) {
      if(!paths.has(p)) throw Error('不支持的文章路径');
      if(preview){const res=await fetch('../'+p);if(!res.ok)throw Error('无法读取文章');return {source:await res.text(),sha:''};}
      const d=await gh('GET','/contents/'+p+'?ref=main');if(!d.sha||d.encoding!=='base64')throw Error('无法读取文章版本');
      return {source:decodeBase64(d.content),sha:d.sha};
    }
    async function load(){
      if(working||isBusy())return;
      if(dirty()&&!confirm('放弃当前尚未发布的修改？'))return;
      const p=path();busy(true);say('正在读取 GitHub 最新版本…');
      try {const d=await read(p);current={...d,path:p,items:blocks(d.source)};query.value='';render();$('article-live').href=url(p);$('article-history').href='https://github.com/edgewander/prison-museum-map/commits/main/'+p;$('article-links').hidden=false;say('已打开：'+select.options[select.selectedIndex].textContent+' · '+(lang.value==='en'?'English':'中文')+'。只修改需要修改的文字。');}
      catch(e){say('读取失败：'+e.message);}
      finally{busy(false);}
    }
    $('article-load').addEventListener('click',load);
    $('article-preview').addEventListener('click',()=>{
      if(!current)return;
      try {
        apply(current.source,current.items);
        const box=$('article-diff');box.replaceChildren();
        for(const b of current.items.filter(changed)) {
          const row=make('div','article-diff-row');row.append(make('strong','',tags[b.kind]||'图片'));
          const before=b.kind==='img'?b.src+' · '+b.alt:b.parts.map(p=>p.text?decode(p.raw):'').join('');
          const after=b.kind==='img'?b.nextSrc+' · '+b.nextAlt:(b.remove?'（删除此段）':b.parts.map(p=>p.text?p.value:'').join(''))+(b.add.trim()?'\n新增：'+b.add:'');
          row.append(make('p','article-before',before),make('p','article-after',after));box.append(row);
        }
        $('article-review').showModal();
      } catch(e){say(e.message);}
    });
    $('article-close-review').addEventListener('click',()=>$('article-review').close());
    $('article-save').addEventListener('click',async()=>{
      if(preview||working||isBusy()||!dirty())return;
      const p=current.path;
      try {
        const output=apply(current.source,current.items);
        if(!confirm('将当前 '+current.items.filter(changed).length+' 处修改发布到网站？\n'+p+'\n历史版本会保留在 GitHub。'))return;
        busy(true);say('正在提交文章…');
        // GitHub refuses a stale blob SHA, so another editor's changes cannot be overwritten.
        const result=await gh('PUT','/contents/'+p,{message:'[article] Edit '+p,branch:'main',sha:current.sha,content:encode(output)},{timeout:60000});
        if(!result.content?.sha)throw Error('未收到版本确认，请重新读取文章核对');
        current={source:output,sha:result.content.sha,path:p,items:blocks(output)};render();
        say('文章已提交 GitHub，等待网站自动部署。请稍后打开正文刷新查看。');
      } catch(e){say('发布未确认：'+e.message+'。如有版本冲突，请保留修改并重新读取最新文章后处理。');}
      finally{busy(false);}
    });
    return {dirty,working:()=>working};
  }
  window.ArticleEditor={mount,blocks,apply,changed,safeImage};
})();
