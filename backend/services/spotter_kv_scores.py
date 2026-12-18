"""Server-side, race-scoped KV scoring from explicitly enabled Recorder evidence.

Invoked ONLY from the recorder score worker, never from the Apex WebSocket
callback or /api/state hot path. A missing recorder/session/team association is
NOT grounds to infer a physical kart. Initial-live teams stay provisional.
"""
from __future__ import annotations

import json
import math
import time
from copy import deepcopy
from spotter_registry_scope import RegistryRuns, _chronological_history
from backend.services.kart_scoring_scope import KartScoringScope


def _valid_time(value):
    try:
        n = float(value)
        return n if math.isfinite(n) and 20 < n < 400 else None
    except (ValueError, TypeError):
        return None


def _filtered(samples):
    numbers = [n for n in (_valid_time(x) for x in samples) if n is not None]
    if not numbers:
        return []
    fastest = sorted(numbers)[:max(3, math.ceil(len(numbers)*.6))]
    med = sorted(fastest)[len(fastest)//2] if len(fastest)%2 else (sorted(fastest)[len(fastest)//2-1]+sorted(fastest)[len(fastest)//2])/2
    return [n for n in numbers if n <= med+max(5,med*.05)]


MIN_HISTORICAL_LAPS = 10
MIN_REFERENCE_KARTS = 3


def _window(laps):
    """Equivalent to client scoring: best three of last five after 5 valid laps."""
    recent=_filtered(laps[-10:])
    # A relay score needs at least two clean, attributable laps. One lap is
    # insufficient for a meaningful provisional pace measurement.
    if len(recent) < 2:
        return None, True
    if len(laps) >= 5 and len(recent) >= 5:
        return sum(sorted(recent)[:3])/3, False
    if not recent:
        return None, True
    chosen=sorted(recent)[:max(1,math.ceil(len(recent)*.6))]
    return sum(chosen)/len(chosen), True


def _event_row(event):
    key=str(event.get('team') or '')
    if not key.startswith('apex:'):return None
    try:
        row=int(key[5:]);return row if row>0 else None
    except ValueError:
        return None


def _evaluate(registry, teams, run_started):
    """Map observed laps to identity intervals without transferring old teams."""
    measurements={}
    # Initial Apex registrations are provisional as *physical identities*, but
    # their first uninterrupted assignment can still earn a 10-lap score.
    # A row must have exactly one unambiguous initial-live team, with no
    # competing KV in the race registry. Never infer identity across pit-outs.
    initial_owners={}
    for identity_row in registry.values():
        if not isinstance(identity_row,dict) or identity_row.get('trace') in ('interrupted','superseded'):
            continue
        owner=str(identity_row.get('autoTeamKey') or '')
        if owner:initial_owners[owner]=initial_owners.get(owner,0)+1
    for kv,row in registry.items():
        if not isinstance(row,dict) or row.get('trace') in ('interrupted','superseded'):continue
        events=_chronological_history(row.get('history') or [])
        intervals=[]
        all_laps=[]
        for index,event in enumerate(events):
            row_id=_event_row(event)
            if row_id is None:continue
            # Each history entry owns its interval, not the entire team's race.
            start=max(int(run_started or 0),int(event.get('at') or 0))
            end=int(events[index+1].get('at') or 0) if index+1<len(events) else None
            bucket=teams.get(row_id) or teams.get(str(row_id)) or {}
            # Pit IN at lap N is followed by the outlap N+1. Exclude that
            # entire lap even if its numeric time is inside the scoring range
            # (e.g. a 46-50 s pit cycle on a 50 s circuit).
            excluded_laps=set()
            for pit in bucket.get('pits') or []:
                if str(pit.get('event') or '').upper()=='IN':
                    try: excluded_laps.add(int(pit.get('lap'))+1)
                    except (ValueError,TypeError): pass
            samples=[]
            for lap in bucket.get('laps') or []:
                try:
                    if int(lap.get('lap') or -1) in excluded_laps:continue
                except (TypeError,ValueError):continue
                # History backfill has retrieval time, NOT lap-passage time.
                # Never credit those laps to an individual KV/relay.
                if lap.get('origin') == 'backfill':continue
                at=int(lap.get('received_at_ms') or 0)
                seconds=_valid_time(lap.get('seconds'))
                if seconds is None or at<start or (end is not None and at>=end):continue
                samples.append((at,seconds))
            samples.sort()
            values=[value for _,value in samples]
            all_laps.extend(samples)
            # Only a currently observed relay receives the active score; old
            # historical scores are kept exactly as recorded.
            intervals.append((index,values,event))
        if not all_laps or not intervals:continue
        all_laps.sort()
        combined=[v for _,v in all_laps]
        # Historical validation uses TEN CLEAN, attributable laps accumulated
        # over the kart's physical history, not ten clean laps among the last
        # ten raw laps. One slower/atypical lap must not prevent validation.
        # Re-evaluate the prefix so a provisional early score cannot become a
        # permanent record before the tenth clean observation exists.
        best=None
        clean_laps=[]
        for end in range(1,len(combined)+1):
            clean_laps=_filtered(combined[:end])
            if len(clean_laps)<MIN_HISTORICAL_LAPS:
                continue
            window,provisional=_window(clean_laps)
            if window is not None and not provisional:
                best=window if best is None else min(best,window)
        qualified_laps=len(clean_laps)
        recent,provisional=_window(intervals[-1][1])
        # An initial-live KV is NOT a confirmed physical identity.
        auto=bool(row.get('autoProvisional'))
        initial_history=events[0] if len(events)==1 else None
        initial_owner=str(row.get('autoTeamKey') or '')
        initial_stable=(auto and initial_history is not None
                        and initial_history.get('source')=='initial-live'
                        and str(initial_history.get('team') or '')==initial_owner
                        and initial_owner.startswith('apex:')
                        and initial_owners.get(initial_owner)==1)
        # For a confirmed kart, normal physical tracking applies. For an
        # initial automatic KV only its own uninterrupted first relay counts.
        scoring_identity_eligible=not auto or initial_stable
        measurements[kv]={'best':best,'recent':recent,'recentProvisional':provisional or auto,
                          'validLaps':qualified_laps,'observedLaps':len(combined),'relayLaps':len(intervals[-1][1]),
                          'activeIndex':intervals[-1][0], 'autoProvisional':auto,
                          'paceProvisional':provisional,
                          'scoringIdentityEligible':scoring_identity_eligible}
    return measurements


def _score(value,reference):
    if value is None or reference is None:return None
    return round(max(0,min(100,100-1000*(value/reference-1))),1)


def apply_recorder_scores(store, recording_id, teams):
    """Best-effort SQL CAS update, called by the server recorder score thread.

    Returns the number of updated KVs. Safe under concurrent browsers and
    multiple Render workers; a stale run or recording is ignored.
    """
    # All collector types (Lab, Session, Karts) score ONLY an explicitly bound
    # circuit-scoped KV run. Session metadata must never redirect scoring into
    # the unscoped workspace registry or resurrect a finished KV analysis.
    rec = store.get_recording(recording_id)
    active_ids = {str(r.get('id')) for r in store.active_recordings()}
    # Legacy test/migration Session rows may not have a persisted Recorder row;
    # the explicit binding and active Session metadata are still authoritative.
    if str(recording_id) not in active_ids:
        sessions=(store.get_race_team_state() or {}).get('sessions',[])
        active_session=next((x for x in sessions if x.get('status')=='active'
                             and str(x.get('recorder_id') or '')==str(recording_id)),None)
        if not active_session:return 0
    binding_row = store._execute(
        'SELECT workspace_id,run_id,circuit_id FROM velocity_kv_recorder_bindings WHERE recording_id=?',
        (str(recording_id),),fetchone=True)
    if not binding_row or (rec and str(binding_row.get('circuit_id') or '') != str(rec.get('circuit_id') or '')):
        return 0
    workspace = str(binding_row['workspace_id'])
    dedicated_run_id = str(binding_row['run_id'])
    run_row = store._execute(
        'SELECT circuit_id,session_id,session_title FROM velocity_spotter_registry_runs WHERE workspace_id=? AND run_id=?',
        (workspace,dedicated_run_id),fetchone=True)
    if not run_row:
        return 0
    context = {'circuit_id':str(run_row.get('circuit_id') or ''),
               'session_id':str(run_row.get('session_id') or ''),
               'session_title':str(run_row.get('session_title') or '')}
    if not workspace:return 0
    # The explicit KV binding is the sole authority for scoring. A running
    # Session Course alone must never reactivate a terminated KV analysis.
    binding=store._execute(
        'SELECT run_id,circuit_id FROM velocity_kv_recorder_bindings WHERE workspace_id=? AND recording_id=?',
        (workspace,str(recording_id)),fetchone=True)
    if not binding:return 0
    # Only short SQL queries take the store lock. Potentially expensive lap
    # aggregation happens OUTSIDE the shared recorder-store lock, ensuring
    # Apex lap persistence is never blocked by evaluating the fleet.
    scope=KartScoringScope(store).read(workspace,context)
    # Kart fixed/Quick Change is OPTIONAL for scoring: it only affects identity moves.
    if dedicated_run_id and scope['run_id'] != dedicated_run_id:return 0
    if str(binding['run_id']) != scope['run_id'] or str(binding['circuit_id']) != str(context['circuit_id']):return 0
    run=scope['registry']
    registry=json.loads(run.get('registry_json') or '{}')
    if not registry:return 0
    measures=_evaluate(registry, teams, int(run.get('started_at_ms') or 0))
    if not measures:return 0
    # The LIVE baseline must remain available at 2 attributable laps, even
    # before the historical fleet qualification threshold is reached.
    confirmed=[x for x in measures.values() if x['scoringIdentityEligible']]
    basis=confirmed or list(measures.values())
    live_reference=min((x['best'] if x['best'] is not None else x['recent']
                        for x in basis if x['best'] is not None or x['recent'] is not None),
                       default=None)
    # A historical record requires three independently tracked KV slots with
    # 10 clean attributable laps. Initial-live slots qualify only in their
    # first uninterrupted, uniquely mapped Apex relay. A subsequent transfer
    # still requires an explicitly confirmed physical KV association.
    qualified=[x['best'] for x in confirmed
               if x['validLaps']>=MIN_HISTORICAL_LAPS and x['best'] is not None]
    historical_reference=min(qualified) if len(qualified)>=MIN_REFERENCE_KARTS else None
    reference=live_reference
    if reference is None:return 0
    now=int(time.time()*1000)
    changed=0
    for kv,values in measures.items():
        row=registry[kv]
        potential=_score(values['best'],historical_reference)
        recent_score=_score(values['recent'],reference)
        historical_eligible=(historical_reference is not None and
                             values['scoringIdentityEligible'] and
                             values['validLaps']>=MIN_HISTORICAL_LAPS and
                             values['best'] is not None and
                             not values['paceProvisional'])
        # Explain a missing historical score without changing the scoring
        # threshold or promoting backfilled/unattributable laps.
        if historical_eligible:
            historical_reason = 'validated'
        elif not values['scoringIdentityEligible']:
            historical_reason = 'identity_unconfirmed'
        elif values['validLaps'] < MIN_HISTORICAL_LAPS:
            historical_reason = 'not_enough_clean_laps'
        elif values['best'] is None or values['paceProvisional']:
            historical_reason = 'not_enough_clean_laps'
        elif historical_reference is None:
            historical_reason = 'fleet_reference_pending'
        else:
            historical_reason = 'pending'
        speed={'historicalReason':historical_reason,
               'historicalCleanLaps':values['validLaps'],
               'historicalObservedLaps':values['observedLaps'],
               'historicalThreshold':MIN_HISTORICAL_LAPS,
               'historicalReferenceKarts':len(qualified),
               'historicalReferenceKartsRequired':MIN_REFERENCE_KARTS,
               'potential':values['best'],'recent':values['recent'],
               'confirmed':bool(values['best'] is not None and not values['autoProvisional']),
               'physicalIdentityProvisional':values['autoProvisional'],
               'provisional':values['recentProvisional'],
               'validLaps':values['validLaps'],'relayLaps':values['relayLaps'],
               'epoch':scope['epoch'],'source':'server-recorder','reference':reference,
               'historicalReference':historical_reference,
               'historicalEligible':historical_eligible}
        prior=row.get('speed') or {}
        if all(prior.get(key)==value for key,value in speed.items()):continue
        speed['updatedAt']=now
        row['speed']=speed
        history=row.get('history') or []
        index=values['activeIndex']
        if index<len(history):
            event=history[index]
            if recent_score is not None:
                event['score']=recent_score
                event['scoreProvisional']=values['recentProvisional']
                event['scoreOrigin']='server-recorder'
                event['updatedAt']=now
        if potential is not None:
            row['analyzerPotential']=potential
            row['analyzerPotentialEpoch']=scope['epoch']
        # V1884: the note visible as CURRENT is the scored recent window of the
        # active assignment, not the kart's qualified historical potential.
        # The all-time maximum captures actual observed scores and is NOT
        # recomputed against a later fleet reference. Persist the reference
        # used at the instant of the record for reproducibility.
        previous_record=row.get('bestEver') if isinstance(row.get('bestEver'),dict) else {}
        previous_score=previous_record.get('score')
        qualified_record_score=_score(values['recent'],historical_reference) if historical_eligible else None
        # Never promote a provisional live score or a 5-9 lap estimate to the
        # lifetime record. Preserve older qualified records across deployments.
        if qualified_record_score is not None and (previous_score is None or qualified_record_score>float(previous_score)):
            row['bestEver']={'score':qualified_record_score,'at':now,'reference':historical_reference,
                             'pace':values['recent'],'kv':kv,
                             'provisional':False,
                             'team':(history[index].get('team') if index<len(history) else ''),
                             'teamLabel':(history[index].get('teamLabel') if index<len(history) else '')}
        history_score=row.setdefault('scoreHistory',[])
        if (prior.get('potential')!=speed['potential'] or prior.get('recent')!=speed['recent'] or prior.get('reference')!=reference):
            history_score.append({'at':now,'potential':values['best'],
                 'recent':values['recent'],'recentScore':recent_score,
                 'reference':reference,'historicalReference':historical_reference,
                 'confirmed':speed['confirmed'],
                 'assignmentIndex':index,'epoch':scope['epoch']})
            row['scoreHistory']=history_score[-1500:]
        changed+=1
    if not changed:return 0
    baseline=int(run.get('updated_at_ms') or 0)
    stamped=max(now,baseline+1)
    saved=store._execute('''UPDATE velocity_spotter_registry_runs
        SET registry_json=?,updated_at_ms=? WHERE workspace_id=? AND run_id=?
        AND updated_at_ms=? RETURNING run_id''',
        (json.dumps(registry,ensure_ascii=False,separators=(',',':')),stamped,
         workspace,scope['run_id'],baseline),fetchone=True)
    return changed if saved else 0
