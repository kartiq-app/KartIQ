"""V1936: first live KV may score, but ambiguous/transfer identities may not."""
import unittest
from backend.services.spotter_kv_scores import _evaluate


def laps(n, at=2000):
    return [{'received_at_ms':at+1000*i,'seconds':65+i*0.01,'lap':i+1} for i in range(n)]


class FirstRunScoringTests(unittest.TestCase):
    def test_initial_ten_laps_qualifies_without_claiming_physical_verification(self):
        row={'autoProvisional':True,'autoTeamKey':'apex:7','history':[
            {'at':1000,'team':'apex:7','source':'initial-live'}]}
        for count in (2,9,10):
            info=_evaluate({'KV01':row},{7:{'laps':laps(count)}},1000)['KV01']
            self.assertEqual(info['scoringIdentityEligible'],True)
            self.assertTrue(info['autoProvisional'])
            self.assertEqual(info['best'] is not None,count>=10)
            self.assertIsNotNone(info['recent'])

    def test_duplicate_apex_owner_never_validates_initial_record(self):
        row={'autoProvisional':True,'autoTeamKey':'apex:7','history':[
            {'at':1000,'team':'apex:7','source':'initial-live'}]}
        out=_evaluate({'KV01':row,'KV02':dict(row)}, {7:{'laps':laps(10)}}, 1000)
        self.assertFalse(out['KV01']['scoringIdentityEligible'])
        self.assertFalse(out['KV02']['scoringIdentityEligible'])

    def test_changed_team_without_explicit_transfer_does_not_qualify(self):
        row={'autoProvisional':True,'autoTeamKey':'apex:7','history':[
            {'at':1000,'team':'apex:7','source':'initial-live'},
            {'at':15000,'team':'apex:8','source':'spotter'}]}
        out=_evaluate({'KV01':row},{7:{'laps':laps(10)},8:{'laps':laps(3,16000)}},1000)
        self.assertFalse(out['KV01']['scoringIdentityEligible'])

    def test_backfill_is_not_counted(self):
        row={'autoProvisional':True,'autoTeamKey':'apex:7','history':[
            {'at':1000,'team':'apex:7','source':'initial-live'}]}
        data=laps(10)
        for d in data:d['origin']='backfill'
        self.assertEqual(_evaluate({'KV01':row},{7:{'laps':data}},1000),{})

if __name__=='__main__':unittest.main()
