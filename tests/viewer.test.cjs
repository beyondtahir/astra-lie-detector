// Unit tests for the actual inline script using numeric pixels and sound.
// No browser, camera, microphone, packages or network are involved.
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const test = require('node:test');
const assert = require('node:assert/strict');
const html = fs.readFileSync(path.join(__dirname, '../assets/Meter.html'), 'utf8');
const script = new vm.Script(html.split('<script>')[1].split('</script>')[0]);

function fixture() {
  const pixels = new Uint8ClampedArray(108*72*4);
  const clock = { now: 0 };
  const noop = () => {};
  const ctx = new Proxy({
    getImageData: () => ({data: pixels.slice()}),
    createLinearGradient: () => ({addColorStop: noop}),
    createRadialGradient: () => ({addColorStop: noop})
  }, {get: (obj,k) => obj[k] || noop});
  const make = () => ({ getContext: () => ctx, addEventListener: noop,
    getAttribute(k){return this[k]}, removeAttribute(k){delete this[k]} });
  const elements = Object.fromEntries([...html.matchAll(/ id="(.*?)"/g)].map(m => [m[1],make()]));
  const handlers = {};
  const v = Object.assign(elements.movie, {paused:true, currentTime:0, readyState:0,
    duration:6, ended:false, videoWidth:96, videoHeight:64,
    pause(){this.paused=true}, play(){this.paused=false;this.onplaying();return Promise.resolve()},
    load(){this.currentTime=0;this.readyState=0;this.ended=false}
  });
  let nextFrame = null;
  const env = {
    window:{addEventListener: (name, cb)=>handlers[name]=cb}, navigator:{},
    document:{createElement:make, getElementById:id=>elements[id], hidden:false,
      fonts:{ready:Promise.resolve()}, addEventListener:(name, cb)=>handlers[name]=cb},
    performance:{now:()=>clock.now}, URL:{createObjectURL:()=> 'blob:local', revokeObjectURL:noop},
    requestAnimationFrame(cb){nextFrame=cb;return 1}, setTimeout:noop,clearTimeout:noop
  };
  vm.createContext(env);
  script.runInContext(env);
  const run = code => vm.runInContext(code, env);
  const start = () => {
    v.readyState=4;v.onloadeddata();v.paused=false;v.onplaying();
  };
  function tick(time, gray, level=0) {
    clock.now += 120; v.currentTime=time;
    pixels.fill(gray);
    env.amplitude = level;
    run("an={getFloatTimeDomainData(b){b.fill(amplitude)},disconnect(){}}");
    const cb=nextFrame;
    nextFrame=null;
    if(cb)cb(clock.now);
  }
  return {elements,env,v,start,tick,run,handlers,scheduled:()=>Boolean(nextFrame)};
}

test('idle, pause and end stop the loop', () => {
  const f=fixture();
  assert.equal(f.scheduled(),false);
  f.start();f.tick(0.1,10);assert.ok(f.scheduled());
  f.v.pause();f.tick(0.2,10);assert.equal(f.scheduled(),false);
  f.start();f.v.ended=true;f.v.paused=true;f.v.onended();f.tick(6,10);
  assert.equal(f.scheduled(),false);
  assert.equal(f.elements.status.textContent,'Complete');
});
test('fixed pixels, step change and normalized sound yield expected readings', () => {
  const f=fixture();f.start();f.tick(0,10);f.tick(0.1,10);f.tick(0.2,18);f.tick(0.3,18,0.125);
  const samples=f.run('csvText()').trim().split(/\r?\n/);
  assert.deepEqual(samples,['time_s,motion_0_100,audio_0_100,signal_0_100',
    '0.000,0.00,0.00,0.00','0.100,0.00,0.00,0.00',
    '0.200,50.00,0.00,25.00','0.300,0.00,55.00,27.50']);
  assert.equal(f.elements.download.hidden,false);
  f.elements.seek.oninput({target:{value:1}});
  assert.equal(f.elements.download.hidden,true);
  assert.equal(f.run('readings.length'),0);
});
test('extreme changes saturate without exceeding 100 and the log is bounded', () => {
  const f=fixture();f.start();f.tick(0,0);f.tick(0.15,255,1);
  assert.match(f.run('csvText()'),/100.00,100.00,100.00/);
  f.run('for(let i=1;i<=6100;i++)recordSample(i,0,0)');
  assert.equal(f.run('readings.length'),6000);
});
test('leaving a camera tab releases both simulated streams', () => {
  const f=fixture();
  let stopped=0;
  f.env.testTracks=[{stop(){stopped++}},{stop(){stopped++}}];
  f.run("choose('camera');live={getTracks:()=>testTracks}");
  f.env.document.hidden=true;
  f.handlers.visibilitychange();
  assert.equal(stopped,2);
  assert.equal(f.run('kind'),'sample');
});
test('a late camera response is stopped after the user cancels', async () => {
  const f=fixture();
  let resolve, stopped=false;
  f.env.navigator.mediaDevices={getUserMedia:()=>new Promise(r=>resolve=r)};
  const request=f.elements.cam.onclick();
  f.elements.reset.onclick();
  resolve({getTracks:()=>[{stop(){stopped=true}}]});
  await request;
  assert.equal(stopped,true);
  assert.equal(f.run('kind'),'sample');
});
test('permission denial restores the local example', async () => {
  const f=fixture();
  f.env.navigator.mediaDevices={getUserMedia:async()=>{throw Error('denied')}};
  await f.elements.cam.onclick();
  assert.match(f.elements.message.textContent,/permission/);
  assert.equal(f.run('kind'),'sample');
});
