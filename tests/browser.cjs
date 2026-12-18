const {spawn}=require('child_process'),fs=require('fs'),path=require('path'),assert=require('assert')
const tmp=fs.mkdtempSync('/tmp/oche-'),out=process.env.OUT||tmp
const proc=spawn('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',['--headless','--disable-background-networking','--no-first-run','--disable-extensions','--user-data-dir='+tmp,'--remote-debugging-port=0','about:blank'])
proc.stderr.on("data",a=>console.error(a.toString().slice(0,300)))
const wait=ms=>new Promise(r=>setTimeout(r,ms))
;(async()=>{
let f=tmp+'/DevToolsActivePort';for(let n=0;n<100&&!fs.existsSync(f);n++)await wait(100)
let port=fs.readFileSync(f,'utf8').split('\n')[0],tab=(await(await fetch('http://127.0.0.1:'+port+'/json')).json()).find(x=>x.type=='page'),w=new WebSocket(tab.webSocketDebuggerUrl),pending={},seq=0
await new Promise(r=>w.onopen=r)
w.onmessage=e=>{let a=JSON.parse(e.data);if(a.id)pending[a.id](a.result)}
function c(method,params={}){return new Promise(r=>{pending[++seq]=r;w.send(JSON.stringify({method,params,id:seq}))})}
async function js(expression){let a=await c('Runtime.evaluate',{expression,returnByValue:true});if(a.exceptionDetails)throw Error(a.exceptionDetails.exception.description);return a.result.value}
await c('Page.navigate',{url:process.env.URL||'file://'+path.resolve('demo/index.html')});await wait(800)
for(let width of [390,375,768,1440]){
 await c('Emulation.setDeviceMetricsOverride',{width,height:width<500?844:980,deviceScaleFactor:1,mobile:width<500})
 await js("change('page',0);change('match',0);change('objective',0)")
 for(let [id,expr] of Object.entries({main:'render()',leg:"change('page',1);change('part',5)",performance:"change('page',2)",profiles:"change('page',3)"})){
 await js(expr);await wait(90);fs.writeFileSync(out+'/'+id+width+'.png',Buffer.from((await c('Page.captureScreenshot')).data,'base64'))}
 console.log(width,await js(`(()=>{let n=0;function check(){if(document.documentElement.scrollWidth>innerWidth||/NaN|undefined/.test($('app').innerText))throw Error(JSON.stringify(s));n++}
 change('page',0);db.matches.forEach((_,i)=>{change('match',i);for(let j=0;j<3;j++){change('objective',j);check()}})
 change('page',1);chapters.forEach((_,i)=>{change('part',i);check()});change('part',4);Object.keys(profile(s.a).states).forEach(r=>{change('r',r);check()});change('part',5);traces.forEach(k=>{change('trace',k);change('turn',1);check()})
 change('page',2);for(let g of new Set(db.stats.scores.map(t=>t.group))){change('group',g);for(let i=0;i<3;i++){change('perf',i);check()}}
 change('page',3);players.forEach(k=>{change('a',k);check()});if(odds(.25)!=='4.00')throw Error();return n})()`))
}
w.close()
})().catch(e=>{console.error(e);process.exitCode=1}).finally(()=>proc.kill())
