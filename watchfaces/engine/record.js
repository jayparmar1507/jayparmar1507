// Records one face's clips and still pictures. usage: node engine/record.js <face> <outDir> <clip[:part/parts]> ...   or  stills
const {chromium}=require('playwright'),http=require('http'),fs=require('fs'),path=require('path');
const root=path.join(__dirname,'..'),[face,out,...jobs]=process.argv.slice(2),FPS=25,types={html:'text/html',js:'text/javascript',json:'application/json',webp:'image/webp',woff2:'font/woff2'};
(async()=>{
 const srv=http.createServer((q,r)=>{let u=q.url.split('?')[0],f=u.endsWith('/page.html')?path.join(root,'engine/page.html'):path.join(root,path.normalize(u));if(!fs.existsSync(f)){r.writeHead(404);return r.end()}r.writeHead(200,{'content-type':types[f.split('.').pop()]||''});fs.createReadStream(f).pipe(r)}).listen(0);
 const b=await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']}),p=await b.newPage({viewport:{width:500,height:500}});
 p.on('pageerror',e=>{console.log('ERR',e.message);process.exit(1)});
 await p.goto(`http://localhost:${srv.address().port}/faces/${face}/page.html#cap`);await p.waitForFunction(()=>window.face?.clips,null,{timeout:60000});
 await p.evaluate(()=>{face.rec.size(900)});
 const used=JSON.parse(fs.readFileSync(path.join(root,'faces',face,'face.json'))).taps;          // only the frames the watch gets are drawn (ALL=1: every frame)
 const save=(n,u)=>{const f=path.join(out,n);fs.mkdirSync(path.dirname(f),{recursive:true});fs.writeFileSync(f,Buffer.from(u.split(',')[1],'base64'))};
 for(const j of jobs){
  if(j==='stills'){
   const s=await p.evaluate(()=>{const o={},r=face.rec;face.reset();r.show(face.main);face.draw=()=>{};o.rest=r.shot('#000','image/png');
    for(const c of'0123456789:'){face.glyph(c,false);r.show(['clock']);o['g'+(c===':'?'c':c)]=r.shot('#000','image/png');o['w'+(c===':'?'c':c)]=r.shot('#fff','image/png')}
    o.aodfig=face.aodShot();for(const c of'0123456789:'){face.glyph(c,true);r.show(['aod']);o['a'+(c===':'?'c':c)]=r.shot('#000','image/png')}o.adv=JSON.stringify(face.advances());return o});
   fs.mkdirSync(out,{recursive:true});fs.writeFileSync(path.join(out,'advances.json'),s.adv);delete s.adv;for(const k in s)save('stills/'+k+'.png',s[k]);continue}
  if(j==='sprites'){for(const n of await p.evaluate(()=>Object.keys(face.sprites))){const s=await p.evaluate(n=>{face.reset();face.sprites[n]();return{k:face.rec.shot('#000','image/png'),w:face.rec.shot('#fff','image/png')}},n);for(const c in s)save(`sprites/${n}_${c}.png`,s[c])}console.log(face,'sprites');continue}
  const [n,part='0/1']=j.split(':'),[k,m]=part.split('/').map(Number);
  const N=await p.evaluate(([n,FPS])=>{face.reset();const c=face.clips[n];window.C=c;window.N_=Math.round(c.dur*FPS);c.run();window.go=i=>{const s=i/FPS;face.rec.amb(Math.min(1,s/.4,Math.max(0,(c.dur-.5-s)/.4)));if(!c.done&&s>=c.dur-.75){c.done=1;if(!c.only)face.settle()}face.advance(1/FPS)};return N_},[n,FPS]);
  const a=Math.floor(N*k/m),z=Math.floor(N*(k+1)/m);await p.evaluate(a=>{for(let i=0;i<a;i++)go(i)},a);
  for(let i=a;i<z;i++){if(used[n]&&!process.env.ALL&&!used[n].includes(i)){await p.evaluate(i=>go(i),i);continue}
   const s=await p.evaluate(i=>{go(i);const r=face.rec,o={};if(C.only){r.show(C.only);o.add=r.shot();r.show(C.solid);o.k=r.shot('#000');o.w=r.shot('#fff')}else{r.show(face.main.filter(l=>!C.hide?.includes(l)));o.f=r.shot()}return o},i);
   for(const x in s)save(`${n}/${String(i).padStart(4,'0')}_${x}.jpg`,s[x])}
  console.log(face,n,part,N)}
 await b.close();srv.close()})();
