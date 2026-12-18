"""End-to-end SQL tests: browser-independent physical scores and race isolation."""
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from data_recorder import RecorderStore
from backend.services.kart_scoring_scope import KartScoringScope
from backend.services.spotter_kv_scores import apply_recorder_scores, _evaluate, _window, _score
from spotter_registry_scope import RegistryRuns, kv_scoped_workspace, kv_migrate_legacy_scope


class ConsolidatedKartScoringTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.env=patch.dict(os.environ,{},clear=False)
        self.env.start()
        os.environ.pop('DATABASE_URL',None)
        self.store=RecorderStore(Path(self.tmp.name))
        self.workspace='TEAM-A'
        self.ctx={'circuit_id':'RKO','session_id':'S1','session_title':'12H'}

    def tearDown(self):
        self.env.stop()
        self.tmp.cleanup()

    def _seed(self, store=None):
        store=store or self.store
        score=KartScoringScope(store)
        current=score.read(self.workspace,self.ctx)
        selected,_=score.select(self.workspace,self.ctx,mode='quick',
                                expected_run_id=current['run_id'])
        ok,run=RegistryRuns(store).seed_live(self.workspace,selected['run_id'],
                                  [{'key':'apex:17','label':'EQUIPE TEST','kart':'25'}],**self.ctx)
        self.assertTrue(ok)
        registry=json.loads(run['registry_json'])
        kv=next(iter(registry))
        return selected,registry,kv

    def _record(self,store=None):
        store=store or self.store
        store.put_race_team_state({'sessions':[{'id':'S1','workspace_id':self.workspace,
                  'circuit_id':'RKO','name':'12H','status':'active','recorder_id':'REC-1'}]})
        # V1891: only an explicit KV start permits scoring on the shared
        # Session Course recorder; session creation alone is not consent.
        scope=KartScoringScope(store).read(self.workspace,self.ctx)
        store._execute("""INSERT INTO velocity_kv_recorder_bindings
            (workspace_id,run_id,circuit_id,recording_id,updated_at_ms)
            VALUES(?,?,?,?,?) ON CONFLICT(workspace_id) DO UPDATE SET
            run_id=excluded.run_id,recording_id=excluded.recording_id""",
            (self.workspace,scope['run_id'],'RKO','REC-1',1))

    def test_v1893_legacy_run_migrates_with_binding_and_history(self):
        legacy_scope=KartScoringScope(self.store).read(self.workspace,{'circuit_id':'RKO'})
        run=legacy_scope['run_id']
        ok,_=RegistryRuns(self.store).save(self.workspace,run,
              {'KV01':{'bestEver':{'score':98.7},'history':[{'team':'OLD TEAM','at':1}]}},
              circuit_id='RKO')
        self.assertTrue(ok)
        self.store._execute('INSERT INTO velocity_kv_recorder_bindings (workspace_id,run_id,circuit_id,recording_id,updated_at_ms) VALUES(?,?,?,?,?)',
              (self.workspace,run,'RKO','REC-LEGACY',1))
        scoped=kv_migrate_legacy_scope(self.store,self.workspace,'RKO')
        self.assertEqual(scoped,kv_scoped_workspace(self.workspace,'RKO'))
        moved=KartScoringScope(self.store).read(scoped,{'circuit_id':'RKO'})
        self.assertEqual(moved['run_id'],run)
        self.assertEqual(json.loads(moved['registry']['registry_json'])['KV01']['bestEver']['score'],98.7)
        self.assertEqual(self.store._execute('SELECT workspace_id FROM velocity_kv_recorder_bindings WHERE recording_id=?',('REC-LEGACY',),fetchone=True)['workspace_id'],scoped)
        # Navigating another circuit may not steal or rotate the migrated run.
        other=kv_migrate_legacy_scope(self.store,self.workspace,'OTHER')
        self.assertNotEqual(other,scoped)
        KartScoringScope(self.store).read(other,{'circuit_id':'OTHER'})
        self.assertEqual(KartScoringScope(self.store).read(scoped,{'circuit_id':'RKO'})['run_id'],run)

    def test_mode_epoch_survives_new_store_instance_and_redeployment(self):
        scope,reg,kv=self._seed()
        store2=RecorderStore(Path(self.tmp.name))
        incoming=KartScoringScope(store2).read(self.workspace,self.ctx)
        self.assertEqual(incoming['epoch'],scope['run_id'])
        self.assertEqual(incoming['mode'],'quick')
        self.assertIn(kv,json.loads(incoming['registry']['registry_json']))
        new,previous=KartScoringScope(store2).rotate(
            self.workspace,self.ctx,expected_run_id=scope['run_id'])
        self.assertNotEqual(new['epoch'],scope['epoch'])
        self.assertEqual(new['mode'],'quick')
        self.assertEqual(json.loads(new['registry']['registry_json']),{})
        self.assertTrue(RegistryRuns(store2).archives(self.workspace))
        unchanged,actual=KartScoringScope(store2).rotate(
            self.workspace,self.ctx,expected_run_id=scope['run_id'])
        self.assertIsNone(unchanged)
        self.assertEqual(actual['epoch'],new['epoch'])

    def test_session_recorder_never_scores_karts_without_explicit_binding(self):
        scope,registry,kv=self._seed()
        self._record()
        at=int(registry[kv]['history'][0]['at'])
        teams={17:{'laps':[{'received_at_ms':at+(i+1)*10000,'seconds':46.1,'lap':i+1} for i in range(10)]}}
        # Session Course stays active, but the explicit KV switch is OFF.
        self.store._execute('DELETE FROM velocity_kv_recorder_bindings WHERE workspace_id=?',(self.workspace,))
        self.assertEqual(apply_recorder_scores(self.store,'REC-1',teams),0)
        self.assertNotIn('speed',json.loads(RegistryRuns(self.store).current(self.workspace,**self.ctx)['registry_json'])[kv])

    def test_stop_boundary_preserves_spotter_transfer_and_rejects_stale_run(self):
        scope,registry,kv=self._seed()
        self._record()
        run=RegistryRuns(self.store).current(self.workspace,**self.ctx)
        ok,confirmed,_=RegistryRuns(self.store).confirm_transfer(self.workspace,scope['run_id'],kv,'apex:18','Bravo',
            base_updated_at_ms=run['updated_at_ms'],**self.ctx)
        self.assertTrue(ok)
        self.store._execute('DELETE FROM velocity_kv_recorder_bindings WHERE workspace_id=?',(self.workspace,))
        fresh,old=KartScoringScope(self.store).rotate(self.workspace,self.ctx,expected_run_id=scope['run_id'])
        self.assertNotEqual(fresh['run_id'],scope['run_id'])
        self.assertEqual(json.loads(fresh['registry']['registry_json']),{})
        archived=next(a for a in RegistryRuns(self.store).archives(self.workspace) if a['run_id']==scope['run_id'])
        self.assertEqual(len(json.loads(archived['registry_json'])[kv]['history']),2)
        self.assertFalse(RegistryRuns(self.store).save(self.workspace,scope['run_id'],registry)[0])

    def test_scoring_runs_without_browser_and_stops_after_session_end(self):
        scope,registry,kv=self._seed()
        self._record()
        at=max(int(scope['registry']['started_at_ms']),registry[kv]['history'][0]['at'])
        laps=[{'received_at_ms':at+(i+1)*10000,'seconds':46.0+(i%3)*.06,'lap':i+1}
              for i in range(13)]
        teams={17:{'laps':laps}}
        self.assertEqual(apply_recorder_scores(self.store,'REC-1',teams),1)
        row=json.loads(KartScoringScope(self.store).read(self.workspace,self.ctx)['registry']['registry_json'])[kv]
        self.assertEqual(row['speed']['source'],'server-recorder')
        self.assertEqual(row['speed']['epoch'],scope['epoch'])
        self.assertGreaterEqual(row['speed']['validLaps'],8)
        self.assertIsNotNone(row['speed']['potential'])
        self.assertIsNotNone(row['history'][-1]['score'])
        # Provisional initial observation must not be validated physically.
        self.assertFalse(row['speed']['confirmed'])
        # Observer updates without fresh evidence do not fabricate a new score.
        self.assertEqual(apply_recorder_scores(self.store,'REC-1',teams),0)
        self.store.put_race_team_state({'sessions':[{'id':'S1','workspace_id':self.workspace,
                'circuit_id':'RKO','name':'12H','status':'ended','recorder_id':'REC-1'}]})
        teams[17]['laps'].append({'received_at_ms':at+180000,'seconds':44.9,'lap':14})
        self.assertEqual(apply_recorder_scores(self.store,'REC-1',teams),0)

    def test_new_course_excludes_prior_laps_and_stale_browser_scores(self):
        scope,reg,kv=self._seed()
        self._record()
        start=int(reg[kv]['history'][0]['at'])
        teams={17:{'laps':[{'received_at_ms':start+1000*i,'seconds':46.3+i*.02}
                            for i in range(1,11)]}}
        self.assertEqual(apply_recorder_scores(self.store,'REC-1',teams),1)
        before=KartScoringScope(self.store).read(self.workspace,self.ctx)
        row=json.loads(before['registry']['registry_json'])[kv]
        browser=json.loads(before['registry']['registry_json'])
        browser[kv]['speed']={'potential':30,'epoch':scope['epoch'],'source':'client'}
        browser[kv]['history'][0]['score']=1
        saved,after=RegistryRuns(self.store).save(self.workspace,scope['run_id'],browser,
             base_updated_at_ms=int(before['registry']['updated_at_ms']),**self.ctx)
        self.assertTrue(saved)
        clean=json.loads(after['registry_json'])[kv]
        self.assertEqual(clean['speed']['source'],'server-recorder')
        self.assertNotEqual(clean['history'][0]['score'],1)
        next_course,_=KartScoringScope(self.store).rotate(self.workspace,self.ctx,
                                    expected_run_id=scope['run_id'])
        # No old data can be injected into a new race even from a stale POST.
        stale,current=RegistryRuns(self.store).save(self.workspace,scope['run_id'],browser,
                                    base_updated_at_ms=int(after['updated_at_ms']),**self.ctx)
        self.assertFalse(stale)
        self.assertEqual(json.loads(current['registry_json']),{})
        # Must seed the new race before scores are available.
        self.assertEqual(apply_recorder_scores(self.store,'REC-1',teams),0)

    def test_server_scoring_updates_only_current_relay_after_quick_change(self):
        scope,registry,kv=self._seed()
        self._record()
        first_at=int(registry[kv]['history'][0]['at'])
        first_laps=[{'received_at_ms':first_at+1000*(i+1),'seconds':46.1} for i in range(9)]
        self.assertEqual(apply_recorder_scores(self.store,'REC-1',{17:{'laps':first_laps}}),1)
        old=KartScoringScope(self.store).read(self.workspace,self.ctx)['registry']
        row=json.loads(old['registry_json'])[kv]
        frozen=row['history'][0]['score']
        transition=first_at+30_000
        row['history'].append({'team':'apex:28','source':'pit_out','at':transition})
        row['autoProvisional']=False
        self.assertTrue(RegistryRuns(self.store).save(self.workspace,scope['run_id'],{kv:row},
            base_updated_at_ms=int(old['updated_at_ms']),**self.ctx)[0])
        second_laps=[{'received_at_ms':transition+1000*(i+1),'seconds':47.3} for i in range(9)]
        self.assertEqual(apply_recorder_scores(self.store,'REC-1',
                          {17:{'laps':first_laps},28:{'laps':second_laps}}),1)
        latest=json.loads(KartScoringScope(self.store).read(self.workspace,self.ctx)['registry']['registry_json'])[kv]
        self.assertEqual(latest['history'][0]['score'],frozen,
                         'a previous relay score is frozen')
        self.assertIsNotNone(latest['history'][1]['score'])
        self.assertEqual(latest['speed']['relayLaps'],9)
        self.assertEqual(latest['history'][1]['scoreOrigin'],'server-recorder')

    def test_v1884_best_ever_survives_slow_relay_and_stale_client(self):
        scope,registry,kv=self._seed()
        self._record()
        first_at=int(registry[kv]['history'][0]['at'])
        # Regression: preserve an already committed historical record across
        # later deployments, even when the new fleet has not qualified yet.
        original=KartScoringScope(self.store).read(self.workspace,self.ctx)['registry']
        old=json.loads(original['registry_json'])
        old[kv]['bestEver']={'score':98.7,'reference':46.1,'provisional':False}
        self.assertTrue(RegistryRuns(self.store).save(self.workspace,scope['run_id'],old,
            base_updated_at_ms=int(original['updated_at_ms']),**self.ctx)[0])
        first_laps=[{'received_at_ms':first_at+1000*(i+1),'seconds':46.1,'lap':i+1}
                    for i in range(10)]
        self.assertEqual(apply_recorder_scores(self.store,'REC-1',{17:{'laps':first_laps}}),1)
        state=KartScoringScope(self.store).read(self.workspace,self.ctx)['registry']
        initial=json.loads(state['registry_json'])[kv]
        initial_best=initial['bestEver']['score']
        self.assertIsNotNone(initial['bestEver']['reference'])
        self.assertEqual(initial_best,98.7)
        at=first_at+25_000
        rows=json.loads(state['registry_json'])
        rows[kv]['history'].append({'team':'apex:28','teamLabel':'ÉQUIPE B','at':at})
        rows[kv]['autoProvisional']=False
        self.assertTrue(RegistryRuns(self.store).save(self.workspace,scope['run_id'],rows,
                base_updated_at_ms=int(state['updated_at_ms']),**self.ctx)[0])
        slow=[{'received_at_ms':at+1000*(i+1),'seconds':50.5,'lap':i+1}
              for i in range(10)]
        self.assertEqual(apply_recorder_scores(self.store,'REC-1',
                         {17:{'laps':first_laps},28:{'laps':slow}}),1)
        latest=KartScoringScope(self.store).read(self.workspace,self.ctx)['registry']
        result=json.loads(latest['registry_json'])[kv]
        self.assertLess(result['history'][-1]['score'],initial_best)
        self.assertEqual(result['bestEver']['score'],initial_best)
        self.assertEqual(result['history'][0]['score'],initial['history'][0]['score'])
        # A browser writing an obsolete or forged best cannot change the server record.
        copy=json.loads(latest['registry_json'])
        copy[kv]['bestEver']={'score':0}
        ok,new=RegistryRuns(self.store).save(self.workspace,scope['run_id'],copy,
                   base_updated_at_ms=int(latest['updated_at_ms']),**self.ctx)
        self.assertTrue(ok)
        self.assertEqual(json.loads(new['registry_json'])[kv]['bestEver']['score'],initial_best)

    def test_short_pit_cycle_is_not_scored_as_a_fast_track_lap(self):
        registry={'KV01':{'kv':'KV01','history':[{'team':'apex:17','at':1000}]}}
        laps=[{'lap':i,'received_at_ms':2000+i*1000,'seconds':50.0} for i in range(1,11)]
        laps[5]['seconds']=48.0  # an in-range pit outlap, not a 48-second track lap
        teams={17:{'laps':laps,'pits':[{'event':'IN','lap':5}]}}
        result=_evaluate(registry,teams,1000)['KV01']
        self.assertEqual(result['validLaps'],9)
        self.assertIsNone(result['best'], 'nine clean laps must not qualify a historical record')

    def test_relay_transition_does_not_transfer_prior_team_laps(self):
        reg={'KV01':{'kv':'KV01','history':[
               {'team':'apex:17','at':1000,'source':'initial-live'},
               {'team':'apex:28','at':9000,'source':'pit_out'}]}}
        teams={17:{'laps':[{'received_at_ms':2000,'seconds':44.8}]},
               28:{'laps':[{'received_at_ms':10000,'seconds':47.5},
                           {'received_at_ms':11000,'seconds':47.5}]}}
        result=_evaluate(reg,teams,1000)['KV01']
        self.assertEqual(result['validLaps'],3)
        self.assertEqual(result['relayLaps'],2)
        self.assertEqual(result['recent'],47.5)

if __name__=='__main__':unittest.main()

class BackfillProvenanceTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.env=patch.dict(os.environ,{},clear=False)
        self.env.start();os.environ.pop('DATABASE_URL',None)
        self.store=RecorderStore(Path(self.tmp.name))

    def tearDown(self):
        self.env.stop();self.tmp.cleanup()

    def _lap(self,t):
        return {'row_id':17,'lap_number':1,'received_at_ms':t,
                'lap_seconds':46.1,'lap_time':'46.100'}

    def test_historical_lap_does_not_acquire_false_course_timestamp(self):
        # Apex history is fetched *after* the KV course starts, but its
        # acquisition timestamp must not be used to claim physical laps.
        self.assertTrue(self.store.upsert_lap('R',self._lap(20_000),preserve_existing_timestamp=True))
        lap=self.store.worker_history('R')[0][0]
        self.assertEqual(lap['origin'],'backfill')
        self.assertNotIn('KV01',_evaluate({'KV01':{'history':[
            {'team':'apex:17','at':10_000}]}},
            {17:{'laps':[{'seconds':46.1,'received_at_ms':20_000,
                        'origin':lap['origin']}]}},10_000))
        self.assertFalse(self.store.upsert_lap('R',self._lap(30_000)))
        live=self.store.worker_history('R')[0][0]
        self.assertEqual(live['received_at_ms'],30_000)
        self.assertEqual(live['origin'],'live')
        self.assertFalse(self.store.upsert_lap('R',self._lap(40_000),preserve_existing_timestamp=True))
        retained=self.store.worker_history('R')[0][0]
        self.assertEqual(retained['received_at_ms'],30_000)
        self.assertEqual(retained['origin'],'live')


# V1851: standalone opt-in tracking, no Session Course or kart mode.
"""Regression: optional kart mode, explicit KV collector, isolation of run and stop."""
import json
import tempfile
import unittest
from pathlib import Path
from data_recorder import RecorderStore
from spotter_registry_scope import RegistryRuns, kv_scoped_workspace, kv_migrate_legacy_scope
from backend.services.kart_scoring_scope import KartScoringScope
from backend.services.spotter_kv_scores import apply_recorder_scores

class NoSessionKVTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.store=RecorderStore(Path(self.tmp.name))
        self.workspace='TEAM-A'
        self.ctx={'circuit_id':'actua-karting','session_id':'','session_title':'ESSAIS'}
        self.scope=KartScoringScope(self.store).read(self.workspace,self.ctx)
        self.assertEqual(self.scope['mode'],'')
        ok,self.run=RegistryRuns(self.store).seed_live(self.workspace,self.scope['run_id'],
                        [{'key':'apex:17','label':'TEST','kart':'25'}],**self.ctx)
        self.assertTrue(ok)
        self.kv=next(iter(json.loads(self.run['registry_json'])))
        self.rec=self.store.create_recording(
            'KV_TRACK_V1851:TEAM-A:'+self.scope['run_id'],
            {'id':'actua-karting','name':'Actua','websocket_url':'wss://example.invalid/'})
        self.store._execute("""INSERT INTO velocity_kv_recorder_bindings
            (workspace_id,run_id,circuit_id,recording_id,updated_at_ms)
            VALUES(?,?,?,?,?)""",
            (self.workspace,self.scope['run_id'],self.ctx['circuit_id'],str(self.rec['id']),1))
        at=int(json.loads(self.run['registry_json'])[self.kv]['history'][0]['at'])
        self.laps=[{'received_at_ms':at+(i+1)*10000,'seconds':48.1,'lap':i+1} for i in range(12)]
    def tearDown(self):
        self.tmp.cleanup()
    def test_mode_optional_and_no_session(self):
        self.assertEqual(apply_recorder_scores(self.store,self.rec['id'],{17:{'laps':self.laps}}),1)
        reg=KartScoringScope(self.store).read(self.workspace,self.ctx)['registry']
        row=json.loads(reg['registry_json'])[self.kv]
        self.assertIsNotNone(row['speed']['potential'])
        self.assertTrue(row['speed']['provisional'])
    def test_stopped_recorder_does_not_score(self):
        self.store.request_stop(self.rec['id'])
        self.assertEqual(apply_recorder_scores(self.store,self.rec['id'],{17:{'laps':self.laps}}),0)
    def test_new_run_rejects_old_recorder(self):
        KartScoringScope(self.store).rotate(self.workspace,self.ctx,expected_run_id=self.scope['run_id'])
        self.assertEqual(apply_recorder_scores(self.store,self.rec['id'],{17:{'laps':self.laps}}),0)
    def test_unrelated_lab_recorder_never_scores(self):
        rec=self.store.create_recording('Velocity Lab',{'id':'other','name':'Other','websocket_url':'wss://example.invalid/'})
        self.assertEqual(apply_recorder_scores(self.store,rec['id'],{17:{'laps':self.laps}}),0)



# V1875: KV relay provisional score starts at two clean, attributed laps.
class TwoCleanLapsTests(unittest.TestCase):
    def test_zero_one_lap_does_not_publish(self):
        for laps in ([], [70.0], [70.0, 900.0], [70.0, 10.0]):
            self.assertEqual(_window(laps), (None, True))

    def test_two_laps_publish_provisional_using_existing_formula(self):
        pace, provisional = _window([70.0, 71.0])
        self.assertEqual(pace, 70.5)
        self.assertTrue(provisional)
        self.assertEqual(_score(70.5, 70.0), 92.9)

    def test_updates_each_clean_lap(self):
        p2, prov2 = _window([70., 72.])
        p3, prov3 = _window([70., 72., 71.])
        self.assertTrue(prov2 and prov3)
        self.assertNotEqual(p2, p3)

    def test_qualified_at_eight_laps(self):
        pace, provisional = _window([70.0] * 8)
        self.assertEqual(pace, 70.0)
        self.assertFalse(provisional)

    def test_bad_times_dont_count_as_clean(self):
        self.assertEqual(_window([70., 400.]), (None, True))
        self.assertEqual(_window([20., 70.]), (None, True))


@unittest.skipUnless(__import__("importlib").util.find_spec("flask") is not None, "Flask absent dans cet environnement de test")
class KVExplicitLifecycleRouteTest(unittest.TestCase):
    """The real POST/DELETE routes must archive instead of reusing scores."""
    def setUp(self):
        import importlib
        self.appmod=importlib.import_module('app')
        self.temp=tempfile.TemporaryDirectory()
        self.store=RecorderStore(Path(self.temp.name))
        self.ws='KV-LIFECYCLE'
        self.context={'circuit_id':'RKO','session_id':'','session_title':'COURSE'}
        self.client=self.appmod.app.test_client()
        self.patches=[
            patch.object(self.appmod,'_spotter_registry_run_context',return_value=(self.ws,self.context)),
            patch.object(self.appmod,'_spotter_persistent_store',return_value=self.store),
            patch.object(self.appmod,'_retire_obsolete_vvce_recorders',return_value=None),
            patch.object(self.appmod,'_active_session_for_workspace',return_value=None),
        ]
        for p in self.patches:p.start()
        store=self.store
        class DummyManager:
            def __init__(self):self.store=store;self.stopped=[]
            def create(self,name,circuit,origin='kv_manual'):
                return store.create_recording(name,{'id':circuit,'name':'RKO','websocket_url':'wss://example.invalid/'})
            def stop(self,rid):
                self.stopped.append(str(rid));store.request_stop(rid)
        self.manager=DummyManager()
        self.manager_patch=patch.object(self.appmod,'_get_recorder_manager',return_value=self.manager)
        self.manager_patch.start()

    def tearDown(self):
        self.manager_patch.stop()
        for p in reversed(self.patches):p.stop()
        self.temp.cleanup()

    def test_start_stop_start_creates_empty_run_and_archives_spotter_transfers(self):
        run=RegistryRuns(self.store).current(self.ws,**self.context)
        # Simulate the notes accidentally left by a previous version.
        self.store._execute('UPDATE velocity_spotter_registry_runs SET registry_json=? WHERE workspace_id=?',
                            (json.dumps({'KV01':{'bestEver':{'score':100},'history':[]}}),self.ws))
        first=self.client.post('/api/spotter-kv-tracking').get_json()
        self.assertTrue(first['ok'],first)
        self.assertNotEqual(run['run_id'],first['run_id'])
        self.assertEqual(json.loads(RegistryRuns(self.store).current(self.ws,**self.context)['registry_json']),{})
        self.assertEqual(len(RegistryRuns(self.store).archives(self.ws)),1)
        seed=self.client.post('/api/spotter-registry/seed-live',json={
            'run_id':first['run_id'],'teams':[{'key':'apex:1','label':'Alpha','kart':'7'}]})
        self.assertEqual(seed.status_code,200)
        live=seed.get_json()
        kv=list(live['registry'])[0]
        ok,transferred,message=RegistryRuns(self.store).confirm_transfer(self.ws,first['run_id'],kv,
            'apex:2','Bravo',base_updated_at_ms=live['registry_updated_at_ms'],**self.context)
        self.assertTrue(ok,message)
        second=self.client.delete('/api/spotter-kv-tracking').get_json()
        self.assertTrue(second['stopped'])
        self.assertNotEqual(second['run_id'],first['run_id'])
        self.assertEqual(json.loads(RegistryRuns(self.store).current(self.ws,**self.context)['registry_json']),{})
        archive=next(a for a in RegistryRuns(self.store).archives(self.ws) if a['run_id']==first['run_id'])
        self.assertEqual(len(json.loads(archive['registry_json'])[kv]['history']),2)
        # Repeated stop must not destroy or rotate the fresh empty run.
        repeat=self.client.delete('/api/spotter-kv-tracking').get_json()
        self.assertFalse(repeat['stopped'])
        self.assertEqual(repeat['run_id'],second['run_id'])
        restarted=self.client.post('/api/spotter-kv-tracking').get_json()
        self.assertTrue(restarted['ok'],restarted)
        self.assertEqual(restarted['run_id'],second['run_id'])
        self.assertEqual(json.loads(RegistryRuns(self.store).current(self.ws,**self.context)['registry_json']),{})
        # Old browser cannot write assignments or scores into the new activity.
        accepted,_=RegistryRuns(self.store).save(self.ws,first['run_id'],live['registry'],**self.context)
        self.assertFalse(accepted)
        self.assertIn(str(first['recording_id']),self.manager.stopped)

    def test_scoring_and_seed_require_explicit_start(self):
        run=RegistryRuns(self.store).current(self.ws,**self.context)
        response=self.client.post('/api/spotter-registry/seed-live',json={
            'run_id':run['run_id'],'teams':[{'key':'apex:1','label':'Alpha'}]})
        self.assertEqual(response.status_code,409)
        status=self.client.get('/api/spotter-registry').get_json()
        self.assertFalse(status['kart_tracking_active'])
        started=self.client.post('/api/spotter-kv-tracking').get_json()
        self.assertTrue(started['ok'],started)
        status=self.client.get('/api/spotter-registry').get_json()
        self.assertTrue(status['kart_tracking_active'])
        self.client.delete('/api/spotter-kv-tracking')
        status=self.client.get('/api/spotter-registry').get_json()
        self.assertFalse(status['kart_tracking_active'])


"""V1934: never turn provisional lap evidence into immutable kart records."""
import unittest, tempfile, os, json
from pathlib import Path
from unittest.mock import patch
from data_recorder import RecorderStore
from spotter_registry_scope import RegistryRuns
from backend.services.kart_scoring_scope import KartScoringScope
from backend.services.spotter_kv_scores import _evaluate, _window, apply_recorder_scores, MIN_HISTORICAL_LAPS, MIN_REFERENCE_KARTS

class HistoricalMin10Tests(unittest.TestCase):
    def test_two_to_nine_laps_have_live_but_no_historical_potential(self):
        registry={'KV12':{'history':[{'team':'apex:6','at':1000}]}}
        for count in (2, 5, 9):
            data={6:{'laps':[{'received_at_ms':2000+i*1000,'seconds':70.0+i*.01} for i in range(count)]}}
            result=_evaluate(registry,data,1000)['KV12']
            self.assertIsNotNone(result['recent'])
            self.assertIsNone(result['best'])
        data={6:{'laps':[{'received_at_ms':2000+i*1000,'seconds':70.0+i*.01} for i in range(10)]}}
        self.assertIsNotNone(_evaluate(registry,data,1000)['KV12']['best'])

    def test_ten_across_assigned_relays_and_short_current_live(self):
        registry={'KV12':{'history':[{'team':'apex:6','at':1000},{'team':'apex:7','at':12000}]}}
        teams={6:{'laps':[{'received_at_ms':2000+i*1000,'seconds':70} for i in range(8)]},
               7:{'laps':[{'received_at_ms':13000+i*1000,'seconds':71} for i in range(2)]}}
        result=_evaluate(registry,teams,1000)['KV12']
        self.assertEqual(result['validLaps'],10)
        self.assertIsNotNone(result['recent'])
        self.assertTrue(result['recentProvisional'])
        self.assertIsNotNone(result['best'])

    def test_reference_requires_three_qualified_physical_karts(self):
        self.assertEqual(MIN_HISTORICAL_LAPS,10)
        self.assertEqual(MIN_REFERENCE_KARTS,3)
        tmp=tempfile.TemporaryDirectory()
        with patch.dict(os.environ,{},clear=False):
            os.environ.pop('DATABASE_URL',None)
            try:
                store=RecorderStore(Path(tmp.name));ctx={'circuit_id':'RKC','session_id':'S1','session_title':'Course'}
                workspace='test1934'
                scope=KartScoringScope(store).read(workspace,ctx)
                scope,_=KartScoringScope(store).select(workspace,ctx,mode='quick',expected_run_id=scope['run_id'])
                ok,run=RegistryRuns(store).seed_live(workspace,scope['run_id'],[{'key':f'apex:{i}','label':f'T{i}','kart':str(i)} for i in (6,7,8)],**ctx)
                self.assertTrue(ok)
                registry=json.loads(run['registry_json'])
                ok,_=RegistryRuns(store).save(workspace,scope['run_id'],registry,base_updated_at_ms=int(run['updated_at_ms']),**ctx)
                self.assertTrue(ok)
                store.put_race_team_state({'sessions':[{'status':'active','recorder_id':'REC-1934'}]})
                store._execute('INSERT INTO velocity_kv_recorder_bindings (workspace_id,run_id,circuit_id,recording_id,updated_at_ms) VALUES(?,?,?,?,?)',(workspace,scope['run_id'],'RKC','REC-1934',1))
                start=min(int(row['history'][0]['at']) for row in registry.values())
                def supply(n):
                    return {i:{'laps':[{'received_at_ms':start+1000*(j+1),'seconds':70+i/10,'lap':j+1} for j in range(n)]} for i in (6,7,8)}
                for count in (2,5,9):
                    self.assertEqual(apply_recorder_scores(store,'REC-1934',supply(count)),3)
                    rows=json.loads(KartScoringScope(store).read(workspace,ctx)['registry']['registry_json'])
                    self.assertTrue(all('bestEver' not in row for row in rows.values()))
                    self.assertTrue(all(row['history'][0].get('score') is not None for row in rows.values()))
                self.assertEqual(apply_recorder_scores(store,'REC-1934',supply(10)),3)
                rows=json.loads(KartScoringScope(store).read(workspace,ctx)['registry']['registry_json'])
                self.assertTrue(all(row.get('bestEver',{}).get('provisional') is False for row in rows.values()))
                self.assertTrue(all(row['speed']['historicalEligible'] for row in rows.values()))
                self.assertTrue(all(row['autoProvisional'] for row in rows.values()))
                self.assertTrue(all(row['speed']['physicalIdentityProvisional'] for row in rows.values()))
            finally:tmp.cleanup()


