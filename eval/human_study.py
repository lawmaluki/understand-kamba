"""Build a blinded, offline 60-item pilot; analyse only real returned ratings.

Run --build for materials, --analyse PATH [PATH ...] for returned JSON files.
No model calls, network requests, names, or simulated ratings.
"""
import argparse
import html
import json
import random
from collections import defaultdict
from pathlib import Path
import numpy as np
from research_audit import ROOT, datasets, digest, write_json

OUT = ROOT / 'eval/research/human_study'
ERRORS = ['meaning', 'omission', 'addition', 'name_number', 'grammar', 'spelling', 'wrong_language']

RUBRIC = '''<h1>Kikamba translation review</h1>
<p>This research pilot studies translation quality. Participation is voluntary. You may skip
an item, take breaks, or stop. Do not enter your name or personal information in comments.
Your coded reviewer ID and ratings will be used in aggregate research reporting.
Ask the study coordinator about compensation, storage, and withdrawal arrangements before starting.
No information is transmitted by this page: export your answers and return the file to the coordinator.</p>
<label><input id="consent" type="checkbox"> I am 18 or older, understand the study,
am comfortable reviewing Kikamba and English, and agree to participate.</label>
<p>Rate each translation against its source. The model identity and reference translation are hidden.
Do not use another translation tool or discuss ratings with other reviewers before submitting.</p>
<p><b>Adequacy (meaning):</b> 1 = no useful meaning preserved; 2 = major meaning missing or wrong;
3 = main message partly preserved, important errors; 4 = meaning mostly preserved, minor errors;
5 = all meaning preserved, including names, numbers and negation.</p>
<p><b>Fluency:</b> 1 = incomprehensible; 2 = difficult to understand; 3 = understandable but awkward;
4 = mostly natural with small grammatical issues; 5 = natural and grammatical.</p>
<p><b>Kikamba orthography:</b> 1 = spelling severely obstructs reading; 2 = frequent disruptive errors;
3 = several distracting errors; 4 = minor inconsistencies; 5 = consistent accepted spelling.
Respect legitimate dialect and spelling variation; do not automatically penalize absence of tildes.
Use the separate comment for variety differences. Orthography is not rated for English output.</p>
<p>Flag error types independently. A <b>critical error</b> reverses or seriously changes the message,
such as wrong negation, person, number or an invented claim. A low spelling score alone is not critical.
Skip if you cannot judge the language or content; provide a short reason. Rate independently, without reference translations.</p>
<p>Suggested workflow: discuss the rubric using coordinator-provided practice examples first;
then rate the study items independently in three blocks of 20, taking breaks.</p>'''


def build():
    _, stories, flores = datasets()
    cache_path = ROOT / 'eval/outputs/llm/nllb.json'
    cache = json.loads(cache_path.read_text(encoding='utf-8'))
    rng = random.Random(20261113)
    selected = {'kam_to_en': [], 'en_to_kam': []}
    # Two distinct rows per story, one in each direction; no reverse counterpart.
    used = set()
    for doc in sorted({r['doc'] for r in stories}):
        a, b = rng.sample([r for r in stories if r['doc'] == doc], 2)
        selected['kam_to_en'].append(('stories', a))
        selected['en_to_kam'].append(('stories', b))
        used.update([a['item_id'], b['item_id']])
    extra = rng.sample([r for r in stories if r['item_id'] not in used], 10)
    formal = rng.sample(flores[:100], 30)
    for index, direction in enumerate(selected):
        selected[direction] += [('stories', r) for r in extra[index * 5:(index + 1) * 5]]
        selected[direction] += [('flores100', r) for r in formal[index * 15:(index + 1) * 15]]
    items = []
    for direction, rows in selected.items():
        source, target, key = ('kam', 'eng', 'kam_to_eng') if direction == 'kam_to_en' else ('eng', 'kam', 'eng_to_kam')
        for domain, row in rows:
            items.append({'id': f'K{len(items) + 1:03d}', 'source_item_id': row['item_id'],
                'domain': domain, 'doc': row['doc'], 'direction': direction,
                'source': row[source], 'translation': cache[key][row[source]], 'reference': row[target]})
    assert len(items) == 60 and len({r['source_item_id'] for r in items}) == 60
    manifest = {'study_id': 'kamba-pilot-v1', 'status': 'Prepared; zero human ratings collected',
        'seed': 20261113, 'system': 'lawmaluki/nllb-200-1.3B-kamba-ft-ct2-int8',
        'checkpoint_revision': None, 'cache_sha256': digest(cache_path),
        'design': 'Single-system diagnostic pilot; cannot estimate the causal benefit of fine-tuning',
        'raters_planned': 3, 'items': items}
    write_json(OUT / 'coordinator_manifest.json', manifest)
    for number in range(1, 4):
        code = f'R{number:02d}'
        order = items.copy()
        random.Random(20261113 + number).shuffle(order)
        body = []
        def select(name):
            return f'<select data-field="{name}"><option value="">Choose</option>' + ''.join(
                f'<option>{i}</option>' for i in range(1, 6)) + '</select>'
        for index, item in enumerate(order, 1):
            direction = 'Kikamba to English' if item['direction'] == 'kam_to_en' else 'English to Kikamba'
            body.append(f'<section data-id="{item["id"]}"><h2>{index}/60 · {item["id"]} · {direction}</h2>'
                f'<p><b>Source:</b> {html.escape(item["source"])}</p>'
                f'<p><b>Translation:</b> {html.escape(item["translation"])}</p>'
                f'<label>Adequacy {select("adequacy")}</label> <label>Fluency {select("fluency")}</label> ' +
                (f'<label>Orthography {select("orthography")}</label>' if item['direction'] == 'en_to_kam' else '') +
                '<p>' + ' '.join(f'<label><input type="checkbox" data-error="{e}">{e.replace("_", " ")}</label>' for e in ERRORS) + '</p>'
                '<label><input type="checkbox" data-field="critical">Critical meaning error</label> '
                '<label><input type="checkbox" data-field="skip">Skip item</label>'
                '<p><textarea data-field="comment" placeholder="Error explanation, dialect note, or reason for skipping" rows="2"></textarea></p></section>')
        script = '''
const code=CODE, study='kamba-pilot-v1';
function readAnswers(){return [...document.querySelectorAll('section')].map(s=>{
 let row={item_id:s.dataset.id,errors:[...s.querySelectorAll('[data-error]:checked')].map(x=>x.dataset.error)};
 s.querySelectorAll('[data-field]').forEach(x=>row[x.dataset.field]=x.type==='checkbox'?x.checked:x.value);
 return row; });}
function download(){
 if(!document.getElementById('consent').checked){alert('Please read and confirm consent before exporting.');return;}
 const ratings=readAnswers();
 const incomplete=ratings.filter(r=>!r.skip&&(!r.adequacy||!r.fluency||('orthography' in r&&!r.orthography)));
 const emptySkip=ratings.filter(r=>r.skip&&!r.comment.trim());
 if(incomplete.length||emptySkip.length){alert('Complete every score or skip with a reason. Use Save draft to keep unfinished work.');return;}
 save({study_id:study,reviewer:code,consent:true,ratings},code+'-ratings.json');
}
function save(obj,name){const u=URL.createObjectURL(new Blob([JSON.stringify(obj,null,2)],{type:'application/json'}));
 const a=document.createElement('a');a.href=u;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(u),1000);}
function draft(){save({study_id:study,reviewer:code,consent:document.getElementById('consent').checked,ratings:readAnswers()},code+'-draft.json');}
async function restore(file){
 try{const d=JSON.parse(await file.text());if(d.study_id!==study||d.reviewer!==code)throw Error('Wrong reviewer or study');
 document.getElementById('consent').checked=!!d.consent;
 for(const r of d.ratings){const s=[...document.querySelectorAll('section')].find(x=>x.dataset.id===r.item_id);if(!s)throw Error('Unknown item');
 s.querySelectorAll('[data-field]').forEach(x=>{if(x.type==='checkbox')x.checked=!!r[x.dataset.field];else x.value=r[x.dataset.field]??'';});
 s.querySelectorAll('[data-error]').forEach(x=>x.checked=(r.errors||[]).includes(x.dataset.error));}
 }catch(e){alert('Unable to restore: '+e.message);}
}
'''.replace('CODE', json.dumps(code))
        document = '<!doctype html><html lang="en"><meta charset="utf-8"><title>Kikamba review ' + code + '</title>' + '''
<style>body{max-width:950px;margin:30px auto;padding:0 20px;font:17px/1.5 Georgia,serif;color:#172b3a}
section{border-top:2px solid #ccd9df;padding:20px 0}h2{font-size:20px}label{display:inline-block;margin:5px 10px 5px 0}
select,button,input,textarea{font:16px sans-serif}textarea{width:95%}button{padding:12px;margin:8px;background:#e6f0f6}
.tools{position:sticky;top:0;background:#fff;border-bottom:1px solid #bbb;padding:8px;z-index:1}
@media print{.tools{display:none}section{break-inside:avoid}}</style>''' + RUBRIC + f'<p><b>Reviewer code: {code}</b></p>' + '''
<div class="tools"><button onclick="draft()">Save draft</button><button onclick="download()">Export completed ratings</button>
<label>Restore draft <input type="file" accept=".json" onchange="if(this.files[0])restore(this.files[0])"></label>
<small>Save drafts before closing. This page does not save automatically.</small></div>''' + ''.join(body) + '<script>' + script + '</script></html>'
        (OUT / f'reviewer_{code}.html').write_text(document, encoding='utf-8')
    print(f'Prepared 3 blinded forms, 60 distinct source pairs, 15 items per domain/direction: {OUT}')


def analyse(paths):
    manifest = json.loads((OUT / 'coordinator_manifest.json').read_text(encoding='utf-8'))
    items = {r['id']: r for r in manifest['items']}
    ratings = defaultdict(list)
    reviewers = set()
    skipped = 0
    for path in paths:
        data = json.loads(path.read_text(encoding='utf-8'))
        if data.get('study_id') != manifest['study_id'] or data.get('consent') is not True:
            raise ValueError(f'{path}: wrong study or missing consent')
        reviewer = data['reviewer']
        if reviewer not in ['R01', 'R02', 'R03'] or reviewer in reviewers:
            raise ValueError('Unknown or duplicate reviewer')
        reviewers.add(reviewer)
        rows = data['ratings']
        if len(rows) != len(items) or {r['item_id'] for r in rows} != set(items):
            raise ValueError('Missing or duplicate items')
        for row in rows:
            if not isinstance(row.get('skip'), bool) or not isinstance(row.get('critical'), bool):
                raise ValueError('Skip and critical fields must be booleans')
            if not isinstance(row.get('errors'), list) or not set(row['errors']) <= set(ERRORS):
                raise ValueError('Invalid error flags')
            if row['skip']:
                if not row.get('comment', '').strip():
                    raise ValueError('Skipped item needs a reason')
                skipped += 1
                continue
            fields = ['adequacy', 'fluency'] + (['orthography'] if items[row['item_id']]['direction'] == 'en_to_kam' else [])
            for field in fields:
                if str(row.get(field)) not in ['1', '2', '3', '4', '5']:
                    raise ValueError(f'Invalid {field} rating')
                row[field] = int(row[field])
            ratings[row['item_id']].append(row)
    summary = {'status': 'Observed submitted human ratings', 'reviewers': sorted(reviewers),
        'planned_reviewers': 3, 'complete_rater_panel': len(reviewers) == 3,
        'skipped_judgments': skipped, 'valid_judgments': sum(map(len, ratings.values())),
        'items_with_three_valid_ratings': sum(len(v) == 3 for v in ratings.values()),
        'interpretation': 'Diagnostic single-system pilot. Fixed raters; no population-wide rater inference. No fine-tuning preference claim.',
        'strata': {}}
    for domain in ['stories', 'flores100']:
        for direction in ['kam_to_en', 'en_to_kam']:
            ids = [i for i, r in items.items() if r['domain'] == domain and r['direction'] == direction and ratings[i]]
            stats = {'items_rated': len(ids), 'judgments': sum(len(ratings[i]) for i in ids)}
            for field in ['adequacy', 'fluency'] + (['orthography'] if direction == 'en_to_kam' else []):
                values = {i: float(np.mean([r[field] for r in ratings[i]])) for i in ids}
                groups = defaultdict(list)
                for i in ids:
                    groups[items[i]['doc'] if domain == 'stories' else i].append(i)
                units = list(groups)
                if not units:
                    stats[field] = None
                    continue
                rng = np.random.default_rng(1234)
                distribution = []
                for _ in range(2000):
                    sampled = rng.integers(0, len(units), len(units))
                    distribution.append(np.mean([values[i] for u in sampled for i in groups[units[u]]]))
                differences = [abs(a[field] - b[field]) for i in ids for j, a in enumerate(ratings[i]) for b in ratings[i][j + 1:]]
                stats[field] = {'item_mean': float(np.mean(list(values.values()))),
                    'rating_distribution': {str(v): sum(r[field] == v for i in ids for r in ratings[i]) for v in range(1, 6)},
                    'ci95_fixed_raters': np.percentile(distribution, [2.5, 97.5]).tolist(),
                    'paired_rater_comparisons': len(differences),
                    'exact_agreement': float(np.mean(np.asarray(differences) == 0)) if differences else None,
                    'mean_absolute_rater_difference': float(np.mean(differences)) if differences else None}
            stats['critical_error_judgments'] = sum(r['critical'] for i in ids for r in ratings[i])
            stats['error_counts'] = {e: sum(e in r['errors'] for i in ids for r in ratings[i]) for e in ERRORS}
            summary['strata'][f'{domain}/{direction}'] = stats
    destination = ROOT / 'eval/research/human_private/analysis.json'
    write_json(destination, summary)
    print(f'Analysed observed ratings: {destination}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument('--build', action='store_true')
    action.add_argument('--analyse', type=Path, nargs='+')
    args = parser.parse_args()
    build() if args.build else analyse(args.analyse)
