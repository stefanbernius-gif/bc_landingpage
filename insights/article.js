/* Insights article pages (v3 neon pixel · B reading rail). Shared by every article. */
(function(){
  /* pixel B logo (same as homepage) */
  document.querySelectorAll('.mark').forEach(function(c){var g=c.getContext('2d');g.fillStyle='#002349';g.fillRect(0,0,7,7);g.fillStyle='#C6FF3D';
    '1111010001111101000111110'.split('').forEach(function(b,i){if(b==='1')g.fillRect(1+i%5,1+Math.floor(i/5),1,1)})});

  /* phones: contents start folded */
  var det=document.querySelector('.toc details'),narrow=matchMedia('(max-width:900px)');
  function fold(){if(det)det.open=!narrow.matches}
  fold();(narrow.addEventListener?narrow.addEventListener('change',fold):narrow.addListener(fold));
  if(det)det.addEventListener('click',function(e){if(e.target.closest('a')&&narrow.matches)det.open=false});

  /* reading progress + active heading in the contents */
  var body=document.querySelector('.article-body'),bar=document.querySelector('.rp i'),
      links=[].slice.call(document.querySelectorAll('.toc ol a')),
      heads=links.map(function(a){return document.getElementById(a.hash.slice(1))}),cur=-1,tick=false;
  function upd(){tick=false;
    var r=body.getBoundingClientRect(),vh=innerHeight,p=Math.min(1,Math.max(0,(vh*.35-r.top)/(r.height-vh*.35)));
    bar.style.width=(p*100).toFixed(2)+'%';bar.classList.toggle('on',p>0&&p<1);
    var off=(document.querySelector('.top').offsetHeight||70)+40,n=-1;
    for(var i=0;i<heads.length;i++){if(heads[i]&&heads[i].getBoundingClientRect().top<=off)n=i;else break}
    if(n!==cur){if(cur>-1)links[cur].removeAttribute('aria-current');if(n>-1)links[n].setAttribute('aria-current','true');cur=n}}
  function req(){if(!tick){tick=true;requestAnimationFrame(upd)}}
  if(body&&bar){addEventListener('scroll',req,{passive:true});addEventListener('resize',req);upd()}

  /* phones: menu toggle */
  var b=document.getElementById('menu-btn'),m=document.getElementById('mnav');
  function set(o){b.setAttribute('aria-expanded',o);m.hidden=!o}
  b.addEventListener('click',function(){set(m.hidden)});
  m.addEventListener('click',function(e){if(e.target.closest('a'))set(false)});
  document.addEventListener('keydown',function(e){if(e.key==='Escape'&&!m.hidden){set(false);b.focus()}});

  /* cookie banner: same storage key and behaviour as the homepage */
  var ck=document.getElementById('cookie-banner');
  function ckGet(){try{return localStorage.getItem('cookie_consent')}catch(e){return null}}
  function ckSet(v){try{localStorage.setItem('cookie_consent',v)}catch(e){}ck.style.display='none';sbar()}
  if(ck){if(!ckGet())ck.style.display='block';
    document.getElementById('cookie-accept').addEventListener('click',function(){ckSet('accepted')});
    document.getElementById('cookie-decline').addEventListener('click',function(){ckSet('declined')});}

  /* phones: sticky Gap Call after the hero, hidden over the end CTA, the footer and the cookie banner */
  var mb=document.getElementById('mbar'),ml=mb.querySelector('a'),past=false,cover={};
  function sbar(){var on=past&&!cover.start&&!cover.ft&&!(ck&&ck.style.display==='block')&&narrow.matches;
    mb.classList.toggle('on',on);mb.setAttribute('aria-hidden',!on);ml.tabIndex=on?0:-1}
  if('IntersectionObserver' in window){
    new IntersectionObserver(function(es){past=!es[0].isIntersecting&&es[0].boundingClientRect.top<0;sbar()}).observe(document.querySelector('.ah'));
    [['start','#start'],['ft','.ft']].forEach(function(k){var el=document.querySelector(k[1]);if(el)new IntersectionObserver(function(es){cover[k[0]]=es[0].isIntersecting;sbar()}).observe(el)});
  }
  addEventListener('resize',sbar);
})();
