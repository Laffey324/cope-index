"""Prepare a blank research record or append a validated, dated review locally."""
import json
from datetime import datetime,timezone
from pathlib import Path
import sys
from engine import history

def validate(row,names,now):
    if set(row['factors'])!=set(names):
        raise ValueError('Keep the four factor names unchanged.')
    if not all(x['source'].strip().startswith('https://') and len(x['source'].strip())>8 for x in row['factors'].values()):
        raise ValueError('Each factor needs a source link.')
    history([row],now.date())
    stamp=datetime.fromisoformat(row['published_at'])
    if stamp.tzinfo is None or stamp>now or stamp.astimezone(timezone.utc).date().isoformat()!=row['date']:
        raise ValueError('Invalid UTC timestamp.')

if __name__=='__main__':
    path=Path(__file__).with_name('reviews.json')
    rows=json.loads(path.read_text())
    now=datetime.now(timezone.utc)
    names=rows[0]['factors']
    if len(sys.argv)==1:
        print(json.dumps(dict(basis='',factors={k:dict(score=None,note='',source='') for k in names}),indent=2))
    else:
        row=json.loads(Path(sys.argv[1]).read_text())
        row.update(date=now.date().isoformat(),published_at=now.isoformat())
        validate(row,names,now)
        rows.append(row)
        history(rows,now.date())
        temp=path.with_suffix('.tmp')
        temp.write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n')
        temp.replace(path)
        print('Local record added. Publish reviews.json with the same UTC date.')
