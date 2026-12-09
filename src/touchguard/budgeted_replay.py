"""One validation-selected routing experiment; no fitting."""
import hashlib
import json
import math
import time
from pathlib import Path
import numpy as np
import pandas as pd
from .infer import load_frozen_artifacts
from .sequence_io import sha256_file
from .replay import (verify_artifacts, quality_failed, evaluate_policy, summarize_policy,
                     load_needed_frames, score_sequences_with_model, cluster_interval)
from .replay_run import _maybe_reuse_test_frames

OUT = Path('reports/replay_budgeted')
SEEDS = list(range(1001, 1021))

def dump(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, allow_nan=False), encoding='utf-8')

def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()

def trigger(episodes, scores, target):
    invalid = sum(quality_failed(scores[e['contact1_sequence_id']].get('quality_fail')) for e in episodes)
    values = sorted(scores[e['contact1_sequence_id']]['confidence'] for e in episodes
                    if not quality_failed(scores[e['contact1_sequence_id']].get('quality_fail')))
    k = max(0, min(len(values), math.ceil(target*len(episodes))-invalid))
    return float(np.nextafter(values[k-1], np.inf)) if k else 0.0

def flags_for(episodes, scores, threshold):
    return {e['episode_id']: quality_failed(scores[e['contact1_sequence_id']].get('quality_fail')) or
            scores[e['contact1_sequence_id']]['confidence'] < threshold for e in episodes}

def choose(candidates, split='val'):
    if split != 'val':
        raise ValueError('Selection must use validation only')
    eligible = [c for c in candidates if c['metrics']['coverage'] >= .90 and c['metrics']['mean_contacts'] <= 1.50]
    return min(eligible, key=lambda c: (c['metrics']['wrong_accepted_over_episodes'],
                 -c['metrics']['correct_accepted_over_episodes'], c['metrics']['mean_contacts'], c['target'])) if eligible else None

def random_flags(episodes, seed, rate=None, quota=None):
    rng = np.random.default_rng(seed)
    if quota is None:
        return {e['episode_id']: bool(rng.random() < rate) for e in episodes}
    if not 0 <= quota <= len(episodes):
        raise ValueError('Invalid quota')
    picked = set(rng.permutation(len(episodes))[:quota].tolist())
    return {e['episode_id']: i in picked for i,e in enumerate(episodes)}

def run_schedule(eps, scores, classes, tau, flags):
    rows, metrics = evaluate_policy(eps, scores, policy_id='F_E', classes=classes,
                                    threshold=tau, request_flags=flags)
    ungated, _ = evaluate_policy(eps, scores, policy_id='F_E', classes=classes,
                                 threshold=0.0, request_flags=flags)
    u = summarize_policy(ungated, 'A', classes)
    return rows, {'selective': metrics, 'without_final_abstention': u}

def check_identity(actual, expected):
    if actual != expected:
        raise RuntimeError('Provenance mismatch')

def run():
    t0 = time.perf_counter()
    OUT.mkdir(parents=True, exist_ok=True)
    protocol = Path('docs/budgeted_trigger_protocol.md')
    lock = {'protocol_sha256': sha256_file(protocol), 'seeds': SEEDS, 'targets': [.25,.5,.75]}
    dump(OUT/'protocol_lock.json', lock)  # before validation
    artifacts = load_frozen_artifacts(Path('reports/category/model'), Path('reports/category/gates'))
    prov = verify_artifacts(artifacts)
    if not prov['matches_demo_freeze']:
        raise RuntimeError('Model/gate provenance mismatch')
    classes, tau = artifacts['classes'], artifacts['gate'].confidence_threshold
    check_identity(artifacts['gate_raw']['classes'], classes)
    eps = {}
    hashes = {}
    for split in ('val','test'):
        path = Path(f'reports/replay/episodes_{split}.json')
        eps[split] = json.loads(path.read_text(encoding='utf-8'))
        hashes[str(path)] = sha256_file(path)
        used_seq, used_comp = set(), set()
        for e in eps[split]:
            assert e['split'] == split
            assert e['contact1_position_id'] != e['contact2_position_id']
            for n in (1,2):
                sid, comp = e[f'contact{n}_sequence_id'], e[f'contact{n}_component_id']
                assert sid not in used_seq and comp not in used_comp
                used_seq.add(sid); used_comp.add(comp)
    def scores_for(split):
        needed = {e[f'contact{n}_sequence_id'] for e in eps[split] for n in (1,2)}
        frames = load_needed_frames(Path('reports/category/splits'), split, needed)
        identity = dict(hashes, model=prov['model_sha256'], gate=prov['gate_sha256'], classes=classes)
        identity['split_sha256'] = sha256_file(Path(f'reports/category/splits/{split}.csv'))
        # Hash actual input bytes so cache identity cannot silently outlive modified inputs.
        identity['inputs'] = digest([(str(r.relative_image_path), sha256_file(Path('data/rct/rct_dataset')/r.relative_image_path))
                                    for r in frames.itertuples()])
        cache = OUT/f'cache/{split}.json'
        if cache.exists():
            saved = json.loads(cache.read_text(encoding='utf-8'))
            check_identity(saved['identity'], identity)
            return saved['scores']
        scores = _maybe_reuse_test_frames(Path('reports/category/eval'), classes, needed) if split=='test' else {}
        if not scores:
            scores = score_sequences_with_model(frames, Path('data/rct/rct_dataset'), artifacts)
        reference = pd.read_csv('reports/category/gates/val_sequences.csv' if split=='val' else 'reports/category/eval/test_sequences_clean.csv').set_index('sequence_id')
        for sid in needed:
            s = scores[sid]; old = reference.loc[sid]
            check_identity(list(s['scores']), classes)
            if s['pred'] != old['pred'] or abs(s['confidence']-old['confidence']) > 1e-9 or quality_failed(s.get('quality_fail')) != quality_failed(old['quality_fail']):
                raise RuntimeError('Reconstructed score differs from historical output: '+sid)
        dump(cache, {'identity': identity, 'scores': scores})
        return scores
    val = scores_for('val')
    candidates = []
    for target in lock['targets']:
        threshold = trigger(eps['val'], val, target)
        _, result = run_schedule(eps['val'], val, classes, tau, flags_for(eps['val'], val, threshold))
        candidates.append({'target': target, 'request_threshold': threshold, 'metrics': result['selective'], 'ungated': result['without_final_abstention']})
    selected = choose(candidates)
    config = {'selection': 'SELECTED' if selected else 'NO_CANDIDATE', 'selected': selected,
              'final_threshold': tau, 'provenance': prov, 'episode_hashes': hashes, 'protocol': lock}
    dump(OUT/'validation.json', {'candidates': candidates, 'selection': config['selection']})
    dump(OUT/'chosen_config.json', config)
    config_hash = sha256_file(OUT/'chosen_config.json')
    dump(OUT/'selection_lock.json', {'config_sha256': config_hash, 'before_test_scores_loaded': True})
    result = {'validation': candidates, 'selection': config['selection'], 'config_sha256': config_hash,
              'limitations': ['Exploratory test reuse motivated by historical findings', 'Material overlap across splits',
               'Catalog IDs are not specimen UUIDs', 'Sparse classes', 'Uncalibrated routing score', 'Recorded replay only'], 'provenance': prov}
    if selected:
        test = scores_for('test')
        schedules = {'one_contact': {e['episode_id']:False for e in eps['test']},
                     'original': flags_for(eps['test'], test, tau),
                     'always_two': {e['episode_id']:True for e in eps['test']},
                     'selected': flags_for(eps['test'], test, selected['request_threshold'])}
        result['test'] = {}; rows_by = {}
        for name, flags in schedules.items():
            rows, result['test'][name] = run_schedule(eps['test'], test, classes, tau, flags)
            rows_by[name] = rows
            dump(OUT/f'details/{name}.json', rows)
        quota = sum(schedules['selected'].values())
        rate = selected['metrics']['fraction_request_second']
        result['random_controls'] = {}
        for mode in ('bernoulli','exact_budget_batch_diagnostic'):
            runs = []
            for seed in SEEDS:
                flags = random_flags(eps['test'], seed, rate=rate) if mode=='bernoulli' else random_flags(eps['test'], seed, quota=quota)
                _, metrics = run_schedule(eps['test'], test, classes, tau, flags)
                runs.append({'seed':seed, **metrics})
            result['random_controls'][mode] = runs
        result['paired_selected_minus_original'] = {}
        delta = []
        for a,b in zip(rows_by['selected'], rows_by['original']):
            delta.append({'material_id':a['material_id'], 'decision':'PREDICT', 'contacts_consumed':a['contacts_consumed'],
                          'final_correct':True, 'difference': int(a['decision']=='PREDICT' and a['final_correct'] is False)-int(b['decision']=='PREDICT' and b['final_correct'] is False)})
        mats = sorted({r['material_id'] for r in delta}); rng = np.random.default_rng(42)
        samples = []
        for _ in range(200):
            sample = [r['difference'] for m in rng.choice(mats,len(mats),replace=True) for r in delta if r['material_id']==m]
            samples.append(float(np.mean(sample)))
        result['paired_selected_minus_original'] = {'wrong_accepted_over_N':float(np.mean([r['difference'] for r in delta])),
            'material_cluster_descriptive_95_interval':np.percentile(samples,[2.5,97.5]).tolist(), 'resamples':200}
        s = result['test']['selected']['selective']
        result['dominators'] = [name for name,r in result['test'].items() if name!='selected' and
             r['selective']['mean_contacts'] <= s['mean_contacts'] and r['selective']['coverage'] >= s['coverage'] and
             r['selective']['wrong_accepted_over_episodes'] <= s['wrong_accepted_over_episodes'] and
             any(r['selective'][k] != s[k] for k in ('mean_contacts','coverage','wrong_accepted_over_episodes'))]
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt
        fig,ax = plt.subplots(figsize=(7,4))
        for name,r in result['test'].items():
            m=r['selective']; ax.scatter(m['mean_contacts'],m['wrong_accepted_over_episodes']); ax.annotate(name,(m['mean_contacts'],m['wrong_accepted_over_episodes']))
        for mode,runs in result['random_controls'].items():
            ax.scatter([r['selective']['mean_contacts'] for r in runs],[r['selective']['wrong_accepted_over_episodes'] for r in runs],alpha=.4,label=mode)
        ax.set(xlabel='Mean contacts',ylabel='Wrong accepted / all episodes',title='Exploratory replay: coverage is reported separately'); ax.legend(fontsize=7)
        fig.tight_layout(); fig.savefig(OUT/'cost_quality.png'); plt.close(fig)
    # References and diagnostic plot use validation only even when selection fails.
    references = {}
    for name,flags in {
        'one_contact':{e['episode_id']:False for e in eps['val']},
        'original':flags_for(eps['val'],val,tau),
        'always_two':{e['episode_id']:True for e in eps['val']},
    }.items():
        _,references[name]=run_schedule(eps['val'],val,classes,tau,flags)
    result['validation_references']=references
    cache_path=OUT/'cache/val.json'
    cache_data=json.loads(cache_path.read_text(encoding='utf-8'))
    dump(OUT/'provenance.json',{'identity':cache_data['identity'], 'cache_sha256':sha256_file(cache_path),
         'score_reconstruction':'Frozen preprocessing/model; pred, confidence and quality checked against historical validation rows',
         'no_fitting':True})
    if not selected:
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt
        fig,axes=plt.subplots(1,2,figsize=(9,4))
        for c in candidates:
            m=c['metrics']
            for ax,field in zip(axes,['wrong_accepted_over_episodes','coverage']):
                ax.scatter(m['mean_contacts'],m[field]); ax.annotate(str(c['target']), (m['mean_contacts'],m[field]))
        for name,r in references.items():
            m=r['selective']
            for ax,field in zip(axes,['wrong_accepted_over_episodes','coverage']):
                ax.scatter(m['mean_contacts'],m[field],marker='x'); ax.annotate(name,(m['mean_contacts'],m[field]),fontsize=7)
        for ax in axes: ax.set_xlabel('Mean validation contacts'); ax.axvline(1.5,color='gray',linestyle=':')
        axes[0].set_ylabel('Wrong accepted / N'); axes[1].set_ylabel('Coverage'); axes[1].axhline(.90,color='gray',linestyle=':')
        fig.suptitle('Validation only: NO_CANDIDATE'); fig.tight_layout(); fig.savefig(OUT/'cost_quality.png'); plt.close(fig)
    result['runtime_seconds'] = time.perf_counter()-t0
    dump(OUT/'summary.json', result)
    print(json.dumps({'selection':result['selection'], 'chosen':selected, 'runtime_seconds':result['runtime_seconds']},indent=2))
    return result

if __name__ == '__main__':
    run()
