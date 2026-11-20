const {test} = require('node:test');
const assert = require('node:assert/strict');
const handlers = require('../apps/distribution_suite/realtime/handlers.js');

function connection({user='member', type='System User', request}={}) {
  const events={}, emitted=[], rooms=new Set(['native-room', 'distribution:doctype:Supplier']);
  let reads=0;
  const socket={user, user_type:type, rooms, connected:true,
    on:(name,fn)=>events[name]=fn,
    emit:name=>emitted.push(name),
    join:async room=>{rooms.add(room);}, leave:room=>rooms.delete(room),
    frappe_request:async (path,args,opts)=>{
      reads++; assert.equal(path,'/api/method/distribution_suite.realtime.subscription_doctypes');
      assert.ok(opts.signal);
      return request ? request() : {ok:true,json:async()=>({message:['Customer']})};
    }};
  handlers(socket);
  const subscribe=()=>new Promise(resolve=>events.distribution_subscribe(resolve));
  return {socket,rooms,subscribe,events,emitted,reads:()=>reads};
}

test('acknowledges only after allowed rooms join and removes stale own rooms', async()=>{
  const c=connection(); let release;
  c.socket.join=room=>new Promise(resolve=>{release=()=>{c.rooms.add(room);resolve();};});
  let settled=false; const result=c.subscribe().then(value=>{settled=true;return value;});
  await new Promise(resolve=>setImmediate(resolve)); assert.equal(settled,false);
  release(); assert.deepEqual(await result,{ok:true,doctypes:['Customer']});
  assert.deepEqual([...c.rooms].sort(),['distribution:doctype:Customer','native-room']);
});

test('guests and website users cannot join business update rooms', async()=>{
  for(const options of [{user:'Guest'}, {type:'Website User'}]) {
    const c=connection(options); assert.deepEqual(await c.subscribe(),{ok:false});
    assert.equal(c.reads(),0); assert.ok(!c.rooms.has('distribution:doctype:Customer'));
  }
});

test('failed or malformed permission response fails closed', async()=>{
  for(const request of [async()=>{throw Error('network');},
    async()=>({ok:false}), async()=>({ok:true,json:async()=>({message:'all'})})]) {
    const c=connection({request}); assert.deepEqual(await c.subscribe(),{ok:false});
    assert.deepEqual([...c.rooms],['native-room']);
  }
});

test('concurrent subscribe requests share one permission read', async()=>{
  let release;
  const c=connection({request:()=>new Promise(resolve=>{release=()=>resolve({ok:true,json:async()=>({message:['Customer']})});})});
  const first=c.subscribe(), second=c.subscribe();
  assert.equal(c.reads(),1); release();
  assert.deepEqual(await first,await second); assert.equal(c.reads(),1);
});

test('permissions expire server-side even if a client ignores renewal', async t=>{
  t.mock.timers.enable({apis:['setTimeout']});
  const c=connection(); await c.subscribe();
  t.mock.timers.tick(60001);
  assert.deepEqual([...c.rooms],['native-room']);
  assert.ok(c.emitted.includes('distribution_subscription_expired'));
});
