/* Isolated public replay. Only ?demo=1 intercepts application APIs. */
(() => {
  'use strict';
  const enabled = new URLSearchParams(location.search).get('demo') === '1';
  const hosted = window.AFTERMATH_PUBLIC_DEMO === true;
  const originalFetch = window.fetch.bind(window);
  const NativeEventSource = window.EventSource;
  const copies = value => JSON.parse(JSON.stringify(value));
  const state = {entries:new Map(), reports:[], stopped:false, epoch:1};
  let recordings, ready;
  const response = (value, status=200) => new Response(JSON.stringify(value), {status, headers:{'Content-Type':'application/json'}});
  const status = () => ({mode:'RECORDED_DEMO', agntid:'RECORDED_CLIENT_OBSERVATIONS', intent_required:false,
    vendor_audit:'NOT_IMPORTED', planner:'RECORDED_BOUNDED_WORKFLOW', llm:'NO_PUBLIC_MODEL_ACCESS',
    tenant:'public-demo', database:'BROWSER_MEMORY_ONLY', external_effects:'NONE_REPLAY_ONLY'});
  function seed(name='lost_ack') {
    const record = recordings.cases[name];
    if (!record) throw new Error('This scenario has no published recording.');
    const id=record.snapshot.incident.id;
    state.entries.set(id,{record:copies(record),progress:0});
    return {incident_id:id,order_id:record.snapshot.order.id,operation_id:record.snapshot.order.operation_id,
      mode:'RECORDED_DEMO',source_incident_id:id};
  }
  function snapshot(entry) {
    const result=copies(entry.record.snapshot), events=entry.record.events.slice(0,entry.progress);
    const complete=entry.progress>=entry.record.events.length;
    if (!complete) {
      result.incident.state=state.stopped?'REPLAY_PAUSED':'REPLAYING';
      result.order.acceptance='UNKNOWN'; result.order.version=1;
      result.order.retry_held=events.some(event=>event.type==='retry.held')?1:0;
      result.actions=[]; result.evidence=[]; result.mandate.phase='CONTAIN';
      if(events.some(event=>event.type==='evidence.validated')) {result.evidence=copies(entry.record.snapshot.evidence);result.mandate.phase='INVESTIGATE';}
      if(events.some(event=>event.type==='action.committed')) {result.actions=copies(entry.record.snapshot.actions);result.order=copies(entry.record.snapshot.order);result.mandate.phase='VERIFY';}
    }
    result.cursor=entry.progress;
    result.replay={mode:'RECORDED_DEMO',source:'ACTUAL_CAPTURED_RUN',new_external_effects:0};
    return result;
  }
  async function load() {
    if (!ready) ready=originalFetch('/static/demo-recordings.json').then(r=>{
      if(!r.ok)throw new Error('Demo recordings are unavailable.');return r.json();
    }).then(data=>{recordings=data;if(!state.entries.size)seed();return data;});
    return ready;
  }
  function paintMode() {
    if (!enabled) return;
    const banner=document.querySelector('.mode-banner');
    const heading=banner?.querySelector('strong'), detail=banner?.querySelector('span:last-child');
    if(heading && heading.textContent!=='RECORDED DEMO')heading.textContent='RECORDED DEMO';
    const message='Interactive replay of captured runs. Browser-only state. No new vendor calls or external effects.';
    if(detail && detail.textContent!==message)detail.textContent=message;
    const stream=document.getElementById('stream-status');
    if(stream?.textContent==='Live')stream.textContent='Replay';
    const lab=document.getElementById('run-lab');if(lab && lab.textContent!=='Replay recorded intent pair')lab.textContent='Replay recorded intent pair';
    const call=document.querySelector('#lab pre'), paired=recordings?.intent_pair?.outcomes?.[0];
    if(call && paired){const actualCall=JSON.stringify({tool:paired.tool,arguments:paired.arguments},null,2);if(call.textContent!==actualCall)call.textContent=actualCall;}
    const notice=document.querySelector('#lab .notice');
    if(notice && !notice.textContent.startsWith('RECORDED DEMO'))notice.textContent='RECORDED DEMO. Replays an actual same-call AgntID intent experiment. It does not execute a new call.';
    const create=document.getElementById('create');if(create && create.textContent!=='Replay selected scenario')create.textContent='Replay selected scenario';
    const model=document.getElementById('model-run');if(model){model.disabled=true;model.title='This public replay shows recorded evidence. Connect a planner in the authenticated local app for model execution.';}
    const release=document.getElementById('release-fixture');if(release){release.disabled=true;release.title='Recorded replay cannot release an actual supplier operation.';}
    const logout=document.getElementById('logout');if(logout && logout.textContent!=='Exit demo')logout.textContent='Exit demo';
    const write=(node,value)=>{if(node && node.textContent!==value)node.textContent=value;};
    const cards=document.querySelectorAll('#integrations .integration-card');
    if(cards[0]){write(cards[0].querySelector('.badge'),'RECORDED');write(cards[0].querySelector('p'),'Captured AgntID intent and policy decisions are replayed with their independently observed buyer effects. No new vendor call runs here.');write(cards[0].querySelector('.integration-detail'),'Execution mode: recorded replay. Original runtime observations remain attached to each captured run.');}
    if(cards[1]){write(cards[1].querySelector('.badge'),'RECORDED');write(cards[1].querySelector('p'),'Captured buyer, supplier and warehouse evidence is displayed locally. Public demo actions change browser memory only.');write(cards[1].querySelector('.integration-detail'),'No live service, database or credential is connected to this public replay.');}
    if (cards[2]) {
      write(cards[2].querySelector('.badge'), 'RECORDED MODEL EVIDENCE');
      write(cards[2].querySelector('p'),
        'A connected planner proposes bounded workflows in the authenticated local application. This public demo replays recorded outcomes.');
      write(cards[2].querySelector('.integration-detail'),
        'Use the repository setup instructions to connect a planner and run model-assisted recovery locally.');
    }
    for(const row of document.querySelectorAll('#service-checks .service-row')){write(row.children[1],'Recorded only');write(row.children[2],'No live reachability or authentication check runs in the hosted demo.');}
  }
  if (enabled || hosted) {
    window.fetch=async function(input,options={}) {
      const url=new URL(typeof input==='string'?input:input.url,location.href);
      if(url.origin!==location.origin || !url.pathname.startsWith('/api/'))return originalFetch(input,options);
      if(!enabled)return response({detail:'Choose Try demo to explore the captured workflow.'},401);
      await load();
      const path=url.pathname, method=(options.method||'GET').toUpperCase();
      if(path==='/api/status')return response(status());
      if(path==='/api/session'){
        if(method==='DELETE'){location.href=location.pathname;return response({authenticated:false});}
        return response({authenticated:true,mode:'RECORDED_DEMO'});
      }
      if(path==='/api/model-run')return response({detail:'This demo replays recorded evidence. Connect a planner in the authenticated local application to run model-assisted recovery.'},409);
      if(path==='/api/scenarios' && method==='POST'){
        if(state.stopped)return response({detail:'Replay paused. Reset the demo to begin again.'},409);
        if(state.entries.size>=16)return response({detail:'All published recordings are loaded. Reset the demo to start again.'},429);
        let body;try{body=JSON.parse(options.body||'{}');}catch{return response({detail:'Invalid scenario.'},422);}
        if(!recordings.cases[body.case])return response({detail:'No published recording exists for this scenario.'},422);
        return response(seed(body.case));
      }
      if(path==='/api/incidents')return response({incidents:[...state.entries.values()].map(x=>snapshot(x).incident).reverse(),controls:{stopped:state.stopped,epoch:state.epoch}});
      const match=path.match(/^\/api\/incidents\/([A-Za-z0-9_-]+)(?:\/(audit|events|release-fixture))?$/);
      if(match){const entry=state.entries.get(match[1]);if(!entry)return response({detail:'Recording not found in this demo session.'},404);
        if(match[2]==='release-fixture')return response({detail:'Recorded replay has no remote operation to release.'},409);
        if(match[2]==='audit')return response(entry.record.events.slice(0,entry.progress).filter(x=>x.seq>Number(url.searchParams.get('after')||0)).slice(0,100));
        return response(snapshot(entry));
      }
      if(path==='/api/stop' && method==='POST'){state.stopped=true;state.epoch+=1;return response({stopped:true,epoch:state.epoch,mode:'RECORDED_DEMO'});}
      if(path==='/api/lab' && method==='POST'){
        const report=copies(recordings.intent_pair);report.mode='RECORDED_DEMO';report.replay=true;
        state.reports.unshift({id:'recorded_intent_pair',kind:'intent',report,created_at:recordings.recorded_at});return response(report);
      }
      if(path==='/api/reports')return response([...state.reports,...[...state.entries.values()].filter(x=>x.progress>=x.record.events.length).map(x=>({
        id:'recorded_'+x.record.snapshot.incident.id,kind:'recovery',created_at:x.record.snapshot.incident.created_at,
        report:{...copies(x.record.worker),incident_id:x.record.snapshot.incident.id,replay:true}}))]);
      if(path==='/api/integrations')return response({status:status(),services:['buyer','supplier','warehouse','gateway'].map(name=>({name,reachable:false,checked_at:recordings.recorded_at,authentication:'RECORDED_NOT_CONNECTED'}))});
      if(path==='/api/studies')return response({mode:'NOT_RUN_IN_PUBLIC_REPLAY',records:[]});
      return response({detail:'This operation is unavailable in recorded demo mode.'},404);
    };
  }
  if(enabled){
    window.EventSource=class ReplayEventSource {
      constructor(input){this.url=input;this.listeners={};this.closed=false;this.readyState=0;
        const url=new URL(input,location.href), match=url.pathname.match(/^\/api\/incidents\/([A-Za-z0-9_-]+)\/events$/);
        this.cursor=Number(url.searchParams.get('after')||0);
        load().then(()=>{if(this.closed)return;this.readyState=1;this.onopen?.({type:'open'});
          this.timer=setInterval(()=>{if(this.closed||state.stopped)return;const entry=state.entries.get(match?.[1]);if(!entry)return;
            if(entry.progress<entry.record.events.length)entry.progress+=1;
            for(const event of entry.record.events.slice(0,entry.progress).filter(x=>x.seq>this.cursor)){
              this.cursor=event.seq;const message={data:JSON.stringify(event),lastEventId:String(event.seq),type:'trace'};
              for(const listener of this.listeners.trace||[])listener(message);
            }
            if(entry.progress>=entry.record.events.length){clearInterval(this.timer);Promise.resolve(window.loadRunFacts?.(true)).then(paintMode).catch(()=>paintMode());}
          },90);
        }).catch(()=>this.onerror?.({type:'error'}));
      }
      addEventListener(name,callback){(this.listeners[name]||=[]).push(callback);}
      removeEventListener(name,callback){this.listeners[name]=(this.listeners[name]||[]).filter(x=>x!==callback);}
      close(){this.closed=true;this.readyState=2;clearInterval(this.timer);}
    };
  }
  window.afterMathDemo={start(){const url=new URL(location.href);url.searchParams.set('demo','1');url.hash='';location.href=url.href;},
    reset(){const url=new URL(location.href);url.searchParams.set('demo','1');url.hash='';location.href=url.href;},enabled};
  document.addEventListener('DOMContentLoaded',()=>{
    document.getElementById('try-demo')?.addEventListener('click',()=>window.afterMathDemo.start());
    if(hosted){document.body.classList.add('hosted-demo');const form=document.getElementById('login-form');if(form)form.closest('details')?.setAttribute('hidden','');
      const style=document.createElement('style');style.textContent='.hosted-demo #login-form,.hosted-demo #login-error,.hosted-demo #login small{display:none!important}';document.head.append(style);}
    if(enabled){document.body.classList.add('recorded-demo');const reset=document.createElement('button');reset.type='button';reset.className='quiet';reset.textContent='Reset demo';reset.id='reset-demo';reset.onclick=()=>window.afterMathDemo.reset();document.querySelector('.header-right')?.prepend(reset);
      new MutationObserver(paintMode).observe(document.getElementById('app'),{subtree:true,childList:true,characterData:true});paintMode();}
  });
  window.afterMathNativeEventSource=NativeEventSource;
})();
