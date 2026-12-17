import json, sys
d = json.load(open(sys.argv[1]))
ranked = [n for n in d['ntas'] if n.get('ws') is not None]
city = [p for p in d['pantries'] if not p.get('ext')]
errs = []
if len(ranked) < 150: errs.append(f'only {len(ranked)} neighborhoods have need scores')
if len(city) < 400: errs.append(f'only {len(city)} pantry sites')
if not d['dh'].get('f05_year'): errs.append('no inspection counts')
if not d['dh'].get('insp_boro'): errs.append('no inspected-places counts')
if errs: sys.exit('CHECK FAILED: ' + '; '.join(errs))
print(f"snapshot {d['snap']}, {len(ranked)} scored neighborhoods, {len(city)} city pantry sites, inspections through {d['dh']['last']}")
