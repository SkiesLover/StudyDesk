"""Run with python -B test_empty.py. Isolates all local settings and files."""
import tempfile,os
from pathlib import Path
with tempfile.TemporaryDirectory() as tmp:
    os.environ['USERPROFILE']=tmp
    import library as l
    l.BASE=Path(tmp);l.DB=l.BASE/'index.sqlite';l.ROOT=l.BASE/'copies'
    import jobs,api,cleanup,management,organize,intelligence,bridge
    api.brain._CONFIG=l.BASE/'deepseek.json'
    jobs.start()
    try:
        r=bridge.dispatch('state',{'page':1})
        assert r['total']==0 and not r['status']['watch'] and not r['cleanup']['enabled'] and not r['settings']['share']
        assert l.ROOT.exists()
        print('clean setup ok',r['status'])
    finally:
        jobs.stop()
        if api._version:api._version.close()
