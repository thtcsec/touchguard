"""Synthetic routing tests; no scientific results."""
import pytest
from touchguard.budgeted_replay import trigger, choose, check_identity, random_flags, run_schedule

def fixture():
    eps=[{'episode_id':str(i),'contact1_sequence_id':f'a{i}','contact2_sequence_id':f'b{i}','label':'x','material_id':str(i)} for i in range(4)]
    scores={}
    for i in range(4):
        scores[f'a{i}']={'pred':'x','confidence':.6,'scores':{'x':.6,'y':.4},'quality_fail':None}
        scores[f'b{i}']={'pred':'x','confidence':.9,'scores':{'x':.9,'y':.1},'quality_fail':None}
    return eps,scores

def test_ties_request_together():
    e,s=fixture()
    t=trigger(e,s,.25)
    assert t>.6
    from touchguard.budgeted_replay import flags_for
    assert sum(flags_for(e,s,t).values())==4

def test_separate_trigger_and_final_threshold():
    e,s=fixture()
    flags={x['episode_id']:True for x in e}
    rows, m=run_schedule(e,s,['x','y'],.7,flags)
    assert all(r['contacts_consumed']==2 and r['decision']=='PREDICT' for r in rows)
    rows,m=run_schedule(e,s,['x','y'],.95,flags)
    assert m['selective']['n_accepted']==0
    assert m['selective']['selective_risk'] is None
    assert all(r['decision']=='ABSTAIN' for r in rows)

def test_validation_only_and_no_candidate():
    assert choose([]) is None
    with pytest.raises(ValueError): choose([],split='test')
    assert choose([{'metrics':{'coverage':.99,'mean_contacts':1.51}}]) is None

def test_exact_budget_and_provenance_mismatch():
    e,s=fixture()
    assert sum(random_flags(e,1001,quota=2).values())==2
    assert random_flags(e,1001,quota=2)==random_flags(e,1001,quota=2)
    with pytest.raises(RuntimeError): check_identity({'hash':'a'},{'hash':'b'})

def test_invalid_evidence_never_accepted():
    e,s=fixture()
    for row in s.values(): row['quality_fail']='constant_or_black'
    rows,m=run_schedule(e,s,['x','y'],.36,{x['episode_id']:True for x in e})
    assert all(r['decision']=='ABSTAIN' for r in rows)
    assert m['selective']['selective_risk'] is None

def test_selection_ties_and_strict_constraints():
    def c(target,wrong,correct,cost):
        return {'target':target,'metrics':{'coverage':.95,'mean_contacts':cost,'wrong_accepted_over_episodes':wrong,'correct_accepted_over_episodes':correct}}
    assert choose([c(.25,.4,.5,1.25),c(.5,.4,.55,1.5)])['target']==.5
    assert choose([c(.25,.4,.55,1.25),c(.5,.4,.55,1.5)])['target']==.25
    assert choose([c(.5,.3,.6,1.505)]) is None

def test_budgeted_view_exposes_no_candidate(tmp_path):
    import json
    from touchguard.demo_server import _budgeted_page
    folder=tmp_path/'reports/replay_budgeted';folder.mkdir(parents=True)
    (folder/'summary.json').write_text(json.dumps({'selection':'NO_CANDIDATE','validation':[]}))
    text=_budgeted_page({'repo_root':tmp_path}).decode()
    assert 'NOT RUN' in text and 'NO_CANDIDATE' in text
    assert '/replay' in text
