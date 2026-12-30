/* Run the offline chart with a small DOM model against real verified traces.
 * The only executable JS comes from the local template. */
const fs = require('node:fs'), path=require('node:path'), vm=require('node:vm');
const assert = require('node:assert/strict');
const version=process.argv[2]||'z21b';
assert.match(version,/^z(?:21[ab]?|22[a-z]?|23|24)$/);
const dir=path.join(__dirname,'..','dist');
const file=path.join(dir,'desktop-'+version+'-review');
const report=JSON.parse(fs.readFileSync(file+'.json','utf8'));
const html=fs.readFileSync(file+'.html','utf8');
const chart=fs.readFileSync(path.join(__dirname,'manet-z20-timing.html'),'utf8');
const source=chart.split('<script>')[1].split('</script>')[0];
const data=JSON.parse(html.match(/const data=(.+);[\r\n]/)[1]);
const versions=Object.keys(data.tests);
assert.ok(versions.includes(version));
class Element {
  constructor(tag) {this.tag=tag;this.innerHTML='';this.children=[];this.attr={};this.handlers={};this.parts={};}
  appendChild(node){this.children.push(node);}
  replaceChildren(){this.children=[];}
  setAttribute(k,v){this.attr[k]=v;}
  addEventListener(k,v){this.handlers[k]=v;}
  insertAdjacentHTML(pos,html){assert.equal(pos,'beforeend');this.innerHTML+=html;}
  querySelector(tag){return this.parts[tag]??=new Element(tag);}
  getBoundingClientRect(){return {left:0,width:1110};}
}
const tabs=new Element('nav'),charts=new Element('div'),sources=new Element('div');
const document={createElement:tag=>new Element(tag),getElementById:id=>({tabs,charts,sources})[id]};
vm.runInNewContext(source.replace('/*TRACE_DATA*/','trace'),{document,trace:data},{timeout:5000});
assert.equal(tabs.children.length,9);
assert.equal(sources.children.length,versions.length);
let views=0;
tabs.children.forEach((tab,group)=>{
  tab.handlers.click();
  assert.equal(tab.attr['aria-pressed'],'true');
  assert.equal(charts.children.length,versions.length);
  charts.children.forEach((card,i)=>{
    const key=versions[i],test=report[key],el=card.querySelector('svg'),out=card.querySelector('output');
    assert.equal(test.sha256,data.tests[key].sha256);
    if(key==='z23')assert.ok(card.innerHTML.includes('双层混合实验'));
    if(key==='z24'){
      assert.ok(card.innerHTML.includes('纹理覆盖与触摸调度实验'));
      assert.ok(!('mix' in data.tests[key]) && !('stripes' in data.tests[key]));
      assert.ok(!('layers_z23' in test) && !('stripe' in test));
      assert.deepEqual(data.tests[key].input,test.touch.phases);
    }
    if(test.diagnostic){
      assert.equal(test.diagnostic.verified,false);
      assert.equal(test.timing.reason,'final fence or surface');
      assert.ok(!test.timing.rows && card.innerHTML.includes('仅供卡顿诊断'));
    }
    const timing=test.diagnostic||test.timing;
    const rows=timing.rows.filter(r=>!group||r.phase===group+1);
    assert.ok(rows.length>0);
    assert.doesNotMatch(card.innerHTML,/NaN|Infinity|undefined|其他配置/);
    const rate=(rows.filter(r=>r.fence).length*1e6/rows.reduce((s,r)=>s+r.dt,0)).toFixed(2);
    assert.ok(card.innerHTML.includes('GPU 写入 / 秒<b>'+rate+'</b>'));
    if(group&&timing.phases[group+1].held)assert.ok(card.innerHTML.includes('按下至松开'));
    if(group&&timing.phases[group+1].held?.breakdown_us){
      const h=timing.phases[group+1].held;
      assert.equal(Object.values(h.breakdown_us).reduce((a,x)=>a+x,0),h.elapsed_us);
      assert.ok(card.innerHTML.includes('每秒 '+h.rate.toFixed(2)+' 次'));
    }
    const event=group && test.touch?.phases[group+1];
    if(event){
      assert.ok(card.innerHTML.includes('输入派发 '+(event.hid_us/1000).toFixed(2)+' ms'));
      if(event.first_us)assert.ok(card.innerHTML.includes('距按下 '+(event.first_us/1000).toFixed(2)+' ms'));
      assert.equal(card.innerHTML.includes('记录首次显示回调'),!!event.link);
    }
    if(test.layers_z23 && !test.layers_z23.errors.length && [0,7,8].includes(group)){
      const g=test.layers_z23.groups, rows=group?[g[group-6]]:g;
      assert.ok(card.innerHTML.includes('整层写回 '+rows.reduce((n,r)=>n+r.full,0)+' 次'));
    }
    if(data.tests[key].stripes&&[0,7,8].includes(group)){
      const groups=test.stripe.groups, chosen=group?[groups[group-6]]:groups;
      const sum=k=>chosen.reduce((n,t)=>n+t[k],0);
      if(sum('px'))assert.ok(card.innerHTML.includes((100*sum('fpx')/sum('px')).toFixed(3)+'%'));
    }
    function check(r){
      assert.ok(out.textContent.includes('第 '+r.frame+' 帧'));
      assert.ok(out.textContent.includes((r.dt/1000).toFixed(2)+' ms'));
      assert.ok(out.textContent.includes(r.fence?'完成信号 '+r.fence:'已跳过写入'));
    }
    check(rows.reduce((a,b)=>a.dt>=b.dt?a:b));
    el.handlers.pointerdown({clientX:0});check(rows[0]);
    for(const r of rows.slice(1)){
      el.handlers.keydown({key:'ArrowRight',preventDefault(){}});check(r);
    }
    el.handlers.pointermove({clientX:1110,pointerType:'mouse'});check(rows.at(-1));
    el.handlers.keydown({key:'ArrowLeft',preventDefault(){}});check(rows[Math.max(0,rows.length-2)]);
    assert.doesNotMatch(el.querySelector('.cursor').attr.transform,/NaN|Infinity/);
    views++;
  });
});
console.log('PASS',views,'phase views, counts, rate, longest gap, cursor, replay and duplicate labels');
