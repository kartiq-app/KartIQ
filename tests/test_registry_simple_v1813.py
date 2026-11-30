"""V1813: passive reads across Render workers cannot blank an active KV run."""
import json
import unittest
from test_registry_isolation_v1811 import SQLiteStore
from spotter_registry_scope import RegistryRuns


class StableLiveRegister(unittest.TestCase):
    def setUp(self):
        self.store = SQLiteStore()
        self.runs = RegistryRuns(self.store)
        self.workspace = 'kart-race'
        self.first = self.runs.current(self.workspace,circuit_id='dunois',session_title='ENDURANCE 12H')
        self.kv = {f'KV{i:02d}':{'kv':f'KV{i:02d}', 'history':[{'team':f'TEAM {i}', 'at':i}]} for i in range(1,15)}
        self.assertTrue(self.runs.save(self.workspace,self.first['run_id'],self.kv,circuit_id='dunois')[0])

    def test_passive_gets_from_disagreeing_workers_cannot_rotate(self):
        for idx in range(60):
            circuit='dunois' if idx%2 else 'bresse'
            session='race-old' if idx%3 else 'race-new'
            run=self.runs.current(self.workspace,circuit_id=circuit,session_id=session,
                                  circuit_observed_at_ms=10**16)
            self.assertEqual(run['run_id'],self.first['run_id'])
            self.assertEqual(len(json.loads(run['registry_json'])),14)
        self.assertEqual(self.runs.archives(self.workspace),[])

    def test_background_saves_with_stale_context_do_not_rotate(self):
        for circuit in ['bresse','dunois','another']:
            ok,run=self.runs.save(self.workspace,self.first['run_id'],{},circuit_id=circuit,session_id='stale')
            self.assertTrue(ok)
            self.assertEqual(len(json.loads(run['registry_json'])),14)
        self.assertEqual(self.runs.archives(self.workspace),[])

    def test_real_circuit_selection_rotates_once(self):
        next_run=self.runs.current(self.workspace,circuit_id='bresse',explicit_circuit_change=True)
        self.assertNotEqual(next_run['run_id'],self.first['run_id'])
        self.assertEqual(json.loads(next_run['registry_json']),{})
        for _ in range(10):
            # Every worker still has its own circuit but nobody gets to change it via GET.
            fetched=self.runs.current(self.workspace,circuit_id='dunois',session_id='old-session')
            self.assertEqual(fetched['run_id'],next_run['run_id'])
        self.assertEqual(len(self.runs.archives(self.workspace)),1)
        self.assertEqual(len(json.loads(self.runs.archives(self.workspace)[0]['registry_json'])),14)
        again=self.runs.current(self.workspace,circuit_id='bresse',explicit_circuit_change=True)
        self.assertEqual(again['run_id'],next_run['run_id'])

    def test_confirm_initial_identity_does_not_create_fake_relay(self):
        initial=self.runs.current(self.workspace,circuit_id='dunois')
        self.assertTrue(self.runs.save(self.workspace,initial['run_id'],{
            'KV15':{'kv':'KV15','autoProvisional':True,'history':[{'team':'apex:1','at':1,'source':'initial-live'}]}},
            base_updated_at_ms=initial['updated_at_ms'],circuit_id='dunois')[0])
        run=self.runs.current(self.workspace,circuit_id='dunois')
        ok,updated,message=self.runs.confirm_transfer(self.workspace,run['run_id'],'KV15','apex:1','Alpha',
            base_updated_at_ms=run['updated_at_ms'],circuit_id='dunois')
        self.assertTrue(ok,message)
        row=json.loads(updated['registry_json'])['KV15']
        self.assertFalse(row['autoProvisional'])
        self.assertEqual(len(row['history']),1)

    def test_transfer_keeps_old_relay_and_rejects_stale_revision(self):
        run=self.runs.current(self.workspace,circuit_id='dunois')
        run_id=run['run_id']
        ok,first,_=self.runs.confirm_transfer(self.workspace,run_id,'KV01','apex:1','Alpha',
            base_updated_at_ms=run['updated_at_ms'],circuit_id='dunois')
        self.assertTrue(ok)
        ok,second,_=self.runs.confirm_transfer(self.workspace,run_id,'KV01','apex:2','Bravo',
            base_updated_at_ms=first['updated_at_ms'],circuit_id='dunois')
        self.assertTrue(ok)
        history=json.loads(second['registry_json'])['KV01']['history']
        self.assertEqual([x['team'] for x in history[-2:]],['apex:1','apex:2'])
        ok,_,_=self.runs.confirm_transfer(self.workspace,run_id,'KV01','apex:3','Charlie',
            base_updated_at_ms=first['updated_at_ms'],circuit_id='dunois')
        self.assertFalse(ok)
        self.assertEqual(len(json.loads(self.runs.current(self.workspace,circuit_id='dunois')['registry_json'])['KV01']['history']),3)

    def test_transfer_cannot_claim_another_confirmed_kv(self):
        run=self.runs.current(self.workspace,circuit_id='dunois')
        ok,first,_=self.runs.confirm_transfer(self.workspace,run['run_id'],'KV01','apex:1','Alpha',
            base_updated_at_ms=run['updated_at_ms'],circuit_id='dunois')
        self.assertTrue(ok)
        ok,_,message=self.runs.confirm_transfer(self.workspace,run['run_id'],'KV02','apex:1','Alpha',
            base_updated_at_ms=first['updated_at_ms'],circuit_id='dunois')
        self.assertFalse(ok)
        self.assertIn('déjà affectée',message)

    def test_explicit_new_race_still_creates_empty_kv(self):
        next_run=self.runs.current(self.workspace,circuit_id='dunois',new_run=True,session_id='race-new')
        self.assertNotEqual(self.first['run_id'],next_run['run_id'])
        self.assertFalse(self.runs.save(self.workspace,self.first['run_id'],self.kv)[0])
        self.assertEqual(json.loads(next_run['registry_json']),{})
        self.assertEqual(len(self.runs.archives(self.workspace)),1)


if __name__=='__main__': unittest.main()
