const $ = id => document.getElementById(id);
const categories = ["伴手禮", "超商美食", "爆紅小物/藥妝", "IP商品/周邊", "餐廳美食", "咖啡甜點", "在地酒類"];
const colors = ['#e3f1f7','#ffebcf','#e0f1e8','#eee6fa','#fbe0d7'];
const storageKey = 'hokkaido-wishes-v1';
let items = [], category = '', mine = false, wishes = new Set();
try { wishes = new Set(JSON.parse(localStorage.getItem(storageKey)) || []); } catch {}
function add(parent, tag, text, cls='') {
  const el = document.createElement(tag);
  el.className = cls;
  el.textContent = text;
  parent.append(el);
  return el;
}
['全部', ...categories].forEach((name,i) => {
  const btn = add($('cats'),'button',['▦ ','🍪 ','🍙 ','🧴 ','🧸 ','🍜 ','☕ ','🍶 '][i]+name,i?'':'active');
  btn.dataset.category=i?name:'';
  add(btn,'span','','count');
  btn.onclick = () => {
    category = i ? name : '';
    for (const b of $('cats').children) b.classList.toggle('active', b===btn);
    render();
  };
});
let previews = {}, brands = {};
function gallery(box,item,ix){
  const fallback = 'assets/'+({'demo-1':0,'demo-2':1,'demo-3':2,'demo-6':4}[item.id] ?? ([0,1,3,2,1,4][ix] ?? 'north'))+'.svg';
  const slides = [];
  for(const source of item.source_links){
    if(!/^https:\/\/(www\.)?(instagram\.com|threads\.(net|com))\//.test(source)) continue;
    for(const url of previews[source] || []){
      if(/^https:\/\/[a-z0-9.-]+\.(cdninstagram\.com|fbcdn\.net)\//i.test(url) &&
         !slides.some(s=>s.url===url)) slides.push({url,source,label:'貼文預覽'});
    }
  }
  const brand=brands[item.id] || brands[item.item_name];
  if(brand && /^https:\/\//.test(brand.source) && /^https:\/\//.test(brand.url))
    slides.push({...brand,label:'品牌圖片'});
  const link=add(box,'a','','photo');
  link.draggable=false;
  link.target='_blank';
  link.rel='noopener noreferrer';
  const caption=add(link,'span','');
  const prev=add(box,'button','‹','arrow prev');
  const next=add(box,'button','›','arrow next');
  prev.setAttribute('aria-label','上一張');
  next.setAttribute('aria-label','下一張');
  let i=0, start, dragged=false;
  function show(step){
    i=slides.length?(i+step+slides.length)%slides.length:0;
    const slide=slides[i];
    prev.hidden=next.hidden=slides.length<2;
    link.querySelector('img')?.remove();
    const img=add(link,'img','');
    img.loading='lazy';
    img.referrerPolicy='no-referrer';
    img.draggable=false;
    img.alt=slide?item.item_name+' '+slide.label:'';
    link.classList.toggle('real',!!slide);
    if(slide){
      link.href=slide.source;
      caption.textContent=slide.label+' ↗'+(slides.length>1?'　'+(i+1)+' / '+slides.length:'');
      img.onerror=()=>{
        if(!link.contains(img)) return;
        slides.splice(i,1);
        show(0);
      };
      img.onload=()=>{if(img.naturalWidth<160 || img.naturalHeight<160) img.onerror();};
    } else {
      link.removeAttribute('href');
      caption.textContent='示意圖';
    }
    img.src=slide?.url || fallback;
  }
  prev.onclick=()=>show(-1);
  next.onclick=()=>show(1);
  link.onpointerdown=e=>{start=e.clientX;dragged=false;link.setPointerCapture(e.pointerId);};
  link.onpointerup=e=>{
    if(slides.length>1 && Math.abs(e.clientX-start)>40){
      dragged=true;
      show(e.clientX<start?1:-1);
    }
  };
  link.onclick=e=>{if(dragged){e.preventDefault();dragged=false;}};
  show(0);
}
function card(item) {
  const a = add($('cards'),'article','');
  const box = add(a,'div','','art');
  const ix = categories.indexOf(item.category);
  box.style.background = colors[ix % colors.length];
  gallery(box,item,ix);
  add(box,'span',item.category,'badge');
  const heart = add(box,'button','','heart');
  function mark(){
    const on = wishes.has(item.id);
    heart.textContent = on?'♥':'♡';
    heart.title = on?'移出我的願望清單':'加入我的願望清單';
    heart.setAttribute('aria-label',heart.title+' '+item.item_name);
    heart.setAttribute('aria-pressed',on);
  }
  mark();
  heart.onclick = () => {
    if (wishes.has(item.id)) wishes.delete(item.id);
    else wishes.add(item.id);
    try { localStorage.setItem(storageKey,JSON.stringify([...wishes])); }
    catch { alert('瀏覽器無法儲存，清單僅在本頁有效。'); }
    if (mine) render();
    else { mark(); updateCount(); }
  };
  const body = add(a,'div','','copy');
  const details = add(body,'details','');
  add(details,'summary','🔥 已有 '+item.mention_count+' 篇推薦');
  if(item.sample) add(details,'small','示意數字，範例沒有真實貼文。');
  item.source_links.forEach((url,i)=>{
    if(!/^https:\/\/(www\.)?(threads\.(net|com)|instagram\.com)\//i.test(url)) return;
    const link=add(details,'a',(url.includes('instagram.com/')?'Instagram':'Threads')+' #'+(i+1)+' ↗');
    link.href=url;
    link.target='_blank';
    link.rel='noopener noreferrer';
  });
  add(body,'h3',item.item_name);
  if(item.variants?.length) add(body,'p','口味／規格 · '+item.variants.join('、'),'variants');
  const tags=add(body,'div','','tags');
  item.platforms.forEach(p=>add(tags,'span',p,p));
  const place=add(body,'p','⚑ '+item.buy_location,'place');
  if(['餐廳美食','咖啡甜點'].includes(item.category)){
    const map=add(place,'a','地圖 ↗');
    const location=item.buy_location==='原文未註明'?'':item.buy_location;
    map.href='https://www.google.com/maps/search/?api=1&query='+encodeURIComponent('北海道 '+location+' '+item.item_name);
    map.target='_blank';
    map.rel='noopener noreferrer';
  }
  add(body,'p',item.reason);
  add(body,'small','首次 '+item.first_seen+'　最近 '+item.last_seen);
}
const saved = () => items.filter(x=>wishes.has(x.id));
function updateCount(){
  $('total').textContent=saved().length;
  $('csv').disabled=!saved().length;
}
const normalize = s=>s.normalize('NFKC').trim().toLowerCase().replaceAll('宫','宮').replaceAll('の','');
const areas = {
  '札幌': /北海道神宮|札幌|すすきの|薄野|狸小路|大通公園|定山溪|定山渓|sapporo/i,
  '小樽': /小樽|otaru/i,
  '函館': /函館|hakodate/i,
  '旭川': /旭川|asahikawa/i,
  '美瑛・富良野': /美瑛|富良野|biei|furano/i,
  '登別・洞爺湖': /登別|洞爺|noboribetsu|toya/i,
  '千歲': /千歲|千歳|chitose/i,
  '道東': /道東|十勝|帶廣|帯広|網走|知床|釧路|阿寒|北見|根室/
};
function inArea(x,area){
  return !area || areas[area].test([x.item_name,x.buy_location,x.reason].join(' '));
}
function render(){
  updateCount();
  $('all').classList.toggle('active',!mine);
  $('mine').classList.toggle('active',mine);
  $('heading').textContent=mine?'我的願望清單':'推薦一覽';
  $('csv').hidden=!mine;
  const key=$('sort').value, platform=$('platform').value, q=normalize($('query').value);
  const matches=(mine?saved():items).filter(x=>
    inArea(x,$('area').value) && (!platform||x.platforms.includes(platform)) &&
    q.split(/\s+/).every(word=>normalize([x.item_name,x.category,x.reason,x.buy_location,...(x.aliases||[]),...(x.variants||[])].join(' ')).includes(word))
  );
  for(const btn of $('cats').children){
    const cat=btn.dataset.category;
    btn.querySelector('.count').textContent=matches.filter(x=>!cat||cat===x.category).length;
  }
  const list=matches.filter(x=>!category||category===x.category)
    .sort((a,b)=>key==='mention_count'?b[key]-a[key] || b.first_seen.localeCompare(a.first_seen):b[key].localeCompare(a[key]));
  $('hits').textContent='共 '+list.length+' 項';
  $('cards').replaceChildren();
  list.forEach(card);
  if(!list.length) add($('cards'),'p',mine&&!saved().length?'點選卡片右上角的 ♡ 加入清單。':'找不到推薦，請調整篩選條件。');
}
$('mine').onclick=()=>switchTab(true);
$('all').onclick=()=>switchTab(false);
function switchTab(value){
  mine=value;
  $('query').value=$('area').value=$('platform').value='';
  $('cats').firstChild.click();
}
for(const id of ['query','sort','platform','area']) $(id).oninput=render;
$('csv').onclick=()=>{
  const rows=[['名稱','分類','口味／規格','地點或通路','推薦原因','平台','推薦篇數','原文','首次收錄','最近提起','範例'],
    ...saved().map(x=>[x.item_name,x.category,(x.variants||[]).join("、"),x.buy_location,x.reason,x.platforms.join(' / '),x.mention_count,x.source_links.join(' '),x.first_seen,x.last_seen,x.sample?'是':'否'])];
  const quote=v=>'"'+String(v).replace(/^([\s]*[=+@-])/,"'$1").replaceAll('"','""')+'"';
  const csv=rows.map(row=>row.map(quote).join(',')).join('\r\n');
  const a=document.createElement('a');
  a.href=URL.createObjectURL(new Blob(['\uFEFF',csv],{type:'text/csv;charset=utf-8'}));
  a.download='北海道願望清單.csv';
  a.click();
  setTimeout(()=>URL.revokeObjectURL(a.href),1000);
};
async function load(name){
  const res=await fetch('data/'+name+'.json',{cache:'no-store'});
  if(!res.ok) throw Error(res.status);
  return res.json();
}
Promise.all([load('items'),load('meta'),load('previews').catch(()=>({})),load('brands').catch(()=>({}))]).then(([data,meta,photos,catalog])=>{
  previews=photos; brands=catalog;
  items=data.filter(item=>categories.includes(item.category));
  for(const item of items) for(const id of item.previous_ids || []){
    if(wishes.delete(id)) wishes.add(item.id);
  }
  for(const name of Object.keys(areas).slice(1)){
    if(items.some(x=>inArea(x,name))) add($('area'),'option',name);
  }
  const stats=$('stats');
  stats.replaceChildren();
  add(stats,'span','◷ 最後自動更新 '+(meta.last_updated?new Date(meta.last_updated).toLocaleString('zh-TW',{timeZone:'Asia/Taipei',hour12:false,dateStyle:'short',timeStyle:'short'}):'尚未執行'));
  add(stats,'span','推薦 '+items.length+' 項');
  add(stats,'span','推薦貼文 '+meta.total_posts+' 篇');
  if(items.some(x=>x.sample)) $('demo').textContent='範例資料・推薦數為示意';
  render();
}).catch(()=>{$('stats').textContent='資料載入失敗，請重新整理。';});
