// Orientation du support de kart : preference locale, sans appel reseau.
// V7.2.1933 — Le message plein écran suit exactement le sens de Focus Endurance.
// Uniquement local et visuel : aucun effet sur les invitations et les messages serveur.
function velocitySyncDriverMessageOrientation(){
 const focus=document.getElementById('enduranceFocus');
 const message=document.getElementById('driverMessageOverlay');
 if(!message)return;
 message.classList.toggle('velocity-focus-rotated',Boolean(focus?.classList.contains('show')&&focus.classList.contains('velocity-focus-rotated')));
}
function velocityRotateFocus(mode){
 const id=mode==='sprint'?'sprintFocus':'enduranceFocus';
 const overlay=document.getElementById(id);if(!overlay)return;
 const flipped=overlay.classList.toggle('velocity-focus-rotated');
 if(mode==='endurance')velocitySyncDriverMessageOrientation();
 try{localStorage.setItem('velocity-focus-rotated-'+mode,flipped?'1':'0')}catch(_){}
}
function velocityRestoreFocusRotation(mode){
 const overlay=document.getElementById(mode==='sprint'?'sprintFocus':'enduranceFocus');if(!overlay)return;
 try{overlay.classList.toggle('velocity-focus-rotated',localStorage.getItem('velocity-focus-rotated-'+mode)==='1')}catch(_){}
 if(mode==='endurance')velocitySyncDriverMessageOrientation();
}
async function openSprintFocus(){
 const overlay=document.getElementById('sprintFocus');if(!overlay)return;
 overlay.classList.add('show');velocityRestoreFocusRotation('sprint');document.body.classList.add('sprint-focus-active');rememberVelocityFocus('sprint');setFocusLandscapeLock(true);focusLastLapDeltaReset('sprint');sprintFocusPenaltyInitialized=false;sprintFocusPenaltySeen.clear();sprintFocusPenaltyAlert=null;sprintFocusPenaltyAlertUntil=0;void maybeAutoFollowBrice();renderSprintFocus();
 try{if(document.documentElement.requestFullscreen&&!document.fullscreenElement)await document.documentElement.requestFullscreen()}catch(e){}
 await lockFocusOrientationForAndroid();
 try{if('wakeLock' in navigator)sprintFocusWakeLock=await navigator.wakeLock.request('screen')}catch(e){}
}
async function closeSprintFocus(){
 focusLastLapDeltaReset('sprint');document.getElementById('sprintFocus')?.classList.remove('show');document.body.classList.remove('sprint-focus-active');clearVelocityFocusMemory('sprint');setFocusLandscapeLock(false);
 try{if(sprintFocusWakeLock){await sprintFocusWakeLock.release();sprintFocusWakeLock=null}}catch(e){}
 unlockFocusOrientationForAndroid();
 try{if(document.fullscreenElement&&document.exitFullscreen)await document.exitFullscreen()}catch(e){}
}
async function openEnduranceFocus(){
 const overlay=document.getElementById('enduranceFocus');if(!overlay)return;
 overlay.classList.add('show');velocityRestoreFocusRotation('endurance');document.body.classList.add('endurance-focus-active');if(typeof velocityGuestFocusTransition==='function')velocityGuestFocusTransition();rememberVelocityFocus('endurance');setFocusLandscapeLock(true);focusLastLapDeltaReset('endurance');endurancePenaltyInitialized=false;endurancePenaltySeen.clear();endurancePenaltyAlert=null;endurancePenaltyAlertUntil=0;void maybeAutoFollowBrice();renderEnduranceFocus();
 try{if(document.documentElement.requestFullscreen&&!document.fullscreenElement)await document.documentElement.requestFullscreen()}catch(e){}
 await lockFocusOrientationForAndroid();
 try{if('wakeLock' in navigator)enduranceFocusWakeLock=await navigator.wakeLock.request('screen')}catch(e){}
}
async function closeEnduranceFocus(){
 focusLastLapDeltaReset('endurance');document.getElementById('enduranceFocus')?.classList.remove('show');velocitySyncDriverMessageOrientation();document.body.classList.remove('endurance-focus-active');if(typeof velocityGuestFocusTransition==='function')velocityGuestFocusTransition();clearVelocityFocusMemory('endurance');setFocusLandscapeLock(false);
 // Une reponse PIT historique ne doit pas reactiver l'overlay apres fermeture.
 endurancePitOfficialLookupToken++;
 endurancePitOutPhase='idle';
 endurancePitOfficialDeadline=0;
 endurancePitOutUntil=0;
 setEndurancePitOverlay(null);
 try{if(enduranceFocusWakeLock){await enduranceFocusWakeLock.release();enduranceFocusWakeLock=null}}catch(e){}
 unlockFocusOrientationForAndroid();
 try{if(document.fullscreenElement&&document.exitFullscreen)await document.exitFullscreen()}catch(e){}
}

function sprintDriverAhead(driver){if(!driver?.pos||Number(driver.pos)<=1)return null;return (state.drivers||[]).find(d=>Number(d.pos)===Number(driver.pos)-1)||null}
function sprintDriverBehind(driver){if(!driver?.pos)return null;return (state.drivers||[]).find(d=>Number(d.pos)===Number(driver.pos)+1)||null}
function sprintGapAhead(driver){
 const ahead=sprintDriverAhead(driver);if(!ahead)return '--';
 return formatRaceInterval(driver,ahead,'+');
}
function sprintGapBehind(driver){
 const behind=sprintDriverBehind(driver);if(!behind)return '--';
 return formatRaceInterval(behind,driver,'-');
}
function penaltyTime(p){if(p?.time)return p.time;const at=String(p?.at||'');return at.length>=16?at.slice(11,16):'--:--'}
function escapePenaltyHtml(value){return String(value??'').replace(/[&<>"']/g,ch=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[ch]))}
function penaltyRawText(p){return String(p?.penalty||p?.comment||'').trim()}
function penaltyDurationLabel(p){
 const raw=penaltyRawText(p).replace(',', '.');
 const matches=[...raw.matchAll(/(?:^|[^\d])([+-]?\d+(?:\.\d+)?)\s*(?:s|sec|secondes?|秒)?(?=$|[^\d])/gi)];
 if(!matches.length)return '—';
 const preferred=[...matches].reverse().find(m=>m[0].match(/\.|\b(?:s|sec|secondes?|秒)\b/i))||matches[matches.length-1];
 const numeric=Number(preferred[1]);
 const duration=Number.isFinite(numeric)?String(Number(numeric.toFixed(3))):preferred[1].replace(/^\+/, '');
 return `${duration} s`;
}
function penaltyHeaderText(p){return `${penaltyTime(p)} | ${p?.driver||'—'} | ${penaltyDurationLabel(p)}`}
function penaltyDetailText(p){return penaltyRawText(p)||'Pénalité'}
function compactPenaltyText(p){return `${p?.driver||'—'} • ${penaltyDurationLabel(p)}`}
function fullPenaltyText(p){return `${penaltyHeaderText(p)} | ${penaltyDetailText(p)}`}
function lapSeconds(value){
 const raw=String(value||'').trim().replace(',', '.');if(!raw||raw==='—'||raw==='--')return null;
 const parts=raw.split(':').map(Number);if(parts.some(v=>!Number.isFinite(v)))return null;
 return parts.length===2?parts[0]*60+parts[1]:parts.length===3?parts[0]*3600+parts[1]*60+parts[2]:Number(raw);
}
function frenchOrdinal(rank){return rank===1?`${rank}ᵉʳ`:`${rank}ᵉ`}
function frenchOrdinalMarkup(rank){return `<span class="rank-number">${frenchOrdinal(rank)}</span><span class="rank-label">TEMPS</span>`}

function sprintFastestLastLapForFollowed(followed=state.followed){
 const followedLaps=Number(followed?.laps);
 if(!Number.isFinite(followedLaps))return null;
 const candidates=(state.drivers||[])
  .filter(d=>Number(d?.laps)===followedLaps)
  .map(d=>({...d,_lastSec:lapSeconds(d.last)}))
  .filter(d=>Number.isFinite(d._lastSec))
  .sort((a,b)=>a._lastSec-b._lastSec);
 return candidates[0]||null;
}
function sprintFocusRankMarkup(rank){
 if(!Number.isFinite(Number(rank)))return '—';
 const value=Number(rank);
 return `<span class="sprint-focus-stopwatch" aria-hidden="true"><svg viewBox="0 0 24 24" focusable="false"><path d="M9 2h6v2H9zM11 5h2v2h-2zM17.03 6.97l1.42-1.42 1.41 1.41-1.42 1.42A8 8 0 1 1 17.03 6.97ZM12 8a6 6 0 1 0 6 6 6 6 0 0 0-6-6Zm1 2v3.59l2.54 2.53-1.42 1.42L11 14.41V10Z"/></svg></span><span class="sprint-focus-rank-number">${value}</span>`;
}

function sprintLastLapRanking(driver){
 const liveRank=typeof window.velocityLiveLastLapRanking==='function'?window.velocityLiveLastLapRanking(driver):null;
 if(!liveRank)return null;
 return {rank:liveRank.rank,label:`${frenchOrdinal(liveRank.rank)} temps`,driver:String(driver?.driver||''),lap:liveRank.lap,compared:liveRank.compared};
}

// Delta temporaire dans la case du dernier tour, sans nouveau flux Apex.
// Le marqueur est celui du dernier tour valide deja retenu pour le classement P1/P2.
const FOCUS_LAST_LAP_DELTA_MS=10000;
const focusLastLapDeltaState={sprint:{key:'',marker:'',until:0,delta:null,timer:null},endurance:{key:'',marker:'',until:0,delta:null,timer:null}};
function focusLastLapDeltaKey(f){return String(f?.apex_row??f?.driver??'').trim()}
function focusLastLapSignedDelta(liveRank){
 if(!liveRank||!Number.isFinite(liveRank.targetSeconds)||liveRank.compared<2)return null;
 const first=Number(liveRank.firstSeconds),second=Number(liveRank.secondSeconds);
 if(liveRank.rank===1){
  if(!Number.isFinite(second))return null;
  return {value:liveRank.targetSeconds-second,rank:1};
 }
 if(!Number.isFinite(first))return null;
 return {value:Math.max(0,liveRank.targetSeconds-first),rank:liveRank.rank};
}
function focusLastLapDeltaText(value){
 const rounded=Math.round(Math.abs(value)*1000);
 return `${value<0?'−':'+'}${Math.floor(rounded/1000)}.${String(rounded%1000).padStart(3,'0')}`;
}
function focusLastLapDeltaReset(mode){
 const item=focusLastLapDeltaState[mode];if(!item)return;
 if(item.timer){clearTimeout(item.timer);item.timer=null}
 item.key='';item.marker='';item.until=0;item.delta=null;
}
function focusLastLapDeltaDisplay(mode,driver,liveRank){
 const item=focusLastLapDeltaState[mode];if(!item)return null;
 const key=focusLastLapDeltaKey(driver);
 if(!key){focusLastLapDeltaReset(mode);return null}
 const marker=String(liveRank?.lapMarker||'');
 if(item.key!==key){
  focusLastLapDeltaReset(mode);
  item.key=key;item.marker=marker; // L'ouverture du Focus ne declenche pas un faux passage.
  return null;
 }
 if(marker&&marker!==item.marker){
  item.marker=marker;
  const delta=focusLastLapSignedDelta(liveRank);
  item.delta=delta;
  item.until=delta?Date.now()+FOCUS_LAST_LAP_DELTA_MS:0;
  if(item.timer){clearTimeout(item.timer);item.timer=null}
  if(delta){
   item.timer=setTimeout(()=>{
    item.timer=null;item.until=0;item.delta=null;
    if(mode==='sprint')renderSprintFocus();else renderEnduranceFocus();
   },FOCUS_LAST_LAP_DELTA_MS);
  }
 }
 if(!item.delta||Date.now()>=item.until)return null;
 return {text:focusLastLapDeltaText(item.delta.value),rank:item.delta.rank};
}

let sprintFocusPenaltyInitialized=false;
let sprintFocusPenaltySeen=new Set();
let sprintFocusPenaltyAlertUntil=0;
let sprintFocusPenaltyAlert=null;
let sprintFocusPenaltyHideTimer=null;

function sprintFocusPenaltyKey(p){return String(p?.id||`${p?.time||''}|${p?.flag||p?.kind||''}|${p?.kart||''}|${p?.driver||''}|${p?.penalty||p?.comment||''}`)}
function sprintFocusPenaltyItems(){
 // Même source que la carte « PÉNALITÉS ET INFORMATIONS » d'Analyzer.
 if(typeof analyzerPenaltyItems==='function')return analyzerPenaltyItems();
 const events=Array.isArray(state?.comment_events)?state.comment_events:[];
 if(events.length)return events;
 return Array.isArray(state?.comment_penalties)?state.comment_penalties:[];
}
function sprintFocusIsPenalty(p){return String(p?.kind||'').toLowerCase()==='penalty'||String(p?.flag||'').toLowerCase()==='penalty'||Boolean(String(p?.penalty||'').trim())}
function sprintFocusPenaltyTargetsFollowed(p,f){
 if(typeof samePenaltyTarget==='function'&&samePenaltyTarget(p,f))return true;
 const pd=String(p?.driver||'').trim().toLowerCase(),fd=String(f?.driver||state.followed_driver||'').trim().toLowerCase();
 if(pd&&fd&&pd===fd)return true;
 const pk=String(p?.kart||'').replace(/\D/g,''),fk=String(f?.apex||f?.kart||'').replace(/\D/g,'');
 return Boolean(pk&&fk&&pk===fk);
}
function hideSprintPenaltyBanner(){
 const banner=document.getElementById('sprintPenaltyBanner');
 if(banner)banner.classList.remove('show');
 sprintFocusPenaltyAlert=null;sprintFocusPenaltyAlertUntil=0;
}
function renderSprintFocusPenaltyAlert(f){
 const banner=document.getElementById('sprintPenaltyBanner');
 const name=document.getElementById('sprintPenaltyBannerName');
 const text=document.getElementById('sprintPenaltyBannerText');
 if(!banner)return;
 const list=sprintFocusPenaltyItems().filter(sprintFocusIsPenalty);
 if(!sprintFocusPenaltyInitialized){list.forEach(p=>sprintFocusPenaltySeen.add(sprintFocusPenaltyKey(p)));sprintFocusPenaltyInitialized=true;banner.classList.remove('show');return}
 const newest=list.find(p=>!sprintFocusPenaltySeen.has(sprintFocusPenaltyKey(p))&&sprintFocusPenaltyTargetsFollowed(p,f));
 list.forEach(p=>sprintFocusPenaltySeen.add(sprintFocusPenaltyKey(p)));
 if(newest){
  sprintFocusPenaltyAlert=newest;sprintFocusPenaltyAlertUntil=Date.now()+4000;
  if(name)name.textContent=String(newest?.driver||f?.driver||state.followed_driver||'—').trim()||'—';
  if(text)text.textContent=String(newest?.penalty||newest?.comment||'PÉNALITÉ').trim()||'PÉNALITÉ';
  banner.classList.add('show');
  if(sprintFocusPenaltyHideTimer)clearTimeout(sprintFocusPenaltyHideTimer);
  sprintFocusPenaltyHideTimer=setTimeout(hideSprintPenaltyBanner,4000);
  return;
 }
 if(!sprintFocusPenaltyAlert||Date.now()>=sprintFocusPenaltyAlertUntil)banner.classList.remove('show');
}

function sprintFocusLastLapClass(f){
 const seconds=lapSeconds(f?.last),absoluteBest=absoluteSessionBestSeconds();
 if(Number.isFinite(seconds)&&Number.isFinite(absoluteBest)&&Math.abs(seconds-absoluteBest)<0.0005)return 'fastest-session-best';
 return f?.last_improved_personal_best?'fastest-lap-green':'fastest-lap-orange';
}

function applyAnalyzerDeltaColors(f,aheadEl,behindEl){
 try{
  if(typeof analyzerUpdateFollowedDeltas!=='function')return;
  const data=analyzerUpdateFollowedDeltas(f);
  if(aheadEl){aheadEl.classList.remove('good','bad','neutral');aheadEl.classList.add(data.aheadTrend||'neutral')}
  if(behindEl){behindEl.classList.remove('good','bad','neutral');behindEl.classList.add(data.behindTrend||'neutral')}
 }catch(_error){}
}

function renderSprintFocus(){
 const overlay=document.getElementById('sprintFocus');if(!overlay?.classList.contains('show'))return;
 const f=state.followed||{};
 const position=document.getElementById('sprintFocusPosition'),name=document.getElementById('sprintFocusName'),lastRankEl=document.getElementById('sprintFocusLastRank');
 const aheadEl=document.getElementById('sprintFocusAhead'),behindEl=document.getElementById('sprintFocusBehind');
 const aheadNameEl=document.getElementById('sprintFocusAheadName'),behindNameEl=document.getElementById('sprintFocusBehindName');
 const timeEl=document.getElementById('sprintFocusTime'),lapsEl=document.getElementById('sprintFocusLaps'),lastLapEl=document.getElementById('sprintFocusLastLap');
 if(position)position.textContent=f.pos?'P'+f.pos:'—';if(name)name.textContent=f.driver||state.followed_driver||'—';
 const lastRank=sprintLastLapRanking(f);if(lastRankEl)lastRankEl.innerHTML=lastRank?sprintFocusRankMarkup(lastRank.rank):'—';
 const aheadDriver=sprintDriverAhead(f),behindDriver=sprintDriverBehind(f);
 const focusAhead=sprintGapAhead(f),focusBehind=sprintGapBehind(f),isLeader=Number(f.pos)===1,hasDriverBehind=Boolean(behindDriver);
 if(aheadNameEl){aheadNameEl.textContent=aheadDriver?.driver||'—';aheadNameEl.style.display=isLeader?'none':''}
 if(aheadEl){aheadEl.textContent=focusAhead;aheadEl.style.display=isLeader?'none':''}
 if(behindEl){behindEl.textContent=focusBehind;behindEl.style.display=(!isLeader&&!hasDriverBehind)?'none':''}
 if(behindNameEl){behindNameEl.textContent=behindDriver?.driver||'—';behindNameEl.style.display=(!isLeader&&!hasDriverBehind)?'none':''}
 applyAnalyzerDeltaColors(f,aheadEl,behindEl);
 const deltas=overlay.querySelector('.sprint-focus-deltas');if(deltas)deltas.classList.toggle('leader-only',isLeader);
 const divider=overlay.querySelector('.sprint-focus-divider');if(divider)divider.style.display=(isLeader||!hasDriverBehind)?'none':'';
 // Focus Sprint : le bloc bas-gauche affiche le temps restant de la session.
 const lapMode=raceUsesLapTarget(),ms=lapMode?null:liveRemainingMilliseconds();
 if(timeEl){timeEl.textContent=lapMode?formatRaceLapProgress():(ms===null?(state.time_remaining||'—'):formatRemainingMilliseconds(ms));timeEl.classList.toggle('time-critical',!lapMode&&Number.isFinite(ms)&&ms<=120000)}
 const laps=String(state.apex_laps_remaining||'').trim();if(lapsEl){lapsEl.textContent=lapMode?'':((laps&&laps!=='—')?(laps.toLowerCase().includes('tour')?laps:`${laps} tours`):'');lapsEl.style.display=lapsEl.textContent?'':'none'}
 if(lastLapEl){
  const delta=focusLastLapDeltaDisplay('sprint',f,typeof window.velocityLiveLastLapRanking==='function'?window.velocityLiveLastLapRanking(f):null);
  lastLapEl.textContent=delta?delta.text:(f.last||'—');
  lastLapEl.classList.remove('fastest-session-best','fastest-lap-green','fastest-lap-orange','focus-lap-delta-good','focus-lap-delta-bad');
  if(delta)lastLapEl.classList.add(delta.rank===1?'focus-lap-delta-good':'focus-lap-delta-bad');
  else if(f.last&&f.last!=='—')lastLapEl.classList.add(sprintFocusLastLapClass(f));
 }
 renderSprintFocusPenaltyAlert(f);
}


function enduranceOrdinalMarkup(rank){
 if(!Number.isFinite(Number(rank)))return '—';
 const value=Number(rank);
 return `<span class="endurance-focus-stopwatch" aria-hidden="true"><svg viewBox="0 0 24 24" focusable="false"><path d="M9 2h6v2H9zM11 5h2v2h-2zM17.03 6.97l1.42-1.42 1.41 1.41-1.42 1.42A8 8 0 1 1 17.03 6.97ZM12 8a6 6 0 1 0 6 6 6 6 0 0 0-6-6Zm1 2v3.59l2.54 2.53-1.42 1.42L11 14.41V10Z"/></svg></span><span class="endurance-focus-rank-number">${value}</span>`;
}

let endurancePitPreviousStatus='unknown';
let endurancePitLastTime='—';
let endurancePitOutUntil=0;
let endurancePitSimulation=null;
let enduranceTrackStartedAt=0;
let endurancePitPassageCount=0;
let endurancePitTeamKey='';
let endurancePitOfficialLookupToken=0;
const ENDURANCE_PIT_OUT_DISPLAY_MS=8000;
// Attendre au maximum 20 secondes la duree officielle Apex apres un PIT OUT.
// Pendant l'attente, l'ecran noir n'affiche aucun chrono provisoire.
const ENDURANCE_PIT_OFFICIAL_WAIT_MS=20000;
let endurancePitOutPhase='idle'; // idle | waiting | official
let endurancePitOfficialDeadline=0;

// V7.2.1751 — Focus Endurance : la couleur vert/orange est propre au pilote
// du relais en cours. Elle est réinitialisée à chaque sortie des stands.
let enduranceRelayLapColorState={teamKey:'',pilotKey:'',lastMarker:'',bestSeconds:null,lastImproved:false};
function enduranceRelayTeamKey(f){return String(f?.apex_row??f?.driver??'').trim()}
function enduranceRelayPilotKey(f){return String(f?.pilot||f?.driver||'').trim().toLowerCase()}
function enduranceRelayLapMarker(f){return `${String(f?.laps??'')}|${String(f?.last??'')}`}
function resetEnduranceRelayLapColor(f){
 enduranceRelayLapColorState={
  teamKey:enduranceRelayTeamKey(f),
  pilotKey:enduranceRelayPilotKey(f),
  // On mémorise le tour encore affiché au PIT OUT pour ne pas le prendre comme
  // premier tour du nouveau relais. Le prochain nouveau marker sera la référence.
  lastMarker:enduranceRelayLapMarker(f),
  bestSeconds:null,
  lastImproved:false
 };
}
function enduranceRelayLapImproved(f){
 const teamKey=enduranceRelayTeamKey(f),pilotKey=enduranceRelayPilotKey(f),marker=enduranceRelayLapMarker(f);
 const ctx=enduranceRelayLapColorState;
 if(ctx.teamKey!==teamKey||ctx.pilotKey!==pilotKey){
  resetEnduranceRelayLapColor(f);
  return false;
 }
 if(!marker||marker==='|')return false;
 if(marker===ctx.lastMarker)return Boolean(ctx.lastImproved);
 const seconds=lapSeconds(f?.last);
 ctx.lastMarker=marker;
 if(!Number.isFinite(seconds)){ctx.lastImproved=false;return false}
 const previousBest=ctx.bestSeconds;
 const improved=!Number.isFinite(previousBest)||seconds<previousBest-0.0005;
 ctx.lastImproved=improved;
 if(!Number.isFinite(previousBest)||seconds<previousBest)ctx.bestSeconds=seconds;
 return improved;
}

function formatEndurancePitDuration(ms){
 const totalMs=Math.max(0,Math.floor(Number(ms||0)));
 const minutes=Math.floor(totalMs/60000);
 const seconds=Math.floor((totalMs%60000)/1000);
 const millis=totalMs%1000;
 return `${String(minutes).padStart(2,'0')}:${String(seconds).padStart(2,'0')}.${String(millis).padStart(3,'0')}`;
}
// V7.2.1840 — Ne jamais inventer les millisecondes d'un chrono Apex.
// Le champ otr|to arrive avec une precision variable selon le circuit.
function formatEndurancePitClock(value){
 const raw=String(value??'').trim();
 if(!raw||raw==='—'||raw==='--')return '—';
 const clean=raw.replace(',', '.').replace(/\.$/,'');
 if(!/^\d+(?::\d{1,2}){0,2}(?:\.\d{1,3})?$/.test(clean))return '—';
 const parts=clean.split(':');
 if(parts.length>1&&Number(parts[parts.length-1])>=60)return '—';
 if(parts.length===3&&Number(parts[1])>=60)return '—';
 const seconds=Number(parts.pop());
 const minutes=parts.length?Number(parts.pop()):0;
 const hours=parts.length?Number(parts.pop()):0;
 const totalMs=Math.round((hours*3600+minutes*60+seconds)*1000);
 if(!Number.isFinite(totalMs)||totalMs<0)return '—';
 const fullMinutes=Math.floor(totalMs/60000);
 const secondWhole=Math.floor(totalMs%60000/1000);
 const fractionMatch=raw.replace(',','.').match(/\.(\d{1,3})$/);
 const fractional=fractionMatch?'.'+String(totalMs%1000).padStart(3,'0'):'';
 return `${String(fullMinutes).padStart(2,'0')}:${String(secondWhole).padStart(2,'0')}${fractional}`;
}

// V7.2.1842 — Pendant le PIT IN, afficher exclusivement les secondes
// effectivement recues d'Apex. Ne jamais interpoler les millisecondes.
function endurancePitOfficialLiveSeconds(value){
 const official=formatEndurancePitClock(value);
 return official==='—'?'—':official.split('.')[0];
}

// Affichage HH:MM uniquement : les valeurs brutes Apex sont conservees pour
// tous les calculs (reglement, previsions et deltas de relais).
function velocityTrackHoursMinutes(value){
 const raw=String(value??'').trim();
 const match=raw.match(/^(\d{1,3}):(\d{2})(?::\d{2})?$/);
 if(!match)return raw||'—';
 if(Number(match[2])>=60)return raw;
 return `${String(Number(match[1])).padStart(2,'0')}:${match[2]}`;
}
function enduranceElapsedTrackHoursMinutes(milliseconds){
 const totalMinutes=Math.max(0,Math.floor(Number(milliseconds||0)/60000));
 return `${String(Math.floor(totalMinutes/60)).padStart(2,'0')}:${String(totalMinutes%60).padStart(2,'0')}`;
}

function endurancePitPassageLabel(count){
 const value=Math.max(1,Number(count)||1);
 return `${value}${value===1?'er':'e'} passage aux stands`;
}
function setEndurancePitOverlay(mode,timeValue='—',passageCount=endurancePitPassageCount){
 const overlay=document.getElementById('endurancePitOverlay');
 const inTime=document.getElementById('endurancePitInTime');
 const safety=document.getElementById('endurancePitSafety');
 const outMessage=document.getElementById('endurancePitOutMessage');
 const outPassage=document.getElementById('endurancePitOutPassage');
 const outTime=document.getElementById('endurancePitOutTime');
 if(!overlay)return;
 // mode=waiting : plein ecran noir, aucun temps final provisoire.
 overlay.classList.toggle('show',Boolean(mode));
 overlay.classList.toggle('pit-in-active',mode==='in');
 if(safety)safety.setAttribute('aria-hidden',mode==='in'?'false':'true');
 overlay.classList.toggle('pit-out-active',mode==='out');
 overlay.classList.toggle('pit-out-waiting',mode==='waiting');
 if(inTime)inTime.textContent=endurancePitOfficialLiveSeconds(timeValue);
 if(outPassage)outPassage.textContent=endurancePitPassageLabel(passageCount);
 if(outTime)outTime.textContent=mode==='out'?formatEndurancePitClock(timeValue):'';
 if(outMessage)outMessage.setAttribute('aria-hidden',mode==='out'?'false':'true');
}
function simulateEndurancePitIn(){
 endurancePitSimulation={mode:'in',startedAt:Date.now(),duration:'—'};
 enduranceTrackStartedAt=0;
 endurancePitOutUntil=0;
 endurancePitOutPhase='idle';
 endurancePitOfficialDeadline=0;
 renderEnduranceFocus();
}
function simulateEndurancePitOut(){
 const now=Date.now();
 let duration=endurancePitLastTime;
 if(endurancePitSimulation?.mode==='in')duration=formatEndurancePitDuration(now-endurancePitSimulation.startedAt);
 endurancePitLastTime=duration||'—';
 endurancePitPassageCount=Math.max(1,endurancePitPassageCount+1);
 endurancePitSimulation={mode:'out',startedAt:now,duration:endurancePitLastTime,passageCount:endurancePitPassageCount};
 resetEnduranceRelayLapColor(enduranceFocusSelectedDriver());
 enduranceTrackStartedAt=now;
 endurancePitOutUntil=now+ENDURANCE_PIT_OUT_DISPLAY_MS;
 renderEnduranceFocus();
}
function resetEndurancePitSimulation(){
 endurancePitSimulation=null;
 endurancePitOutUntil=0;
 endurancePitPreviousStatus='unknown';
 endurancePitTeamKey='';
 endurancePitOfficialLookupToken++;
 endurancePitLastTime='—';
 endurancePitOutPhase='idle';
 endurancePitOfficialDeadline=0;
 enduranceTrackStartedAt=0;
 setEndurancePitOverlay(null);
}
// La requete historique ne part qu'apres un PIT OUT confirme et ne bloque
// jamais l'arrivee des trames Apex. La valeur du tableau otr|to reste celle
// affichee durant le passage ; le record historique est autoritaire pour
// la duree finale exacte (milliemes compris, si disponibles).
async function enduranceFetchOfficialFinishedPit(f,teamKey,stopNumber,token){
 const rowId=Number(f?.apex_row);
 if(!Number.isInteger(rowId)||rowId<=0||!Number.isInteger(stopNumber)||stopNumber<=0)return;
 if(typeof apexHistoryRequest!=='function'||typeof parseApexPitLine!=='function')return;
 const command=`D#-3#D${rowId}.P`;
 // Requetes secondaires, sequentielles et bornees : jamais dans le flux live.
 for(let attempt=0;attempt<12;attempt++){
  const remaining=endurancePitOfficialDeadline-Date.now();
  if(remaining<=0||token!==endurancePitOfficialLookupToken||endurancePitTeamKey!==teamKey||endurancePitOutPhase!=='waiting')return;
  await new Promise(resolve=>setTimeout(resolve,Math.min(remaining,attempt===0?600:1300)));
  if(token!==endurancePitOfficialLookupToken||endurancePitTeamKey!==teamKey||endurancePitOutPhase!=='waiting'||Date.now()>=endurancePitOfficialDeadline)return;
  let raw='';
  try{raw=await apexHistoryRequest(command,{timeoutMs:1800})}catch(_error){continue}
  if(token!==endurancePitOfficialLookupToken||endurancePitTeamKey!==teamKey||endurancePitOutPhase!=='waiting'||Date.now()>=endurancePitOfficialDeadline)return;
  const pit=String(raw||'').split(/\r?\n/).map(line=>parseApexPitLine(line,rowId))
   .find(entry=>entry&&Number(entry.stop)===stopNumber);
  if(!pit)continue;
  const explicit=Number(pit.pitTimeMs);
  const inferred=Number(pit.pitOutMs)-Number(pit.pitInMs);
  const officialMs=explicit>0?explicit:inferred;
  if(!Number.isFinite(officialMs)||officialMs<=0)continue;
  // Ne montrer qu'une valeur finale issue de l'historique Apex et laisser
  // huit secondes ENTIERES de lecture a compter de son apparition.
  endurancePitLastTime=formatEndurancePitDuration(officialMs);
  endurancePitOutPhase='official';
  endurancePitOutUntil=Date.now()+ENDURANCE_PIT_OUT_DISPLAY_MS;
  setEndurancePitOverlay('out',endurancePitLastTime,endurancePitPassageCount);
  return;
 }
}
function enduranceFocusTeamIdentity(f){
 return `${String(state?.circuit_id||'')}|${String(state?.session_name||'')}|${String(f?.apex_row??f?.driver??'')}`;
}
function renderEndurancePitState(f){
 const now=Date.now();
 const teamKey=enduranceFocusTeamIdentity(f);
 if(teamKey!==endurancePitTeamKey){
  // Aucun temps ni resultat en attente ne doit fuiter entre deux equipes.
  endurancePitTeamKey=teamKey;
  endurancePitOfficialLookupToken++;
  endurancePitPreviousStatus='unknown';
  endurancePitLastTime='—';
  endurancePitOutUntil=0;
  endurancePitOutPhase='idle';
  endurancePitOfficialDeadline=0;
  enduranceTrackStartedAt=0;
  endurancePitPassageCount=0;
 }
 if(endurancePitSimulation?.mode==='in'){
  const value=formatEndurancePitDuration(now-endurancePitSimulation.startedAt);
  setEndurancePitOverlay('in',value);
  return true;
 }
 if(endurancePitSimulation?.mode==='out'){
  if(now<endurancePitOutUntil){
   setEndurancePitOverlay('out',endurancePitSimulation.duration||endurancePitLastTime,endurancePitSimulation.passageCount||endurancePitPassageCount);
   return true;
  }
  endurancePitSimulation=null;
  endurancePitOutUntil=0;
 }
 const status=String(f?.status||'unknown').toLowerCase();
 const apexPitTime=String(f?.pit_timer??'').trim();
 const apexPassages=Number(f?.pit_stops);
 if(Number.isInteger(apexPassages)&&apexPassages>=0)endurancePitPassageCount=apexPassages;
 if(status==='pit'){
  if(endurancePitPreviousStatus!=='pit'){
   endurancePitLastTime='—';
   endurancePitOutPhase='idle';
   endurancePitOfficialDeadline=0;
   endurancePitOutUntil=0;
   endurancePitOfficialLookupToken++;
  }
  if(formatEndurancePitClock(apexPitTime)!=='—')endurancePitLastTime=apexPitTime;
  enduranceTrackStartedAt=0;
  endurancePitPreviousStatus='pit';
  endurancePitOutUntil=0;
  setEndurancePitOverlay('in',endurancePitLastTime);
  return true;
 }
 if(status==='track'&&endurancePitPreviousStatus==='pit'){
  // PIT OUT : ne JAMAIS afficher le dernier chrono live en temps final.
  // L'ecran reste noir jusqu'a la duree precise de l'historique Apex.
  endurancePitOutPhase='waiting';
  endurancePitOfficialDeadline=now+ENDURANCE_PIT_OFFICIAL_WAIT_MS;
  endurancePitOutUntil=0;
  resetEnduranceRelayLapColor(f);
  enduranceTrackStartedAt=now;
  const token=++endurancePitOfficialLookupToken;
  void enduranceFetchOfficialFinishedPit(f,teamKey,endurancePitPassageCount,token);
 }
 endurancePitPreviousStatus=status;
 if(endurancePitOutPhase==='waiting'){
  if(now<endurancePitOfficialDeadline){
   setEndurancePitOverlay('waiting');
   return true;
  }
  // Apex indisponible : revenir au Focus, jamais afficher une estimation.
  endurancePitOutPhase='idle';
  endurancePitOfficialLookupToken++;
 }
 if(endurancePitOutPhase==='official'&&endurancePitOutUntil>now){
  setEndurancePitOverlay('out',endurancePitLastTime,endurancePitPassageCount);
  return true;
 }
 if(endurancePitOutPhase==='official'&&endurancePitOutUntil<=now)endurancePitOutPhase='idle';
 if(endurancePitOutUntil&&endurancePitOutUntil<=now)endurancePitOutUntil=0;
 setEndurancePitOverlay(null);
 return false;
}

function enduranceFocusPitStopsValue(f){
 const liveStops=Number(f?.pit_stops);
 if(Number.isFinite(liveStops)&&liveStops>=0)return Math.trunc(liveStops);
 const simulatedStops=Number(endurancePitPassageCount);
 if(Number.isFinite(simulatedStops)&&simulatedStops>=0)return Math.trunc(simulatedStops);
 return 0;
}

function enduranceTrackTimeValue(f){
 const status=String(f?.status||'unknown').toLowerCase();
 if(status!=='track')return '—';
 const apexValue=String(f?.track_timer||'').trim();
 // Apex expose directement le temps en piste dans les trames `|to|`.
 if(apexValue&&apexValue!=='—')return velocityTrackHoursMinutes(apexValue);
 // Repli local, ancré exclusivement sur la transition OUT reçue d'Apex.
 if(enduranceTrackStartedAt>0)return enduranceElapsedTrackHoursMinutes(Date.now()-enduranceTrackStartedAt);
 return '—';
}

function enduranceLastLapColorClass(f){
 const lastSec=lapSeconds(f?.last);
 // On met toujours à jour la référence du relais, même lorsque le tour sera
 // affiché en violet : le tour suivant doit bien être comparé à ce chrono.
 const relayImproved=enduranceRelayLapImproved(f);
 // Violet : meilleur temps absolu de toute la grille, conformément à la
 // convention automobile. La référence vert/orange reste, elle, propre au
 // pilote et au relais courant.
 const sessionBest=absoluteSessionBestSeconds();
 if(Number.isFinite(lastSec)&&Number.isFinite(sessionBest)&&Math.abs(lastSec-sessionBest)<0.0005)return 'endurance-last-purple';
 // Vert / orange : comparaison uniquement avec le meilleur du pilote sur le
 // relais courant, remis à zéro lors de chaque PIT OUT.
 if(relayImproved)return 'endurance-last-green';
 return 'endurance-last-orange';
}

let endurancePenaltyInitialized=false;
let endurancePenaltySeen=new Set();
let endurancePenaltyAlertUntil=0;
let endurancePenaltyAlert=null;
function samePenaltyTarget(p,f){
 const pd=String(p?.driver||'').trim().toLowerCase();
 const fd=String(f?.driver||state.followed_driver||'').trim().toLowerCase();
 if(pd&&fd&&pd===fd)return true;
 const pk=String(p?.kart||'').replace(/\D/g,'');
 const fk=String(f?.apex||f?.kart||'').replace(/\D/g,'');
 return Boolean(pk&&fk&&pk===fk);
}
function renderEndurancePenaltyAlert(list,f){
 // V7.2.1750 — messages automatiques de pénalité désactivés en Focus Endurance.
 // Les données de pénalité restent disponibles dans les autres écrans de Velocity.
 const banner=document.getElementById('endurancePenaltyBanner');
 if(banner)banner.classList.remove('show');
 endurancePenaltyAlert=null;
 endurancePenaltyAlertUntil=0;
}


function splitDriverMessageLines(value){
 const words=String(value||'').trim().toUpperCase().split(/\s+/).filter(Boolean);
 if(words.length<=1)return words.length?words:['—'];
 const lineCount=words.length>=7||words.join(' ').length>34?3:2;
 const lines=[];
 let start=0;
 for(let lineIndex=0;lineIndex<lineCount;lineIndex++){
  const remainingLines=lineCount-lineIndex;
  const remainingWords=words.length-start;
  if(remainingLines===1){lines.push(words.slice(start).join(' '));break}
  let bestEnd=start+1;
  let bestScore=Infinity;
  const totalRemainingLength=words.slice(start).join(' ').length;
  const target=totalRemainingLength/remainingLines;
  const maxEnd=words.length-(remainingLines-1);
  for(let end=start+1;end<=maxEnd;end++){
   const candidate=words.slice(start,end).join(' ');
   const score=Math.abs(candidate.length-target);
   if(score<bestScore){bestScore=score;bestEnd=end}
  }
  lines.push(words.slice(start,bestEnd).join(' '));
  start=bestEnd;
 }
 return lines.filter(Boolean);
}


function fitDriverMessageText(text,lineCount){
 if(!text)return;
 const host=text.parentElement;
 if(!host)return;
 const maxWidth=Math.max(1,host.clientWidth-4);
 const maxHeight=Math.max(1,host.clientHeight-4);
 let size=Math.min(
  lineCount>=3?Math.min(maxHeight/3.05,maxWidth/7):
  lineCount===2?Math.min(maxHeight/2.05,maxWidth/5.2):
  Math.min(maxHeight*.82,maxWidth/3.2),
  220
 );
 size=Math.max(18,Math.floor(size));
 text.style.fontSize=size+'px';
 for(let i=0;i<80;i++){
  const tooWide=[...text.children].some(line=>line.scrollWidth>maxWidth);
  const tooTall=text.scrollHeight>maxHeight;
  if(!tooWide&&!tooTall)break;
  size-=2;
  if(size<=18){size=18;break}
  text.style.fontSize=size+'px';
 }
 text.style.fontSize=size+'px';
}

function renderDriverMessageOverlay(){
 velocitySyncDriverMessageOrientation();
 const host=document.getElementById('driverMessageOverlay');
 const text=document.getElementById('driverMessageText');
 if(!host||!text)return;
 const message=window.VELOCITY_INVITED_ACCESS&&!window.VELOCITY_PUBLIC_VIEW
  ?(window.velocityInvitedDriverMessage||null):state?.driver_message;
 const delivered=Number(message?.delivered_at_ms);
 const duration=Number(message?.duration_ms)||15000;
 const elapsed=Date.now()-delivered;
 const focusActive=Boolean(
  document.getElementById('sprintFocus')?.classList.contains('show')||
  document.getElementById('qualificationFocus')?.classList.contains('show')||
  document.getElementById('enduranceFocus')?.classList.contains('show')
 );
 const exitDuration=320;
 const active=Boolean(focusActive&&message?.message&&Number.isFinite(delivered)&&elapsed>=0&&elapsed<duration);
 const leaving=Boolean(focusActive&&message?.message&&Number.isFinite(delivered)&&elapsed>=duration&&elapsed<duration+exitDuration);
 host.classList.toggle('show',active);
 host.classList.toggle('leaving',leaving);
 host.setAttribute('aria-hidden',(active||leaving)?'false':'true');
 if(active||leaving){
  const value=String(message.message||'').trim();
  const lines=splitDriverMessageLines(value);
  text.replaceChildren(...lines.map(line=>{
   const span=document.createElement('span');
   span.className='driver-message-line';
   span.textContent=line;
   return span;
  }));
  text.classList.toggle('message-three-lines',lines.length>=3);
  text.classList.toggle('message-two-lines',lines.length===2);
  text.classList.toggle('message-one-line',lines.length===1);
  fitDriverMessageText(text,lines.length);
 }else{
  text.textContent='—';
  text.style.removeProperty('font-size');
  text.classList.remove('message-one-line','message-two-lines','message-three-lines');
 }
}


function enduranceFocusSelectedDriver(){
 const session=window.velocityRaceSession||null;
 const row=String(session?.pilot_focus_apex_row??'').trim();
 if(row){const exact=(state.drivers||[]).find(d=>String(d?.apex_row??'')===row);if(exact)return exact}
 for(const name of [session?.pilot_focus_driver,session?.team_name]){
  const target=String(name||'').trim().toLowerCase();
  if(target){const exact=(state.drivers||[]).find(d=>String(d?.driver||'').trim().toLowerCase()===target);if(exact)return exact}
 }
 // Never display an unrelated team's timings while the selected guest
 // target is temporarily absent from the live grid.
 if(window.VELOCITY_RACE_ACCESS?.token&&session?.pilot_focus_driver){
  return {driver:String(session.pilot_focus_driver),apex_row:session.pilot_focus_apex_row,
          status:'unknown',last:'—',pit_stops:0};
 }
 return state.followed||{};
}
function fitEnduranceLastLap(){
 const el=document.getElementById('enduranceFocusLastLap');if(!el)return;
 const cell=el.closest('.endurance-focus-last-lap-cell');if(!cell)return;
 // Taille maximale avec un blanc tournant permanent, sans jamais sortir de la case.
 const style=getComputedStyle(cell),padX=(parseFloat(style.paddingLeft)||0)+(parseFloat(style.paddingRight)||0),padY=(parseFloat(style.paddingTop)||0)+(parseFloat(style.paddingBottom)||0);
 const maxW=Math.max(1,cell.clientWidth-padX-8),maxH=Math.max(1,cell.clientHeight-padY-8);
 // V7.2.173 : viser +50 % par rapport à l'ancien rendu, tout en gardant
 // l'auto-fit comme garde-fou absolu sur la largeur et la hauteur disponibles.
 let lo=36,hi=Math.max(36,Math.min(360,maxH*1.68)),best=lo;
 el.style.fontSize=hi+'px';
 for(let i=0;i<10;i++){
  const mid=(lo+hi)/2;el.style.fontSize=mid+'px';
  if(el.scrollWidth<=maxW&&el.scrollHeight<=maxH){best=mid;lo=mid}else hi=mid;
 }
 el.style.fontSize=Math.floor(best)+'px';
}
function renderEnduranceFocus(){
 const overlay=document.getElementById('enduranceFocus');if(!overlay?.classList.contains('show'))return;
 const f=enduranceFocusSelectedDriver();
 renderEndurancePitState(f);
 const endurancePenaltyList=[...(state.comment_penalties||[])].sort((a,b)=>String(b.time||b.at||'').localeCompare(String(a.time||a.at||'')));
 renderEndurancePenaltyAlert(endurancePenaltyList,f);
 const position=document.getElementById('enduranceFocusPosition');
 const name=document.getElementById('enduranceFocusName');
 const lastRankEl=document.getElementById('enduranceFocusLastRank');
 const aheadEl=document.getElementById('enduranceFocusAhead');
 const behindEl=document.getElementById('enduranceFocusBehind');
 const aheadNameEl=document.getElementById('enduranceFocusAheadName');
 const behindNameEl=document.getElementById('enduranceFocusBehindName');
 const timeEl=document.getElementById('enduranceFocusTime');
 const lastLapEl=document.getElementById('enduranceFocusLastLap');
 const pitStopsEl=document.getElementById('enduranceFocusPitStops');
 if(position)position.textContent=f.pos?'P'+f.pos:'—';
 if(name)name.textContent=f.driver||state.followed_driver||'—';
 if(pitStopsEl){const count=enduranceFocusPitStopsValue(f);pitStopsEl.textContent=String(count);pitStopsEl.setAttribute('aria-label',`Arrêts aux stands : ${count}`)}
 const lastRank=sprintLastLapRanking(f);if(lastRankEl)lastRankEl.innerHTML=lastRank?enduranceOrdinalMarkup(lastRank.rank):'—';
 const aheadDriver=sprintDriverAhead(f);const behindDriver=sprintDriverBehind(f);
 const focusAhead=sprintGapAhead(f);const focusBehind=sprintGapBehind(f);const isLeader=Number(f.pos)===1;const hasDriverBehind=Boolean(behindDriver);
 if(aheadNameEl){aheadNameEl.textContent=aheadDriver?.driver||'—';aheadNameEl.style.display=isLeader?'none':''}
 if(aheadEl){aheadEl.textContent=focusAhead;aheadEl.style.display=isLeader?'none':''}
 if(behindEl){behindEl.textContent=focusBehind;behindEl.style.display=(!isLeader&&!hasDriverBehind)?'none':''}
 if(behindNameEl){behindNameEl.textContent=behindDriver?.driver||'—';behindNameEl.style.display=(!isLeader&&!hasDriverBehind)?'none':''}
 applyAnalyzerDeltaColors(f,aheadEl,behindEl);
 const deltasBox=overlay.querySelector('.sprint-focus-deltas');if(deltasBox)deltasBox.classList.toggle('leader-only',isLeader);
 const divider=overlay.querySelector('.sprint-focus-divider');if(divider)divider.style.display=(isLeader||!hasDriverBehind)?'none':'';
 if(timeEl){timeEl.textContent=enduranceTrackTimeValue(f);timeEl.classList.remove('time-critical')}
 if(lastLapEl){
  const delta=focusLastLapDeltaDisplay('endurance',f,typeof window.velocityLiveLastLapRanking==='function'?window.velocityLiveLastLapRanking(f):null);
  lastLapEl.textContent=delta?delta.text:(f.last||'—');
  lastLapEl.classList.remove('endurance-last-orange','endurance-last-green','endurance-last-purple','focus-lap-delta-good','focus-lap-delta-bad');
  if(delta)lastLapEl.classList.add(delta.rank===1?'focus-lap-delta-good':'focus-lap-delta-bad');
  else lastLapEl.classList.add(enduranceLastLapColorClass(f));
  requestAnimationFrame(fitEnduranceLastLap);
 }
}

let enduranceFocusWakeLock=null;

let qualificationFocusWakeLock=null;
