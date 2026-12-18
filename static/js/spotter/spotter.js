/* Velocity V7.2.1787 — Option Pas de Quick Change */
const SPOTTER_STORAGE_KEY=velocityWorkspaceStorageKey('velocity_spotter_v7_foundation');
function spotterResolveAppRelease(){
 const explicit=String(window.VELOCITY_APP_VERSION||'').trim();
 if(explicit)return explicit;
 // Secours : le template versionne aussi spotter.js avec ?v=<release>.
 // Cela évite tout numéro de version Spotter codé en dur dans ce fichier.
 try{
  const script=[...document.scripts].find(node=>String(node.src||'').includes('/static/js/spotter/spotter.js'));
  const version=script?new URL(script.src,window.location.href).searchParams.get('v'):'';
  if(version)return String(version).trim();
 }catch(_){ }
 return '';
}
const SPOTTER_APP_RELEASE=spotterResolveAppRelease();
if(!SPOTTER_APP_RELEASE)console.warn('[Spotter] Version Velocity introuvable : synchronisation serveur suspendue jusqu’au prochain chargement complet.');
const spotterState={
 version:6,mode:1,setupKarts:['X'],setupQueueFiles:[1],queue:[],maintenance:[],incoming:[],configured:false,
 assignments:{},movementLog:[],nextKvNumber:1,lastDriverStatus:{},monitorPrimed:false,
 freeMode:false,freeStartedAt:null,freePitIns:0,freePitOuts:0,freeNeedsRecalibration:false,recalibrating:false,autoNextFile:1,incomingQueueSelections:{},undoSnapshot:null,
 replacementRequest:null,
 kartTrackingEnabled:false,kartRegistry:{}
};
// V1858: localStorage is only a best-effort, bounded Quick Change cache.
// The race-scoped KV registry and its history belong to the server, never to
// this browser backup. A full browser quota must not prevent starting Spotter.
let spotterLocalCacheWarningShown=false;
function spotterPersistLocalSnapshot(){
 try{
  const {kartRegistry,undoSnapshot,movementLog,lastDriverStatus,...operational}=spotterState;
  const snapshot={...operational,movementLog:(movementLog||[]).slice(0,40),lastDriverStatus:{}};
  const payload=JSON.stringify({version:6,
   circuit_id:String(spotterLiveState()?.circuit_id||spotterLiveState()?.selected_circuit||''),
   appRelease:SPOTTER_APP_RELEASE,savedAt:new Date().toISOString(),state:snapshot});
  // Avoid a large browser backup even if some other operational field grows.
  if(payload.length>240000){
   console.warn('[Spotter] Cache local trop volumineux : stockage serveur prioritaire');
   return false;
  }
  localStorage.setItem(SPOTTER_STORAGE_KEY,payload);
  spotterLocalCacheWarningShown=false;
  return true;
 }catch(error){
  // A previously stored full KV registry may occupy the entire origin quota.
  // Replacing this single obsolete cache is safe because the live state is
  // already in memory and the authoritative state persists on the server.
  if(error?.name==='QuotaExceededError'||error?.code===22||error?.code===1014){
   try{
    localStorage.removeItem(SPOTTER_STORAGE_KEY);
    const {kartRegistry,undoSnapshot,movementLog,lastDriverStatus,...operational}=spotterState;
    const snapshot={...operational,movementLog:(movementLog||[]).slice(0,40),lastDriverStatus:{}};
    const payload=JSON.stringify({version:6,
     circuit_id:String(spotterLiveState()?.circuit_id||spotterLiveState()?.selected_circuit||''),
     appRelease:SPOTTER_APP_RELEASE,savedAt:new Date().toISOString(),state:snapshot});
    if(payload.length<=240000){localStorage.setItem(SPOTTER_STORAGE_KEY,payload);return true;}
   }catch(_){/* Keep Spotter live even when browser storage is full. */}
  }
  if(!spotterLocalCacheWarningShown){
   console.warn('[Spotter] Cache local indisponible ; synchro serveur maintenue',error);
   spotterLocalCacheWarningShown=true;
  }
  return false;
 }
}
function spotterSafeLocalSet(key,value){
 try{localStorage.setItem(key,value);return true}
 catch(error){console.warn('[Spotter] Stockage facultatif indisponible',key,error);return false}
}
function spotterPadKv(index){return `KV${String(index+1).padStart(2,'0')}`}
function spotterKvFromNumber(number){return `KV${String(Math.max(1,Number(number)||1)).padStart(2,'0')}`}
function spotterKvNumber(kv){const match=String(kv||'').match(/(\d+)/);return match?Number(match[1]):0}
function spotterCardId(prefix='card'){return `${prefix}-${Date.now()}-${Math.random().toString(36).slice(2,8)}`}
function spotterDefaultKartName(index){
 const sequence=['X','Y','Z'];
 if(index<sequence.length)return sequence[index];
 let n=index-sequence.length,label='';
 do{label=String.fromCharCode(65+(n%26))+label;n=Math.floor(n/26)-1}while(n>=0);
 return label;
}
function spotterEnsureSetupDefaults(){
 if(!Array.isArray(spotterState.setupKarts)||!spotterState.setupKarts.length)spotterState.setupKarts=['X'];
 spotterState.setupKarts=spotterState.setupKarts.map((value,index)=>String(value||spotterDefaultKartName(index)));
 if(!Array.isArray(spotterState.setupQueueFiles)||spotterState.setupQueueFiles.length!==spotterState.setupKarts.length){
  spotterState.setupQueueFiles=spotterState.setupKarts.map((_,index)=>(index%Math.max(1,Number(spotterState.mode)||1))+1);
 }
 if(!spotterState.assignments||typeof spotterState.assignments!=='object')spotterState.assignments={};
 if(!Array.isArray(spotterState.movementLog))spotterState.movementLog=[];
 if(!spotterState.lastDriverStatus||typeof spotterState.lastDriverStatus!=='object')spotterState.lastDriverStatus={};
 // Nettoie les cartes de test héritées de la Foundation V7.0.x. Elles n'avaient
 // ni équipe ni KV retourné exploitables par le moteur FIFO V7.1.
 if(!Array.isArray(spotterState.incoming))spotterState.incoming=[];
 spotterState.incoming=spotterState.incoming.filter(item=>item&&item.id&&item.team&&item.returnedKv&&item.source!=='dev');
 if(typeof spotterState.freeMode!=='boolean')spotterState.freeMode=false;
 if(!Number.isFinite(Number(spotterState.autoNextFile)))spotterState.autoNextFile=1;
 if(!Number.isFinite(Number(spotterState.freePitIns)))spotterState.freePitIns=0;
 if(!Number.isFinite(Number(spotterState.freePitOuts)))spotterState.freePitOuts=0;
 if(typeof spotterState.freeNeedsRecalibration!=='boolean')spotterState.freeNeedsRecalibration=false;
 if(typeof spotterState.recalibrating!=='boolean')spotterState.recalibrating=false;
 if(!spotterState.incomingQueueSelections||typeof spotterState.incomingQueueSelections!=='object')spotterState.incomingQueueSelections={};
 if(!('undoSnapshot' in spotterState))spotterState.undoSnapshot=null;
 if(!('replacementRequest' in spotterState))spotterState.replacementRequest=null;
 if(typeof spotterState.kartTrackingEnabled!=='boolean')spotterState.kartTrackingEnabled=false;
 if(!spotterState.kartRegistry||typeof spotterState.kartRegistry!=='object'||Array.isArray(spotterState.kartRegistry))spotterState.kartRegistry={};
 spotterState.mode=Math.max(1,Math.min(3,Number(spotterState.mode)||1));
 [...(spotterState.queue||[]),...(spotterState.maintenance||[])].forEach((item,index)=>{if(!item)return;if(!item.cardId)item.cardId=spotterCardId('queue');if(!Number.isFinite(Number(item.queueFile)))item.queueFile=(index%spotterState.mode)+1;item.queueFile=Math.max(1,Math.min(spotterState.mode,Number(item.queueFile)||1));});
 Object.values(spotterState.assignments||{}).forEach(item=>{if(item&&!item.cardId)item.cardId=spotterCardId('track')});
 spotterState.version=6;
 const all=[...(spotterState.queue||[]),...(spotterState.maintenance||[]),...Object.values(spotterState.assignments||{})];
 const max=all.reduce((value,item)=>Math.max(value,spotterKvNumber(item?.kv)),0);
 spotterState.nextKvNumber=Math.max(Number(spotterState.nextKvNumber)||1,max+1);
}

const SPOTTER_CLIENT_STORAGE_KEY=velocityWorkspaceStorageKey('velocity_spotter_client_id');
const SPOTTER_CLIENT_ID=sessionStorage.getItem(SPOTTER_CLIENT_STORAGE_KEY)||`spotter-${Date.now()}-${Math.random().toString(36).slice(2,8)}`;
sessionStorage.setItem(SPOTTER_CLIENT_STORAGE_KEY,SPOTTER_CLIENT_ID);
let spotterApplyingRemote=false;
let spotterLastRemoteUpdate=0;
let spotterServerRevision=0;
let spotterUiStep=null;
let spotterSessionOpened=false;
let spotterPushInFlight=false;
let spotterPushQueued=false;
let spotterLocalMutationAt=0;
let spotterDeferredRemote=null;
let spotterWorkspaceStatus="Connexion en cours";
let spotterLastSyncError="";
let spotterConfirmedSnapshot=null;
let spotterMonitorLeaseOwner=false;
let spotterMonitorLeaseUntil=0;
let spotterLastMonitorLeaseWorkspace='';
let spotterSyncLastReadAt=0;
let spotterSyncLastWriteAt=0;
let spotterRetryDelayMs=0;
let spotterSetupDraft=null;
let spotterSetupOrigin='spotter';
let spotterSetupRequested=false;
// V1857: a new Quick Change setup must not be erased by a stale GET.
let spotterLaunchAwaitingServer=false;
let spotterCircuitContext='';
function spotterKvHeaders(json=false){return {...(json?{'Content-Type':'application/json'}:{}),'X-Velocity-KV-Circuit':spotterCurrentCircuit()};}
function spotterCurrentCircuit(){
 return String(spotterLiveState()?.circuit_id||spotterLiveState()?.selected_circuit||'').trim();
}
function spotterEnsureCircuitContext(){
 const circuit=spotterCurrentCircuit();
 if(!circuit||circuit===spotterCircuitContext)return false;
 const previous=spotterCircuitContext;
 spotterCircuitContext=circuit;
 if(!previous)return false;
 // Only transient browser state is cleared. Stored per-circuit data remains
 // authoritative on the server and is retrieved on the next GET.
 clearTimeout(spotterSyncTimer);spotterPushQueued=false;
 spotterServerRevision=0;spotterConfirmedSnapshot=null;spotterLastRemoteUpdate=0;
 spotterLocalMutationAt=0;spotterDeferredRemote=null;spotterPushInFlight=false;
 spotterMonitorLeaseOwner=false;spotterMonitorLeaseUntil=0;spotterLastMonitorLeaseWorkspace='';
 spotterState.queue=[];spotterState.maintenance=[];spotterState.incoming=[];
 spotterState.assignments={};spotterState.incomingQueueSelections={};spotterState.movementLog=[];
 spotterState.lastDriverStatus={};spotterState.monitorPrimed=false;
 spotterState.configured=false;spotterState.replacementRequest=null;spotterState.undoSnapshot=null;
 spotterState.kartTrackingEnabled=false;spotterState.kartRegistry={};
 spotterState.nextKvNumber=1;spotterState.freePitIns=0;spotterState.freePitOuts=0;
 spotterState.freeMode=false;spotterState.recalibrating=false;spotterState.freeStartedAt=null;
 spotterSetupDraft=null;spotterSetupRequested=false;spotterUiStep='mode';spotterLaunchAwaitingServer=false;
 spotterLastSyncError='';spotterUpdateSyncBadge();
 spotterPublishSharedState();
 return true;
}

function spotterClone(value){return JSON.parse(JSON.stringify(value??null))}
function spotterUndoState(){
 return {
  mode:spotterState.mode,
  queue:spotterClone(spotterState.queue||[]),
  maintenance:spotterClone(spotterState.maintenance||[]),
  incoming:spotterClone(spotterState.incoming||[]),
  assignments:spotterClone(spotterState.assignments||{}),
  incomingQueueSelections:spotterClone(spotterState.incomingQueueSelections||{}),
  movementLog:spotterClone(spotterState.movementLog||[]),
  freeMode:Boolean(spotterState.freeMode),
  freeStartedAt:spotterState.freeStartedAt||null,
  freePitIns:Number(spotterState.freePitIns)||0,
  freePitOuts:Number(spotterState.freePitOuts)||0,
  freeNeedsRecalibration:Boolean(spotterState.freeNeedsRecalibration),
  recalibrating:Boolean(spotterState.recalibrating),
  autoNextFile:Number(spotterState.autoNextFile)||1,
  nextKvNumber:Number(spotterState.nextKvNumber)||1,
  kartTrackingEnabled:Boolean(spotterState.kartTrackingEnabled),
  kartRegistry:spotterClone(spotterState.kartRegistry||{})
 };
}
function spotterRememberUndo(){spotterState.undoSnapshot=spotterUndoState()}
function spotterCanUndo(){return Boolean(spotterState.undoSnapshot)}
function spotterUndoLastAction(){
 if(!spotterCanUndo())return;
 if(!confirm('Annuler l’action précédente ?'))return;
 const previous=spotterClone(spotterState.undoSnapshot);
 spotterState.undoSnapshot=null;
 Object.assign(spotterState,previous);
 spotterLogMovement('undo_last_action');
 saveSpotterFoundation();
 spotterScheduleRegistryPush();
 spotterRenderCurrent();
}

function spotterUiIsInteractive(){
 return Boolean(
  spotterDrag?.active||
  spotterDrag?.timer||
  spotterState.replacementRequest||
  spotterSetupDraft||
  ['mode','queue','addkart'].includes(String(spotterUiStep||''))
 );
}
function spotterRemoteMutationAt(remote){
 return Number(remote?.mutation_at_ms)||Number(remote?.updated_at_ms)||0;
}
function spotterMergeProtectedMaintenance(remoteMaintenance){
 const remote=Array.isArray(remoteMaintenance)?spotterClone(remoteMaintenance):[];
 const recentReinserted=new Map(
  (spotterState.queue||[])
   .filter(item=>item?.cardId&&Number(item?.reinsertedAt)>0&&Date.now()-Number(item.reinsertedAt)<10000)
   .map(item=>[String(item.cardId),item])
 );
 return remote.filter(item=>!recentReinserted.has(String(item?.cardId||'')));
}
// Les validations locales restent protégées contre les snapshots Render retardés.
const SPOTTER_ACK_KEY=velocityWorkspaceStorageKey('velocity_spotter_acknowledged_v1803');
const spotterAcknowledgedIncoming=new Map();
try{for(const entry of JSON.parse(localStorage.getItem(SPOTTER_ACK_KEY)||'[]')){
 if(entry?.id&&entry?.record&&Date.now()-Number(entry.record.at)<43200000)spotterAcknowledgedIncoming.set(entry.id,entry.record)
}}catch(_){}
function spotterPersistAcknowledged(){spotterSafeLocalSet(SPOTTER_ACK_KEY,JSON.stringify([...spotterAcknowledgedIncoming].slice(-300)))}
function spotterRememberAcknowledged(item){
 if(!item?.id)return;
 spotterAcknowledgedIncoming.set(String(item.id),{team:String(item.team||''),at:Date.now()});
 for(const [id,record] of spotterAcknowledgedIncoming)if(Date.now()-record.at>43200000)spotterAcknowledgedIncoming.delete(id);
 spotterPersistAcknowledged();
}
function spotterMergeProtectedIncoming(remoteIncoming,remoteSnapshot=null){
 const acknowledgements=[...spotterAcknowledgedIncoming.values()];
 const acknowledged=item=>spotterAcknowledgedIncoming.has(String(item?.id||''))||acknowledgements.some(record=>record.team===String(item?.team||''));
 const remote=(Array.isArray(remoteIncoming)?spotterClone(remoteIncoming):[]).filter(item=>!acknowledged(item));
 const ids=new Set(remote.map(item=>String(item?.id||'')));
 // A validation on another device moves the returned kart into the queue or
 // maintenance. Such an incoming kart must never be resurrected locally.
 const validatedReturns=new Set([...(remoteSnapshot?.queue||[]),...(remoteSnapshot?.maintenance||[])].map(item=>String(item?.cardId||'')));
 const recentValidations=new Set((remoteSnapshot?.movement_log||[])
  .filter(entry=>['validate','validate_maintenance'].includes(String(entry?.action||entry?.type||'')))
  .map(entry=>String(entry?.returnedKv||'')));
 const protectedLocal=(spotterState.incoming||[]).filter(item=>{
  if(!item||ids.has(String(item.id||''))||acknowledged(item))return false;
  // Developer entries must obey the authoritative snapshot too. Previously
  // they were retained indefinitely, causing the mobile/desktop double card.
  if(item.source==='dev')return false;
  if(validatedReturns.has(String(item.returnedCardId||'')))return false;
  if(recentValidations.has(String(item.returnedKv||'')))return false;
  const age=Date.now()-Number(item.pitInAt||0);
  return age>=0&&age<5000;
 });
 return [...remote,...spotterClone(protectedLocal)];
}
function spotterApplyRemoteSnapshot(remote,{force=false}={}){
 if(!remote||typeof remote!=='object'||!Object.keys(remote).length)return;
 const wasConfigured=Boolean(spotterState.configured);
 // A release number is NOT a data schema version. Old V1804-V1807 snapshots
 // have compatible fields and must migrate without a destructive reset.
 if(!Array.isArray(remote.queue)||!Array.isArray(remote.incoming)||!Array.isArray(remote.maintenance)){
  spotterLastSyncError='État serveur incompatible (schéma)';spotterUpdateSyncBadge();return;
 }
 const currentCircuit=String(spotterLiveState()?.circuit_id||spotterLiveState()?.selected_circuit||'');
 if(remote.circuit_id&&currentCircuit&&String(remote.circuit_id)!==currentCircuit){
  spotterLastSyncError=`Circuit distant différent : ${remote.circuit_id}`;
  spotterUpdateSyncBadge();return;
 }
 const updated=Number(remote.updated_at_ms)||0;
 // Server revision is authoritative; timestamps from different devices are not.
 const remoteRevision=Number(remote.revision)||0;
 if(!force&&remoteRevision<=spotterServerRevision)return;
 // The server may reply to a prior GET after the launch button was pressed.
 // Do not let an old unconfigured snapshot undo the local configuration before
 // the compare-and-swap POST has been acknowledged.
 if(typeof spotterLaunchAwaitingServer!=='undefined' && spotterLaunchAwaitingServer && spotterState.configured && remote.configured===false)return;
 const remoteMutation=spotterRemoteMutationAt(remote);
 // A reset is an authoritative state transition, not a regular queue merge.
 const remoteReset=remote.configured===false && Array.isArray(remote.queue) && remote.queue.length===0 && Array.isArray(remote.incoming) && remote.incoming.length===0;
 // Once the pending local write is finished, a newer server revision wins.
 // Comparing timestamps from two different devices can permanently block sync.
 // A local unsent action must finish its compare-and-swap before applying a
 // competing server revision. Conflict handling then restores the winner.
 if(!force&&(spotterPushInFlight||spotterPushQueued))return;
 spotterLastRemoteUpdate=updated;
 spotterServerRevision=Number(remote.revision)||0;
 spotterApplyingRemote=true;
 try{
  if(Number.isFinite(Number(remote.queue_mode)))spotterState.mode=Math.max(1,Math.min(3,Number(remote.queue_mode)));
  if(Array.isArray(remote.setup_karts)&&remote.setup_karts.length)spotterState.setupKarts=remote.setup_karts.map(value=>String(value||''));
  if(Array.isArray(remote.setup_queue_files)&&remote.setup_queue_files.length)spotterState.setupQueueFiles=remote.setup_queue_files.map(value=>Math.max(1,Math.min(3,Number(value)||1)));
  if(remoteReset){
   // Emptying a queue must not keep locally protected cards or incoming events.
   spotterState.queue=[];spotterState.maintenance=[];spotterState.incoming=[];
   spotterState.incomingQueueSelections={};spotterState.lastDriverStatus={};
   spotterState.monitorPrimed=false;spotterState.replacementRequest=null;
   // The Quick Change state and the race-scoped KV history are separate stores.
   // A remote queue reset must NEVER erase a loaded KV table; only a new
   // server run_id (or an explicit course change) can switch its history.
   spotterState.undoSnapshot=null;
   spotterDeferredRemote=null;spotterSetupDraft=null;spotterSetupRequested=false;
   spotterAcknowledgedIncoming.clear();spotterPersistAcknowledged();
   clearTimeout(spotterSyncTimer);spotterPushQueued=false;
   spotterLocalMutationAt=0;
  }
  if(Array.isArray(remote.queue)&&!remoteReset){
   spotterState.queue=spotterClone(remote.queue);
  }
  if(Array.isArray(remote.maintenance)&&!remoteReset)spotterState.maintenance=spotterClone(remote.maintenance);
  if(Array.isArray(remote.incoming)&&!remoteReset)spotterState.incoming=spotterClone(remote.incoming);
  if(remote.assignments&&typeof remote.assignments==='object')spotterState.assignments=spotterClone(remote.assignments);
  if(Array.isArray(remote.movement_log))spotterState.movementLog=spotterClone(remote.movement_log);
  // Apex monitoring and KV allocator are operational shared state, never client-only.
  if(remote.last_driver_status&&typeof remote.last_driver_status==='object')spotterState.lastDriverStatus=spotterClone(remote.last_driver_status);
  if(typeof remote.monitor_primed==='boolean')spotterState.monitorPrimed=remote.monitor_primed;
  if(Number.isFinite(Number(remote.next_kv_number))&&Number(remote.next_kv_number)>0)
   spotterState.nextKvNumber=Math.max(Number(remote.next_kv_number),spotterMaxSharedKvNumber(remote)+1);
  if(remote.incoming_queue_selections&&typeof remote.incoming_queue_selections==='object')spotterState.incomingQueueSelections=spotterClone(remote.incoming_queue_selections);
  if(typeof remote.kart_tracking_enabled==='boolean')spotterState.kartTrackingEnabled=remote.kart_tracking_enabled;
  spotterState.configured=Boolean(remote.configured);
  spotterState.freeMode=remote.mode==='auto';
  spotterState.recalibrating=Boolean(remote.recalibrating);
  spotterState.freeStartedAt=remote.free_started_at||null;
  spotterState.freePitIns=Number(remote.pit_ins)||0;
  spotterState.freePitOuts=Number(remote.pit_outs)||0;
  spotterState.autoNextFile=Math.max(1,Math.min(spotterState.mode,Number(remote.auto_next_file)||1));
  spotterConfirmedSnapshot=spotterClone(remote);
  spotterPublishSharedState(remote);
  spotterLastSyncError='';spotterUpdateSyncBadge();
  // Remote snapshot is authoritative on the server; no browser rewrite on each poll.
  if(document.body.classList.contains('current-spotter')&&(remoteReset||!(spotterDrag?.active||spotterSetupDraft))){
   // Un snapshot distant peut rafraîchir le LIVE, mais ne remplace jamais
   // un menu de configuration / ajout / Quick Change en cours.
   if(remoteReset){spotterUiStep='mode';renderSpotterFoundation('mode')}
   else if(!wasConfigured&&spotterState.configured)spotterRenderCurrent();
   else if(spotterUiStep==='live'||spotterUiStep==='recalibrate')spotterRenderCurrent();
  }
 }finally{spotterApplyingRemote=false}
}
async function spotterPullSharedState({force=false}={}){
 try{
  spotterEnsureCircuitContext();
  const requestedCircuit=spotterCurrentCircuit();
  const response=await fetch(`/api/spotter-state?circuit_id=${encodeURIComponent(requestedCircuit)}`,{cache:'no-store',headers:{...((typeof velocityDeviceHeaders==='function')?velocityDeviceHeaders():{})}});
  if(!response.ok){spotterLastSyncError=`Lecture serveur HTTP ${response.status}`;spotterUpdateSyncBadge();return false;}
  const payload=await response.json();
  if(requestedCircuit!==spotterCurrentCircuit()||String(payload?.circuit_id||'')!==requestedCircuit){
   spotterEnsureCircuitContext();return false;
  }
  const previousWorkspace=spotterWorkspaceStatus;
  spotterWorkspaceStatus=String(payload?.workspace_id||'INCONNU');
  if(previousWorkspace!==spotterWorkspaceStatus){
   spotterMonitorLeaseOwner=false;spotterMonitorLeaseUntil=0;
   if(previousWorkspace!=='Connexion en cours'&&previousWorkspace!=='INCONNU'){
    // Never carry queues and revision numbers into a different workspace.
    spotterServerRevision=0;spotterConfirmedSnapshot=null;
    spotterState.queue=[];spotterState.maintenance=[];spotterState.incoming=[];
    spotterState.assignments={};spotterState.configured=false;
    spotterState.nextKvNumber=1;spotterState.lastDriverStatus={};spotterState.monitorPrimed=false;
    spotterPushQueued=false;clearTimeout(spotterSyncTimer);
   }
  }
  spotterLastSyncError='';
  spotterApplyRemoteSnapshot(payload?.spotter,{force});
  if(payload?.storage_backend&&payload.storage_backend!=='postgres')spotterLastSyncError='Stockage local : '+payload.storage_backend;
  spotterSyncLastReadAt=Date.now();
  spotterUpdateSyncBadge();
  return true;
 }catch(error){spotterLastSyncError='Serveur indisponible';spotterUpdateSyncBadge();console.warn('[Spotter] Lecture de l’état partagé impossible',error);return false}
}

function loadSpotterFoundation(){
 spotterCircuitContext=spotterCurrentCircuit();
 try{
  const saved=JSON.parse(localStorage.getItem(SPOTTER_STORAGE_KEY)||'null');
  // Migration V7.1.2 : les sauvegardes V7.1.1 et antérieures peuvent contenir
  // des cartes rouges et événements de test. On repart une seule fois du menu
  // de configuration, puis les sessions V7.1.2 sont conservées normalement.
  if(saved?.version>=6&&saved?.state){
   // V7.2.1784 : une mise à jour Velocity ne doit jamais effacer une course
   // Spotter en cours. On migre l'état local vers la release courante puis on
   // laisse les protections circuit/session décider d'une éventuelle remise à zéro.
   if(saved.circuit_id&&saved.circuit_id===spotterCircuitContext){
    Object.assign(spotterState,saved.state);
   }
   // Legacy unscoped saves must never reappear on a different track.
  }else if(saved){
   // Seules les très anciennes sauvegardes au format incompatible sont purgées.
   localStorage.removeItem(SPOTTER_STORAGE_KEY);
  }
 }catch(_){localStorage.removeItem(SPOTTER_STORAGE_KEY)}
 spotterEnsureSetupDefaults();
 spotterPublishSharedState();
 spotterPersistLocalSnapshot();
 renderSpotterFoundation();
}
let spotterSyncTimer=null;
function spotterSharedSnapshot(){
 const clone=value=>JSON.parse(JSON.stringify(value??null));
 return {
  configured:Boolean(spotterState.configured),app_release:SPOTTER_APP_RELEASE,
  client_id:SPOTTER_CLIENT_ID,mutation_at_ms:Number(spotterLocalMutationAt)||0,queue_mode:Number(spotterState.mode)||1,setup_karts:clone(spotterState.setupKarts||[]),setup_queue_files:clone(spotterState.setupQueueFiles||[]),
  mode:spotterState.recalibrating?'recalibrating':(spotterState.freeMode?'auto':'live'),
  queue:clone(spotterState.queue||[]),maintenance:clone(spotterState.maintenance||[]),incoming:clone(spotterState.incoming||[]),
  assignments:clone(spotterState.assignments||{}),movement_log:clone((spotterState.movementLog||[]).slice(0,40)),incoming_queue_selections:clone(spotterState.incomingQueueSelections||{}),
  kart_tracking_enabled:Boolean(spotterState.kartTrackingEnabled),
  free_started_at:spotterState.freeStartedAt||null,pit_ins:Number(spotterState.freePitIns)||0,pit_outs:Number(spotterState.freePitOuts)||0,recalibrating:Boolean(spotterState.recalibrating),auto_next_file:Number(spotterState.autoNextFile)||1,
  next_kv_number:Number(spotterState.nextKvNumber)||1,last_driver_status:clone(spotterState.lastDriverStatus||{}),monitor_primed:Boolean(spotterState.monitorPrimed),
  circuit_id:String(spotterLiveState()?.circuit_id||spotterLiveState()?.selected_circuit||'')
 };
}
function spotterUpdateSyncBadge(){
 const id=String(spotterWorkspaceStatus||'INCONNU');
 const badge=document.getElementById('spotter-sync-diagnostic');
 const line=`ESPACE ${id.slice(0,14)} · R${spotterServerRevision}${spotterLastSyncError?' · '+spotterLastSyncError:''}`;
 if(badge){badge.textContent=line;badge.style.color=spotterLastSyncError?'#ff7777':'#8cdbb4';badge.title=`Espace serveur : ${id}`}
 // Mobile: a fixed-height concise diagnostic, visible even when desktop header
 // is hidden by portrait CSS, without covering any Kart/Quick Change buttons.
 let mobile=document.getElementById('spotter-sync-mobile');
 if(!mobile){const root=document.getElementById('spotterApp');if(root){mobile=document.createElement('div');mobile.id='spotter-sync-mobile';mobile.style.cssText='padding:3px 8px;font:600 10px sans-serif;color:#8cdbb4;text-align:center;white-space:normal;overflow-wrap:anywhere';root.prepend(mobile)}}
 if(mobile){mobile.textContent=line;mobile.style.color=spotterLastSyncError?'#ff7777':'#8cdbb4'}
}
function spotterPublishSharedState(snapshot=null){
 const published=spotterClone(snapshot||spotterSharedSnapshot());
 if(!published||typeof published!=='object')return;
 if(!published.app_release)published.app_release=SPOTTER_APP_RELEASE;
 if(!published.client_id)published.client_id=SPOTTER_CLIENT_ID;
 if(!published.updated_at_ms)published.updated_at_ms=spotterLastRemoteUpdate||Date.now();
 if(!published.circuit_id)published.circuit_id=String(spotterLiveState()?.circuit_id||spotterLiveState()?.selected_circuit||'');
 window.velocitySharedSpotterState=published;
 try{window.dispatchEvent(new CustomEvent('velocity:spotter-state',{detail:spotterClone(published)}))}catch(_){}
}
function spotterSame(a,b){return JSON.stringify(a??null)===JSON.stringify(b??null)}
function spotterMaxSharedKvNumber(snapshot){
 const objects=[...(snapshot?.queue||[]),...(snapshot?.maintenance||[]),...(snapshot?.incoming||[]),...Object.values(snapshot?.assignments||{})];
 return objects.reduce((max,item)=>Math.max(max,spotterKvNumber(item?.kv),spotterKvNumber(item?.returnedKv)),0);
}
function spotterRebaseCards(baseList,localList,remoteList,key){
 const b=Array.isArray(baseList)?baseList:[],l=Array.isArray(localList)?localList:[],r=Array.isArray(remoteList)?remoteList:[];
 const id=item=>String(item?.[key]||'');
 const baseMap=new Map(b.map(item=>[id(item),item]));
 const localMap=new Map(l.map(item=>[id(item),item]));
 const next=r.map(item=>spotterClone(item));
 const indexOf=(value)=>next.findIndex(item=>id(item)===value);
 for(const [keyId,oldItem] of baseMap){
  if(!keyId||localMap.has(keyId))continue;
  const position=indexOf(keyId);
  if(position>=0)next.splice(position,1); // local validation explicitly removed it
 }
 for(const item of l){
  const keyId=id(item);if(!keyId)continue;
  const old=baseMap.get(keyId);
  if(old&&spotterSame(old,item))continue;
  const position=indexOf(keyId);
  if(position<0){if(!old)next.push(spotterClone(item));continue}
  if(!old||spotterSame(next[position],old))next[position]=spotterClone(item);
 }
 return next;
}
function spotterRebaseFields(base,local,remote){
 // Two devices must not validate the same pit entrant independently. A
 // business transaction cannot be reconstructed by merging cards and teams.
 const baseIncoming=new Map((base?.incoming||[]).map(item=>[String(item?.id||''),item]));
 const localIncoming=new Set((local?.incoming||[]).map(item=>String(item?.id||'')));
 const remoteIncoming=new Set((remote?.incoming||[]).map(item=>String(item?.id||'')));
 for(const id of baseIncoming.keys()){
  if(id&&!localIncoming.has(id)&&!remoteIncoming.has(id))return null;
 }
 const reservedTeams=list=>new Map((list||[]).filter(item=>item?.status==='reserved'&&item?.reservedTeam).map(item=>[String(item.reservedTeam),String(item.kv||'')]));
 const baseReserved=reservedTeams(base?.queue),localReserved=reservedTeams(local?.queue),remoteReserved=reservedTeams(remote?.queue);
 for(const [team,kv] of localReserved){
  if(remoteReserved.has(team)&&remoteReserved.get(team)!==kv&&baseReserved.get(team)!==kv)return null;
 }
 // Reset is authoritative and must not resurrect old cards or assignments.
 if(remote?.configured===false&&Array.isArray(remote?.queue)&&!remote.queue.length&&
    Array.isArray(remote?.incoming)&&!remote.incoming.length&&base?.configured){
  return null;
 }
 if(local?.configured===false&&base?.configured){
  // Local explicit reset wins when safely retried on top of the latest revision.
  return {...spotterClone(local),app_release:SPOTTER_APP_RELEASE};
 }
 const out=spotterClone(remote||{});
 for(const [field,key] of [['queue','cardId'],['maintenance','cardId'],['incoming','id']]){
  if(!spotterSame(base?.[field],local?.[field]))
   out[field]=spotterRebaseCards(base?.[field],local?.[field],remote?.[field],key);
 }
 for(const field of ['assignments','incoming_queue_selections','last_driver_status']){
  const old=base?.[field]||{}, edited=local?.[field]||{}, server=remote?.[field]||{};
  if(spotterSame(old,edited))continue;
  const next=spotterClone(server);
  for(const key of new Set([...Object.keys(old),...Object.keys(edited)])){
   if(spotterSame(old[key],edited[key]))continue;
   if(spotterSame(old[key],server[key])){
    if(Object.prototype.hasOwnProperty.call(edited,key))next[key]=spotterClone(edited[key]);
    else delete next[key];
   }
  }
  out[field]=next;
 }
 const ignore=new Set(['queue','incoming','maintenance','assignments','incoming_queue_selections','last_driver_status','movement_log','revision','updated_at_ms','client_id','app_release','circuit_id','mutation_at_ms','next_kv_number']);
 for(const key of Object.keys(local||{})){
  if(ignore.has(key))continue;
  if(!spotterSame(base?.[key],local?.[key])&&spotterSame(base?.[key],remote?.[key]))out[key]=spotterClone(local[key]);
 }
 if(!spotterSame(base?.movement_log,local?.movement_log)){
  const previous=new Set((base?.movement_log||[]).map(x=>JSON.stringify(x)));
  const exists=new Set((out.movement_log||[]).map(x=>JSON.stringify(x)));
  const records=spotterClone(out.movement_log||[]);
  for(const item of (local?.movement_log||[])){
   const encoded=JSON.stringify(item);
   if(!previous.has(encoded)&&!exists.has(encoded)){records.unshift(spotterClone(item));exists.add(encoded)}
  }
  out.movement_log=records.slice(0,40);
 }
 const seenReserved=new Set();
 for(const item of (out.queue||[])){
  if(item?.status==='reserved'&&item.reservedTeam){
   if(seenReserved.has(String(item.reservedTeam)))return null;
   seenReserved.add(String(item.reservedTeam));
  }
 }
 out.next_kv_number=Math.max(Number(remote?.next_kv_number)||1,Number(local?.next_kv_number)||1,spotterMaxSharedKvNumber(out)+1);
 out.client_id=SPOTTER_CLIENT_ID;out.app_release=SPOTTER_APP_RELEASE;out.mutation_at_ms=Date.now();
 return out;
}
function spotterApplyRebasedSnapshot(value){
 spotterApplyingRemote=true;
 try{
  spotterState.queue=spotterClone(value.queue||[]);
  spotterState.maintenance=spotterClone(value.maintenance||[]);
  spotterState.incoming=spotterClone(value.incoming||[]);
  spotterState.assignments=spotterClone(value.assignments||{});
  spotterState.movementLog=spotterClone(value.movement_log||[]);
  spotterState.incomingQueueSelections=spotterClone(value.incoming_queue_selections||{});
  spotterState.nextKvNumber=Number(value.next_kv_number)||spotterState.nextKvNumber;
  spotterState.lastDriverStatus=spotterClone(value.last_driver_status||{});
  spotterState.monitorPrimed=Boolean(value.monitor_primed);
  spotterState.configured=Boolean(value.configured);
  spotterState.mode=Math.max(1,Math.min(3,Number(value.queue_mode)||1));
  if(Array.isArray(value.setup_karts))spotterState.setupKarts=spotterClone(value.setup_karts);
  if(Array.isArray(value.setup_queue_files))spotterState.setupQueueFiles=spotterClone(value.setup_queue_files);
  if(typeof value.kart_tracking_enabled==='boolean')spotterState.kartTrackingEnabled=value.kart_tracking_enabled;
  spotterState.freeMode=value.mode==='auto';
  spotterState.recalibrating=Boolean(value.recalibrating);
  spotterState.freeStartedAt=value.free_started_at||null;
  spotterState.freePitIns=Number(value.pit_ins)||0;
  spotterState.freePitOuts=Number(value.pit_outs)||0;
  spotterState.autoNextFile=Math.max(1,Math.min(spotterState.mode,Number(value.auto_next_file)||1));
  spotterPublishSharedState(value);
  if(document.body.classList.contains('current-spotter')){
   if(!spotterState.configured){spotterUiStep='mode';renderSpotterFoundation('mode')}
   else if(spotterUiStep==='live'||spotterUiStep==='recalibrate')spotterRenderCurrent();
  }
 }finally{spotterApplyingRemote=false}
}
async function spotterPushSharedState(){
 if(spotterPushInFlight){spotterPushQueued=true;return}
 spotterPushInFlight=true;spotterPushQueued=false;
 try{
  let edited=spotterSharedSnapshot();
  let confirmed=spotterConfirmedSnapshot?spotterClone(spotterConfirmedSnapshot):null;
  let revision=spotterServerRevision;
  for(let attempt=0;attempt<4;attempt++){
   const response=await fetch('/api/spotter-state',{method:'POST',headers:{'Content-Type':'application/json',...((typeof velocityDeviceHeaders==='function')?velocityDeviceHeaders():{})},body:JSON.stringify({spotter:edited,base_revision:revision}),cache:'no-store'});
   const payload=await response.json().catch(()=>({}));
   if(response.ok){
    spotterLastRemoteUpdate=Number(payload?.updated_at_ms)||Date.now();
    spotterServerRevision=Number(payload?.revision)||revision+1;
    spotterWorkspaceStatus=String(payload?.workspace_id||spotterWorkspaceStatus);
    spotterLaunchAwaitingServer=false;
    spotterSyncLastWriteAt=Date.now();spotterLastSyncError='';
    spotterConfirmedSnapshot=spotterClone({...edited,revision:spotterServerRevision,updated_at_ms:spotterLastRemoteUpdate});
    spotterPublishSharedState(spotterConfirmedSnapshot);spotterUpdateSyncBadge();
    return;
   }
   if(response.status!==409||!payload?.spotter||!Array.isArray(payload.spotter.queue)){
    spotterLastSyncError=payload?.expected?'Version obsolète : recharger l’application':`Écriture HTTP ${response.status}`;
    spotterUpdateSyncBadge();console.warn('[Spotter] écriture refusée',payload);
    if(response.status>=500){spotterPushQueued=true;spotterRetryDelayMs=2500}
    return;
   }
   const remote=payload.spotter;
   if(!confirmed&&Number(remote.revision)>0){
    // A fresh circuit may already have a blank versioned server snapshot.
    // Rebase the launch on it rather than discarding the user's three files.
    if(spotterLaunchAwaitingServer && edited.configured && !remote.configured &&
       !remote.queue.length && !remote.incoming.length && !remote.maintenance.length){
     revision=Number(remote.revision)||0;
     confirmed=spotterClone(remote);
     spotterConfirmedSnapshot=spotterClone(remote);
     spotterServerRevision=revision;
     edited={...edited,client_id:SPOTTER_CLIENT_ID,app_release:SPOTTER_APP_RELEASE,mutation_at_ms:Date.now()};
     continue;
    }
    spotterLaunchAwaitingServer=false;
    spotterApplyRemoteSnapshot(remote,{force:true});
    spotterLastSyncError='État distant déjà actif : vérifier la configuration avant relance';
    spotterUpdateSyncBadge();return;
   }
   const merged=spotterRebaseFields(confirmed||{},edited,remote);
   if(!merged){
    spotterApplyRemoteSnapshot(remote,{force:true});
    spotterLastSyncError='Conflit Quick Change : action concurrente annulée, état serveur rechargé';spotterUpdateSyncBadge();return;
   }
   revision=Number(remote.revision)||0;
   spotterServerRevision=revision;
   spotterConfirmedSnapshot=spotterClone(remote);
   confirmed=spotterClone(remote);
   edited=merged;
   spotterApplyRebasedSnapshot(merged);
   spotterLastSyncError='Conflit détecté : nouvelle tentative';spotterUpdateSyncBadge();
  }
  spotterLastSyncError='Conflit répété : nouvel essai dans 3s';spotterPushQueued=true;spotterRetryDelayMs=3000;spotterUpdateSyncBadge();
 }catch(error){
  spotterLastSyncError='Écriture impossible : reprise automatique';
  spotterPushQueued=true;spotterRetryDelayMs=2500;spotterUpdateSyncBadge();
  console.warn('[Spotter] Synchronisation impossible',error);
 }
 finally{
  spotterPushInFlight=false;
  if(spotterPushQueued)spotterScheduleSharedSync(spotterRetryDelayMs||120);
  spotterRetryDelayMs=0;
 }
}
function spotterScheduleSharedSync(delay=120){
 if(spotterApplyingRemote)return;
 spotterPushQueued=true;clearTimeout(spotterSyncTimer);
 spotterSyncTimer=setTimeout(()=>{spotterPushQueued=false;spotterPushSharedState()},Math.max(120,delay));
}

function saveSpotterFoundation(){
 spotterLocalMutationAt=Date.now();
 spotterPublishSharedState();
 spotterPersistLocalSnapshot();
 spotterScheduleSharedSync();
}

let spotterAddKartDraft=null;
let spotterRegistryPushTimer=null;
// V1811: a KV belongs to a specific race. Never upload a legacy/local registry
// until the server has resolved the current race id.
const SPOTTER_RUN_STORAGE_KEY=velocityWorkspaceStorageKey('velocity_spotter_registry_run_v1811');
let spotterRegistryRunId=localStorage.getItem(SPOTTER_RUN_STORAGE_KEY)||'';
let spotterRegistryReady=false;
let spotterRegistryUpdatedAt=0;
let spotterRegistryWriteInFlight=false;
let spotterRegistryLoading=null;
// V1854: SQL registry availability and KV collection are independent states.
let spotterRegistrySyncState='connecting';
let spotterRegistrySyncLastSuccess=0;
let spotterRegistrySyncFailures=0;
let spotterRegistryNextRetryAt=0;
function spotterRegistrySetSyncState(state){
 spotterRegistrySyncState=state;
 if(state==='online'){
  spotterRegistrySyncLastSuccess=Date.now();spotterRegistrySyncFailures=0;spotterRegistryNextRetryAt=0;
 }else if(state==='offline'){
  spotterRegistrySyncFailures+=1;
  spotterRegistryNextRetryAt=Date.now()+Math.min(30000,1000*Math.pow(2,Math.min(5,spotterRegistrySyncFailures)));
 }
 const badge=(typeof document!=='undefined'&&typeof document.querySelector==='function')?document.querySelector('[data-spotter-registry-sync]'):null;
 if(badge){badge.textContent=state==='online'?'REGISTRE SYNCHRONISÉ':state==='offline'?'REGISTRE EN RECONNEXION':'SYNCHRONISATION…';badge.style.color=state==='offline'?'#ffa96e':'#83e0b0';}
}
function spotterRegistryIsSynced(){return spotterRegistryReady&&spotterRegistrySyncState==='online'}

// When a new course was explicitly created, ignore in-flight GETs from its predecessor.
let spotterRegistryExplicitRunGuard='';
function spotterRegistryBackupLocal(previousId){
 const content=spotterState.kartRegistry||{};
 if(!Object.keys(content).length)return;
 try{
  const key=velocityWorkspaceStorageKey('velocity_kv_unsorted_backup_'+Date.now());
  localStorage.setItem(key,JSON.stringify({previousRunId:previousId||'ancien registre non identifié',savedAt:new Date().toISOString(),registry:content}));
 }catch(error){console.warn('[Spotter] Sauvegarde locale KV impossible',error)}
}
// V1813: like the stable V1799 registry, never replace a visible table with
// a transient empty response. Only a VERIFIED new run may clear its history.
async function spotterPullRegistry({forceServer=false}={}){
 if(spotterRegistryLoading)return spotterRegistryLoading;
 spotterRegistryLoading=(async()=>{
  try{
   const requestedCircuit=spotterCurrentCircuit();
   const read=async()=>{
    const response=await fetch('/api/spotter-registry',{cache:'no-store',
     headers:{'X-Velocity-KV-Circuit':requestedCircuit}});
    if(!response.ok)throw new Error('HTTP '+response.status);
    const payload=await response.json();
    if(requestedCircuit!==spotterCurrentCircuit()||String(payload?.circuit_id||'')!==requestedCircuit)
     throw new Error('Contexte circuit modifié pendant la synchronisation KV');
    if(!payload?.ok||!payload.run_id||!payload.registry||
       typeof payload.registry!=='object'||Array.isArray(payload.registry))
     throw new Error('Contexte course KV invalide');
    return payload;
   };
   let payload=await read();
   let remoteRun=String(payload.run_id);
   if(spotterRegistryExplicitRunGuard&&remoteRun!==spotterRegistryExplicitRunGuard){
    console.warn('[Spotter] Ancienne lecture KV ignoree apres creation de course');
    return false;
   }
   if(remoteRun===spotterRegistryExplicitRunGuard)spotterRegistryExplicitRunGuard='';
   let newRun=spotterRegistryRunId!==remoteRun;
   if(newRun&&spotterRegistryRunId&&Object.keys(spotterState.kartRegistry||{}).length){
    // An alternate Render worker must not make 14 KV / 0 KV oscillate.
    // A real race change is stable on TWO independent SQL reads.
    const verified=await read();
    if(String(verified.run_id)!==remoteRun){
     console.warn('[Spotter] Contexte KV incohérent, ancien tableau conservé');
     return false;
    }
    payload=verified;
   }
   if(newRun){
    spotterRegistryBackupLocal(spotterRegistryRunId);
    spotterState.kartRegistry={};
    spotterRegistryRunId=remoteRun;
    spotterRegistryUpdatedAt=0;
    spotterSafeLocalSet(SPOTTER_RUN_STORAGE_KEY,remoteRun);
    clearTimeout(spotterRegistryPushTimer);spotterRegistryPushTimer=null;
   }
   // The registry response is authoritative for BOTH physical identity and
   // the scoring epoch. Do not invent independent epochs per Render worker.
   if(payload.kart_scoring_epoch===remoteRun){
    window.velocityKartScoringStatus=payload.kart_scoring_status||'';
    window.velocityKartScoredCount=Number(payload.kart_scored_count)||0;
    window.velocityKartServerScope={runId:remoteRun,epoch:remoteRun,
     mode:payload.kart_mode||'',circuitId:payload.circuit_id||'',
     workspaceId:String(payload.workspace_id||window.VELOCITY_WORKSPACE_ID||((typeof spotterLiveState==='function')?spotterLiveState()?.workspace?.id:'')||'')};
    const live=spotterLiveState();
    if(live){live.kart_scoring_epoch=remoteRun;live.kart_setup_mode=payload.kart_mode||null;}
   }
   spotterRegistryReady=true;
   spotterRegistrySetSyncState('online');
   if(!spotterRegistryPushTimer&&!spotterRegistryWriteInFlight){
    spotterRegistryUpdatedAt=Number(payload.registry_updated_at_ms)||0;
    const incoming=payload.registry;
    const oldCount=Object.keys(spotterState.kartRegistry||{}).length;
    const newCount=Object.keys(incoming).length;
    if(!forceServer&&!newRun&&oldCount>0&&newCount<oldCount){
     // An empty snapshot with the SAME run_id is not a new race. SQL
     // registry histories grow during a race; do not blank the table.
     console.warn('[Spotter] Réponse KV incomplète ignorée (même course)');
    }else{
     spotterState.kartRegistry=spotterClone(incoming);
     spotterPublishKartScoreReference();
     spotterReconcilePendingSpareKv();
     // KV registry is server-authoritative and deliberately not stored locally.
    }
   }
   spotterReconcilePendingSpareKv();
   return true;
  }catch(error){
   // Network failures do not invalidate the last reliable registry.
   spotterRegistrySetSyncState('offline');
   console.warn('[Spotter] Registre KV non actualisé, dernier état conservé',error);
   return false;
  }finally{spotterRegistryLoading=null}
 })();
 return spotterRegistryLoading;
}
async function spotterPushRegistry(){
 clearTimeout(spotterRegistryPushTimer);spotterRegistryPushTimer=null;
 if(!spotterRegistryReady||!spotterRegistryRunId)return;
 if(spotterRegistryWriteInFlight){spotterScheduleRegistryPush();return}
 spotterRegistryWriteInFlight=true;
 const sentRun=spotterRegistryRunId;
 const sentSnapshot=spotterClone(spotterState.kartRegistry||{});
 try{
  const response=await fetch('/api/spotter-registry',{
   method:'POST',headers:spotterKvHeaders(true),
   body:JSON.stringify({run_id:sentRun,base_updated_at_ms:spotterRegistryUpdatedAt,registry:sentSnapshot})
  });
  const payload=await response.json().catch(()=>({}));
  if(response.status===409){
   // Never retry a stale full KV snapshot. Preserve the unsaved client
   // snapshot as a local backup, then adopt the authoritative SQL state.
   spotterRegistryBackupLocal(sentRun);
   spotterRegistryReady=false;
   spotterRegistryUpdatedAt=0;
   console.warn('[Spotter] CONFLIT KV: écriture annulée, copie locale préservée');
   spotterLastSyncError='Conflit registre KV : serveur prioritaire';spotterUpdateSyncBadge();
  }else if(response.ok){
   spotterRegistryUpdatedAt=Number(payload.registry_updated_at_ms)||spotterRegistryUpdatedAt;
   if(payload.history_merge_only){
    // The server only appended previously unknown passage events. It kept
    // authoritative NOTE, POT/REC and trace untouched. Do not put an old
    // full snapshot back into the server after this reconciliation.
    const latest=spotterClone(spotterState.kartRegistry||{});
    const canonical=spotterClone(payload.registry||{});
    let pendingNewEvents=0;
    Object.entries(latest).forEach(([kv,row])=>{
     const sent=sentSnapshot[kv]||{};
     const sentIds=new Set((sent.history||[]).map(e=>`${e.team}|${e.at}`));
     const additions=(row.history||[]).filter(e=>!sentIds.has(`${e.team}|${e.at}`));
     if(!additions.length)return;
     if(!canonical[kv])canonical[kv]={kv,trace:'active',history:[]};
     const seen=new Set((canonical[kv].history||[]).map(e=>`${e.team}|${e.at}`));
     additions.forEach(e=>{const key=`${e.team}|${e.at}`;if(!seen.has(key)){
      canonical[kv].history.push(e);seen.add(key);pendingNewEvents++;
     }});
     canonical[kv].history.sort((a,b)=>(Number(a.at)||0)-(Number(b.at)||0));
    });
    // The designated Apex observer may receive newer scoring data while the
    // POST is pending. Preserve only observations made AFTER the snapshot was
    // sent and newer than the data already accepted by the server.
    if(spotterMonitorLeaseOwner){
     Object.entries(latest).forEach(([kv,row])=>{
      const sentSpeed=sentSnapshot[kv]?.speed;
      const currentSpeed=row?.speed;
      const serverSpeed=canonical[kv]?.speed;
      if(!canonical[kv]||!currentSpeed||spotterSame(currentSpeed,sentSpeed))return;
      const currentAt=Number(currentSpeed.updatedAt)||0;
      if(currentAt>(Number(sentSpeed?.updatedAt)||0)&&
         currentAt>(Number(serverSpeed?.updatedAt)||0)){
       canonical[kv].speed=spotterClone(currentSpeed);
       pendingNewEvents++;
      }
     });
    }
    if(sentRun===spotterRegistryRunId){
     spotterState.kartRegistry=canonical;
     spotterPublishKartScoreReference();
     
     // Server holds KV history; never duplicate it into the browser cache.
     if(pendingNewEvents)spotterScheduleRegistryPush();
    }
    console.info('[Spotter] Passages KV concurrents conservés sur Render',payload.history_events_added||0);
   }else{
    // A live lap can update the registry during an in-flight upload.
    spotterPublishKartScoreReference();
    if(!spotterSame(sentSnapshot,spotterState.kartRegistry||{}))spotterScheduleRegistryPush();
   }
  }else{
   console.warn('[Spotter] Registre KV refusé',response.status,payload);
   spotterLastSyncError='Écriture registre refusée';spotterUpdateSyncBadge();
  }
 }catch(error){console.warn('[Spotter] Synchronisation registre KV impossible',error)}
 finally{
  spotterRegistryWriteInFlight=false;
  if(!spotterRegistryReady){
   if(spotterRegistryLoading)await spotterRegistryLoading;
   await spotterPullRegistry({forceServer:true});
  }
 }
}
function spotterPublishKartScoreReference(){
 // Snapshot is race-scoped and must match the epoch of the Apex scoring engine.
 // A physical score is deterministic once all clients receive this snapshot.
 window.velocityKartScoreSharedSnapshot={runId:spotterRegistryRunId,
  epoch:String((typeof spotterLiveState==='function'?spotterLiveState():null)?.kart_scoring_epoch||''),
  registry:spotterClone(spotterState.kartRegistry||{}),at:Date.now()};
}
function spotterScheduleRegistryPush(){
 if(!spotterRegistryReady||!spotterRegistryRunId)return;
 clearTimeout(spotterRegistryPushTimer);
 spotterRegistryPushTimer=setTimeout(spotterPushRegistry,180);
}
function spotterValidScore(score){return score!==null&&score!==undefined&&String(score).trim()!==''&&Number.isFinite(Number(score))&&Number(score)>=0&&Number(score)<=100}
function spotterScoreTone(score){const value=spotterValidScore(score)?Number(score):NaN;return !Number.isFinite(value)?'unknown':value>=98?'gold':value>=90?'green':value>=80?'orange':'red'}
function spotterRegistryEnsure(kv){if(!spotterRegistryReady)return null;const key=String(kv||'').trim();if(!key)return null;if(!spotterState.kartRegistry[key])spotterState.kartRegistry[key]={kv:key,history:[],trace:'active',createdAt:Date.now()};return spotterState.kartRegistry[key]}
function spotterRegistryHistoricalStoredLabel(team){
 const raw=String(team||'').trim();
 const driver=spotterDriverByKey(raw);
 const candidate=String((driver?spotterStableTeamLabel(driver,''):'')||spotterState.assignments?.[raw]?.teamLabel||'').trim();
 return candidate&&!/^apex:\d+$/.test(candidate)&&candidate!=='—'?candidate:null;
}
// V1828 : an initial-live event describes the team at observation start,
// not an immutable proof of the kart's first-ever relay. Only an explicit
// confirmed pit-out can supersede this synthetic event.
function spotterRegistryAppend(kv,team,score=null,{source='spotter'}={}){
 if(!spotterState.kartTrackingEnabled||!spotterRegistryReady)return;
 const row=spotterRegistryEnsure(kv);if(!row)return;
 row.trace='active';delete row.interruptedAt;
 const raw=String(team||'').trim();if(!raw||raw==='Initialisation')return;
 const teamLabel=spotterRegistryHistoricalStoredLabel(raw);
 if(!Array.isArray(row.history))row.history=[];
 const explicitTransfer=source==='pit_out';
 const last=row.history[row.history.length-1];
 if(last&&last.team===raw){
  // Keep the physical kart score authoritative for an existing relay.
  if(teamLabel)last.teamLabel=teamLabel;
  last.updatedAt=Date.now();spotterScheduleRegistryPush();return;
 }
 // If a synthetic observation of this team was written before another
 // confirmed relay, don't leave it as RELAIS 1 when a genuine pit-out of
 // this same team has subsequently been recorded. Never rewrite real events.
 if(explicitTransfer){
  const syntheticIndex=row.history.findIndex(e=>e?.team===raw&&e?.source==='initial-live');
  if(syntheticIndex>=0&&syntheticIndex<row.history.length-1){
   const synthetic=row.history.splice(syntheticIndex,1)[0];
   row.history.push({team:raw,teamLabel:teamLabel||synthetic.teamLabel||null,
    score:spotterValidScore(score)?Math.round(Number(score)):synthetic.score??null,
    at:Date.now(),source:'pit_out',supersedesInitialAt:synthetic.at});
   // A new physical assignment invalidates the old provisional owner.
   if(row.autoProvisional){row.autoTeamKey=raw;row.autoProvisional=false;}
   spotterScheduleRegistryPush();return;
  }
 }
 row.history.push({team:raw,teamLabel,score:spotterValidScore(score)?Math.round(Number(score)):null,at:Date.now(),source});
 if(explicitTransfer&&row.autoProvisional){row.autoTeamKey=raw;row.autoProvisional=false;}
 spotterScheduleRegistryPush();
}
// History scores belong to the server Recorder; old browser score mutation removed.
// V1836 — Physical KV identity is resolved from THIS race's SQL registry.
function velocityKartIdentityForDriver(driver){
 const teamKey=spotterDriverKey(driver);
 if(!teamKey||!spotterRegistryReady||!spotterRegistryRunId)return null;
 // A stale local registry or a changed scoring epoch must never identify a kart.
 const scope=window.velocityKartServerScope||{};
 if(String(scope.runId||'')!==String(spotterRegistryRunId)||
    String(scope.epoch||'')!==String(spotterRegistryRunId)||
    String(scope.circuitId||'')!==String(spotterCurrentCircuit()))return null;
 // The SQL registry for THIS run is the only source of KV identities.
 // A cached Quick Change assignment from a previous run is not proof.
 const registry=spotterState.kartRegistry||{};
 const shared=window.velocitySharedSpotterState||{};
 const candidates=[];
 const local=spotterState.assignments?.[teamKey];
 const remote=shared.assignments?.[teamKey];
 for(const assignment of [local,remote]){
  if(!assignment?.kv)continue;
  const kv=String(assignment.kv);
  const row=registry[kv];
  if(!row||row.trace==='interrupted'||row.trace==='superseded')continue;
  // An old assignment cannot claim a KV provisionally allocated to another team.
  if(row.autoProvisional&&row.autoTeamKey&&row.autoTeamKey!==teamKey)continue;
  const verified=assignment.status==='track'&&!assignment.pendingReplacementKv&&!assignment.estimated;
  if(verified)candidates.push({kv,teamKey,verified:true,provisional:false});
 }
 // The latest confirmed server assignment is authoritative, regardless of
 // whether this browser has ever used Spotter drag-and-drop.
 const confirmed=Object.entries(registry).find(([,row])=>{
  if(!row||row.autoProvisional||row.trace==='interrupted'||row.trace==='superseded')return false;
  const history=Array.isArray(row.history)?row.history:[];
  return history.length&&history[history.length-1]?.team===teamKey;
 });
 if(confirmed)return {kv:String(confirmed[0]),teamKey,verified:true,provisional:false};
 // A confirmed physical transfer wins, otherwise the SQL provisional
 // allocation is authoritative for both the registry and Analyzer.
 if(candidates.length)return candidates[0];
 const provisional=Object.entries(registry).find(([,row])=>
  row?.autoProvisional&&row.autoTeamKey===teamKey&&row.trace!=='interrupted');
 if(provisional)return {kv:String(provisional[0]),teamKey,verified:false,provisional:true};
 // A few Apex session formats temporarily omit/renumber apex_row. In that case
 // link ONLY a uniquely named current registry owner in the SAME SQL run.
 // Never infer ownership from a physical Apex kart number or an old relay.
 const label=spotterReliableIdentityLabel(driver);
 if(label){
  const live=(spotterLiveState()?.drivers||[]);
  const duplicateLive=live.filter(d=>spotterReliableIdentityLabel(d)===label);
  if(duplicateLive.length===1){
   const matches=Object.entries(registry).filter(([,row])=>{
    if(!row||row.trace==='interrupted'||row.trace==='superseded')return false;
    const history=Array.isArray(row.history)?row.history:[];
    const latest=history[history.length-1];
    return latest&&spotterReliableIdentityLabel({driver:latest.teamLabel})===label;
   });
   if(matches.length===1){
    const [kv,row]=matches[0];
    return {kv:String(kv),teamKey,verified:!row.autoProvisional,provisional:!!row.autoProvisional};
   }
  }
 }
 return null;
}
function spotterReliableIdentityLabel(driver){
 const label=String(driver?.team||driver?.driver||driver?.name||'').trim();
 return label&&label!=='—'&&!/^apex:\d+$/i.test(label)?label.toLocaleLowerCase():'';
}
window.velocityKartIdentityForDriver=velocityKartIdentityForDriver;
// V1826 : une seule resolution de note pour le registre et Analyzer.
// Les KV provisoires sont identifies par le registre SQL de la course active.
function velocityKartUnifiedRating(driver,rankings=null){
 const identity=velocityKartIdentityForDriver(driver);
 if(!identity?.kv)return {kv:null,value:null,provisional:false};
 const kv=String(identity.kv);
 const row=spotterState.kartRegistry?.[kv];
 if(!row||row.trace==='interrupted'||row.trace==='superseded')return {kv:null,value:null,provisional:false};
 // The Analyzer ranking and the Karts panel read the SAME server recent pace.
 const speed=row.speed||{};
 const reference=Number(speed.reference);
 const recent=Number(speed.recent);
 const current=speed.recent!=null&&speed.source==='server-recorder'&&String(speed.epoch||'')===String(spotterRegistryRunId)&&Number.isFinite(reference)&&reference>0&&Number.isFinite(recent)
  ?Math.round(Math.max(0,Math.min(100,100-1000*(recent/reference-1)))*10)/10:null;
 return {kv,value:current,provisional:current!==null&&Boolean(speed.provisional||row.autoProvisional)};
}
window.velocityKartUnifiedRating=velocityKartUnifiedRating;
window.velocityKartRegistryLiveAssignment=function(kv){
 const row=spotterState.kartRegistry?.[String(kv)];
 if(!row||row.trace==='interrupted'||row.trace==='superseded')return null;
 const drivers=(typeof spotterLiveState==='function'?spotterLiveState()?.drivers:null)||[];
 const driver=drivers.find(d=>velocityKartIdentityForDriver(d)?.kv===String(kv));
 return driver?{driver,team:driver.driver||'',kv:String(kv)}:null;
};

function velocityKartDisplayAssignment(kv){
 const team=Object.entries(spotterState.assignments||{}).find(([,item])=>item?.kv===kv&&item.status==='track');
 if(team)return {team:spotterStableTeamLabel(spotterFindDriver(team[0]),team[1].teamLabel||team[0]),status:'EN PISTE'};
 const queued=[...(spotterState.queue||[]),...(spotterState.maintenance||[])].find(item=>item?.kv===kv);
 return {team:queued?.lastTeam||'',status:queued?.status==='maintenance'?'MÉCANIQUE':'EN FILE'};
}
window.velocityKartDisplayAssignment=velocityKartDisplayAssignment;

function spotterRegistryClearSpeeds(){
 Object.values(spotterState.kartRegistry||{}).forEach(row=>{if(row)delete row.speed});
 // Le serveur efface aussi les scores de l'ancien epoch ; conserver le suivi des KV.
}
window.spotterRegistryClearSpeeds=spotterRegistryClearSpeeds;
// V1855: retired legacy tracking activation and registry UI. Shared kart identity and score engines remain.
function spotterRegistryShortTeam(value){
 const full=spotterDisplayName(value),letters=Array.from(full);
 return letters.length>30?letters.slice(0,29).join('')+'…':full;
}
function spotterRegistryFormatChrono(value){
 if(value===null||value===undefined||String(value).trim()===''||String(value).trim()==='—')return '—';
 const raw=String(value).trim().replace(/s$/i,'');
 if(/^\d+:\d{2}\.\d{3}$/.test(raw))return raw;
 if(!/^\d+(?:\.\d+)?$/.test(raw))return String(value);
 const numeric=Number(raw);
 if(!Number.isFinite(numeric)||numeric<=0)return '—';
 const millis=Math.round(numeric*1000);
 const min=Math.floor(millis/60000),sec=Math.floor(millis%60000/1000),ms=millis%1000;
 return `${min}:${String(sec).padStart(2,'0')}.${String(ms).padStart(3,'0')}`;
}
function spotterRegistryTrackSeconds(driver){
 // En piste = temps du RELAIS COURANT, jamais temps écoulé depuis le début de course.
 if(!driver||driver.status==='pit')return null;
 const raw=driver.track_timer??driver.on_track_timer??driver.on_track??null;
 if(raw===null||raw===undefined||String(raw).trim()==='')return null;
 if(typeof raw==='number')return Number.isFinite(raw)&&raw>=0?raw:null;
 const value=String(raw).trim();
 const sections=value.split(':');
 if(sections.some(part=>!/^\d+$/.test(part)))return null;
 if(sections.length===3)return Number(sections[0])*3600+Number(sections[1])*60+Number(sections[2]);
 // Apex affiche H:MM dans EN PISTE (0:47 = 47 minutes), pas MM:SS.
 if(sections.length===2)return Number(sections[0])*3600+Number(sections[1])*60;
 return sections.length===1?Number(sections[0]):null;
}
function spotterRegistryTrackLabel(seconds){
 if(!Number.isFinite(seconds)||seconds<0)return '—';
 const total=Math.floor(seconds),h=Math.floor(total/3600),m=Math.floor(total%3600/60),s=total%60;
 return `${h}:${String(m).padStart(2,'0')}:${String(s).padStart(2,'0')}`;
}
function spotterRegistryCurrent(kv){
 const assignment=Object.entries(spotterState.assignments||{}).find(([,a])=>a?.kv===kv&&a.status==='track'&&!a.pendingReplacementKv&&!a.estimated);
 if(!assignment)return {driver:null,team:'—',kart:'—',last:'—',laps:null,seconds:null};
 const driver=spotterFindDriver(assignment[0]);
 return {driver,team:spotterStableTeamLabel(driver,assignment[1].teamLabel||assignment[0]),
  kart:String(driver?.apex||driver?.kart||assignment[1]?.apexKart||'—'),
  last:String(driver?.last||driver?.last_lap||'—'),laps:driver?.laps??null,seconds:spotterRegistryTrackSeconds(driver)};
}
// Les lignes LIVE sont une VUE EPHEMERE du flux Apex : elles ne créent
// aucun KV, aucune affectation, et ne sont jamais envoyées au registre SQL.
// Seul un KV déjà lié et vérifié par Spotter peut être associé au pilote.
let spotterRegistryAutoSeedAt=0;
let spotterRegistryAutoSeedBusy=false;
async function spotterRegistrySeedLiveTeams(){
 if(!spotterRegistryReady||!spotterRegistryRunId||spotterRegistryAutoSeedBusy||
    Date.now()-spotterRegistryAutoSeedAt<5000)return;
 const drivers=spotterLiveState()?.drivers||[];
 if(!Array.isArray(drivers)||!drivers.length)return;
 const teams=drivers.map(driver=>({key:spotterDriverKey(driver),
  label:spotterRegistryLiveTeamName(driver,null),kart:String(driver.apex||driver.kart||'')}))
  .filter(item=>item.key);
 if(!teams.length)return;
 spotterRegistryAutoSeedAt=Date.now();spotterRegistryAutoSeedBusy=true;
 try{
  const response=await fetch('/api/spotter-registry/seed-live',{method:'POST',
   headers:{'Content-Type':'application/json'},body:JSON.stringify({run_id:spotterRegistryRunId,teams})});
  if(response.ok){const payload=await response.json();
   if(payload.ok&&payload.run_id===spotterRegistryRunId&&!spotterRegistryPushTimer&&!spotterRegistryWriteInFlight){
    spotterState.kartRegistry=payload.registry;
    spotterRegistryUpdatedAt=Number(payload.registry_updated_at_ms)||spotterRegistryUpdatedAt;
    spotterPublishKartScoreReference();
   }
  }
 }catch(error){console.warn('[Spotter] Attribution KV provisoire différée',error)}
 finally{spotterRegistryAutoSeedBusy=false}
}
// V1832: names are presentation metadata. A partial Apex frame must not
// erase the last reliable team name for the same row within this registry run.
const spotterRegistryTeamNames=new Map();
let spotterRegistryTeamNamesRun=null;
function spotterRegistryReliableName(value){
 const name=String(value||'').trim();
 return name&&name!=='—'&&!/^apex:\d+$/i.test(name)?name:'';
}
function spotterRegistryLiveTeamName(driver,kv){
 if(spotterRegistryTeamNamesRun!==spotterRegistryRunId){
  spotterRegistryTeamNames.clear();spotterRegistryTeamNamesRun=spotterRegistryRunId;
 }
 const key=spotterDriverKey(driver);
 const fresh=spotterRegistryReliableName(spotterStableTeamLabel(driver,''));
 const history=kv?spotterState.kartRegistry?.[kv]?.history:[];
 const latest=Array.isArray(history)?history[history.length-1]:null;
 const saved=latest&&String(latest.team)===String(key)
  ?spotterRegistryReliableName(latest.teamLabel):'';
 const name=fresh||spotterRegistryTeamNames.get(key)||saved||'—';
 if(name!=='—'&&key)spotterRegistryTeamNames.set(key,name);
 return name;
}
function spotterRegistryLiveRows(){
 const live=spotterLiveState();
 const drivers=Array.isArray(live?.drivers)?live.drivers:[];
 const used=new Set();
 const liveRankings=(typeof window!=='undefined'&&typeof window.velocityKartScoreRankings==='function'
  ?window.velocityKartScoreRankings():[]).filter(item=>String(item.id||'').startsWith('LIVE:')&&
   item.recentScore!==null&&item.recentScore!==undefined&&Number.isFinite(Number(item.recentScore)));
 const liveByKey=new Map(liveRankings.map(item=>[String(item.id),item]));
 // Une reference LIVE a un sens relatif seulement si >=2 machines sont observées.
 const comparable=liveRankings.length>=2;
 return drivers.filter(driver=>{
  const key=spotterDriverKey(driver);
  if(!key||used.has(key))return false;
  used.add(key);return true;
 }).map(driver=>{
  const identity=typeof window.velocityKartIdentityForDriver==='function'?window.velocityKartIdentityForDriver(driver):null;
  const confirmedKv=identity?.verified&&identity?.kv&&spotterState.kartRegistry?.[identity.kv]?identity.kv:null;
  const autoKv=Object.entries(spotterState.kartRegistry||{}).find(([,row])=>
   row?.autoProvisional&&row.autoTeamKey===spotterDriverKey(driver))?.[0]||null;
  const kv=confirmedKv||autoKv;
  const current={driver,team:spotterRegistryLiveTeamName(driver,kv),kart:String(driver.apex||driver.kart||'—'),
   last:String(driver.last||driver.last_lap||'—'),laps:driver.laps??null,seconds:spotterRegistryTrackSeconds(driver)};
  const liveEstimate=!confirmedKv&&comparable?liveByKey.get(`LIVE:${spotterDriverKey(driver)}`):null;
  const rating=liveEstimate?{value:Number(liveEstimate.recentScore),provisional:true,liveOnly:true}:null;
  return {key:`LIVE:${spotterDriverKey(driver)}`,kv,driver,current,position:Number(driver.pos)||99999,rating};
 });
}
// NOTE: un score physique officiel vient du référentiel partagé KV.
// Une vitesse REC sur 1 à 7 tours peut produire une note *PROVISOIRE*,
// sans écraser le POT confirmé ni l'historique de relais.
function spotterRegistryRating(kv){
 if(!kv)return {value:null,provisional:false};
 const rankings=typeof window!=='undefined'&&typeof window.velocityKartScoreRankings==='function'?window.velocityKartScoreRankings():[];
 const entry=rankings.find(item=>String(item.kv||'')===String(kv));
 const official=entry&&!entry.localReference&&spotterValidScore(entry.potential)?Number(entry.potential):null;
 if(official!==null)return {value:official,provisional:Boolean(spotterState.kartRegistry?.[String(kv)]?.autoProvisional)};
 const recent=entry&&spotterValidScore(entry.recentScore)?Number(entry.recentScore):null;
 if(recent!==null)return {value:recent,provisional:true};
 const persisted=spotterKartPotential(kv);
 return {value:spotterValidScore(persisted)?Number(persisted):null,provisional:false};
}

// V1831: NOTE KART is historical potential; NOTE RELAIS is the current
// relay's recent pace, evaluated against the SAME physical-kart reference.
// A relay never inherits the best-ever kart rating.
// Relay score writing is owned by the Session Course recorder on Render.
// The Spotter UI reads immutable SQL results and never publishes browser scores.

function spotterRegistryHistoricalName(entry){
 const raw=String(entry?.team||'').trim();
 const saved=String(entry?.teamLabel||'').trim();
 if(saved&&!/^apex:\d+$/.test(saved))return saved;
 const driver=spotterDriverByKey(raw);
 const resolved=driver?spotterStableTeamLabel(driver,''):'';
 if(resolved&&resolved!=='—'&&!/^apex:\d+$/.test(resolved))return resolved;
 const assigned=spotterState.assignments?.[raw];
 const assignedName=String(assigned?.teamLabel||'').trim();
 if(assignedName&&!/^apex:\d+$/.test(assignedName))return assignedName;
 // Les anciens enregistrements sans correspondance restent identifiables, sans inventer de nom.
 return raw||'—';
}
// V1825: prechargement non bloquant de STATS Apex pour le registre.
// Les tours anterieurs a l'identification physique restent des preuves
// d'equipe PROVISOIRES : ne jamais les injecter dans le score KV officiel.
const spotterStatsWarmCache=new Map();
let spotterStatsWarmToken=0;
function spotterStatsWarmKey(driver){
 const live=spotterLiveState();
 return [String(live?.circuit_id||''),String(live?.session_id||live?.session||''),
  String(driver?.apex_row||''),String(driver?.driver||'')].join('|');
}
function spotterStatsWarmValue(driver){
 const item=spotterStatsWarmCache.get(spotterStatsWarmKey(driver));
 return item&&Date.now()-item.at<180000?item:null;
}
async function spotterWarmRegistryStats(){
 // Reutilise exactement la requete STATS de l'Analyzer, sans modifier ses calculs.
 if(typeof apexHistoryRequest!=='function'||typeof parseApexTeamData!=='function')return;
 const token=++spotterStatsWarmToken;
 const drivers=(spotterLiveState()?.drivers||[]).filter(d=>Number(d.apex_row)>0);
 const pending=drivers.filter(d=>!spotterStatsWarmValue(d));
 let cursor=0;
 const worker=async()=>{
  while(cursor<pending.length&&token===spotterStatsWarmToken){
   const driver=pending[cursor++],row=Number(driver.apex_row),key=spotterStatsWarmKey(driver);
   try{
    // Une seule fenetre de 30 tours par equipe, deux requetes simultanees max.
    // Aucune relecture de l'historique complet, ni polling permanent.
    const raw=await apexHistoryRequest(`D#-30#D${row}.L#-999#D${row}.P#2#D${row}.B#1#D${row}.INF`);
    if(token!==spotterStatsWarmToken)return;
    const laps=parseApexTeamData(raw,row).laps||[];
    const valid=laps.filter(l=>Number(l.lapTime)>20000&&Number(l.lapTime)<400000);
    if(!valid.length)continue;
    // Reutiliser les FONCTIONS du moteur existant, sans nouvelle formule.
    // Evaluation temporaire, non stockee dans un profil physique KV.
    const chronological=valid.slice().reverse().map(l=>({serial:Number(l.lap),seconds:Number(l.lapTime)/1000}));
    const scratch={recentRaw:chronological.slice(-10),windows:[],best:null,recent:null,
     recentProvisional:true,confirmed:false,relay:0,team:key};
    if(typeof velocityKartScoreEvaluate==='function'){
     for(let i=0;i<chronological.length;i++){
      scratch.recentRaw=chronological.slice(Math.max(0,i-9),i+1);
      velocityKartScoreEvaluate(scratch);
     }
    }
    spotterStatsWarmCache.set(key,{at:Date.now(),best:scratch.best?.seconds??null,
     recent:scratch.recent??null,count:valid.length,source:'apex-stats-provisional'});
   }catch(error){console.warn('[Spotter] STATS provisoires indisponibles',row,error)}
  }
 };
 await Promise.all([worker(),worker()]);
}
// V7.2.1795 — Mode de course dans Spotter, jamais sur la Home générale.
// Le choix utilise l'API et le moteur de la V1794 ; pas d'état local concurrent.
function spotterKartModeLabel(){
 const mode=typeof velocityKartScoreMode==='function'?velocityKartScoreMode():null;
 return mode==='fixed'?'KART FIXE':mode==='quick'?'QUICK CHANGE':'À DÉFINIR';
}
function spotterOpenKartModeDialog(){
 document.getElementById('spotterKartModeOverlay')?.remove();
 document.body.insertAdjacentHTML('beforeend',`<div class="spotter-kart-mode-overlay" id="spotterKartModeOverlay" role="presentation" onclick="if(event.target===this)spotterCloseKartModeDialog()">
 <section class="spotter-kart-mode-panel" role="dialog" aria-modal="true" aria-labelledby="spotterKartModeTitle">
  <div class="spotter-kart-mode-head"><h2 id="spotterKartModeTitle">MODE DE COURSE</h2><button type="button" class="spotter-kart-mode-close" onclick="spotterCloseKartModeDialog()" aria-label="Fermer">×</button></div>
  <p class="spotter-kart-mode-hint">Gestion des machines en endurance. Cette option ne concerne pas les courses Sprint ou Qualification.</p>
  <div class="spotter-kart-mode-options">
   <button type="button" class="spotter-kart-mode-choice" data-velocity-kart-mode-option="fixed" aria-pressed="false" onclick="velocitySetKartMode('fixed')"><strong>KART FIXE</strong><span>Même machine pour chaque équipe pendant la course</span></button>
   <button type="button" class="spotter-kart-mode-choice" data-velocity-kart-mode-option="quick" aria-pressed="false" onclick="velocitySetKartMode('quick')"><strong>QUICK CHANGE</strong><span>Machines suivies par identifiant KV dans le registre Spotter</span></button>
  </div>
  <p id="velocityKartModeNotice" class="spotter-kart-mode-notice" aria-live="polite"></p>
  <div class="spotter-kart-mode-actions"><button type="button" class="spotter-kart-mode-done" onclick="spotterCloseKartModeDialog()">FERMER</button></div>
 </section></div>`);
 if(typeof velocityRenderKartModeChoice==='function')velocityRenderKartModeChoice();
 document.querySelector('#spotterKartModeOverlay .spotter-kart-mode-close')?.focus();
}
function spotterCloseKartModeDialog(){document.getElementById('spotterKartModeOverlay')?.remove()}
document.addEventListener('keydown',event=>{
 if(event.key==='Escape'&&document.getElementById('spotterKartModeOverlay'))spotterCloseKartModeDialog();
});

function spotterNormalizePhysicalKart(value){return String(value??'').trim().replace(/^kart\s*/i,'').replace(/\s+/g,' ').toUpperCase()}
function spotterFindPhysicalKartDuplicate(kart){
 const target=spotterNormalizePhysicalKart(kart);if(!target)return null;
 const pool=[...(spotterState.queue||[]),...(spotterState.maintenance||[]),...Object.values(spotterState.assignments||{}),...(spotterState.incoming||[]).map(item=>({kv:item.returnedKv,apexKart:item.returnedKart,lastTeam:item.team}))];
 return pool.find(item=>spotterNormalizePhysicalKart(item?.apexKart)===target)||null;
}
function spotterOpenAddKart(origin){
 if(!spotterState.configured){openSpotterSetup(origin);return}
 const count=Math.max(1,Math.min(3,Number(spotterState.mode)||1));
 spotterAddKartDraft=Array.from({length:count},(_,index)=>({kart:'',file:index+1}));
 spotterSetupOrigin=origin||((typeof currentMode==='string'&&currentMode==='analyzer')?'analyzer':'spotter');
 if(spotterSetupOrigin==='analyzer'&&typeof currentMode==='string'&&currentMode==='analyzer')showMode('spotter');
 spotterUiStep='addkart';renderSpotterFoundation('addkart');
}
function spotterAddKartDraftRow(file){
 const target=Math.max(1,Math.min(spotterState.mode,Number(file)||1));
 spotterAddKartDraft.push({kart:'',file:target});renderSpotterFoundation('addkart');
 setTimeout(()=>document.querySelector(`.spotter-add-kart-file[data-add-file="${target}"] .spotter-setup-row:last-of-type input`)?.focus(),0);
}
function spotterRemoveAddKartDraft(index){
 if(!spotterAddKartDraft?.[index])return;
 const file=Number(spotterAddKartDraft[index].file)||1;
 const same=spotterAddKartDraft.filter(row=>Number(row.file)===file).length;
 if(same<=1)spotterAddKartDraft[index].kart='';else spotterAddKartDraft.splice(index,1);
 renderSpotterFoundation('addkart');
}
function spotterUpdateAddKartDraft(index,value){if(spotterAddKartDraft?.[index])spotterAddKartDraft[index].kart=String(value||'').trim().slice(0,18)}
function spotterRenderAddKartFiles(){
 const count=Math.max(1,Math.min(3,Number(spotterState.mode)||1)),columns=[];
 if(!Array.isArray(spotterAddKartDraft)||!spotterAddKartDraft.length)spotterAddKartDraft=Array.from({length:count},(_,index)=>({kart:'',file:index+1}));
 for(let file=1;file<=count;file+=1){
  const indexes=spotterAddKartDraft.map((row,index)=>Number(row.file)===file?index:-1).filter(index=>index>=0);
  const rows=indexes.map(index=>`<div class="spotter-setup-row"><div class="spotter-kv">NOUVEAU</div><input autocomplete="off" value="${spotterEscape(spotterAddKartDraft[index]?.kart||'')}" placeholder="Nom / numéro du kart" oninput="spotterUpdateAddKartDraft(${index},this.value)"><button class="spotter-remove" type="button" onclick="spotterRemoveAddKartDraft(${index})">×</button></div>`).join('');
  columns.push(`<div class="spotter-setup-file spotter-add-kart-file" data-add-file="${file}"><div class="spotter-setup-file-title">FILE ${file}</div>${rows}<button class="spotter-add-row spotter-add-file-row" type="button" onclick="spotterAddKartDraftRow(${file})">＋ AJOUTER UN KART</button></div>`);
 }
 return `<div class="spotter-setup-files setup-files-${count}">${columns.join('')}</div>`;
}
function spotterConfirmAddKarts(){
 const additions=(spotterAddKartDraft||[]).map(row=>({kart:String(row?.kart||'').trim(),file:Math.max(1,Math.min(spotterState.mode,Number(row?.file)||1))})).filter(row=>row.kart);
 if(!additions.length){alert('Ajoutez au moins un kart.');return}
 const seen=new Set();
 for(const row of additions){
  const normalized=spotterNormalizePhysicalKart(row.kart);
  if(seen.has(normalized)){alert(`Le kart ${row.kart} est présent plusieurs fois dans cet ajout.`);return}
  seen.add(normalized);
  const duplicate=spotterFindPhysicalKartDuplicate(row.kart);
  if(duplicate){alert(`Kart ${row.kart} est déjà suivi par Velocity${duplicate.kv?` sous ${duplicate.kv}`:''}.`);return}
 }
 spotterRememberUndo();
 additions.forEach(row=>{
  const item={cardId:spotterCardId('queue'),kv:spotterAllocateKv(),initialSetup:true,apexKart:row.kart,lastTeam:'Initialisation',currentTeam:null,score:null,confidence:null,status:'available',queueFile:row.file,addedAt:Date.now()};
  spotterState.queue.push(item);
  if(spotterState.kartTrackingEnabled){spotterRegistryEnsure(item.kv);spotterScheduleRegistryPush()}
  spotterLogMovement('manual_kart_added',{kv:item.kv,kart:row.kart,queueFile:row.file});
 });
 const origin=spotterSetupOrigin;spotterAddKartDraft=null;spotterSetupOrigin='spotter';
 saveSpotterFoundation();spotterRenderCurrent();
 if(origin==='analyzer')setTimeout(()=>showMode('analyzer'),0);
}
function spotterCancelAddKart(){
 const origin=spotterSetupOrigin;spotterAddKartDraft=null;spotterSetupOrigin='spotter';
 if(origin==='analyzer'){showMode('analyzer');return}
 spotterRenderCurrent();
}

function spotterBeginSetup(origin){
 if(!spotterSetupDraft)spotterSetupDraft=spotterClone(spotterState);
 spotterSetupOrigin=origin||((typeof currentMode==='string'&&currentMode==='analyzer')?'analyzer':'spotter');
}
function openSpotterSetup(origin){
 spotterBeginSetup(origin);
 if(spotterSetupOrigin==='analyzer'&&typeof currentMode==='string'&&currentMode==='analyzer'){
  spotterSetupRequested=true;
  showMode('spotter');
  return;
 }
 spotterUiStep='mode';renderSpotterFoundation('mode');
}
function spotterCancelSetup(){
 const previous=spotterSetupDraft?spotterClone(spotterSetupDraft):null;
 if(previous)Object.assign(spotterState,previous);
 const origin=spotterSetupOrigin;
 spotterSetupDraft=null;spotterSetupOrigin='spotter';spotterSetupRequested=false;
 // Annuler ne doit ni pousser un état temporaire au serveur ni réinitialiser les files.
 spotterPersistLocalSnapshot();
 if(origin==='analyzer'){showMode('analyzer');return}
 if(spotterState.configured){spotterRenderCurrent();return}
 showHome();
}
function spotterEditQueueSetup(){spotterBeginSetup();spotterUiStep='queue';renderSpotterFoundation('queue')}
async function spotterEnterMode(){
 spotterSessionOpened=true;
 // À l'entrée dans Spotter, le serveur est la source de vérité inter-appareils.
 // Le rendu local "mode" ne doit pas empêcher la récupération du Quick Change
 // préparé depuis Desktop / Analyzer.
 await spotterPullSharedState({force:true});
 if(spotterSetupRequested){spotterSetupRequested=false;spotterUiStep='mode';renderSpotterFoundation('mode');return}
 renderSpotterFoundation(spotterState.configured?(spotterState.recalibrating?'recalibrate':'live'):'mode');
}
function spotterSetupIndexesForFile(file){
 const target=Math.max(1,Math.min(3,Number(file)||1));
 return (spotterState.setupQueueFiles||[]).map((value,index)=>Number(value)===target?index:-1).filter(index=>index>=0);
}
function spotterEnsureSetupPerFile(){
 const count=Math.max(1,Math.min(3,Number(spotterState.mode)||1));
 const karts=[],files=[];
 (spotterState.setupKarts||[]).forEach((kart,index)=>{
  const file=Math.max(1,Math.min(count,Number(spotterState.setupQueueFiles?.[index])||1));
  if(file<=count){karts.push(String(kart||spotterDefaultKartName(index)));files.push(file)}
 });
 spotterState.setupKarts=karts;spotterState.setupQueueFiles=files;
 for(let file=1;file<=count;file+=1){
  if(!spotterSetupIndexesForFile(file).length){
   spotterState.setupKarts.push(spotterDefaultKartName(spotterState.setupKarts.length));
   spotterState.setupQueueFiles.push(file);
  }
 }
}
function setSpotterMode(mode){
 const count=Math.max(1,Math.min(3,Number(mode)||1));
 spotterState.mode=count;spotterEnsureSetupPerFile();spotterUiStep='queue';renderSpotterFoundation('queue');
}
function addSpotterSetupKart(file){
 const target=Math.max(1,Math.min(spotterState.mode,Number(file)||1));
 spotterState.setupKarts.push(spotterDefaultKartName(spotterState.setupKarts.length));
 spotterState.setupQueueFiles.push(target);
 renderSpotterFoundation('queue');
 setTimeout(()=>document.querySelector(`.spotter-setup-file[data-setup-file="${target}"] .spotter-setup-row:last-of-type input`)?.focus(),0);
}
function removeSpotterSetupKart(index){
 const file=Number(spotterState.setupQueueFiles?.[index])||1;
 if(spotterSetupIndexesForFile(file).length<=1)return;
 spotterState.setupKarts.splice(index,1);spotterState.setupQueueFiles.splice(index,1);renderSpotterFoundation('queue');
}
function updateSpotterSetupKart(index,value){
 spotterState.setupKarts[index]=String(value||'').trim().slice(0,18);
 const btn=document.getElementById('spotterLaunchButton');
 if(btn)btn.disabled=!Array.from({length:spotterState.mode},(_,i)=>spotterSetupIndexesForFile(i+1).some(index=>String(spotterState.setupKarts[index]||'').trim())).every(Boolean);
}
function spotterRenderSetupFiles(){
 spotterEnsureSetupPerFile();
 const count=Math.max(1,Math.min(3,Number(spotterState.mode)||1));
 const columns=[];
 for(let file=1;file<=count;file+=1){
  const indexes=spotterSetupIndexesForFile(file);
  const rows=indexes.map(index=>`<div class="spotter-setup-row"><div class="spotter-kv">NOUVEAU</div><input autocomplete="off" value="${spotterEscape(spotterState.setupKarts[index])}" placeholder="Nom du kart" oninput="updateSpotterSetupKart(${index},this.value)"><button class="spotter-remove" type="button" onclick="removeSpotterSetupKart(${index})" aria-label="Supprimer" ${indexes.length<=1?'disabled':''}>×</button></div>`).join('');
  columns.push(`<div class="spotter-setup-file" data-setup-file="${file}"><div class="spotter-setup-file-title">FILE ${file}</div>${rows}<button class="spotter-add-row spotter-add-file-row" type="button" onclick="addSpotterSetupKart(${file})">＋ AJOUTER UN KART</button></div>`);
 }
 return `<div class="spotter-setup-files setup-files-${count}">${columns.join('')}</div>`;
}
function spotterLiveState(){
 try{if(typeof state==='object'&&state)return state}catch(_){ }
 return window.velocityState||window.state||{};
}
function spotterDriverLabel(driver){return String(driver?.team||driver?.driver||driver?.name||'').trim()}
// V7.2.1788 — libellé équipe stable : le pilote courant ne doit jamais remplacer
// le nom de l'équipe sur les cartes Spotter / Analyzer.
function spotterStableTeamLabel(driver,previous=''){
 const pilot=String(driver?.pilot||'').trim();
 const candidates=[driver?.team,driver?.driver,driver?.name].map(value=>String(value||'').trim()).filter(Boolean);
 const team=candidates.find(value=>!pilot||value.toLocaleLowerCase()!==pilot.toLocaleLowerCase());
 return team||String(previous||'').trim()||'—';
}
function spotterStableTeamNumber(driver,previous=''){
 const explicit=driver?.teamNumber??driver?.team_number??driver?.number??driver?.num??driver?.bib;
 if(explicit!==undefined&&explicit!==null&&String(explicit).trim())return String(explicit).trim();
 // Sur Apex Quick Change, le kart présent lors de la création de l'identité équipe
 // sert de numéro stable si aucun numéro d'équipe dédié n'est fourni.
 return String(previous||driver?.apex||driver?.kart||'').trim()||'—';
}
function spotterDriverKey(driver){
 const row=Number(driver?.apex_row);
 if(Number.isFinite(row)&&row>0)return `apex:${row}`;
 return String(driver?.driver||driver?.name||'').trim();
}
function spotterDriverByKey(key){
 const raw=String(key||'').trim();
 const match=raw.match(/^apex:(\d+)$/);
 if(match)return (spotterLiveState()?.drivers||[]).find(driver=>Number(driver?.apex_row)===Number(match[1]))||null;
 return (spotterLiveState()?.drivers||[]).find(driver=>String(driver?.driver||driver?.name||'').trim()===raw)||null;
}
function spotterAssignmentLabel(key){
 const item=spotterState.assignments?.[String(key||'')];
 return String(item?.teamLabel||item?.currentTeamLabel||item?.lastTeamLabel||spotterDriverLabel(spotterDriverByKey(key))||key||'').trim();
}
function spotterLegacyKeyForDriver(driver,assignments){
 const canonical=spotterDriverKey(driver),labels=[driver?.team,driver?.driver,driver?.name].map(value=>String(value||'').trim()).filter(Boolean);
 if(assignments[canonical])return canonical;
 for(const label of labels)if(assignments[label])return label;
 const kart=String(driver?.apex||driver?.kart||'').trim();
 if(kart){
  const matches=Object.entries(assignments).filter(([,item])=>String(item?.apexKart||'').trim()===kart);
  if(matches.length===1)return matches[0][0];
 }
 return null;
}
function spotterCanonicalizeState(drivers){
 if(!Array.isArray(drivers)||!drivers.length)return false;
 let changed=false;
 const assignments=spotterState.assignments||{},remap=new Map();
 for(const driver of drivers){
  const canonical=spotterDriverKey(driver);if(!canonical)continue;
  const legacy=spotterLegacyKeyForDriver(driver,assignments);
  if(legacy&&legacy!==canonical)remap.set(legacy,canonical);
  const labels=[driver?.team,driver?.driver,driver?.name].map(value=>String(value||'').trim()).filter(Boolean);
  labels.forEach(label=>{if(label!==canonical)remap.set(label,canonical)});
 }
 if(!remap.size)return false;
 const next={};
 Object.entries(assignments).forEach(([oldKey,item])=>{
  const key=remap.get(oldKey)||oldKey,driver=spotterDriverByKey(key),label=spotterStableTeamLabel(driver,item?.teamLabel||oldKey);
  const candidate={...item,teamLabel:label,teamNumber:spotterStableTeamNumber(driver,item?.teamNumber),currentTeam:key,lastTeam:item?.lastTeam===oldKey?key:item?.lastTeam};
  if(!next[key])next[key]=candidate;
  else{
   const current=next[key],driverKart=String(driver?.apex||driver?.kart||'').trim();
   const currentMatch=driverKart&&String(current?.apexKart||'').trim()===driverKart,candidateMatch=driverKart&&String(candidate?.apexKart||'').trim()===driverKart;
   if(candidateMatch&&!currentMatch)next[key]=candidate;
  }
  if(key!==oldKey)changed=true;
 });
 spotterState.assignments=next;
 const canonical=value=>remap.get(String(value||''))||String(value||'');
 (spotterState.incoming||[]).forEach(item=>{const old=item.team,itemKey=canonical(old);if(itemKey!==old){item.team=itemKey;changed=true}if(!item.name||item.name===old)item.name=spotterAssignmentLabel(itemKey)});
 const seenIncoming=new Set();
 spotterState.incoming=(spotterState.incoming||[]).filter(item=>{const key=String(item.team||'');if(seenIncoming.has(key)){changed=true;return false}seenIncoming.add(key);return true});
 const reservedByTeam=new Set();
 (spotterState.queue||[]).forEach(item=>{
  if(item?.reservedTeam){const old=item.reservedTeam,key=canonical(old);if(key!==old){item.reservedTeam=key;changed=true}if(reservedByTeam.has(key)){item.status='available';delete item.reservedTeam;delete item.pitInAt;delete item.reservedAt;delete item.sourceLastTeam;changed=true}else reservedByTeam.add(key)}
  if(item?.lastTeam){const key=canonical(item.lastTeam);if(key!==item.lastTeam){item.lastTeam=key;changed=true}}
 });
 (spotterState.maintenance||[]).forEach(item=>{if(item?.lastTeam){const key=canonical(item.lastTeam);if(key!==item.lastTeam){item.lastTeam=key;changed=true}}});
 const nextStatus={};Object.entries(spotterState.lastDriverStatus||{}).forEach(([key,value])=>{nextStatus[canonical(key)]=value;if(canonical(key)!==key)changed=true});spotterState.lastDriverStatus=nextStatus;
 return changed;
}
// Même source de vérité que la Heat Map Analyzer : le statut de grille ET
// l'impulsion Apex brute *in/*out conservée dans velocityApexMap.
function spotterApexMapEntry(driver){
 const row=Number(driver?.apex_row);
 return Number.isFinite(row)?(window.velocityApexMap?.rows?.get(row)||null):null;
}
function spotterDriverPitState(driver){
 // Apex MAP peut conserver un indicateur IN apres la reprise de la piste.
 // Le statut explicite de la grille, lorsqu'il est confirme par une nouvelle
 // progression des tours, prime sur ce marqueur historique (Spotter uniquement).
 const raw=String(driver?.status||'').trim().toLowerCase();
 const entry=spotterApexMapEntry(driver);
 const key=spotterDriverKey(driver);
 const laps=Number(driver?.laps??driver?.tours??driver?.lap_count);
 const memo=spotterPitProgress.get(key);
 const now=Date.now();
 if(raw==='pit'){
  if(Number.isFinite(laps))spotterPitProgress.set(key,{laps,at:now});
  return 'pit';
 }
 if(raw==='track'&&entry?.inPit&&memo&&Number.isFinite(laps)&&laps>memo.laps){
  // Nouveau passage chrono apres l'entree : preuve de retour en piste.
  return 'track';
 }
 const inPit=typeof velocityKartIsInPit==='function'
  ?velocityKartIsInPit(driver)
  :(raw==='pit'||Boolean(entry?.inPit));
 return inPit?'pit':'track';
}
const spotterPitProgress=new Map();
// Spotter ne doit pas confondre « kart actuellement IN » avec « nouvelle entrée
// opérationnelle à traiter ». Une session terminée depuis longtemps peut laisser
// toute la grille Apex en IN : la Heat Map doit continuer à le montrer, mais cela
// ne doit pas remplir artificiellement Karts entrants.
function spotterSessionIsActive(){
 const live=spotterLiveState()||{};
 const drivers=(live.drivers||[]).filter(driver=>spotterDriverKey(driver));
 const totalLaps=Number(live.total_laps),currentLap=Number(live.current_lap);
 if(Number.isFinite(totalLaps)&&totalLaps>0&&Number.isFinite(currentLap))return currentLap<totalLaps;
 const remainingMs=Number(live.time_remaining_ms);
 if(Number.isFinite(remainingMs))return remainingMs>0;
 const raw=String(live.time_remaining||'').trim();
 const parts=raw.match(/^(\d{1,3}):(\d{2})(?::(\d{2}))?$/);
 if(parts){
  const seconds=parts[3]===undefined?(Number(parts[1])*60+Number(parts[2])):(Number(parts[1])*3600+Number(parts[2])*60+Number(parts[3]));
  if(Number.isFinite(seconds))return seconds>0;
 }
 // Pour les sessions sans cible temps/tours exploitable, la présence d'au moins
 // un kart réellement en piste est le meilleur indicateur disponible d'activité.
 if(drivers.some(driver=>spotterDriverPitState(driver)!=='pit'))return true;
 // Toute la grille est IN et aucun compteur actif n'est disponible : on traite
 // la session comme inactive pour Spotter uniquement.
 return false;
}
function spotterMetricsForDriver(driver){
 let score=null,confidence=null;
 try{if(driver&&typeof analyzerKartScore==='function'){const details=typeof analyzerVelocityUnifiedMetrics==='function'?analyzerVelocityUnifiedMetrics(driver):null;score=(details&&details.status==='learning')?null:analyzerKartScore(driver)}}catch(_){ }
 try{if(typeof analyzerConfidence==='function')confidence=analyzerConfidence(driver)}catch(_){ }
 return {score:spotterValidScore(score)?Math.round(Number(score)):null,confidence:Number.isFinite(Number(confidence))?Math.round(Number(confidence)):null};
}
// V1935: the race's physical KV registry is authoritative. A Quick Change
// configuration must NEVER allocate an ID already known on track or in SQL.
function spotterOccupiedKvIds(){
 const used=new Set(Object.keys(spotterState.kartRegistry||{}));
 for(const item of [...(spotterState.queue||[]),...(spotterState.maintenance||[]),...(spotterState.incoming||[]),...Object.values(spotterState.assignments||{})]){
  for(const key of [item?.kv,item?.returnedKv,item?.pendingReplacementKv])if(key)used.add(String(key));
 }
 const shared=window.velocitySharedSpotterState;
 for(const item of [...(shared?.queue||[]),...(shared?.maintenance||[]),...Object.values(shared?.assignments||{})])if(item?.kv)used.add(String(item.kv));
 return used;
}
// V1940: a late SQL registry read must not silently conflate a spare kart
// with a physical KV already registered on track. The initial (unused) spare
// may be safely relabelled; a kart already in use is NEVER silently renamed.
function spotterReconcilePendingSpareKv(){
 if(!spotterRegistryReady||!spotterState.configured)return false;
 const pending=(spotterState.queue||[]).filter(card=>card?.pendingRegistryValidation);
 if(!pending.length)return false;
 const registered=new Set(Object.keys(spotterState.kartRegistry||{}));
 const occupied=new Set(registered);
 for(const row of Object.values(spotterState.assignments||{}))if(row?.kv)occupied.add(String(row.kv));
 for(const row of [...(spotterState.queue||[]),...(spotterState.maintenance||[]),...(spotterState.incoming||[])]){
  if(row?.kv&&!row.pendingRegistryValidation)occupied.add(String(row.kv));
  if(row?.returnedKv)occupied.add(String(row.returnedKv));
 }
 let changed=false,unresolved=false;
 let next=Math.max(1,Number(spotterState.nextKvNumber)||1);
 for(const card of pending){
  const canRelabel=card.initialSetup&&card.status==='available'&&!card.reservedTeam;
  if(occupied.has(String(card.kv))){
   if(canRelabel){
    const allocation=spotterNextUnusedKv(occupied,next);
    card.kv=allocation.kv;next=allocation.next;changed=true;
   }else{
    // Do not corrupt a reservation or historical assignment. Report a real
    // conflict rather than rewriting the kart identity after it was used.
    card.kvConflict=true;unresolved=true;
   }
  }else occupied.add(String(card.kv));
  if(canRelabel){card.pendingRegistryValidation=false;changed=true;}
 }
 spotterState.nextKvNumber=Math.max(Number(spotterState.nextKvNumber)||1,next);
 if(unresolved){spotterLastSyncError='Conflit KV dans Quick Change : vérifier les cartes réservées';spotterUpdateSyncBadge();}
 if(changed){saveSpotterFoundation();if(typeof spotterRenderCurrent==='function'&&spotterUiStep==='live')spotterRenderCurrent();}
 return changed;
}
function spotterNextUnusedKv(used,next){
 let number=Math.max(1,Number(next)||1);
 while(used.has(spotterKvFromNumber(number)))number++;
 const kv=spotterKvFromNumber(number);used.add(kv);
 return {kv,next:number+1};
}
function spotterSeedGridAssignments(used,startNumber){
 const assignments={};let next=Math.max(1,Number(startNumber)||1);
 const drivers=[...(spotterLiveState()?.drivers||[])].filter(driver=>spotterDriverKey(driver)).sort((a,b)=>(Number(a.pos)||999)-(Number(b.pos)||999));
 const assigned=new Set();
 drivers.forEach(driver=>{
  const team=spotterDriverKey(driver);if(assignments[team])return;
  // Reuse a current-race identity already backed by the SQL KV register.
  const identity=typeof velocityKartIdentityForDriver==='function'?velocityKartIdentityForDriver(driver):null;
  const preserved=identity?.kv&&spotterState.kartRegistry?.[identity.kv]&&!assigned.has(String(identity.kv))?String(identity.kv):null;
  let kv=preserved;
  if(!kv){const allocation=spotterNextUnusedKv(used,next);kv=allocation.kv;next=allocation.next;}
  used.add(kv);assigned.add(kv);
  const metrics=spotterMetricsForDriver(driver);
  assignments[team]={cardId:spotterCardId('track'),kv,apexKart:String(driver.apex||driver.kart||'—'),lastTeam:team,currentTeam:team,teamLabel:spotterStableTeamLabel(driver,team),teamNumber:spotterStableTeamNumber(driver),score:metrics.score,confidence:metrics.confidence,status:'track'};
 });
 return {assignments,next};
}
function launchSpotterFoundation(){
 try{
 spotterEnsureSetupPerFile();
 const setup=spotterState.setupKarts.map((kart,index)=>({kart:String(kart||'').trim(),file:Math.max(1,Math.min(spotterState.mode,Number(spotterState.setupQueueFiles?.[index])||1))})).filter(item=>item.kart);
 const everyFileReady=Array.from({length:spotterState.mode},(_,i)=>setup.some(item=>Number(item.file)===i+1));
 if(!setup.length||!everyFileReady.every(Boolean)){alert('Ajoutez au moins un kart dans chaque file.');return}
 // V1940: Quick Change configuration is independent of KV SQL readiness.
 // The live Apex grid is already known and gets its own identities first.
 // Pending spare identities are reconciled on the first successful SQL read.
 const seenPhysical=new Set();
 for(const item of setup){const key=spotterNormalizePhysicalKart(item.kart);
  if(seenPhysical.has(key)){alert(`Le kart ${item.kart} est configuré plusieurs fois.`);return}seenPhysical.add(key);
 }
 const used=spotterOccupiedKvIds();
 // The live assignments are established FIRST, ahead of the spare queue.
 const seeded=spotterSeedGridAssignments(used,spotterState.nextKvNumber);
 let next=seeded.next;
 const karts=setup.map(item=>{const allocation=spotterNextUnusedKv(used,next);next=allocation.next;
  return {cardId:spotterCardId('queue'),kv:allocation.kv,apexKart:item.kart,lastTeam:'Initialisation',score:null,confidence:null,status:'available',queueFile:item.file,initialSetup:true,pendingRegistryValidation:!spotterRegistryReady};
 });
 spotterState.queue=karts;spotterState.incoming=[];spotterState.maintenance=[];spotterState.assignments=seeded.assignments;spotterState.nextKvNumber=next;spotterState.movementLog=[];spotterState.lastDriverStatus={};spotterState.monitorPrimed=false;spotterState.freeMode=false;spotterState.freeStartedAt=null;spotterState.freePitIns=0;spotterState.freePitOuts=0;spotterState.freeNeedsRecalibration=false;spotterState.recalibrating=false;spotterState.autoNextFile=1;spotterState.configured=true;
 const setupOrigin=spotterSetupOrigin;spotterSetupDraft=null;spotterSetupOrigin='spotter';spotterSetupRequested=false;
 // Switch immediately to the live Quick Change UI; a delayed server GET must
 // not send the user back to the file setup screen.
 spotterLaunchAwaitingServer=true;
 spotterUiStep='live';
 saveSpotterFoundation();
 renderSpotterFoundation('live');
 spotterLastSyncError='Configuration en cours de synchronisation';spotterUpdateSyncBadge();
 if(setupOrigin==='analyzer')setTimeout(()=>showMode('analyzer'),0);
 // Dès que la configuration est validée, synchroniser immédiatement les karts
 // déjà signalés IN par Apex, sans attendre le prochain tick de 750 ms.
 setTimeout(spotterMonitorApex,0);
 }catch(error){
  console.error('[Spotter] Impossible de lancer la configuration Quick Change',error);
  spotterLastSyncError='Erreur lors du lancement : consulter la console';
  spotterUpdateSyncBadge();
  alert('Impossible de lancer le Spotter : '+String(error?.message||error));
 }
}
function resetSpotterFoundation(){
 if(!confirm('Réinitialiser la configuration Spotter ?'))return;
 spotterAcknowledgedIncoming.clear();spotterPersistAcknowledged();
 spotterDeferredRemote=null;spotterSetupDraft=null;spotterSetupRequested=false;spotterLaunchAwaitingServer=false;
 Object.assign(spotterState,{mode:1,setupKarts:['X'],setupQueueFiles:[1],queue:[],maintenance:[],incoming:[],assignments:{},movementLog:[],nextKvNumber:1,lastDriverStatus:{},monitorPrimed:false,freeMode:false,freeStartedAt:null,freePitIns:0,freePitOuts:0,freeNeedsRecalibration:false,recalibrating:false,autoNextFile:1,configured:false,kartTrackingEnabled:false});
 saveSpotterFoundation();spotterUiStep='mode';renderSpotterFoundation('mode');
}
function spotterAllocateKv(){
 const used=spotterOccupiedKvIds();
 const allocation=spotterNextUnusedKv(used,spotterState.nextKvNumber);
 spotterState.nextKvNumber=allocation.next;return allocation.kv;
}
function spotterFindDriver(team){return spotterDriverByKey(team)}
function spotterCurrentAssignment(team){return spotterState.assignments[String(team||'')]||null}
function spotterEnsureAssignment(team,driver=null){
 const key=String(team||'').trim();if(!key)return null;
 if(spotterState.assignments[key])return spotterState.assignments[key];
 const metrics=spotterMetricsForDriver(driver||spotterFindDriver(key));
 const assignment={cardId:spotterCardId('track'),kv:spotterAllocateKv(),apexKart:String(driver?.apex||driver?.kart||'—'),lastTeam:key,currentTeam:key,teamLabel:spotterStableTeamLabel(driver,key),teamNumber:spotterStableTeamNumber(driver),score:metrics.score,confidence:metrics.confidence,status:'track'};
 spotterState.assignments[key]=assignment;return assignment;
}
function spotterAutoQueueFile(){
 const count=Math.max(1,Math.min(3,Number(spotterState.mode)||1));
 const start=Math.max(1,Math.min(count,Number(spotterState.autoNextFile)||1));
 for(let offset=0;offset<count;offset++){
  const file=((start-1+offset)%count)+1;
  if(spotterAvailableIndexInFile(file)>=0){spotterState.autoNextFile=(file%count)+1;return file}
 }
 return 0;
}
function spotterAutoProcessPending(){
 if(!spotterState.freeMode||!Array.isArray(spotterState.incoming)||!spotterState.incoming.length)return false;
 let changed=false;
 for(const incoming of [...spotterState.incoming]){
  const autoFile=spotterAutoQueueFile();
  if(!autoFile)break;
  spotterState.incomingQueueSelections[incoming.id]=autoFile;
  if(spotterValidateIncoming(incoming.id,false,{silent:true,estimated:true,targetFile:autoFile}))changed=true;
 }
 return changed;
}
function spotterAddIncoming(team,driver=null,{source='apex'}={}){
 const key=String(team||'').trim();if(!key)return false;
 if(spotterState.incoming.some(item=>item.team===key)||spotterState.queue.some(item=>item.status==='reserved'&&item.reservedTeam===key))return false;
 // Après validation, attendre une véritable sortie de stands avant un nouveau pit-in.
 if(source==='apex'&&[...spotterAcknowledgedIncoming.values()].some(record=>record.team===key))return false;
 const assignment=spotterEnsureAssignment(key,driver);
 // Une ancienne sauvegarde ne doit jamais pouvoir réutiliser le KV d'un kart
 // déjà présent dans la file ou en maintenance.
 const occupied=new Set([...(spotterState.queue||[]),...(spotterState.maintenance||[])].map(item=>item?.kv).filter(Boolean));
 if(occupied.has(assignment.kv))assignment.kv=spotterAllocateKv();
 const metrics=spotterMetricsForDriver(driver||spotterFindDriver(key));
 assignment.score=metrics.score??assignment.score;assignment.confidence=metrics.confidence??assignment.confidence;
 // Physical relay score is synced from the kart rating.
 const incoming={id:`${source}-${Date.now()}-${Math.random().toString(36).slice(2,7)}`,team:key,name:spotterStableTeamLabel(driver||spotterFindDriver(key),assignment.teamLabel||key),teamNumber:assignment.teamNumber||spotterStableTeamNumber(driver),returnedCardId:assignment.cardId||spotterCardId('track'),returnedKv:assignment.kv,returnedKart:assignment.apexKart,score:assignment.score,confidence:assignment.confidence,pitInAt:Date.now(),status:'incoming',source,estimated:Boolean(spotterState.freeMode)};
 spotterState.incoming.push(incoming);
 if(spotterState.freeMode){spotterState.freePitIns+=1;spotterState.freeNeedsRecalibration=true;}
 spotterLogMovement('pit_in',{team:key,kv:assignment.kv,source,estimated:Boolean(spotterState.freeMode)});
 // En mode AUTO, Velocity gère le Quick Change sans validation humaine :
 // choix d'une file par rotation, réservation du premier kart disponible de
 // cette file et ajout du kart rendu au fond de la même file.
 if(spotterState.freeMode){
  const autoFile=spotterAutoQueueFile();
  if(autoFile){
   spotterState.incomingQueueSelections[incoming.id]=autoFile;
   const ok=spotterValidateIncoming(incoming.id,false,{silent:true,estimated:true,targetFile:autoFile});
   if(ok){renderSpotterFoundation('live');return true}
  }
  // Si aucune file n'a de kart disponible, on conserve exceptionnellement le
  // kart dans Entrants afin de ne jamais perdre l'événement Apex.
 }
 saveSpotterFoundation();renderSpotterFoundation('live');return true;
}
function simulateSpotterPitIn(){
 spotterRememberUndo();
 const index=spotterState.movementLog.filter(item=>item.type==='dev_pit_in').length;
 const team=spotterDefaultKartName(index);const score=78+((index*7)%21);const confidence=64+((index*11)%32);
 if(!spotterState.assignments[team])spotterState.assignments[team]={cardId:spotterCardId('track'),kv:spotterAllocateKv(),apexKart:spotterDefaultKartName(index),lastTeam:team,currentTeam:team,score,confidence,status:'track'};
 spotterLogMovement('dev_pit_in',{team});spotterAddIncoming(team,null,{source:'dev'});
}
function simulateSpotterPitOut(){
 spotterRememberUndo();
 const reserved=spotterState.queue.find(item=>item.status==='reserved');
 if(!reserved){alert('Aucun kart attribué n’attend une sortie.');return}
 spotterProcessPitOut(reserved.reservedTeam,{source:'dev'});
}
function spotterLogMovement(type,data={}){spotterState.movementLog.unshift({type,at:Date.now(),...data});spotterState.movementLog=spotterState.movementLog.slice(0,80)}
function spotterAvailableIndex(){return spotterState.queue.findIndex(item=>item.status==='available')}
// Velocity V7.2.107 — sélection du premier kart disponible dans la file choisie
function spotterAvailableIndexInFile(file){
 const target=Math.max(1,Math.min(spotterState.mode,Number(file)||1));
 return spotterState.queue.findIndex(item=>item.status==='available'&&(Number(item.queueFile)||1)===target);
}
function spotterRemoveCardEverywhere(cardId){
 if(!cardId)return;
 spotterState.queue=spotterState.queue.filter(item=>item.cardId!==cardId);
 spotterState.maintenance=spotterState.maintenance.filter(item=>item.cardId!==cardId);
}
function spotterValidateIncoming(id,toMaintenance=false,{silent=false,estimated=false,targetFile=null}={}){
 const index=spotterState.incoming.findIndex(item=>item.id===id);if(index<0)return;
 const incoming=spotterState.incoming[index];
 // En multi-files, la file choisie doit être connue AVANT de sélectionner le kart
 // à attribuer. Chaque file est une file indienne autonome : le premier kart
 // disponible de la file choisie part, et le kart rendu est ajouté au fond de
 // cette même file. Les autres files ne doivent jamais être modifiées.
 let selectedFile=0;
 let availableIndex=-1;
 if(toMaintenance){
  availableIndex=spotterAvailableIndex();
  if(availableIndex>=0)selectedFile=Number(spotterState.queue[availableIndex]?.queueFile)||1;
 }else{
  const requestedFile=Number(targetFile||spotterState.incomingQueueSelections[id]||0);
  if(!requestedFile){if(!silent)alert('Sélectionnez une file avant de valider.');return false}
  selectedFile=Math.max(1,Math.min(spotterState.mode,requestedFile));
  availableIndex=spotterAvailableIndexInFile(selectedFile);
 }
 if(availableIndex<0){
  if(!silent)alert(toMaintenance?'Aucun kart disponible dans les files.':`Aucun kart disponible dans la file ${selectedFile}.`);
  return false;
 }
 const assigned=spotterState.queue[availableIndex];
 if(assigned.kvConflict){if(!silent)alert('Conflit d’identité KV : vérifiez cette carte avant attribution.');return false}
 spotterRememberUndo();
 const current=spotterEnsureAssignment(incoming.team,spotterFindDriver(incoming.team));
 const returned={...current,cardId:incoming.returnedCardId||current.cardId||spotterCardId('return'),kv:incoming.returnedKv||current.kv,apexKart:incoming.returnedKart||current.apexKart,lastTeam:incoming.team,currentTeam:null,score:incoming.score??current.score,confidence:incoming.confidence??current.confidence,status:toMaintenance?'maintenance':'available',enteredAt:Date.now(),queueFile:selectedFile};
 // Ne retire que l'instance exacte du kart retourné. Deux cartes peuvent afficher
 // le même KV sans qu'une validation dans une file supprime l'autre file.
 spotterRemoveCardEverywhere(returned.cardId);
 assigned.status='reserved';assigned.reservedTeam=incoming.team;assigned.pitInAt=incoming.pitInAt||Date.now();assigned.reservedAt=Date.now();assigned.sourceLastTeam=assigned.lastTeam;assigned.estimated=Boolean(estimated||incoming.estimated||spotterState.freeMode);
 spotterState.incoming.splice(index,1);
 spotterRememberAcknowledged(incoming);
 spotterDeferredRemote=null;
 delete spotterState.incomingQueueSelections[id];
 if(toMaintenance)spotterState.maintenance.push(returned);else spotterState.queue.push(returned);
 current.status='pit';current.pendingReplacementKv=assigned.kv;delete current.noQuickChangePending;
 spotterLogMovement(toMaintenance?'validate_maintenance':'validate',{team:incoming.team,receivedKv:assigned.kv,returnedKv:returned.kv,queueFile:selectedFile,estimated:Boolean(assigned.estimated)});
 saveSpotterFoundation();if(!silent)renderSpotterFoundation('live');return true;
}
function spotterReinsertMaintenance(cardId,targetFile=null){
 const key=spotterMaintenanceSelectionKey(cardId);
 const selectedFile=Math.max(1,Math.min(spotterState.mode,Number(targetFile||spotterState.incomingQueueSelections[key])||0));
 if(!selectedFile){alert('Sélectionnez une file avant de valider.');return false}
 if(!confirm(`Voulez-vous vraiment remettre le kart dans la file ${selectedFile} ?`))return false;
 const index=spotterState.maintenance.findIndex(item=>item.cardId===cardId);if(index<0)return false;
 spotterRememberUndo();
 const [item]=spotterState.maintenance.splice(index,1);
 item.status='available';item.reinsertedAt=Date.now();item.enteredAt=null;item.queueFile=selectedFile;
 spotterState.queue.push(item);delete spotterState.incomingQueueSelections[key];
 // Une réinsertion est une mutation structurelle prioritaire : aucun ancien
 // snapshot différé ne doit pouvoir remettre ce kart dans ZONE MECA.
 spotterDeferredRemote=null;
 spotterLogMovement('maintenance_reinsert',{cardId,kv:item?.kv,queueFile:selectedFile});
 saveSpotterFoundation();
 spotterPushSharedState();
 spotterRenderCurrent();
 return true;
}
function spotterProcessPitOut(team,{source='apex'}={}){
 const key=String(team||'').trim();if(!key)return false;
 const driver=spotterFindDriver(key);const metrics=spotterMetricsForDriver(driver);
 for(const [id,record] of spotterAcknowledgedIncoming)if(record.team===key)spotterAcknowledgedIncoming.delete(id);
 spotterPersistAcknowledged();
 const index=spotterState.queue.findIndex(item=>item.status==='reserved'&&item.reservedTeam===key);
 if(index>=0){
  const [assigned]=spotterState.queue.splice(index,1);
  spotterState.assignments[key]={...assigned,initialSetup:false,currentTeam:key,lastTeam:assigned.sourceLastTeam||assigned.lastTeam,teamLabel:spotterStableTeamLabel(driver,spotterAssignmentLabel(key)),teamNumber:assigned.teamNumber||spotterStableTeamNumber(driver),status:'track',reservedTeam:null,pitInAt:null,reservedAt:null,score:assigned.score??metrics.score,confidence:assigned.confidence??metrics.confidence,apexKart:String(driver?.apex||driver?.kart||assigned.apexKart||'—')};
  spotterRegistryAppend(assigned.kv,key,null,{source:'pit_out'});
  if(spotterState.freeMode){spotterState.freePitOuts+=1;spotterState.freeNeedsRecalibration=true;}
  spotterLogMovement('pit_out',{team:key,kv:assigned.kv,source,estimated:Boolean(spotterState.freeMode||assigned.estimated)});
  saveSpotterFoundation();renderSpotterFoundation('live');return true;
 }
 // V7.2.1785 : Apex est autoritaire sur la sortie des stands. Si l'équipe
 // ressort avant d'avoir été validée dans une file, elle doit disparaître de
 // « Karts entrants » sans provoquer de mouvement de file artificiel.
 const incomingIndex=spotterState.incoming.findIndex(item=>item.team===key);
 if(incomingIndex<0){
  const retained=spotterState.assignments?.[key];
  if(!retained||retained.status!=='pit'||!retained.noQuickChangePending)return false;
  retained.status='track';retained.currentTeam=key;retained.lastTeam=key;
  retained.pitInAt=null;retained.pendingReplacementKv=null;
  delete retained.noQuickChangePending;
  if(metrics.score!==null)retained.score=metrics.score;
  if(metrics.confidence!==null)retained.confidence=metrics.confidence;
  retained.apexKart=String(driver?.apex||driver?.kart||retained.apexKart||'—');
  spotterRegistryAppend(retained.kv,key,null,{source:'pit_out_no_quick_change'});
  if(spotterState.freeMode){spotterState.freePitOuts+=1;spotterState.freeNeedsRecalibration=true;}
  spotterLogMovement('pit_out_no_quick_change',{team:key,kv:retained.kv,source});
  saveSpotterFoundation();renderSpotterFoundation('live');return true;
 }
 const [incoming]=spotterState.incoming.splice(incomingIndex,1);
 delete spotterState.incomingQueueSelections[incoming.id];
 const current=spotterEnsureAssignment(key,driver);
 current.status='track';current.currentTeam=key;current.lastTeam=key;current.pitInAt=null;current.pendingReplacementKv=null;
 if(metrics.score!==null)current.score=metrics.score;
 if(metrics.confidence!==null)current.confidence=metrics.confidence;
 current.apexKart=String(driver?.apex||driver?.kart||current.apexKart||incoming.returnedKart||'—');
 // Physical relay score is synced from the kart rating.
 if(spotterState.freeMode){spotterState.freePitOuts+=1;spotterState.freeNeedsRecalibration=true;}
 spotterLogMovement('pit_out_unvalidated',{team:key,kv:current.kv,source});
 saveSpotterFoundation();renderSpotterFoundation('live');return true;
}
function spotterRefreshVelocityMetrics(){
 let changed=false;
 Object.entries(spotterState.assignments||{}).forEach(([team,item])=>{
  if(!item||item.status!=='track')return;
  const driver=spotterFindDriver(team);if(!driver)return;
  const metrics=spotterMetricsForDriver(driver);
  if(metrics.score!==null&&metrics.score!==item.score){item.score=metrics.score;changed=true}
  // Relay history score is synchronized from the kart rating, not Velocity.
  if(metrics.confidence!==null&&metrics.confidence!==item.confidence){item.confidence=metrics.confidence;changed=true}
  item.apexKart=String(driver.apex||driver.kart||item.apexKart||'—');item.currentTeam=team;item.lastTeam=team;item.teamLabel=spotterStableTeamLabel(driver,item.teamLabel);item.teamNumber=spotterStableTeamNumber(driver,item.teamNumber);
 });
 return changed;
}
// Stable pit-state confirmation: two consecutive consistent reads before
// changing operational queue state. Only applied to automatic Apex transitions.
const spotterPitTransitionCandidates=new Map();
function spotterConfirmedPitChange(team,previous,next){
 const old=spotterPitTransitionCandidates.get(team);
 const now=Date.now();
 if(!old||old.from!==previous||old.to!==next){spotterPitTransitionCandidates.set(team,{from:previous,to:next,first:now,count:1});return false}
 old.count+=1;
 if(old.count>=2&&now-old.first>=500){spotterPitTransitionCandidates.delete(team);return true}
 return false;
}
function spotterMonitorApex(){
 if(!spotterState.configured||spotterState.recalibrating||!spotterMonitorLeaseOwner||Date.now()>=spotterMonitorLeaseUntil)return;
 const drivers=(spotterLiveState()?.drivers||[]).filter(driver=>spotterDriverKey(driver));
 if(!drivers.length)return;
 const identityChanged=spotterCanonicalizeState(drivers);
 if(!spotterState.monitorPrimed){
  let primedChange=false;
  const sessionActive=spotterSessionIsActive();
  drivers.forEach(driver=>{
   const team=spotterDriverKey(driver),status=spotterDriverPitState(driver);
   spotterState.lastDriverStatus[team]=status;
   // Si Spotter démarre pendant une session ACTIVE alors que le kart est déjà
   // dans la pit lane, il devient entrant immédiatement. En revanche, une session
   // terminée avec toute la grille laissée IN par Apex ne remplit pas Spotter.
   if(sessionActive&&status==='pit')primedChange=spotterAddIncoming(team,driver,{source:'apex'})||primedChange;
  });
  spotterState.monitorPrimed=true;
  saveSpotterFoundation();
  if(primedChange)renderSpotterFoundation('live');
  return;
 }
 let changed=identityChanged||spotterRefreshVelocityMetrics();
 const sessionActive=spotterSessionIsActive();
 drivers.forEach(driver=>{
  const team=spotterDriverKey(driver),status=spotterDriverPitState(driver),previous=spotterState.lastDriverStatus[team];
  // V7.2.1784 : une vraie transition live piste -> stands est autoritaire.
  // Le garde-fou sessionActive reste réservé à l'initialisation pour éviter
  // de réimporter une ancienne grille entièrement laissée IN par Apex.
  if(previous&&previous!=='pit'&&status==='pit'){
   if(spotterConfirmedPitChange(team,previous,status)){
    changed=spotterAddIncoming(team,driver,{source:'apex'})||changed;
    spotterState.lastDriverStatus[team]=status;
   }
  }else if(previous==='pit'&&status==='track'){
   if(spotterConfirmedPitChange(team,previous,status)){
    changed=spotterProcessPitOut(team,{source:'apex'})||changed;
    spotterPitProgress.delete(team);
    spotterState.lastDriverStatus[team]=status;
   }
  }else{
   spotterPitTransitionCandidates.delete(team);
   spotterState.lastDriverStatus[team]=status;
  }
 });
 if(changed)saveSpotterFoundation();
}

function spotterActivateFree(){
 if(!spotterState.configured||spotterState.freeMode)return;
 spotterState.freeMode=true;spotterState.freeStartedAt=Date.now();spotterState.freePitIns=0;spotterState.freePitOuts=0;spotterState.freeNeedsRecalibration=false;spotterState.recalibrating=false;spotterState.autoNextFile=1;
 spotterLogMovement('auto_start',{at:spotterState.freeStartedAt});
 // Si des karts étaient déjà dans « Entrants » au moment d'activer AUTO, ils
 // sont immédiatement intégrés aux files sans attendre une nouvelle transition Apex.
 spotterAutoProcessPending();
 saveSpotterFoundation();renderSpotterFoundation('live');
}
function spotterRequestResume(){
 if(!spotterState.freeMode)return;
 spotterState.recalibrating=true;spotterState.freeNeedsRecalibration=true;saveSpotterFoundation();renderSpotterFoundation('recalibrate');
}
function spotterConfirmRecalibration(){
 spotterState.queue.forEach(item=>{if(item)delete item.estimated});
 Object.values(spotterState.assignments||{}).forEach(item=>{if(item)delete item.estimated});
 spotterLogMovement('auto_recalibrated',{startedAt:spotterState.freeStartedAt,pitIns:spotterState.freePitIns,pitOuts:spotterState.freePitOuts});
 spotterState.freeMode=false;spotterState.freeStartedAt=null;spotterState.freePitIns=0;spotterState.freePitOuts=0;spotterState.freeNeedsRecalibration=false;spotterState.recalibrating=false;
 saveSpotterFoundation();renderSpotterFoundation('live');
}
function spotterFreeDuration(){return spotterState.freeStartedAt?spotterFormatDuration(Date.now()-Number(spotterState.freeStartedAt)): '00:00'}
function spotterToggleAuto(){
 if(spotterState.freeMode)spotterRequestResume();
 else spotterActivateFree();
}
function spotterModifyQueueMode(){
 const current=Math.max(1,Math.min(3,Number(spotterState.mode)||1));
 const answer=prompt('Nombre de files : 1, 2 ou 3',String(current));
 if(answer===null)return;
 const next=Number(answer);
 if(![1,2,3].includes(next)){alert('Choisissez 1, 2 ou 3 files.');return}
 if(next===current)return;
 if(!confirm(`Passer de ${current} à ${next} file${next>1?'s':''} ?`))return;
 spotterRememberUndo();
 spotterState.mode=next;
 (spotterState.queue||[]).forEach((item,index)=>{
  const previous=Math.max(1,Number(item.queueFile)||1);
  item.queueFile=previous<=next?previous:((index%next)+1);
 });
 (spotterState.maintenance||[]).forEach(item=>{
  item.queueFile=Math.max(1,Math.min(next,Number(item.queueFile)||1));
 });
 Object.keys(spotterState.incomingQueueSelections||{}).forEach(id=>{
  spotterState.incomingQueueSelections[id]=Math.max(1,Math.min(next,Number(spotterState.incomingQueueSelections[id])||1));
 });
 spotterLogMovement('change_queue_mode',{from:current,to:next});
 saveSpotterFoundation();spotterRenderCurrent();
}
function spotterCommandBar(step){
 const undoDisabled=spotterCanUndo()?'':'disabled';
 const menu=`<button class="spotter-back spotter-menu-command" type="button" onclick="showHome()" aria-label="Menu">☰<span>MENU</span></button>`;
 const undo=`<button class="spotter-undo-button" type="button" onclick="spotterUndoLastAction()" aria-label="Annuler la dernière action" title="Annuler la dernière action" ${undoDisabled}>↩</button>`;
 const mobileSettings=`<button class="spotter-icon-btn" type="button" onclick="openSpotterSetup()" aria-label="Préparer la zone Quick Change">⚙<span>QUICK CHANGE</span></button>`;
 const mobileAuto=spotterState.freeMode&&!spotterState.recalibrating
  ? `<button class="spotter-resume-main" type="button" onclick="spotterRequestResume()">▶ REPRENDRE</button>`
  : `<button class="spotter-free-button" type="button" onclick="spotterActivateFree()">AUTO</button>`;
 const mobile=`<div class="spotter-command-bar spotter-command-mobile ${spotterState.freeMode?'free-active':'live-mode'}">${menu}<span class="spotter-live-state">LIVE</span>${undo}${mobileAuto}${mobileSettings}</div>`;
 const desktop=`<div class="spotter-command-bar spotter-command-desktop">
  <span class="spotter-live-state">LIVE</span>
  ${undo}
  <button class="spotter-desktop-command spotter-kart-mode-command" type="button" onclick="spotterOpenKartModeDialog()">MODE KARTS · <span data-spotter-kart-mode-label>${spotterKartModeLabel()}</span></button>
  <button class="spotter-desktop-command spotter-quick-change-command" type="button" onclick="openSpotterSetup()">PRÉPARER LA ZONE QUICK CHANGE</button>
  <button class="spotter-desktop-command spotter-auto-command ${spotterState.freeMode?'active resume':''}" type="button" onclick="spotterToggleAuto()">${spotterState.freeMode?'▶ REPRENDRE':'AUTO'}</button>
  <button class="spotter-desktop-command spotter-add-kart-command" type="button" onclick="spotterOpenAddKart()">AJOUTER UN KART</button>
  <button class="spotter-desktop-command spotter-reset-command" type="button" onclick="resetSpotterFoundation()">RÉINITIALISER</button>
 </div>`;
 return mobile+desktop;
}

function spotterRenderCurrent(){spotterUiStep=spotterState.recalibrating?'recalibrate':'live';renderSpotterFoundation(spotterUiStep)}

const spotterDrag={
 kv:null,from:null,pointerId:null,ghost:null,placeholder:null,timer:null,
 startX:0,startY:0,lastX:0,lastY:0,active:false,card:null,
 originalParent:null,originalNext:null,target:null,lockedScrollY:0,scrollLocked:false
};
function spotterQueueMovable(item){return item&&['available','reserved'].includes(item.status)}
function spotterDragSource(cardId,from){
 return (from==='queue'?spotterState.queue:spotterState.maintenance).find(item=>item.cardId===cardId);
}
function spotterCancelPendingDrag(){
 if(spotterDrag.timer){clearTimeout(spotterDrag.timer);spotterDrag.timer=null}
 spotterDrag.card?.classList.remove('spotter-pressing','spotter-holding');
}
function spotterMoveGhost(x,y){
 if(!spotterDrag.ghost)return;
 const mobile=window.matchMedia('(max-width:899px)').matches;
 const width=Number(spotterDrag.ghost.dataset.lockedWidth)||0;
 const height=Number(spotterDrag.ghost.dataset.lockedHeight)||0;
 const offsetY=mobile?height*.82:height/2;
 const scale=mobile?1.02:1.05;
 spotterDrag.ghost.style.setProperty('left',`${x-width/2}px`,'important');
 spotterDrag.ghost.style.setProperty('top',`${y-offsetY}px`,'important');
 spotterDrag.ghost.style.setProperty('transform',`scale(${scale})`,'important');
}
function spotterClearDropHighlights(){
 document.querySelectorAll('.spotter-file-column.spotter-file-active,.spotter-maintenance.spotter-drop-target')
  .forEach(node=>node.classList.remove('spotter-file-active','spotter-drop-target'));
}
function spotterCreatePlaceholder(rect){
 const placeholder=document.createElement('div');
 placeholder.className='spotter-card-placeholder';
 placeholder.style.width=`${rect.width}px`;
 placeholder.style.height=`${rect.height}px`;
 return placeholder;
}
function spotterCreateGhost(card,rect){
 const width=Math.round(rect.width*100)/100;
 const height=Math.round(rect.height*100)/100;
 const ghost=document.createElement('div');
 ghost.className='spotter-drag-preview';
 ghost.dataset.lockedWidth=String(width);
 ghost.dataset.lockedHeight=String(height);
 ghost.innerHTML=card.innerHTML;
 ghost.querySelectorAll('button,[onpointerdown]').forEach(node=>node.remove());
 const computed=getComputedStyle(card);
 ghost.style.setProperty('position','fixed','important');
 ghost.style.setProperty('left','0px','important');
 ghost.style.setProperty('top','0px','important');
 ghost.style.setProperty('width',`${width}px`,'important');
 ghost.style.setProperty('min-width',`${width}px`,'important');
 ghost.style.setProperty('max-width',`${width}px`,'important');
 ghost.style.setProperty('height',`${height}px`,'important');
 ghost.style.setProperty('min-height',`${height}px`,'important');
 ghost.style.setProperty('max-height',`${height}px`,'important');
 ghost.style.setProperty('box-sizing','border-box','important');
 ghost.style.setProperty('margin','0','important');
 ghost.style.setProperty('padding',computed.padding,'important');
 ghost.style.setProperty('border',computed.border,'important');
 ghost.style.setProperty('border-radius',computed.borderRadius,'important');
 ghost.style.setProperty('background',computed.background,'important');
 ghost.style.setProperty('color',computed.color,'important');
 ghost.style.setProperty('display',computed.display==='none'?'flex':computed.display,'important');
 ghost.style.setProperty('flex-direction',computed.flexDirection,'important');
 ghost.style.setProperty('align-items',computed.alignItems,'important');
 ghost.style.setProperty('justify-content',computed.justifyContent,'important');
 ghost.style.setProperty('gap',computed.gap,'important');
 ghost.style.setProperty('overflow','hidden','important');
 ghost.style.setProperty('pointer-events','none','important');
 ghost.style.setProperty('z-index','100000','important');
 ghost.style.setProperty('transform-origin','center center','important');
 document.body.appendChild(ghost);
 return ghost;
}
function spotterLockMobileScroll(){
 if(!window.matchMedia('(max-width:899px)').matches||spotterDrag.scrollLocked)return;
 const scrollY=window.scrollY||document.documentElement.scrollTop||0;
 spotterDrag.lockedScrollY=scrollY;
 spotterDrag.scrollLocked=true;
 document.documentElement.classList.add('spotter-scroll-locked');
 document.body.classList.add('spotter-scroll-locked');
 document.body.style.setProperty('--spotter-lock-scroll-y',`-${scrollY}px`);
}
function spotterUnlockMobileScroll(){
 if(!spotterDrag.scrollLocked)return;
 const scrollY=Number(spotterDrag.lockedScrollY)||0;
 document.documentElement.classList.remove('spotter-scroll-locked');
 document.body.classList.remove('spotter-scroll-locked');
 document.body.style.removeProperty('--spotter-lock-scroll-y');
 spotterDrag.scrollLocked=false;
 requestAnimationFrame(()=>window.scrollTo(0,scrollY));
}
function spotterPreventTouchScroll(event){
 if(spotterDrag.active)event.preventDefault();
}
let spotterLastDragActivationAt=0;
function spotterActivateDrag(){
 const card=spotterDrag.card;if(!card)return;
 spotterLastDragActivationAt=Date.now();
 spotterDrag.active=true;
 spotterDrag.timer=null;
 card.classList.remove('spotter-pressing');
 card.classList.add('spotter-holding');
 spotterLockMobileScroll();
 document.addEventListener('touchmove',spotterPreventTouchScroll,{passive:false});
 const rect=card.getBoundingClientRect();
 spotterDrag.originalParent=card.parentElement;
 spotterDrag.originalNext=card.nextSibling;
 spotterDrag.placeholder=spotterCreatePlaceholder(rect);
 card.parentElement.insertBefore(spotterDrag.placeholder,card);
 card.classList.add('dragging','drag-ready','spotter-held');
 spotterDrag.ghost=spotterCreateGhost(card,rect);
 spotterMoveGhost(spotterDrag.lastX,spotterDrag.lastY);
 document.body.classList.add('spotter-drag-active');
 if(navigator.vibrate)navigator.vibrate(30);
}
function spotterStartDrag(event,cardId,from){
 if(event.button!==undefined&&event.button!==0)return;
 const source=spotterDragSource(cardId,from);
 if(!source||!spotterQueueMovable(source))return;
 const card=event.currentTarget.closest('.spotter-queue-card');if(!card)return;
 spotterCancelPendingDrag();
 Object.assign(spotterDrag,{
  kv:cardId,from,pointerId:event.pointerId,startX:event.clientX,startY:event.clientY,
  lastX:event.clientX,lastY:event.clientY,active:false,card,target:null,
  ghost:null,placeholder:null,originalParent:null,originalNext:null
 });
 card.classList.add('spotter-pressing');
 try{card.setPointerCapture(event.pointerId)}catch(_){}
 spotterDrag.timer=setTimeout(spotterActivateDrag,450);
 document.addEventListener('pointermove',spotterOnDragMove,{passive:false});
 document.addEventListener('pointerup',spotterEndDrag,{once:true});
 document.addEventListener('pointercancel',spotterEndDrag,{once:true});
}
function spotterFindInsertion(list,y){
 const cards=[...list.querySelectorAll('.spotter-queue-card[data-spotter-queue-kv]')]
  .filter(node=>node!==spotterDrag.card);
 if(!cards.length)return null;
 for(const card of cards){
  const rect=card.getBoundingClientRect();
  const threshold=rect.top+rect.height*.48;
  if(y<threshold)return card;
 }
 return null;
}
function spotterPlacePlaceholder(list,before){
 const placeholder=spotterDrag.placeholder;if(!placeholder)return;
 if(before)list.insertBefore(placeholder,before);
 else list.appendChild(placeholder);
}
function spotterFindTargetColumn(x,y){
 const columns=[...document.querySelectorAll('[data-spotter-file]')];
 if(!columns.length)return null;
 const mobile=window.matchMedia('(max-width:899px)').matches;
 const horizontalTolerance=mobile?22:12;
 const verticalTolerance=mobile?180:100;
 let best=null,bestDistance=Infinity;
 for(const column of columns){
  const rect=column.getBoundingClientRect();
  const insideX=x>=rect.left-horizontalTolerance&&x<=rect.right+horizontalTolerance;
  const insideY=y>=rect.top-verticalTolerance&&y<=rect.bottom+verticalTolerance;
  if(!insideX||!insideY)continue;
  const centerX=(rect.left+rect.right)/2;
  const distance=Math.abs(x-centerX);
  if(distance<bestDistance){best=column;bestDistance=distance}
 }
 return best;
}

function spotterMobileMaintenanceDropTarget(clientX,clientY){
 const zone=document.querySelector('[data-spotter-drop-zone="maintenance"]');
 if(!zone)return null;
 const coarse=window.matchMedia?.('(pointer: coarse)')?.matches
  ||/iPhone|iPad|iPod|Android|Mobile/i.test(String(navigator?.userAgent||''));
 if(!coarse)return null;
 const rect=zone.getBoundingClientRect();
 const padX=34;
 const padTop=110;
 const padBottom=170;
 return clientX>=rect.left-padX&&clientX<=rect.right+padX
  &&clientY>=rect.top-padTop&&clientY<=rect.bottom+padBottom
  ?zone:null;
}

function spotterOnDragMove(event){
 if(spotterDrag.pointerId!==null&&event.pointerId!==spotterDrag.pointerId)return;
 spotterDrag.lastX=event.clientX;spotterDrag.lastY=event.clientY;
 if(!spotterDrag.active){
  const distance=Math.hypot(event.clientX-spotterDrag.startX,event.clientY-spotterDrag.startY);
  if(distance>10)spotterCancelPendingDrag();
  return;
 }
 event.preventDefault();
 if(spotterDrag.scrollLocked&&window.scrollY!==spotterDrag.lockedScrollY)window.scrollTo(0,spotterDrag.lockedScrollY);
 spotterMoveGhost(event.clientX,event.clientY);
 spotterClearDropHighlights();

 const element=document.elementFromPoint(event.clientX,event.clientY);
 const maintenance=spotterMobileMaintenanceDropTarget(event.clientX,event.clientY)
  ||element?.closest('[data-spotter-drop-zone="maintenance"]');
 if(maintenance){
  maintenance.classList.add('spotter-drop-target');
  spotterDrag.target={type:'maintenance'};
  return;
 }

 const column=spotterFindTargetColumn(event.clientX,event.clientY);
 const list=column?.querySelector('.spotter-file-list');
 if(!column||!list){spotterDrag.target=null;return}

 column.classList.add('spotter-file-active');

 const cards=[...list.querySelectorAll('.spotter-queue-card[data-spotter-queue-kv]')]
  .filter(node=>node!==spotterDrag.card);
 let before=null;

 if(cards.length===1){
  const rect=cards[0].getBoundingClientRect();
  before=event.clientY<rect.top+rect.height*.48?cards[0]:null;
 }else{
  before=spotterFindInsertion(list,event.clientY);
 }

 spotterPlacePlaceholder(list,before);
 // La vue inversée affiche les cartes dans l'ordre opposé : traduire la
 // position visuelle en index de la file réelle avant la mutation serveur.
 let beforeKv=before?.dataset.spotterQueueCardId||null;
 if(spotterViewInverted){
  const visualIndex=before?cards.indexOf(before):cards.length;
  beforeKv=visualIndex===0?null:(cards[visualIndex-1]?.dataset.spotterQueueCardId||null);
 }
 spotterDrag.target={
  type:'queue',
  file:column.dataset.spotterFile,
  beforeKv
 };
}
function spotterRestoreOriginalCard(){
 const {card,originalParent,originalNext}=spotterDrag;
 if(!card||!originalParent)return;
 if(originalNext&&originalNext.parentNode===originalParent)originalParent.insertBefore(card,originalNext);
 else originalParent.appendChild(card);
}
function spotterEndDrag(){
 document.removeEventListener('pointermove',spotterOnDragMove);
 document.removeEventListener('touchmove',spotterPreventTouchScroll);
 spotterCancelPendingDrag();
 const target=spotterDrag.active?spotterDrag.target:null;
 if(spotterDrag.active){
  if(target?.type==='maintenance')spotterMoveKartToMaintenance(spotterDrag.kv,spotterDrag.from);
  else if(target?.type==='queue')spotterMoveKartInQueue(spotterDrag.kv,spotterDrag.from,target.beforeKv,target.file);
  else spotterRestoreOriginalCard();
 }
 spotterClearDropHighlights();
 spotterDrag.card?.classList.remove('dragging','drag-ready','spotter-holding','spotter-held','spotter-pressing');
 spotterDrag.ghost?.remove();
 spotterDrag.placeholder?.remove();
 document.body.classList.remove('spotter-drag-active');
 spotterUnlockMobileScroll();
 Object.assign(spotterDrag,{
  kv:null,from:null,pointerId:null,ghost:null,placeholder:null,timer:null,
  startX:0,startY:0,lastX:0,lastY:0,active:false,card:null,
  originalParent:null,originalNext:null,target:null,lockedScrollY:0,scrollLocked:false
 });
}
function spotterMoveKartInQueue(cardId,from,beforeCardId=null,targetFile=null){
 spotterRememberUndo();
 let item=null;
 if(from==='queue'){
  const index=spotterState.queue.findIndex(entry=>entry.cardId===cardId&&['available','reserved'].includes(entry.status));if(index<0)return;
  [item]=spotterState.queue.splice(index,1);
 }else{
  const index=spotterState.maintenance.findIndex(entry=>entry.cardId===cardId);if(index<0)return;
  [item]=spotterState.maintenance.splice(index,1);item.status='available';item.reinsertedAt=Date.now();
 }
 if(targetFile)item.queueFile=Math.max(1,Math.min(spotterState.mode,Number(targetFile)||1));
 let target=beforeCardId?spotterState.queue.findIndex(entry=>entry.cardId===beforeCardId):-1;
 if(target<0)target=spotterState.queue.length;
 // Une carte verte ne peut pas passer devant une carte rouge déjà attribuée.
 // Une carte rouge peut être déplacée librement.
 if(item.status==='available'){
  const firstAvailable=spotterState.queue.findIndex(entry=>entry.status==='available'&&(Number(entry.queueFile)||1)===(Number(item.queueFile)||1));
  if(firstAvailable>=0)target=Math.max(target,firstAvailable);
 }
 spotterState.queue.splice(target,0,item);
 spotterLogMovement('manual_reorder',{cardId,kv:item?.kv,from,to:'queue',beforeCardId});saveSpotterFoundation();spotterRenderCurrent();
}
function spotterCancelReplacement(){
 spotterState.replacementRequest=null;spotterRenderCurrent();
}
function spotterRequestReservedReplacement(cardId){
 const reserved=spotterState.queue.find(entry=>entry.cardId===cardId&&entry.status==='reserved');
 if(!reserved)return false;
 const candidates=spotterState.queue.filter(entry=>entry.cardId!==cardId&&entry.status==='available');
 if(!candidates.length){
  alert(`Aucun autre kart disponible pour ${spotterDisplayName(reserved.reservedTeam)}. Le kart rouge ne peut pas être envoyé en maintenance tant qu’un remplaçant n’est pas disponible.`);
  return false;
 }
 spotterState.replacementRequest={cardId:reserved.cardId,team:reserved.reservedTeam,requestedAt:Date.now()};
 spotterRenderCurrent();return true;
}
// V7.2.1938 — Sélection exceptionnelle du KV attribué sans changer le FIFO normal.
// La sélection ne porte que sur les kart physiques disponibles de la zone QC.
function spotterCloseKvPicker(){
 const picker=document.getElementById('spotter-kv-assign-picker');
 if(picker)picker.remove();
}
function spotterSwapReservedKv(oldCardId,newCardId){
 spotterCloseKvPicker();
 const reserved=spotterState.queue.find(item=>item.cardId===oldCardId&&item.status==='reserved');
 const available=spotterState.queue.find(item=>item.cardId===newCardId&&item.status==='available');
 if(!reserved||!available||reserved===available)return false;
 const team=String(reserved.reservedTeam||'').trim();
 const assignment=spotterState.assignments?.[team];
 // Ne jamais réattribuer après la sortie ; le kart de l'équipe doit encore être au PIT.
 if(!team||!assignment||assignment.status!=='pit'||String(assignment.pendingReplacementKv||'')!==String(reserved.kv||''))return false;
 const oldKv=reserved.kv,newKv=available.kv;
 spotterRememberUndo();
 // Les deux cartes restent physiquement à leur emplacement (file + rang FIFO) d'origine.
 // Seule la réservation change ; aucun identifiant KV, score ni registre n'est réécrit.
 available.status='reserved';
 available.reservedTeam=team;
 available.pitInAt=reserved.pitInAt||Date.now();
 available.reservedAt=reserved.reservedAt||Date.now();
 available.sourceLastTeam=available.lastTeam;
 available.estimated=Boolean(reserved.estimated);
 reserved.status='available';
 reserved.lastTeam=reserved.sourceLastTeam||reserved.lastTeam;
 delete reserved.reservedTeam;
 delete reserved.pitInAt;
 delete reserved.reservedAt;
 delete reserved.sourceLastTeam;
 delete reserved.estimated;
 assignment.pendingReplacementKv=newKv;
 spotterLogMovement('manual_reserved_swap',{team,oldKv,newKv,oldCardId,newCardId,oldQueueFile:Number(reserved.queueFile)||1,newQueueFile:Number(available.queueFile)||1});
 saveSpotterFoundation();spotterRenderCurrent();
 return true;
}
function spotterOpenReservedKvPicker(event,cardId){
 if(event){event.preventDefault();event.stopPropagation()}
 // Un long appui / drag ne doit jamais provoquer une ouverture accidentelle.
 if(spotterDrag.active||Date.now()-spotterLastDragActivationAt<700)return;
 spotterCloseKvPicker();
 const reserved=spotterState.queue.find(item=>item.cardId===cardId&&item.status==='reserved');
 if(!reserved)return;
 const available=spotterState.queue.filter(item=>item.status==='available'&&item.cardId!==cardId);
 const queueIndex=new Map(spotterState.queue.map((item,index)=>[item.cardId,index]));
 available.sort((a,b)=>(Number(a.queueFile)||1)-(Number(b.queueFile)||1)||(queueIndex.get(a.cardId)||0)-(queueIndex.get(b.cardId)||0));
 const select=document.createElement('select');
 select.id='spotter-kv-assign-picker';
 select.className='spotter-kv-assign-picker';
 select.setAttribute('aria-label','Changer le kart attribué à '+spotterDisplayName(reserved.reservedTeam));
 const current=document.createElement('option');current.value='';current.textContent=String(reserved.kv)+' — attribution actuelle';select.appendChild(current);
 available.forEach(item=>{const option=document.createElement('option');option.value=String(item.cardId);option.textContent=String(item.kv)+' · File '+(Number(item.queueFile)||1);select.appendChild(option)});
 if(!available.length){const option=document.createElement('option');option.textContent='Aucun autre KV disponible';option.disabled=true;select.appendChild(option)}
 select.addEventListener('change',()=>{if(select.value)spotterSwapReservedKv(cardId,select.value);else spotterCloseKvPicker()});
 select.addEventListener('keydown',e=>{if(e.key==='Escape')spotterCloseKvPicker()});
 select.addEventListener('blur',()=>setTimeout(spotterCloseKvPicker,140));
 document.body.appendChild(select);
 const anchor=event?.currentTarget||document.querySelector('[data-spotter-queue-card-id="'+cardId+'"] .spotter-kv-value');
 const rect=anchor?.getBoundingClientRect()||{left:10,bottom:40};
 select.style.left=Math.max(8,Math.min(rect.left,window.innerWidth-226))+'px';
 select.style.top=Math.max(8,Math.min(rect.bottom+5,window.innerHeight-48))+'px';
 select.focus();
}
function spotterConfirmReservedReplacement(oldCardId,newCardId){
 const oldIndex=spotterState.queue.findIndex(entry=>entry.cardId===oldCardId&&entry.status==='reserved');
 const newIndex=spotterState.queue.findIndex(entry=>entry.cardId===newCardId&&entry.status==='available');
 if(oldIndex<0||newIndex<0){spotterState.replacementRequest=null;spotterRenderCurrent();return false}
 const oldKart=spotterState.queue[oldIndex],newKart=spotterState.queue[newIndex];
 const team=String(oldKart.reservedTeam||'').trim();if(!team)return false;
 spotterRememberUndo();

 // Toutes les informations d'équipe restent sur le nouveau kart.
 newKart.status='reserved';
 newKart.reservedTeam=team;
 newKart.pitInAt=oldKart.pitInAt||Date.now();
 newKart.reservedAt=oldKart.reservedAt||Date.now();
 newKart.sourceLastTeam=newKart.lastTeam;
 newKart.estimated=Boolean(oldKart.estimated);

 const assignment=spotterState.assignments?.[team];
 if(assignment){assignment.status='pit';assignment.pendingReplacementKv=newKart.kv}

 // L'ancien kart part physiquement en maintenance.
 spotterState.queue.splice(oldIndex,1);
 oldKart.status='maintenance';oldKart.enteredAt=Date.now();oldKart.currentTeam=null;
 oldKart.lastTeam=oldKart.sourceLastTeam||oldKart.lastTeam;
 delete oldKart.reservedTeam;delete oldKart.pitInAt;delete oldKart.reservedAt;delete oldKart.sourceLastTeam;delete oldKart.estimated;
 spotterState.maintenance.push(oldKart);

 spotterState.replacementRequest=null;
 spotterLogMovement('reserved_replacement_maintenance',{team,oldKv:oldKart.kv,newKv:newKart.kv,newQueueFile:Number(newKart.queueFile)||1});
 saveSpotterFoundation();spotterRenderCurrent();return true;
}
function spotterReplacementOverlay(){
 const request=spotterState.replacementRequest;if(!request)return '';
 const reserved=spotterState.queue.find(entry=>entry.cardId===request.cardId&&entry.status==='reserved');
 if(!reserved){spotterState.replacementRequest=null;return ''}
 const queueOrder=new Map(spotterState.queue.map((entry,index)=>[entry.cardId,index]));
 const candidates=spotterState.queue
  .filter(entry=>entry.cardId!==reserved.cardId&&entry.status==='available')
  .slice()
  .sort((a,b)=>{
   const fileDiff=(Number(a.queueFile)||1)-(Number(b.queueFile)||1);
   if(fileDiff)return fileDiff;
   return (queueOrder.get(a.cardId)??0)-(queueOrder.get(b.cardId)??0);
  });
 const cards=candidates.map(item=>`<button type="button" class="spotter-replacement-card" onclick="spotterConfirmReservedReplacement('${spotterEscapeJs(reserved.cardId)}','${spotterEscapeJs(item.cardId)}')"><strong>${spotterEscape(spotterOriginLabel(item))}</strong><span>${spotterEscape(item.kv)} · File ${Number(item.queueFile)||1}</span><small>Score ${item.score??'—'}</small></button>`).join('');
 return `<div class="spotter-replacement-overlay" role="dialog" aria-modal="true"><div class="spotter-replacement-panel"><div class="spotter-replacement-title">CHANGEMENT DE KART</div><p>Cliquez sur le nouveau kart de <strong>${spotterEscape(spotterDisplayName(reserved.reservedTeam))}</strong>.</p><p class="spotter-replacement-note">Le temps d’arrêt aux stands continue sur le nouveau kart.</p><div class="spotter-replacement-grid">${cards||'<div class="spotter-empty">Aucun kart disponible.</div>'}</div><button type="button" class="spotter-secondary" onclick="spotterCancelReplacement()">ANNULER</button></div></div>`;
}
function spotterMoveKartToMaintenance(cardId,from){
 if(from!=='queue')return;
 const item=spotterState.queue.find(entry=>entry.cardId===cardId&&['available','reserved'].includes(entry.status));if(!item)return;
 if(item.status==='reserved'){spotterRequestReservedReplacement(cardId);return}
 spotterRememberUndo();
 const index=spotterState.queue.findIndex(entry=>entry.cardId===cardId);if(index<0)return;
 const [available]=spotterState.queue.splice(index,1);available.status='maintenance';available.enteredAt=Date.now();spotterState.maintenance.push(available);
 spotterLogMovement('manual_maintenance',{cardId,kv:available?.kv});saveSpotterFoundation();spotterRenderCurrent();
}
function spotterQueueVisualState(items,index){
 const item=items[index];
 if(!item)return 'waiting';
 if(item.status==='reserved')return 'reserved';
 const firstAvailableIndex=items.findIndex(entry=>entry?.status==='available');
 return index===firstAvailableIndex?'next':'waiting';
}
const SPOTTER_FILE_COLORS_KEY=velocityWorkspaceStorageKey('velocity_spotter_file_title_colors_v1');
function spotterFileColors(){try{const v=JSON.parse(localStorage.getItem(SPOTTER_FILE_COLORS_KEY)||'[]');return Array.isArray(v)?v:[]}catch(_){return []}}
function spotterFileColor(file){const color=spotterFileColors()[file-1];return /^#[0-9a-fA-F]{6}$/.test(color||'')?color:'#aeb6c5'}
function spotterSetFileTitleColor(file,color){if(!/^#[0-9a-fA-F]{6}$/.test(color||''))return;const list=spotterFileColors();list[file-1]=color;spotterSafeLocalSet(SPOTTER_FILE_COLORS_KEY,JSON.stringify(list));document.querySelectorAll(`[data-spotter-file-title="${file}"]`).forEach(node=>node.style.color=color)}
// V7.2.1931 — Orientation propre à cet appareil, jamais envoyée au serveur.
const SPOTTER_VIEW_ORIENTATION_KEY=velocityWorkspaceStorageKey('velocity_spotter_view_orientation_v1');
let spotterViewInverted=false;
try{spotterViewInverted=localStorage.getItem(SPOTTER_VIEW_ORIENTATION_KEY)==='inverted'}catch(_){}
function spotterToggleViewOrientation(){
 spotterViewInverted=!spotterViewInverted;
 spotterSafeLocalSet(SPOTTER_VIEW_ORIENTATION_KEY,spotterViewInverted?'inverted':'normal');
 spotterRenderCurrent();
 // Les deux panneaux partagent désormais la même orientation sur cet appareil.
 if(typeof analyzerRenderSpotterCards==='function')analyzerRenderSpotterCards();
}
function spotterOrientationButton(){
 return `<button type="button" class="spotter-orientation-toggle ${spotterViewInverted?'active':''}" onclick="spotterToggleViewOrientation()" title="Inverser le sens de sortie des stands" aria-label="Inverser la vue des files et de la ligne de sortie" aria-pressed="${spotterViewInverted?'true':'false'}">↻</button>`;
}
function spotterRenderQueueColumns(sourceState=spotterState){
 const count=Math.max(1,Math.min(3,Number(sourceState.mode||sourceState.queue_mode)||1));
 const columns=[];
 for(let i=0;i<count;i+=1){
  const file=spotterViewInverted?count-i:i+1;
  const items=(sourceState.queue||[]).filter(item=>(Number(item.queueFile)||1)===file);
  // V7.2.1925 — Séparation purement visuelle : aucune mutation de la file,
  // du statut physique, ni de l'ordre stocké côté serveur.
  const reserved=items.filter(item=>item.status==='reserved');
  const available=items.filter(item=>item.status==='available');
  const other=items.filter(item=>item.status!=='reserved'&&item.status!=='available');
  const reservedCards=reserved.map(item=>spotterQueueCard(item,'reserved')).join('');
  const availableCards=available.map((item,index)=>spotterQueueCard(item,index===0?'next':'waiting')).join('');
  const divider=items.length?'<div class="spotter-queue-start-line" role="separator" aria-label="Ligne de sortie des stands"><span>LIGNE DE SORTIE</span></div>':'';
  const cards=items.length?(spotterViewInverted
   ? [...other].reverse().map(item=>spotterQueueCard(item)).join('')+[...available].reverse().map((item,index)=>spotterQueueCard(item,index===available.length-1?'next':'waiting')).join('')+divider+[...reserved].reverse().map(item=>spotterQueueCard(item,'reserved')).join('')
   : reservedCards+divider+availableCards+other.map(item=>spotterQueueCard(item)).join('')):'<div class="spotter-empty spotter-file-empty">File vide</div>';
  const title=`<div class="spotter-file-title" data-spotter-file-title="${file}" style="color:${spotterFileColor(file)}">FILE ${file}<input class="spotter-file-title-color" type="color" aria-label="Couleur du titre FILE ${file}" title="Changer la couleur de FILE ${file}" value="${spotterFileColor(file)}" oninput="spotterSetFileTitleColor(${file},this.value)" onclick="event.stopPropagation()"></div>`;
  const list=`<div class="spotter-file-list" data-spotter-drop-zone="queue">${cards}</div>`;
  columns.push(`<div class="spotter-file-column ${spotterViewInverted?'spotter-file-inverted':''}" data-spotter-file="${file}">${spotterViewInverted?list+title:title+list}</div>`);
 }
 return `<div class="spotter-queues-orientation">${spotterOrientationButton()}<div class="spotter-queues-layout queues-${count} ${spotterViewInverted?'spotter-layout-inverted':''}">${columns.join('')}</div></div>`;
}
// V1883: a compact reader of the SAME server-authoritative KV registry.
// This does not evaluate scores or infer physical identities from Apex numbers.
function spotterKartTrackingPanel(){
 const items=Object.entries(spotterState.kartRegistry||{}).filter(([,row])=>row&&row.trace!=='superseded');
 const rows=items.slice(0,250).map(([kv,row])=>{
  const history=Array.isArray(row.history)?row.history:[];
  const current=history.length?history[history.length-1]:null;
  const reference=Number(row.speed?.reference);
  const recent=Number(row.speed?.recent);
  const note=(v)=>Number.isFinite(v)&&Number.isFinite(reference)&&reference>0?
   (Math.round(Math.max(0,Math.min(100,100-1000*(v/reference-1)))*10)/10).toFixed(1):'—';
  const currentNote=row.speed?.recent==null?'—':note(recent);
  const best=row.bestEver&&Number.isFinite(Number(row.bestEver.score))?Number(row.bestEver.score).toFixed(1):'—';
  return `<tr><td>${spotterEscape(kv)}</td><td>${spotterEscape(spotterDisplayName(current?.teamLabel||current?.team||'—'))}</td><td>${spotterEscape(currentNote)}${currentNote!=='—'&&row.speed?.provisional?'*':''}</td><td>${spotterEscape(best)}${best!=='—'&&row.bestEver?.provisional?'*':''}</td><td><details><summary>${history.length} affectation(s)</summary>${history.map((event,i)=>`<div>${i+1}. ${spotterEscape(spotterDisplayName(event.teamLabel||event.team))} · ${event.score==null?'—':spotterEscape(Number(event.score).toFixed(1))}${event.scoreProvisional?'*':''}</div>`).join('')}<button type="button" class="spotter-secondary kv-transfer-action" onclick="spotterConfirmPhysicalKart('${spotterEscapeJs(kv)}')">CORRIGER TRANSFERT</button></details></td></tr>`;
 }).join('');
 return `<section class="spotter-card" style="margin-bottom:12px"><div class="spotter-card-body"><details id="spotterKvRegistryDetails"><summary style="cursor:pointer;font-weight:800">SUIVI KARTS · REGISTRE KV (${items.length})</summary>
 <p class="spotter-intro">KV attribués automatiquement · notes calculées et enregistrées côté serveur.</p>
 <div style="display:flex;gap:8px;flex-wrap:wrap;margin:8px 0"><button type="button" class="spotter-secondary" onclick="spotterStartKvCollection()">DÉMARRER LE SUIVI</button><button type="button" class="spotter-secondary" onclick="spotterStopKvCollection()">TERMINER LE SUIVI</button></div>
 <div style="overflow-x:auto"><table class="analyzer-kartiq-table"><thead><tr><th>KV</th><th>ÉQUIPE ACTUELLE</th><th>PERF. LIVE</th><th>VELOCITY</th><th>REGISTRE</th></tr></thead><tbody>${rows}</tbody></table></div>
 <p class="spotter-intro">* Note provisoire. La meilleure note est figée au niveau historique atteint pendant la course. Un transfert ambigu reste à confirmer.</p>
 </details></div></section>`;
}
async function spotterStartKvCollection(){
 try{
  const response=await fetch('/api/spotter-kv-tracking',{method:'POST',headers:spotterKvHeaders(true),body:'{}'});
  const data=await response.json();if(!response.ok||!data.ok)throw Error(data.error||'Démarrage impossible');
  await spotterPullRegistry({forceServer:true});await spotterRegistrySeedLiveTeams();window.alert('Collecte KV démarrée côté serveur.');
 }catch(error){window.alert(String(error?.message||error));}
}
async function spotterStopKvCollection(){
 if(!window.confirm('Terminer la collecte KV ? Le registre et ses notes seront conservés.'))return;
 try{
  const response=await fetch('/api/spotter-kv-tracking',{method:'DELETE',headers:spotterKvHeaders()});
  const data=await response.json();if(!response.ok||!data.ok)throw Error(data.error||'Arrêt impossible');
  await spotterPullRegistry({forceServer:true});
  renderSpotterFoundation('live');
  window.alert('Suivi KV terminé. Registre archivé ; le prochain démarrage repart sans anciennes notes.');
 }catch(error){window.alert(String(error?.message||error));}
}
async function spotterConfirmPhysicalKart(kv){
 if(!spotterRegistryRunId||!spotterRegistryReady){window.alert('Registre non synchronisé');return;}
 const drivers=(spotterLiveState()?.drivers||[]).filter(d=>Number(d.apex_row)>0);
 const hint=drivers.slice(0,25).map(d=>`${d.apex_row}: ${d.driver||'Équipe'}`).join('\n');
 const choice=window.prompt(`Affectation physique de ${kv} : numéro de ligne Apex\n${hint}`);
 if(choice===null)return;
 const driver=drivers.find(d=>Number(d.apex_row)===Number(choice.trim()));
 if(!driver){window.alert('Équipe introuvable : transfert annulé');return;}
 if(!window.confirm(`Confirmer ${kv} → ${driver.driver||driver.apex_row} ?`))return;
 try{
  const response=await fetch('/api/spotter-registry/confirm-transfer',{method:'POST',
   headers:{'Content-Type':'application/json'},body:JSON.stringify({run_id:spotterRegistryRunId,
    base_updated_at_ms:spotterRegistryUpdatedAt,kv,
    team:`apex:${driver.apex_row}`,team_label:String(driver.driver||'')})});
  const data=await response.json();if(!response.ok||!data.ok)throw Error(data.error||'Transfert refusé');
  spotterState.kartRegistry=spotterClone(data.registry);
  spotterRegistryUpdatedAt=Number(data.registry_updated_at_ms)||spotterRegistryUpdatedAt;
  spotterPublishKartScoreReference();renderSpotterFoundation('live');
 }catch(error){window.alert(String(error?.message||error));void spotterPullRegistry({forceServer:true});}
}
function renderSpotterFoundation(forceStep){
 const root=document.getElementById('spotterApp');if(!root)return;
 // The live Spotter rerenders often: retain the user's open KV register.
 const kvDetailsOpen=Boolean(root.querySelector('#spotterKvRegistryDetails')?.open);
 const step=forceStep||(spotterState.configured?(spotterState.recalibrating?'recalibrate':'live'):'mode');
 spotterUiStep=step;
 root.innerHTML=`<div class="spotter-shell">
  <div class="spotter-top-accent" aria-hidden="true"></div>
  <div class="spotter-desktop-heading"><span>SPOTTER</span><small id="spotter-sync-diagnostic" style="margin-left:14px;color:#8cdbb4;font:600 10px sans-serif;letter-spacing:.04em"></small></div>
  ${spotterCommandBar(step)}
  <div class="spotter-step ${step==='mode'?'active':''}" id="spotterModeStep">
   <section class="spotter-card"><div class="spotter-card-head"><h2>Mode Quick Change</h2></div><div class="spotter-card-body"><button class="spotter-secondary spotter-mobile-kart-mode-link" type="button" onclick="spotterOpenKartModeDialog()">MODE KARTS · <span data-spotter-kart-mode-label>${spotterKartModeLabel()}</span></button><p class="spotter-intro">Choisissez le nombre de files utilisé par le circuit avant de lancer le Spotter.</p><div class="spotter-mode-grid"><button class="spotter-mode-option ${spotterState.mode===1?'active':''}" type="button" onclick="setSpotterMode(1)"><strong>1</strong><span>File</span><small>Verticale</small></button><button class="spotter-mode-option ${spotterState.mode===2?'active':''}" type="button" onclick="setSpotterMode(2)"><strong>2</strong><span>Files</span><small>Côte à côte</small></button><button class="spotter-mode-option ${spotterState.mode===3?'active':''}" type="button" onclick="setSpotterMode(3)"><strong>3</strong><span>Files</span><small>Côte à côte</small></button></div><button class="spotter-secondary spotter-cancel-setup" type="button" onclick="spotterCancelSetup()">ANNULER</button></div></section>
  </div>
  <div class="spotter-step ${step==='queue'?'active':''}" id="spotterQueueStep">
   <section class="spotter-card"><div class="spotter-card-head"><h2>Initialiser ${spotterState.mode>1?'les files':'la file'}</h2><span>${spotterState.setupKarts.length} kart(s)</span></div><div class="spotter-card-body"><p class="spotter-intro">Chaque file possède son propre stock de karts. Un kart est déjà prévu dans chaque file ; utilisez le bouton « Ajouter un kart » situé sous la file concernée pour compléter uniquement cette file.</p><div id="spotterSetupRows">${spotterRenderSetupFiles()}</div><button id="spotterLaunchButton" class="spotter-primary" type="button" onclick="launchSpotterFoundation()">LANCER LE SPOTTER</button><button class="spotter-secondary spotter-cancel-setup" type="button" onclick="spotterCancelSetup()">ANNULER</button></div></section>
  </div>
  <div class="spotter-step ${step==='addkart'?'active':''}" id="spotterAddKartStep">
   <section class="spotter-card"><div class="spotter-card-head"><h2>Ajouter un kart</h2></div><div class="spotter-card-body"><p class="spotter-intro">Ajoutez un ou plusieurs karts remis en service. Chaque colonne correspond à une file, comme dans la préparation Quick Change. Les nouveaux karts sont ajoutés en dernière position.</p>${spotterRenderAddKartFiles()}<button class="spotter-primary" type="button" onclick="spotterConfirmAddKarts()">AJOUTER</button><button class="spotter-secondary spotter-cancel-setup" type="button" onclick="spotterCancelAddKart()">ANNULER</button></div></section>
  </div>
  <div class="spotter-step ${step==='live'?'active':''}" id="spotterLiveStep">
   ${spotterKartTrackingPanel()}
   ${spotterState.freeMode?`<div class="spotter-free-status"><strong>MODE AUTO — SUIVI ESTIMÉ</strong><span>Depuis ${new Date(Number(spotterState.freeStartedAt||Date.now())).toLocaleTimeString('fr-FR',{hour:'2-digit',minute:'2-digit'})} · ${spotterState.freePitIns} entrée(s) · ${spotterState.freePitOuts} sortie(s)</span></div>`:''}
   <div class="spotter-live-desktop-layout">
    <div class="spotter-desktop-queues">
     <section class="spotter-card spotter-queue-panel"><div class="spotter-card-body">${spotterRenderQueueColumns()}</div></section>
    </div>
    <aside class="spotter-desktop-sidebar">
     <section class="spotter-card spotter-incoming-panel"><div class="spotter-card-body"><div class="spotter-section-title"><span>Karts entrants</span><span class="spotter-badge">${spotterState.incoming.length}</span></div>${spotterState.incoming.length?`<div class="spotter-incoming-grid">${spotterState.incoming.map(spotterIncomingCard).join('')}</div>`:'<div class="spotter-empty">Aucun kart entrant à valider.</div>'}</div></section>
     <section class="spotter-card spotter-maintenance" data-spotter-drop-zone="maintenance"><div class="spotter-card-body"><div class="spotter-section-title"><span>🔧 ZONE MECA</span><span>${spotterState.maintenance.length}</span></div>${spotterState.maintenance.length?`<div class="spotter-maintenance-grid">${spotterState.maintenance.map(spotterMaintenanceCard).join('')}</div>`:'<div class="spotter-empty">Aucun kart en zone méca.</div>'}</div></section>
    </aside>
   </div>
   <div class="spotter-footer-actions"><button class="spotter-secondary spotter-mobile-kart-mode-link" type="button" onclick="spotterOpenKartModeDialog()">MODE KARTS · <span data-spotter-kart-mode-label>${spotterKartModeLabel()}</span></button><button class="spotter-secondary" type="button" onclick="spotterOpenAddKart()">AJOUTER UN KART</button><button class="spotter-secondary" type="button" onclick="resetSpotterFoundation()">RÉINITIALISER</button></div>
  </div>
  <div class="spotter-step ${step==='recalibrate'?'active':''}" id="spotterRecalibrateStep">
   <div class="spotter-recalibrate-desktop-layout">
    <div class="spotter-recalibrate-main">
     <section class="spotter-card spotter-recalibrate-card"><div class="spotter-card-body"><h2>RECALER LA FILE</h2><p>Le mode Auto a continué à suivre la file, mais les attributions restent estimées.</p><div class="spotter-recalibrate-summary"><span>${spotterState.freePitIns} PIT IN</span><span>${spotterState.freePitOuts} PIT OUT</span><span>${spotterFreeDuration()}</span></div></div></section>
     <section class="spotter-card spotter-queue-panel"><div class="spotter-card-body">${spotterRenderQueueColumns()}</div></section>
     <button class="spotter-primary spotter-confirm-recalibration" type="button" onclick="spotterConfirmRecalibration()">✓ VALIDER LE RECALAGE</button>
    </div>
    <aside class="spotter-recalibrate-sidebar">
     <section class="spotter-card"><div class="spotter-card-body"><div class="spotter-section-title"><span>Karts entrants</span><span class="spotter-badge">${spotterState.incoming.length}</span></div>${spotterState.incoming.length?`<div class="spotter-incoming-grid">${spotterState.incoming.map(spotterIncomingCard).join('')}</div>`:'<div class="spotter-empty">Aucun kart entrant à valider.</div>'}</div></section>
     <section class="spotter-card spotter-maintenance" data-spotter-drop-zone="maintenance"><div class="spotter-card-body"><div class="spotter-section-title"><span>🔧 ZONE MECA</span><span>${spotterState.maintenance.length}</span></div>${spotterState.maintenance.length?`<div class="spotter-maintenance-grid">${spotterState.maintenance.map(spotterMaintenanceCard).join('')}</div>`:'<div class="spotter-empty">Aucun kart en zone méca.</div>'}</div></section>
    </aside>
   </div>
  </div>
  ${spotterReplacementOverlay()}
 </div>`;
 const kvDetails=root.querySelector('#spotterKvRegistryDetails');
 if(kvDetails)kvDetails.open=kvDetailsOpen;
 spotterUpdateSyncBadge();
}
function spotterDisplayName(value){
 const raw=String(value??'—').trim();
 const resolved=/^apex:\d+$/.test(raw)?spotterAssignmentLabel(raw):raw;
 return String(resolved||'—').replace(/^\s*Kart\s+/i,'').trim()||'—';
}
function spotterOriginLabel(item){return item?.lastTeam&&item.lastTeam!=='Initialisation'?spotterDisplayName(item.lastTeam):spotterDisplayName(item?.apexKart||'—')}
function spotterSelectIncomingQueue(id,file){
 const count=Math.max(1,Math.min(3,Number(spotterState.mode)||1));
 spotterState.incomingQueueSelections[id]=Math.max(1,Math.min(count,Number(file)||1));
 saveSpotterFoundation();spotterRenderCurrent();
}
function spotterSelectIncomingNoQuickChange(id){
 spotterState.incomingQueueSelections[id]='none';
 saveSpotterFoundation();spotterRenderCurrent();
}
function spotterValidateIncomingNoQuickChange(id){
 const index=spotterState.incoming.findIndex(item=>item.id===id);if(index<0)return false;
 const incoming=spotterState.incoming[index];
 spotterRememberUndo();
 spotterState.incoming.splice(index,1);
 delete spotterState.incomingQueueSelections[id];
 const driver=spotterFindDriver(incoming.team);
 const current=spotterEnsureAssignment(incoming.team,driver);
 // L'équipe reste physiquement aux stands : aucun kart n'est réservé, aucune
 // file n'est modifiée. La future transition Apex pit -> track terminera l'arrêt.
 current.status='pit';current.currentTeam=incoming.team;current.pitInAt=incoming.pitInAt||Date.now();current.pendingReplacementKv=null;
 current.noQuickChangePending=true;
 if(incoming.returnedKv)current.kv=incoming.returnedKv;
 if(incoming.returnedKart)current.apexKart=incoming.returnedKart;
 spotterLogMovement('no_quick_change',{team:incoming.team,kv:current.kv});
 saveSpotterFoundation();renderSpotterFoundation('live');return true;
}
function spotterMaintenanceSelectionKey(cardId){return `maintenance:${String(cardId||'')}`}
// Le potentiel Analyzer appartient au KV physique, pas au dernier relais.
// L'absence de potentiel conserve la couleur neutre (jamais 0 par défaut).
function spotterKartPotential(kv){
 const key=String(kv||'').trim();
 if(!key)return null;
 const item=typeof window.velocityKartScoreRankings==='function'
  ?(window.velocityKartScoreRankings()||[]).find(row=>String(row.kv||'')===key):null;
 const live=item?.potential;
 if(item&&!item.localReference&&spotterValidScore(live))return Number(live);
 const stored=spotterState.kartRegistry?.[key]?.analyzerPotential;
 const epoch=spotterState.kartRegistry?.[key]?.analyzerPotentialEpoch;
 if(String(epoch||'')===String(spotterLiveState()?.kart_scoring_epoch||'')&&spotterValidScore(stored))return Number(stored);
 return null;
}
// Analyzer potentials are now written from Recorder evidence with the KV score.

function spotterQueueRating(kv){
 // S'appuie sur le référentiel KV déjà utilisé par Analyzer, sans inventer
 // d'identité à partir du numéro Apex ni calculer un score dans Spotter.
 const stored=spotterKartPotential(kv);
 if(stored!==null)return stored;
 const shared=spotterRegistryRating(kv);
 return spotterValidScore(shared?.value)?Number(shared.value):null;
}
function spotterDisplayPotential(kv){const value=spotterQueueRating(kv);return value===null?'—':String(Math.round(value*10)/10)}
function spotterQueueColorClass(item){return `score-${spotterScoreTone(spotterQueueRating(item?.kv))}`}
function spotterQueueCard(item,visualState='next'){
 const score=item.initialSetup?'—':spotterDisplayPotential(item.kv);
 if(item.status==='reserved')return `<div class="spotter-queue-card reserved spotter-draggable ${item.estimated?'estimated':''}" data-spotter-queue-kv="${spotterEscape(item.kv)}" data-spotter-queue-card-id="${spotterEscape(item.cardId||'')}" role="button" aria-label="Maintenir pour déplacer le kart attribué" onpointerdown="spotterStartDrag(event,'${spotterEscapeJs(item.cardId||'')}','queue')"><span class="spotter-team-number">${spotterEscape(spotterTeamNumber({team:item.reservedTeam}))}</span><strong>${spotterEscape(spotterDisplayName(item.reservedTeam))}</strong><small>${spotterEscape(spotterOriginLabel(item))}</small><div class="spotter-card-stats"><span class="spotter-score">${score}</span><span class="spotter-kv-value spotter-kv-change-trigger" role="button" tabindex="0" title="Cliquer pour choisir un autre KV disponible ; maintenir pour déplacer" onclick="spotterOpenReservedKvPicker(event,'${spotterEscapeJs(item.cardId||'')}')" onkeydown="if(event.key==='Enter'||event.key===' '){spotterOpenReservedKvPicker(event,'${spotterEscapeJs(item.cardId||'')}')}">${spotterEscape(item.kv)}</span></div>${spotterPitTimerMarkup(item)}</div>`;
 const waiting=visualState==='waiting';
 return `<div class="spotter-queue-card available ${waiting?'waiting ':'spotter-next-kart '}${item.initialSetup?'score-unknown':spotterQueueColorClass(item)} spotter-draggable" data-spotter-queue-kv="${spotterEscape(item.kv)}" data-spotter-queue-card-id="${spotterEscape(item.cardId||'')}" role="button" aria-label="Maintenir pour déplacer le kart" onpointerdown="spotterStartDrag(event,'${spotterEscapeJs(item.cardId||'')}','queue')"><span class="spotter-team-number">${spotterEscape(spotterTeamNumber({team:item.lastTeam}))}</span><strong>${spotterEscape(spotterOriginLabel(item))}</strong><div class="spotter-card-stats"><span class="spotter-score">${score}</span><span class="spotter-kv-value">${spotterEscape(item.kv)}</span></div></div>`;
}
// V1869 — PIT IN : lecture directe du pit_timer Apex, comme Focus Endurance V1854.
// Pas de projection locale ni de valeur issue de l'horloge lissée V1860.
function spotterPitOfficialClockForTeam(team){
 const driver=spotterFindDriver(team);
 if(String(driver?.status||'').toLowerCase()!=='pit')return '—';
 const value=String(driver?.pit_timer??'').trim();
 return typeof endurancePitOfficialLiveSeconds==='function'
  ?endurancePitOfficialLiveSeconds(value):'—';
}
function spotterPitTimerMarkup(item){
 const team=item?.reservedTeam||item?.team||item?.lastTeam||'';
 const official=spotterPitOfficialClockForTeam(team);
 return `<div class="spotter-pit-time ${official==='—'?'spotter-pit-unsynced':''}" data-spotter-pit-team="${spotterEscape(team)}" title="${official==='—'?'Compteur PIT Apex indisponible':'Compteur PIT Apex, identique à Focus Endurance'}">${official}</div>`;
}
function spotterFormatDuration(ms){const total=Math.max(0,Math.floor(Number(ms||0)/1000));const minutes=Math.floor(total/60);const seconds=total%60;return `${String(minutes).padStart(2,'0')}:${String(seconds).padStart(2,'0')}`}
function spotterTeamNumber(item){
 const driver=spotterFindDriver(item?.team||item?.name);
 const assignment=spotterState.assignments?.[String(item?.team||'')];
 const raw=item?.teamNumber??item?.team_number??item?.number??item?.num??assignment?.teamNumber??driver?.teamNumber??driver?.team_number??driver?.number??driver?.num??driver?.bib;
 if(raw!==undefined&&raw!==null&&String(raw).trim())return String(raw).trim();
 const match=String(item?.team||item?.name||'').trim().match(/^(?:TEAM|ÉQUIPE)?\s*#?([0-9]{1,4})\b/i);
 return match?match[1]:'—';
}
function updateSpotterLiveTimers(){
 document.querySelectorAll('[data-spotter-pit-team]').forEach(node=>{
  const official=spotterPitOfficialClockForTeam(node.dataset.spotterPitTeam||'');
  node.textContent=official;
  node.classList.toggle('spotter-pit-unsynced',official==='—');
  node.title=official==='—'?'Compteur PIT Apex indisponible':'Compteur PIT Apex, identique à Focus Endurance';
 });
}
function spotterIncomingCard(item){
 const selection=spotterState.incomingQueueSelections[item.id];
 const selected=Number(selection)||0;
 const noQuickChange=selection==='none';
 const count=Math.max(1,Math.min(3,Number(spotterState.mode)||1));
 const queueButtons=Array.from({length:count},(_,index)=>{
  const file=index+1;
  return `<button type="button" class="spotter-file-choice ${selected===file?'active':''}" onclick="spotterSelectIncomingQueue('${spotterEscapeJs(item.id)}',${file})" aria-pressed="${selected===file?'true':'false'}">${file}</button>`;
 }).join('')+`<button type="button" class="spotter-file-choice spotter-no-qc-choice ${noQuickChange?'active':''}" onclick="spotterSelectIncomingNoQuickChange('${spotterEscapeJs(item.id)}')" aria-pressed="${noQuickChange?'true':'false'}" title="Pas de Quick Change">✕</button>`;
 const canValidate=Boolean(selected||noQuickChange);
 const validateAction=noQuickChange?`spotterValidateIncomingNoQuickChange('${spotterEscapeJs(item.id)}')`:`spotterValidateIncoming('${spotterEscapeJs(item.id)}',false,{targetFile:${selected||'null'}})`;
 return `<div class="spotter-incoming-card">
  <div class="spotter-incoming-info">
   <span class="spotter-team-number">${spotterEscape(spotterTeamNumber(item))}</span>
   <strong>${spotterEscape(spotterDisplayName(item.name||item.team))}</strong>
   <span class="spotter-score">${spotterDisplayPotential(item.returnedKv)}</span>
   
   <span class="spotter-kv-value">${spotterEscape(item.returnedKv||'—')}</span>
   ${spotterPitTimerMarkup(item)}
  </div>
  <div class="spotter-incoming-control">
   <div class="spotter-file-choices">${queueButtons}</div>
   <div class="spotter-incoming-buttons">
    <button type="button" class="spotter-validate ${canValidate?'ready':''}" onclick="${validateAction}" ${canValidate?'':'disabled'}>VALIDER</button>
    <button type="button" class="spotter-maintenance-btn" onclick="spotterValidateIncoming('${spotterEscapeJs(item.id)}',true)" aria-label="Envoyer en maintenance" title="Maintenance">⚠</button>
   </div>
  </div>
 </div>`;
}
function spotterMaintenanceCard(item){
 const key=spotterMaintenanceSelectionKey(item.cardId||item.kv);
 const selected=Number(spotterState.incomingQueueSelections[key])||0;
 const count=Math.max(1,Math.min(3,Number(spotterState.mode)||1));
 const queueButtons=Array.from({length:count},(_,index)=>{
  const file=index+1;
  return `<button type="button" class="spotter-file-choice ${selected===file?'active':''}" onclick="spotterSelectIncomingQueue('${spotterEscapeJs(key)}',${file})" aria-pressed="${selected===file?'true':'false'}">${file}</button>`;
 }).join('');
 return `<div class="spotter-incoming-card spotter-maintenance-action-card">
  <div class="spotter-incoming-info">
   <span class="spotter-team-number">${spotterEscape(spotterTeamNumber({team:item.lastTeam}))}</span>
   <strong>${spotterEscape(spotterOriginLabel(item))}</strong>
   <span class="spotter-score">${spotterDisplayPotential(item.kv)}</span>
   
   <span class="spotter-kv-value">${spotterEscape(item.kv||'—')}</span>
   <div class="spotter-pit-time" data-spotter-pit-start="${Number(item.enteredAt||Date.now())}">${spotterFormatDuration(Date.now()-Number(item.enteredAt||Date.now()))}</div>
  </div>
  <div class="spotter-incoming-control">
   <div class="spotter-file-choices">${queueButtons}</div>
   <div class="spotter-incoming-buttons maintenance-return-buttons">
    <button type="button" class="spotter-validate ${selected?'ready':''}" onclick="spotterReinsertMaintenance('${spotterEscapeJs(item.cardId||item.kv)}',${selected||'null'})" ${selected?'':'disabled'}>VALIDER</button>
   </div>
  </div>
 </div>`;
}
function spotterEscapeJs(value){return String(value??'').replace(/\\/g,'\\\\').replace(/'/g,"\\'")}
function spotterEscape(value){return String(value??'').replace(/[&<>'"]/g,ch=>({'&':'&amp;','<':'&lt;','>':'&gt;',"'":'&#39;','"':'&quot;'}[ch]))}
async function spotterRenewMonitorLease(){
 if(!spotterState.configured){spotterMonitorLeaseOwner=false;spotterMonitorLeaseUntil=0;return}
 try{
  const response=await fetch('/api/spotter-monitor-lease',{method:'POST',headers:{'Content-Type':'application/json',...((typeof velocityDeviceHeaders==='function')?velocityDeviceHeaders():{})},body:JSON.stringify({client_id:SPOTTER_CLIENT_ID}),cache:'no-store'});
  const data=await response.json();
  spotterMonitorLeaseOwner=Boolean(response.ok&&data.owner);
  spotterMonitorLeaseUntil=spotterMonitorLeaseOwner?Math.min(Number(data.lease_until_ms)||0,Date.now()+4600):0;
  spotterLastMonitorLeaseWorkspace=data.workspace_id||'';
 }catch(_){spotterMonitorLeaseOwner=false;spotterMonitorLeaseUntil=0}
}
// V1835: one clearly named scheduler, with unchanged cadences and no Apex hot-path changes.
// The relay writer runs once per 2s cycle, not additionally on each table render.
function spotterRunRegistryCycle(){
 // Presentation only. No duplicate scoring or SQL write on render.
 
 if(false)void spotterRegistrySeedLiveTeams();
}
function spotterRunMetricsCycle(){
 if(!spotterState.configured)return;
 if(!spotterRefreshVelocityMetrics())return;
 spotterPublishSharedState();
 // Display-only metrics are never persisted to browser storage on each tick.
 if(document.body.classList.contains('current-spotter')&&spotterUiStep==='live'&&!spotterUiIsInteractive()){
  spotterRenderCurrent();
 }
}
function spotterStartScheduledWork(){
 // Read-only invitations must NOT run the Spotter writer/lease/monitor loop
 // in the background. Their live Apex socket and the 250ms timing loop are
 // unaffected. The Spotter view can still read its isolated state on demand.
 if(window.VELOCITY_INVITED_ACCESS&&!window.VELOCITY_PUBLIC_VIEW){
  loadSpotterFoundation(); // Initialisation locale uniquement, sans bail ni ecriture SQL
  setInterval(()=>{
   if(window.VELOCITY_GUEST_ENDED||!document.body.classList.contains('current-spotter'))return;
   void spotterPullSharedState();
  },2500);
  setInterval(()=>{
   if(window.VELOCITY_GUEST_ENDED||!document.body.classList.contains('current-spotter'))return;
   void spotterPullRegistry();
  },5000);
  setInterval(()=>{
   if(document.body.classList.contains('current-spotter'))updateSpotterLiveTimers();
  },1000);
  return;
 }
 loadSpotterFoundation();
 spotterPullSharedState({force:true});
 spotterPullRegistry();
 // Preserve the live polling frequency: never gate Apex on registry or scoring.
 setInterval(spotterPullSharedState,750);
 setInterval(spotterMonitorApex,750);
 setInterval(updateSpotterLiveTimers,1000);
 setInterval(spotterRenewMonitorLease,2000);
 setInterval(spotterRunRegistryCycle,2000);
 setInterval(spotterRunMetricsCycle,2000);
 setInterval(()=>{
  const tracking=window.velocityKartScoringStatus&&window.velocityKartScoringStatus!=='tracking_not_active';
  if((tracking||spotterState.kartTrackingEnabled||document.getElementById('spotterRegistryOverlay'))&&Date.now()>=spotterRegistryNextRetryAt){
   void spotterPullRegistry();
   if(tracking)void spotterRegistrySeedLiveTeams();
  }
 },3000);
}
document.addEventListener('DOMContentLoaded',spotterStartScheduledWork);
