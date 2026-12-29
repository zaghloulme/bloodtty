#!/usr/bin/env python3
import argparse, json, os, signal, statistics, subprocess, tempfile, time, shutil
from pathlib import Path

def app_record(name, app_bundle, cli_rel, gui_rel):
    bundle = Path(app_bundle).expanduser()
    return {'cli': str(bundle / cli_rel), 'gui': str(bundle / gui_rel), 'app': str(bundle), 'version_cmd': ['--version']}

ap = argparse.ArgumentParser(description='Benchmark Bloodtty against major macOS terminals on the same host.')
ap.add_argument('--bloodtty', required=True, help='path to Bloodtty.app')
ap.add_argument('--ghostty', default='/Applications/Ghostty.app')
ap.add_argument('--alacritty', default='/Applications/Alacritty.app')
ap.add_argument('--kitty', default='/Applications/kitty.app')
ap.add_argument('--json', default='bench/terminals.json')
args = ap.parse_args()
apps = {
    'Bloodtty': app_record('Bloodtty', args.bloodtty, 'Contents/MacOS/bloodtty', 'Contents/MacOS/bloodtty-gui'),
    'Ghostty': app_record('Ghostty', args.ghostty, 'Contents/MacOS/ghostty', 'Contents/MacOS/ghostty'),
    'Alacritty': app_record('Alacritty', args.alacritty, 'Contents/MacOS/alacritty', 'Contents/MacOS/alacritty'),
}
if Path(args.kitty).exists():
    apps['kitty'] = app_record('kitty', args.kitty, 'Contents/MacOS/kitty', 'Contents/MacOS/kitty')


def iso_env(home):
    env={k:v for k,v in os.environ.items() if not k.startswith(('BLOODTTY_','XDG_','GHOSTTY_','ALACRITTY_','KITTY_'))}
    env['HOME']=home; env['XDG_CONFIG_HOME']=home+'/.config'; env['XDG_CACHE_HOME']=home+'/.cache'; env['XDG_STATE_HOME']=home+'/.local/state'
    return env

def pct(vals,p):
    s=sorted(vals); k=(len(s)-1)*p/100; f=int(k); c=min(f+1,len(s)-1); return s[f]+(s[c]-s[f])*(k-f)
def dist(vals): return {'n':len(vals),'p50':round(pct(vals,50),3),'p95':round(pct(vals,95),3),'mean':round(statistics.mean(vals),3),'min':round(min(vals),3),'max':round(max(vals),3)}

def measure_cli(app, n=30):
    home=tempfile.mkdtemp(prefix='btb-cli-'); env=iso_env(home)
    vals=[]
    for i in range(n):
        t0=time.perf_counter_ns()
        p=subprocess.run([app['cli']]+app['version_cmd'],stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,env=env)
        if p.returncode!=0: raise RuntimeError(f'cli failed {app}')
        vals.append((time.perf_counter_ns()-t0)/1e6)
    shutil.rmtree(home,ignore_errors=True)
    return dist(vals)

def make_runner(work,name,marker,delay=0.0):
    script=os.path.join(work,f'runner-{name}.sh')
    lines=['#!/bin/sh']
    if delay: lines.append(f'/bin/sleep {delay}')
    lines.append(f': > "{marker}"')
    lines.append('/bin/sleep 30')
    open(script,'w').write('\n'.join(lines)+'\n'); os.chmod(script,0o755); return script

def start_app(name,app,gui,work,script):
    home=tempfile.mkdtemp(prefix=f'btb-{name}-',dir=work)
    env=iso_env(home)
    if name=='Bloodtty':
        cfg=os.path.join(home,'config.blood'); open(cfg,'w').write('shell-integration = "detect"\nauto-update = "off"\n')
        argv=[gui,'--config',cfg,'--cols','80','--rows','24','--cmd',script]
    elif name=='Ghostty':
        cfg=os.path.join(home,'config'); open(cfg,'w').write(f'window-width = 80\nwindow-height = 24\ncommand = {script}\n')
        argv=[gui,f'--config-file={cfg}','--config-default-files=false']
    elif name=='Alacritty':
        cfg=os.path.join(home,'alacritty.toml'); open(cfg,'w').write('[window]\npadding = { x = 0, y = 0 }\n[terminal]\nshell = "/bin/sh"\n')
        argv=[gui,'--config-file',cfg,'-e',script]
    elif name=='kitty':
        cfg=os.path.join(home,'kitty.conf'); open(cfg,'w').write('font_size 12\n')
        argv=[gui,'--config',cfg,script]
    else: raise ValueError(name)
    return subprocess.Popen(argv,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,env=env,start_new_session=True)

def kill_tree(p, script):
    for fn in (lambda: os.killpg(p.pid,signal.SIGTERM),):
        try: fn()
        except Exception: pass
    try: p.wait(timeout=1.5)
    except Exception:
        try: os.killpg(p.pid,signal.SIGKILL)
        except Exception: pass
        try: p.wait(timeout=1.0)
        except Exception: pass
    subprocess.run(['pkill','-f',script],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)

def measure_gui(name,app,work,launch_runs=5,idle_runs=3):
    launch=[]; idle=[]
    for i in range(launch_runs):
        marker=os.path.join(work,f'm-{name}-launch-{i}')
        script=make_runner(work,f'{name}-launch-{i}',marker)
        t0=time.perf_counter_ns()
        p=start_app(name,app,app['gui'],work,script)
        deadline=t0+20_000_000_000; ok=False
        while time.perf_counter_ns()<deadline:
            if os.path.exists(marker): ok=True; break
            if p.poll() is not None: break
            time.sleep(0.004)
        ms=(time.perf_counter_ns()-t0)/1e6
        if not ok:
            err=None
            kill_tree(p,script)
            raise RuntimeError(f'launch failed {name} i={i} rc={p.poll()}')
        launch.append(ms)
        kill_tree(p,script)
        if os.path.exists(marker): os.remove(marker)
    for i in range(idle_runs):
        marker=os.path.join(work,f'm-{name}-idle-{i}')
        script=make_runner(work,f'{name}-idle-{i}',marker)
        p=start_app(name,app,app['gui'],work,script)
        t0=time.perf_counter()
        while not os.path.exists(marker) and time.perf_counter()-t0<15: time.sleep(0.01)
        if os.path.exists(marker):
            time.sleep(1.0)
            try:
                rss=int(subprocess.check_output(['ps','-o','rss=','-p',str(p.pid)]).strip())*1024
                idle.append(rss)
            except Exception as e: pass
        kill_tree(p,script)
        if os.path.exists(marker): os.remove(marker)
    return {'launch_to_marker_ms':dist(launch),'idle_rss_bytes_after_1s':dist(idle)}

def app_size(path):
    return int(subprocess.check_output(['du','-sk',path]).split()[0])*1024

work=tempfile.mkdtemp(prefix='btb-multi-')
out={'host':subprocess.check_output(['sysctl','-n','machdep.cpu.brand_string']).decode().strip(),
     'macos':subprocess.check_output(['sw_vers','-productVersion']).decode().strip(),
     'captured_at':time.strftime('%Y-%m-%d'), 'terminals':{}}
for name,app in apps.items():
    print('measuring',name,flush=True)
    rec={'version':subprocess.check_output([app['cli']]+app['version_cmd']).decode().strip().splitlines()[0],
         'cli_version_warm':measure_cli(app),'bundle_bytes':app_size(app['app'])}
    try: rec.update(measure_gui(name,app,work))
    except Exception as e: rec['gui_error']=str(e); print('gui error',name,e)
    out['terminals'][name]=rec
    print(name,rec,flush=True)
shutil.rmtree(work,ignore_errors=True)
Path(args.json).parent.mkdir(parents=True, exist_ok=True)
Path(args.json).write_text(json.dumps(out, indent=2) + '\n')
print('saved', args.json)
