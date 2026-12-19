import os, resource, shutil, subprocess, sys, tempfile, time, json, platform

def cpu():
    r = resource.getrusage(resource.RUSAGE_CHILDREN)
    return r.ru_utime + r.ru_stime

def run_set(bot, files, check):
    tot_cpu = 0.0; tot_wall = 0.0; ok = True
    for inp, exp in files:
        d = tempfile.mkdtemp(); i = os.path.join(d, 'in'); o = os.path.join(d, 'out')
        os.makedirs(i); os.makedirs(o)
        name = os.path.basename(inp)
        shutil.copy(inp, os.path.join(i, name))
        env = {**os.environ, 'MAKEFUN_INPUT_DIR': i, 'MAKEFUN_OUTPUT_DIR': o}
        c0 = cpu(); t0 = time.perf_counter()
        p = subprocess.run([sys.executable, '-P', '-s', bot], env=env,
                           stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        tot_wall += time.perf_counter() - t0; tot_cpu += cpu() - c0
        if check:
            out = os.path.join(o, name[:-3] + '.out')
            got = open(out, 'rb').read() if os.path.exists(out) else b''
            if got != open(exp, 'rb').read() or p.returncode != 0 or p.stdout or p.stderr:
                ok = False; print('MISMATCH', name, p.returncode, p.stdout[:200], p.stderr[:200])
        shutil.rmtree(d, ignore_errors=True)
    return tot_cpu * 1000, tot_wall * 1000, ok

def trimmed(xs):
    s = sorted(xs); return sum(s[1:-1]) / (len(s) - 2)

print('python', platform.python_version(), platform.machine())
open('/tmp/null.py', 'w').write('pass\n')
result = {}
for label in ['dev', 'final64']:
    files = sorted((f'testdata/{label}/{f}', f'testdata/{label}/{f[:-3]}.out')
                   for f in os.listdir(f'testdata/{label}') if f.endswith('.in'))
    print(label, len(files), 'files')
    run_set('main.py', files, True)  # warmup + correctness
    rounds = []
    for r in range(5):
        sc, sw, ok = run_set('main.py', files, r == 0)
        nc, nw, _ = run_set('/tmp/null.py', files, False)
        rounds.append({'round': r + 1, 'solver_cpu_ms': round(sc, 3), 'null_cpu_ms': round(nc, 3),
                       'net_cpu_ms': round(sc - nc, 3), 'solver_wall_ms': round(sw, 3),
                       'null_wall_ms': round(nw, 3), 'net_wall_ms': round(sw - nw, 3), 'exact': ok})
        print(label, rounds[-1])
    result[label] = {'rounds': rounds,
                     'trimmed_net_cpu_ms': round(trimmed([x['net_cpu_ms'] for x in rounds]), 3),
                     'trimmed_solver_cpu_ms': round(trimmed([x['solver_cpu_ms'] for x in rounds]), 3),
                     'trimmed_null_cpu_ms': round(trimmed([x['null_cpu_ms'] for x in rounds]), 3)}
print('RESULT_JSON', json.dumps(result))
