"""10,000 reproducible fault-injection cycles of actual shared validation/startup functions.
OS labels model deployment scenarios, not execution of native installers."""
import sys,random,json,collections
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'PROGRAMA'))
from startup import ensure_server, classify, validate_install, VERSION, REQUIRED
rng=random.Random(3212026)
results={}
class Child:
    returncode=None
    def poll(self):return self.returncode

def startup(case):
    child=Child();calls=[];states=[];expected=None
    if case=='ready': states=['ready'];expected='reused'
    elif case=='foreign': states=['foreign'];expected='error'
    elif case=='old':states=['old'];expected='error'
    elif case=='late':states=['free']+['foreign']*rng.randrange(0,5)+['ready'];expected='started'
    elif case=='timeout':states=['free']+['foreign']*6;expected='error'
    elif case=='crash':states=['free','free'];child.returncode=rng.choice([1,2,3,127]);expected='error'
    elif case=='race':states=['free','old'];expected='error'
    else:states=['free'];expected='error'
    def probe():
        if not states:return 'foreign'
        st=states.pop(0)
        return classify({'versao':VERSION,'scan3d':False} if st=='ready' else {'versao':'3.2B','scan3d':False} if st=='old' else rng.choice([None,[],{},'bad']),st!='free')
    def spawn():
        calls.append(1)
        if case=='spawn_error':raise PermissionError('injected')
        return child
    try:out=ensure_server(probe,spawn,lambda _:None,attempts=6)
    except (RuntimeError,OSError):out='error'
    assert out==expected,(case,out,expected)
    assert len(calls)==(0 if case in ('ready','foreign','old') else 1)

def install(case):
    missing=rng.choice(REQUIRED) if case=='missing' else None
    version=(3,rng.randrange(6,10)) if case=='old_python' else (3,rng.randrange(10,16))
    calls=[]
    def exists(name):
        if case=='permission':raise PermissionError('injected path access')
        return name!=missing
    def core():
        calls.append('core')
        if case=='import_error':raise ImportError('injected missing core')
    def profiles():
        calls.append('profiles')
        if case=='disk':raise OSError('injected disk IO')
        return [] if case=='no_profiles' else ['printer']
    try:validate_install(version,exists,core,profiles);out='ok'
    except (RuntimeError,OSError,ImportError):out='error'
    assert out==('ok' if case=='valid' else 'error'),(case,out)
    if case in ('old_python','missing','permission'):assert not calls
    if case=='import_error':assert calls==['core']

cases1=['ready','foreign','old','late','timeout','crash','race','spawn_error']
cases2=['valid','missing','old_python','permission','import_error','disk','no_profiles']
for os_name,count in [('Windows',3334),('Linux',3333),('macOS',3333)]:
    counts=collections.Counter()
    for i in range(count):
        if i%2:case=rng.choice(cases2);install(case);counts['install:'+case]+=1
        else:case=rng.choice(cases1);startup(case);counts['startup:'+case]+=1
    results[os_name]={'cycles':count,'passed':sum(counts.values()),'cases':dict(counts)}
print(json.dumps({'seed':3212026,'total':10000,'mode':'fault injection on shared Python code; native OS installation not executed','results':results},indent=2))
