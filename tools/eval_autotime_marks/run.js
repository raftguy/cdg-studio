// Runs Accurate auto-timing in the real editor on songs whose word timing is known, and writes
// per word: the true start, the auto-timed start and whether the word got a red mark.
// Each song is also run with broken lyrics (words added, left out or changed) so there is
// something for the marks to find. Read the result with score.py.
//
//   node run.js SONGS_DIR MODELS_DIR ORT_DIR OUT.json [--iso]
//
// SONGS_DIR: pairs of NAME.json + NAME.wav (or .mp3). The .json is either from synth.py, or a
//   CD+G Studio project whose word timing you have checked by hand (its times are the truth).
// MODELS_DIR: conformer-ctc-small.int8.onnx and conformer-ctc-small.tokens.txt (and the two
//   spleeter files for --iso), named as in AIM in index.html.
// ORT_DIR: onnxruntime-web's dist folder (ort.wasm.min.js and its .wasm/.mjs files).
// Needs Node with Playwright. Nothing is downloaded.
const {chromium}=require('playwright');const fs=require('fs'),path=require('path'),http=require('http');
const args=process.argv.slice(2).filter(a=>!a.startsWith('--')),iso=process.argv.includes('--iso');
const [songs,models,ortDir,out]=args;if(!out){console.error('usage: node run.js SONGS_DIR MODELS_DIR ORT_DIR OUT.json [--iso]');process.exit(2)}
const ROOT=path.resolve(__dirname,'../..');

// The editor's script is one block; expose what this needs on window.
const html=fs.readFileSync(path.join(ROOT,'index.html'),'utf8');const open='<script>\n{\n';
if(html.split(open).length!==2)throw new Error('index.html changed shape: update the hook in run.js');
const page=html.replace(open,open+'window.__T=()=>({S,AI,AT,AIS,songProbs,setSong,setLyrics});\n');

const types={'.js':'text/javascript','.mjs':'text/javascript','.wasm':'application/wasm','.html':'text/html'};
function serve(){return new Promise(res=>{const srv=http.createServer((q,r)=>{const u=decodeURIComponent(q.url.split('?')[0]);
  let f=null;if(u==='/'||u==='/index.html'){r.writeHead(200,{'content-type':'text/html'});return r.end(page)}
  if(u.startsWith('/models/'))f=path.join(models,path.basename(u));else if(u.startsWith('/vendor/ort/'))f=path.join(ortDir,path.basename(u));else if(u.startsWith('/songs/'))f=path.join(songs,path.basename(u));
  if(!f||!fs.existsSync(f)){r.writeHead(404);return r.end()}
  r.writeHead(200,{'content-type':types[path.extname(f)]||'application/octet-stream'});fs.createReadStream(f).pipe(r)});
  srv.listen(0,'127.0.0.1',()=>res(srv))})}

function rng(seed){let s=seed>>>0;return ()=>{s=(s*1664525+1013904223)>>>0;return s/2**32}}
const FILL=['baby','really','yeah','now','little','together','tonight','away'];
// words: [{line, word, t}] as sung. Each variant: the lyrics given to auto-timing, and per lyric
// word the true time (null for a word that is not sung) and whether it is the wrong word.
function variants(words,seed){const r=rng(seed),base=words.map(w=>({line:w.line,word:w.word,tt:w.t,sub:false})),res=[{kind:'clean',words:base}];
  {const ws=base.map(x=>({...x}));for(let k=0;k<3;k++){const p=Math.floor(r()*ws.length);ws.splice(p,0,{line:ws[p].line,word:FILL[Math.floor(r()*FILL.length)],tt:null,sub:false})}res.push({kind:'extra',words:ws})}
  {const ws=base.map(x=>({...x}));for(let k=0;k<3;k++){const p=1+Math.floor(r()*(ws.length-2));if(ws.filter(x=>x.line===ws[p].line).length>2)ws.splice(p,1)}res.push({kind:'missing',words:ws})}
  {const ws=base.map(x=>({...x}));for(let k=0;k<3;k++){const p=Math.floor(r()*ws.length);ws[p]={...ws[p],word:FILL[Math.floor(r()*FILL.length)],sub:true}}res.push({kind:'subst',words:ws})}
  return res}

(async()=>{
  const srv=await serve(),url=`http://127.0.0.1:${srv.address().port}/`;
  const b=await chromium.launch(),pg=await b.newPage();pg.setDefaultTimeout(1800000);
  pg.on('pageerror',e=>console.error('page error:',e.message));
  await pg.goto(url);await pg.waitForFunction("document.querySelector('#lyr').value!==''");
  const results=[];
  for(const f of fs.readdirSync(songs).filter(f=>f.endsWith('.json')).sort()){
    const name=f.slice(0,-5),audio=fs.readdirSync(songs).find(a=>a!==f&&a.startsWith(name+'.'));if(!audio){console.error('no audio for',f);continue}
    const o=JSON.parse(fs.readFileSync(path.join(songs,f)));
    await pg.evaluate(async([a,iso])=>{const T=__T(),bl=await (await fetch('songs/'+a)).blob();T.setSong(new File([bl],a));window._P=await T.songProbs(iso)},[audio,iso]);
    // The sung words with their true times: from synth.py, or from a project's first token of each word.
    const words=o.words||await pg.evaluate(o=>{const {S,setLyrics}=__T();setLyrics(o.lyrics,false);const w=[];
      S.lines.forEach((l,i)=>{let cur=null;l.toks.forEach((k,j)=>{if(!cur){cur={line:i,word:'',t:o.times?.[i]?.[j]??null};w.push(cur)}cur.word+=k.s;if(k.sp)cur=null})});return w},o);
    for(const v of variants(words,name.length*7+words.length)){
      const lines=[];v.words.forEach(w=>(lines[w.line]=lines[w.line]||[]).push(w.word));
      const r=await pg.evaluate(text=>{const {S,AI,AT,AIS,setLyrics}=__T();setLyrics(text,false);
        const L=S.lines.map(l=>({toks:l.toks.map(k=>({s:k.s,sp:k.sp,t:null}))})),D=AI.align(window._P,AIS.tok,L);
        L.forEach((l,i)=>l.toks.forEach((k,j)=>k.t=D.times[i][j]));const sc=AT.doubt(L,D.ev);
        const w=[];S.lines.forEach((l,i)=>{let cur=null;l.toks.forEach((k,j)=>{if(!cur){cur={s:'',t:D.times[i][j],ev:D.ev[i][j],mark:sc[i][j]};w.push(cur)}cur.s+=k.s;if(k.sp)cur=null})});return w},
        lines.filter(Boolean).map(l=>l.join(' ')).join('\n'));
      if(r.length!==v.words.length){console.error(name,v.kind,'word count differs, skipped');continue}
      r.forEach((w,q)=>{w.tt=v.words[q].tt;w.sub=v.words[q].sub});
      results.push({song:name,kind:v.kind,words:r});console.error(name,v.kind,r.length,'words')}}
  fs.writeFileSync(out,JSON.stringify(results));await b.close();srv.close()})();
