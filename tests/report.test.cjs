// Test inline report logic against a minimal DOM with generated timeline values.
const test = require('node:test');
const assert = require('node:assert/strict');
const vm = require('node:vm');
const path = require('node:path');
const fs = require('node:fs');
const html = fs.readFileSync(path.join(__dirname,'../assets/review.html'),'utf8');
const script = new vm.Script(html.split('<script>')[1].split('</script>')[0]);
function report(rows,extra) {
  const node=()=>({style:{},attributes:{},children:[],
    setAttribute(k,v){this.attributes[k]=v}, appendChild(item){this.children.push(item)},
    getBoundingClientRect(){return {width:800,left:10}}});
  const ids=Object.fromEntries([...html.matchAll(/ id="(.*?)"/g)].map(m=>[m[1],node()]));
  const base={start_s:0,end_s:1,sample_rate_hz:10,one_face_samples:0,aligned_pairs:0,
    audio_samples:0,pitch_samples:0,quiet_intervals_s:[],no_face_intervals_s:[],
    multiple_face_intervals_s:[],moments:[],limits:'limits'};
  ids.source.textContent=JSON.stringify({rows,summary:{...base,...extra}});
  const context={document:{createElement:node,createElementNS:node,getElementById:id=>ids[id]}};
  script.runInNewContext(context);
  return ids;
}
const rows=Array.from({length:10},(_,i)=>({time_s:i/10,face_count:0,level_dbfs:null,
  pitch_hz:null,upper_change:null,lower_change:null,shift_pct:null}));
test('missing audio, missing face, no fabricated numbers',()=>{
  const page=report(rows,{});
  assert.equal(page.pitch.textContent,'—');
  assert.equal(page.quiet.textContent,'—');
  assert.match(page.cue.textContent,/No face detected/);
  assert.equal(page.tracks.children.length,5);
  assert.equal(page.tracks.children[2].children[2].textContent,'—');
});
test('scrubber, timestamp button and timeline clicks update readings',()=>{
  const sample=rows.map(r=>({...r,face_count:1,lower_change:12,level_dbfs:-25,pitch_hz:166}));
  const page=report(sample,{moments:[{time_s:.6,observations:['Test cue']}],
     aligned_pairs:9,one_face_samples:10,pitch_samples:10,audio_samples:10});
  assert.equal(page.clock.textContent,'00:00.6');
  page.scrub.oninput({target:{value:4}});
  assert.equal(page.clock.textContent,'00:00.4');
  page.events.children[0].onclick();
  assert.equal(page.clock.textContent,'00:00.6');
  page.tracks.children[0].children[1].onclick({clientX:810});
  assert.equal(page.clock.textContent,'00:00.9');
  assert.equal(page.tracks.children[4].children[2].textContent,'166.0 Hz');
  assert.equal(page.coverage.textContent,'100%');
});
test('multiple faces, no individual attribution',()=>{
  const page=report(rows.map(r=>({...r,face_count:2})),{multiple_face_intervals_s:[[0,1]]});
  assert.match(page.cue.textContent,/Multiple faces/);
  assert.match(page.tips.children[0].textContent,/single-person/);
});
