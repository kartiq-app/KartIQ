"""Isolation and non-destructive archiving of Velocity Spotter kart registries.

A KV identifier belongs to a physical kart only *within a run*: neither the
workspace ID nor the Apex kart number is a safe race identifier. Old unscoped
registries are preserved as legacy archives, never merged into a new run.
"""
from __future__ import annotations

import json
from copy import deepcopy
import time
import uuid


def _json(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def _read_json(raw):
    try:
        value = json.loads(raw or "{}")
        return value if isinstance(value, dict) else {}
    except (ValueError, TypeError):
        return {}


def _title(value):
    return " ".join(str(value or "").split())[:180]


def _chronological_history(events):
    """Keep real events in time order; suppress synthetic events superseded by pit-out.

    The supersedesInitialAt marker survives concurrent SQL merges, so a stale
    client cannot resurrect an initial-live observation as RELAIS 1.
    """
    ordered = sorted((e for e in events if isinstance(e, dict)),
                     key=lambda e: int(e.get('at') or 0))
    superseded = {(str(e.get('team')), str(e.get('supersedesInitialAt')))
                  for e in ordered if e.get('supersedesInitialAt') is not None}
    return [e for e in ordered if not (e.get('source') == 'initial-live' and
            (str(e.get('team')), str(e.get('at'))) in superseded)]


def kv_scoped_workspace(workspace_id, circuit_id):
    """Use a persistent circuit-specific KV registry, shared by Spotter and Analyzer."""
    wid, cid = str(workspace_id or '').strip(), str(circuit_id or '').strip()
    if not wid or not cid:
        raise ValueError('Espace et circuit requis pour le registre KV')
    return f'{wid}:circuit:{cid}'


def kv_migrate_legacy_scope(store, workspace_id, circuit_id):
    """Move only a matching legacy current KV run without changing its run_id.

    This is transactional under RecorderStore._lock and preserves old archives.
    Returning to a different circuit cannot take over that run.
    """
    scoped = kv_scoped_workspace(workspace_id, circuit_id)
    with store._lock:
        if store._execute('SELECT run_id FROM velocity_spotter_registry_runs WHERE workspace_id=?',
                          (scoped,), fetchone=True):
            return scoped
        old = store._execute('SELECT circuit_id FROM velocity_spotter_registry_runs WHERE workspace_id=?',
                             (workspace_id,), fetchone=True)
        if not old or str(old.get('circuit_id') or '') != str(circuit_id):
            return scoped
        store._execute('UPDATE velocity_spotter_registry_runs SET workspace_id=? WHERE workspace_id=? AND circuit_id=?',
                       (scoped, workspace_id, circuit_id))
        store._execute('UPDATE velocity_kart_scoring_scope SET workspace_id=? WHERE workspace_id=?',
                       (scoped, workspace_id))
        store._execute('UPDATE velocity_kv_recorder_bindings SET workspace_id=? WHERE workspace_id=? AND circuit_id=?',
                       (scoped, workspace_id, circuit_id))
    return scoped


class RegistryRuns:
    """Atomic within a RecorderStore connection; all data lives in SQL."""

    def __init__(self, store):
        self.store = store

    def _row(self, workspace):
        return self.store._execute(
            "SELECT * FROM velocity_spotter_registry_runs WHERE workspace_id=?",
            (workspace,), fetchone=True)

    def _archive(self, workspace, row):
        if row is None:
            return
        self.store._execute(
            """INSERT INTO velocity_spotter_registry_archive
            (workspace_id,run_id,circuit_id,session_id,session_title,registry_json,started_at_ms,archived_at_ms)
            VALUES(?,?,?,?,?,?,?,?)
            ON CONFLICT(workspace_id,run_id) DO NOTHING""",
            (workspace, row["run_id"], row.get("circuit_id") or "",
             row.get("session_id") or "", row.get("session_title") or "",
             row.get("registry_json") or "{}", int(row.get("started_at_ms") or 0),
             int(time.time()*1000)),
        )

    def _new(self, workspace, circuit, session_id, title, *, expected_run_id=None):
        now = int(time.time()*1000)
        run_id = uuid.uuid4().hex
        if expected_run_id is None:
            # Two Render workers starting at the same time must agree on one id.
            self.store._execute(
                """INSERT INTO velocity_spotter_registry_runs
                (workspace_id,run_id,circuit_id,session_id,session_title,registry_json,started_at_ms,updated_at_ms)
                VALUES(?,?,?,?,?,?,?,?) ON CONFLICT(workspace_id) DO NOTHING""",
                (workspace,run_id,circuit,session_id,title,"{}",now,now),
            )
        else:
            # Cross-worker compare-and-swap: never replace a more recent run.
            self.store._execute(
                """UPDATE velocity_spotter_registry_runs SET
                run_id=?,circuit_id=?,session_id=?,session_title=?,
                registry_json=?,started_at_ms=?,updated_at_ms=?
                WHERE workspace_id=? AND run_id=?""",
                (run_id,circuit,session_id,title,"{}",now,now,workspace,expected_run_id),
            )
        return self._row(workspace)

    def current(self, workspace, *, circuit_id="", session_id="", session_title="",
                title_observed_at_ms=0, circuit_observed_at_ms=0, new_run=False,
                explicit_circuit_change=False):
        """Resolve active course without inferring race identity from Apex titles.

        Empty context values mean 'not yet received', not a new course.
        Only an explicit circuit selection, explicit Session Course creation or
        explicit new course rotates the registry. Passive GETs or saves from
        worker-local STATE can NEVER rotate a race. Apex titles are metadata.
        """
        workspace = str(workspace or "LEGACY")
        circuit = str(circuit_id or "").strip()[:128]
        session = str(session_id or "").strip()[:128]
        title = _title(session_title)
        title_seen = int(title_observed_at_ms or 0)
        circuit_seen = int(circuit_observed_at_ms or 0)
        with self.store._lock:
            row = self._row(workspace)
            if row is None:
                # One-time migration: old storage may contain several races.
                # Keep it intact AND archive it under an explicitly uncertain id.
                old = self.store._execute(
                    "SELECT registry_json,updated_at_ms FROM velocity_spotter_shared_registry WHERE workspace_id=?",
                    (workspace,), fetchone=True)
                if old and _read_json(old.get("registry_json")):
                    old_run = {
                        "run_id": "legacy-"+uuid.uuid4().hex,
                        "registry_json": old["registry_json"],
                        "started_at_ms": int(old.get("updated_at_ms") or 0),
                        "session_title": "HISTORIQUE ANCIEN — COURSE NON IDENTIFIÉE",
                        "circuit_id": "", "session_id": "",
                    }
                    self._archive(workspace,old_run)
                return self._new(workspace,circuit,session,title)
            rotate = bool(new_run)
            # V1813: passive requests must NEVER create a new run.  Render
            # workers keep independent STATE and can briefly disagree about
            # circuit_id or session_id, even with a shared PostgreSQL store.
            # Only /api/circuit explicitly selecting a different circuit and
            # /api/race-session/create explicitly creating a new Session may
            # rotate the registered course. A GET cannot blank a live table.
            if (explicit_circuit_change and circuit and row.get("circuit_id")
                    and circuit != row["circuit_id"]):
                rotate = True
            # Apex emits title1 and title2 independently, and their labels may
            # alternate during ONE race (e.g. "ENDURANCE 12H" / "ENDURANCE").
            # A display title is metadata, not a stable race identifier: never
            # rotate the active KV register merely because this text changes.
            # Different races on the same circuit require a new Session Course
            # or the explicit "Nouvelle course KV" command.
            if rotate:
                self._archive(workspace,row)
                return self._new(workspace,circuit or row.get("circuit_id") or "",session,title,expected_run_id=row["run_id"])
            # Fill unknown metadata without changing the run id. In particular,
            # do NOT clear a registry when a second client finally loads Apex.
            updates={}
            if circuit and not row.get("circuit_id"):updates["circuit_id"]=circuit
            if session and not row.get("session_id"):updates["session_id"]=session
            if title and not row.get("session_title"):updates["session_title"]=title
            if updates:
                row={**row,**updates}
                self.store._execute(
                    """UPDATE velocity_spotter_registry_runs
                    SET circuit_id=?,session_id=?,session_title=? WHERE workspace_id=?""",
                    (row.get("circuit_id") or "",row.get("session_id") or "",
                     row.get("session_title") or "",workspace),
                )
            return row

    def save(self, workspace, run_id, clean, *, base_updated_at_ms=None, circuit_id="", session_id="", session_title="",
             title_observed_at_ms=0, circuit_observed_at_ms=0):
        """No data from another run can enter the current registry."""
        with self.store._lock:
            current=self.current(workspace,circuit_id=circuit_id,session_id=session_id,session_title=session_title,
                                 title_observed_at_ms=title_observed_at_ms,circuit_observed_at_ms=circuit_observed_at_ms)
            if not run_id or str(run_id)!=str(current["run_id"]):
                return False,current
            # The run identifier protects race isolation; the server revision
            # additionally protects all fields inside an individual KV against
            # stale mobile/desktop snapshots. Existing internal callers without
            # a revision remain supported for migrations/tests, while the API
            # requires the revision on every client write.
            baseline = int(current.get("updated_at_ms") or 0)
            if base_updated_at_ms is not None and int(base_updated_at_ms) != baseline:
                # V1817: a stale whole-registry snapshot must NEVER overwrite
                # speeds, trace, team labels or previously recorded event scores.
                # But NEW immutable history events are independent operations:
                # preserve them even when another client published first.
                authoritative = _read_json(current.get("registry_json"))
                changes = 0
                for kv, incoming_row in clean.items():
                    if not isinstance(incoming_row, dict):
                        continue
                    previous_row = authoritative.get(kv)
                    # A NEW independent KV is a valid concurrent creation,
                    # including before its first relay has been scored.
                    if previous_row is None:
                        authoritative[kv] = deepcopy(incoming_row)
                        changes += 1
                        continue
                    prior_history = previous_row.get("history") or []
                    if not isinstance(prior_history, list):
                        prior_history = []
                    previous_ids = {(str(e.get("team")), str(e.get("at")))
                                    for e in prior_history if isinstance(e, dict)}
                    new_events = []
                    for event in (incoming_row.get("history") or []):
                        if not isinstance(event, dict) or not str(event.get("team") or "").strip():
                            continue
                        try:
                            timestamp = int(event.get("at"))
                        except (TypeError, ValueError):
                            continue
                        if timestamp <= 0:
                            continue
                        event_id = (str(event.get("team")), str(timestamp))
                        if event_id in previous_ids:
                            continue
                        previous_ids.add(event_id)
                        new_events.append(event)
                    if not new_events:
                        continue
                    previous_row["history"] = _chronological_history(prior_history + new_events)
                    changes += len(new_events)
                if not changes:
                    return False, current
                # The lock protects both reads and CAS writes in this worker;
                # SQL CAS still protects against writes by other workers.
                now = max(int(time.time()*1000), baseline+1)
                updated = self.store._execute(
                    """UPDATE velocity_spotter_registry_runs SET registry_json=?,updated_at_ms=?
                    WHERE workspace_id=? AND run_id=? AND updated_at_ms=? RETURNING run_id""",
                    (_json(authoritative), now, workspace, run_id, baseline),fetchone=True)
                if not updated:
                    return False, self._row(workspace)
                return True, {**current, "registry_json": _json(authoritative),
                              "updated_at_ms": now, "history_merge_only": True,
                              "history_events_added": changes}
            merged=_read_json(current.get("registry_json"))
            for kv,row in clean.items():
                old=merged.get(kv) or {}
                previous=old.get("history") or []
                incoming=row.get("history") or []
                keyed={(str(h.get("team")),str(h.get("at"))):h for h in previous if isinstance(h,dict)}
                for event in incoming:
                    if isinstance(event,dict):
                        key=(str(event.get("team")),str(event.get("at")))
                        prior=keyed.get(key)
                        if prior is None or int(event.get("updatedAt") or event.get("at") or 0) >= int(prior.get("updatedAt") or prior.get("at") or 0):
                            keyed[key]=event
                # Archive every recorded passage; any UI limit belongs solely
                # to the renderer, never to the authoritative SQL JSON.
                combined=_chronological_history(keyed.values())
                # The active Session Course scorer owns score fields. A stale
                # browser may append movement events, never overwrite scoring.
                server_scores={(str(h.get('team')),str(h.get('at'))):h
                               for h in previous if isinstance(h,dict)
                               and h.get('scoreOrigin')=='server-recorder'}
                for event in combined:
                    official=server_scores.get((str(event.get('team')),str(event.get('at'))))
                    if official:
                        for field in ('score','scoreProvisional','scoreOrigin','updatedAt'):
                            event[field]=official.get(field)
                record={**old,**row,'history':combined}
                # Explicit physical confirmations belong to the server. An old
                # Spotter snapshot is allowed to add events, not to erase the
                # confirmed identity or resurrect a superseded provisional slot.
                if old.get('confirmedAt'):
                    record['confirmedAt']=old['confirmedAt']
                    record['autoProvisional']=False
                    record['autoTeamKey']=old.get('autoTeamKey')
                    record['currentTeam']=old.get('currentTeam')
                if old.get('trace')=='superseded':
                    record['trace']='superseded'
                    record['supersededBy']=old.get('supersededBy')
                    record['autoTeamKey']=None
                if isinstance(old.get('speed'),dict) and old['speed'].get('source')=='server-recorder':
                    for field in ('speed','analyzerPotential','analyzerPotentialEpoch','scoreHistory','bestEver'):
                        if field in old:record[field]=deepcopy(old[field])
                merged[kv]=record
            now=max(int(time.time()*1000),baseline+1)
            result=self.store._execute(
                """UPDATE velocity_spotter_registry_runs SET registry_json=?,updated_at_ms=?
                WHERE workspace_id=? AND run_id=? AND updated_at_ms=? RETURNING run_id""",
                (_json(merged),now,workspace,run_id,baseline),fetchone=True,
            )
            if not result:return False,self._row(workspace)
            return True,{**current,"registry_json":_json(merged),"updated_at_ms":now}

    def confirm_transfer(self, workspace, run_id, kv, team, team_label="", *, base_updated_at_ms=None, **context):
        """Explicit, race-scoped physical KV confirmation/transfer.

        Only a user-confirmed transfer may change a physical identity. SQL CAS
        prevents another Spotter/Analyzer browser from losing an assignment.
        Returns (ok, run, error). No score is calculated in this request.
        """
        kv = str(kv or "").strip().upper()
        team = str(team or "").strip()
        if not (kv.startswith("KV") and kv[2:].isdigit() and 1 <= int(kv[2:]) <= 250):
            return False, None, "Numéro KV invalide"
        if not (team.startswith("apex:") and team[5:].isdigit() and int(team[5:]) > 0):
            return False, None, "Équipe Apex invalide"
        if base_updated_at_ms is None:
            return False, None, "Révision du registre absente"
        with self.store._lock:
            current = self.current(workspace, **context)
            if str(current['run_id']) != str(run_id):
                return False, current, "La course active a changé"
            baseline = int(current.get('updated_at_ms') or 0)
            if int(base_updated_at_ms) != baseline:
                return False, current, "Le registre a changé, rechargez les affectations"
            rows = _read_json(current.get('registry_json'))
            row = rows.get(kv)
            if not isinstance(row, dict):
                return False, current, "KV introuvable dans le registre"
            history = _chronological_history(row.get('history') or [])
            last = history[-1] if history else None
            if last and str(last.get('team')) == team and not row.get('autoProvisional'):
                return True, current, "déjà confirmé"
            for other_kv, other in rows.items():
                if other_kv == kv or not isinstance(other, dict) or other.get('trace') in ('superseded','interrupted'):
                    continue
                other_events = _chronological_history(other.get('history') or [])
                other_team = str((other_events[-1] if other_events else {}).get('team') or '')
                if other_team != team:
                    continue
                if not other.get('autoProvisional'):
                    return False, current, f"Équipe déjà affectée au {other_kv} : résolvez le conflit"
                # Preserve the temporary trace in archives without letting it
                # claim the same active Apex team as this confirmed physical KV.
                other['trace'] = 'superseded'
                other['supersededBy'] = kv
                other['autoTeamKey'] = None
            now = max(int(time.time()*1000), baseline+1)
            if last and str(last.get('team')) == team:
                # First confirmation does not invent an extra relay boundary.
                last['identityConfirmedAt'] = now
                last['identityConfirmed'] = True
            else:
                history.append({'team':team,'teamLabel':_title(team_label) or team,
                                'at':now,'source':'confirmed-transfer',
                                'identityConfirmed':True,'identityConfirmedAt':now,
                                'score':None})
                # Kart potential belongs to the physical machine; recent pace
                # belongs to the relay that just ended. Never display that
                # relay pace as the new team's current performance.
                if isinstance(row.get('speed'),dict):
                    row['speed']['recent']=None
                    row['speed']['relayLaps']=0
                    row['speed']['updatedAt']=now
            row['history'] = history
            row['trace'] = 'active'
            row['autoProvisional'] = False
            row['autoTeamKey'] = team
            row['confirmedAt'] = now
            row['currentTeam'] = team
            rows[kv] = row
            updated = self.store._execute(
                """UPDATE velocity_spotter_registry_runs SET registry_json=?,updated_at_ms=?
                WHERE workspace_id=? AND run_id=? AND updated_at_ms=? RETURNING run_id""",
                (_json(rows),now,workspace,run_id,baseline),fetchone=True)
            if not updated:
                return False, self._row(workspace), "Conflit de synchronisation, réessayez"
            return True, {**current, 'registry_json':_json(rows), 'updated_at_ms':now}, "confirmé"

    def seed_live(self, workspace, run_id, teams, **context):
        """CAS-safe provisional KV slots. Never asserts a physical kart identity."""
        with self.store._lock:
            current=self.current(workspace, **context)
            if str(run_id)!=str(current['run_id']):
                return False,current
            registry=_read_json(current.get('registry_json'))
            seen={str(row.get('autoTeamKey')):kv for kv,row in registry.items()
                  if isinstance(row,dict) and row.get('autoTeamKey')}
            occupied={str(row.get('autoTeamKey')) for row in registry.values()
                      if isinstance(row,dict) and row.get('autoTeamKey')}
            changed=False
            now_event=int(time.time()*1000)
            # A provisional slot represents the first OBSERVED team in this run.
            # Historical STATS laps never create physical kart transfers.
            for team in teams[:150]:
                if not isinstance(team,dict):continue
                key=str(team.get('key') or '').strip()[:128]
                if not key:continue
                if key in occupied:
                    # The Apex header can arrive AFTER an initial provisional KV
                    # was seeded as "Ligne Apex 28". Repair only presentation
                    # metadata for the very same stable Apex row. Never invent
                    # a pit-out or rewrite a physical kart assignment / score.
                    old_kv=seen.get(key)
                    old=registry.get(old_kv) if old_kv else None
                    if isinstance(old,dict) and old.get('autoProvisional') and old.get('trace') not in ('interrupted','superseded'):
                        history=old.get('history')
                        if not isinstance(history,list):history=[]
                        if not history:
                            label=_title(team.get('label')) or key
                            old['history']=[{'team':key,'teamLabel':label,'score':None,
                                             'at':now_event,'source':'initial-live'}]
                            changed=True
                        elif len(history)==1 and isinstance(history[0],dict) and history[0].get('source')=='initial-live' and str(history[0].get('team'))==key:
                            label=_title(team.get('label'))
                            prior=_title(history[0].get('teamLabel'))
                            def provisional_name(value):
                                return not value or value=='—' or value==key or bool(__import__('re').fullmatch(r'Ligne Apex\s+\d+',value,flags=__import__('re').IGNORECASE))
                            if label and not provisional_name(label) and provisional_name(prior):
                                history[0]['teamLabel']=label
                                changed=True
                    continue
                # Reuse an empty KV slot only; never steal an actual relay history.
                candidate=None
                for number in range(1,251):
                    kv=f'KV{number:02d}'
                    row=registry.get(kv)
                    if row is None or (not row.get('history') and not row.get('autoTeamKey')
                                       and not row.get('currentTeam') and not row.get('speed')):
                        candidate=kv;break
                if candidate is None:break
                row=registry.get(candidate) or {'kv':candidate,'history':[],'trace':'active'}
                # RELAIS 1 is the current team at the start of observation.
                row['history']=[{'team':key,'teamLabel':_title(team.get('label')) or key,
                                 'score':None,'at':now_event,'source':'initial-live'}]
                row['autoTeamKey']=key
                row['autoApex']=str(team.get('kart') or '')[:32]
                row['autoProvisional']=True
                registry[candidate]=row
                occupied.add(key);changed=True
            if not changed:return True,current
            baseline=int(current.get('updated_at_ms') or 0)
            now=max(int(time.time()*1000),baseline+1)
            result=self.store._execute(
                """UPDATE velocity_spotter_registry_runs SET registry_json=?,updated_at_ms=?
                WHERE workspace_id=? AND run_id=? AND updated_at_ms=? RETURNING run_id""",
                (_json(registry),now,workspace,run_id,baseline),fetchone=True)
            if not result:return False,self._row(workspace)
            return True,{**current,'registry_json':_json(registry),'updated_at_ms':now}

    def archives(self, workspace):
        return self.store._execute(
            """SELECT * FROM velocity_spotter_registry_archive
            WHERE workspace_id=? ORDER BY archived_at_ms DESC""",
            (workspace,), fetchall=True) or []
