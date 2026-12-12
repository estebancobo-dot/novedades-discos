const { chromium } = require('playwright');
(async()=>{
 const b=await chromium.launch(); const base='http://localhost:8765/';
 const res={};
 const medir=()=>{
  const sel='button,a[href],input:not([type=hidden]),select,summary,[role=tab],[role=button]';
  const raiz=document.querySelector('#ficha[open]')||document;const els=[...raiz.querySelectorAll(sel)].filter(e=>{const r=e.getBoundingClientRect();const s=getComputedStyle(e);return r.width>0&&r.height>0&&s.visibility!=='hidden'&&e.offsetParent!==null});
  const R=els.map(e=>({e,r:e.getBoundingClientRect()}));
  const circ=(r)=>({x:r.left+r.width/2,y:r.top+r.height/2,rad:12});
  const interRectCirc=(c,r)=>{const nx=Math.max(r.left,Math.min(c.x,r.right)),ny=Math.max(r.top,Math.min(c.y,r.bottom));return (c.x-nx)**2+(c.y-ny)**2<c.rad**2};
  const fallos=[];let peq=0,inline=0;
  for(const a of R){ if(a.r.width>=24&&a.r.height>=24) continue; peq++;
    const par=a.e.parentElement; const propio=(a.e.textContent||'').trim().length; const resto=par?((par.textContent||'').trim().length-propio):0;
    const enLinea=a.e.tagName==='A'&&resto>3&&['P','LI','SMALL','SPAN','DIV'].includes(par.tagName)&&getComputedStyle(a.e).display==='inline';
    if(enLinea){inline++;continue}
    const c=circ(a.r); let choca=null;
    for(const o of R){ if(o===a||a.e.contains(o.e)||o.e.contains(a.e)) continue;
      if(interRectCirc(c,o.r)){choca=o;break}}
    if(choca) fallos.push((a.e.id||a.e.className||a.e.tagName)+':'+Math.round(a.r.width)+'x'+Math.round(a.r.height)+' ↔ '+(choca.e.id||choca.e.className||choca.e.tagName));
  }
  return {total:R.length,menores24:peq,enLinea:inline,fallan_espaciado:fallos.length,ejemplos:fallos.slice(0,8)};
 };
 for(const [dn,o] of Object.entries({movil:{viewport:{width:412,height:923},isMobile:true,hasTouch:true},escritorio:{viewport:{width:1280,height:900}}})){
  const ctx=await b.newContext({...o,locale:'es-ES',serviceWorkers:'block'});const p=await ctx.newPage();
  const ir=async q=>{await p.goto(base+q);await p.waitForFunction(()=>typeof DATOS!=='undefined'&&DATOS&&!document.querySelector('.previa'),null,{timeout:60000});await p.waitForTimeout(800)};
  
  await ir('');await p.locator('#contenido .tarjeta, #contenido [data-id]').first().click();await p.waitForTimeout(1500);res['ficha_'+dn]=await p.evaluate(medir);
  
  await ctx.close();
 }
 await b.close();console.log(JSON.stringify(res,null,1));
})();
