"""Two-level Boolean SOP minimization; standard-library Python 3.10+.
Usage: python logic_minimization.py --out results
Each cube is a tuple of characters 0, 1, or -. "-" means a free variable.
"""
import argparse, csv, functools, itertools, json, platform, random, statistics, time, os
from pathlib import Path

METHODS=("Canonical SOP","QM exact","QM greedy")
N_VALUES=(3,4,5,6)
DENSITIES=(0.25,0.50,0.75)
TRIALS=20
REPEATS=3
BASE_SEED=20261217

def minterm(x,n):
    return tuple(f"{x:0{n}b}")

def literals(cube):
    return sum(x!="-" for x in cube)

def covers(cube,x):
    return all(c=="-" or c==b for c,b in zip(cube,minterm(x,len(cube))))

def truth_mask(cubes,n):
    return sum(1<<x for x in range(1<<n) if any(covers(c,x) for c in cubes))

def prime_implicants(on,n):
    current={minterm(x,n) for x in on}
    primes=set()
    while current:
        combined=set()
        next_round=set()
        for cube in sorted(current):
            for i,c in enumerate(cube):
                if c!="0": continue
                other=cube[:i]+("1",)+cube[i+1:]
                if other in current:
                    combined.update((cube,other))
                    next_round.add(cube[:i]+("-",)+cube[i+1:])
        primes.update(current-combined)
        current=next_round
    return sorted(primes)

def create_chart(primes,on):
    # A mask records which ON minterms are covered by a prime.
    return [sum(1<<x for x in on if covers(p,x)) for p in primes]

def cover_cost(indices,primes):
    return (len(indices),sum(literals(primes[i]) for i in indices))

def essential_primes(masks,target):
    essential=set()
    while target:
        bit=target & -target
        choices=[i for i,m in enumerate(masks) if m & bit]
        if len(choices)==1: essential.add(choices[0])
        target ^= bit
    return sorted(essential)

def greedy_indices(primes,masks,target):
    selected=essential_primes(masks,target)
    for i in selected: target &= ~masks[i]
    while target:
        i=min(range(len(primes)),key=lambda i:(-(masks[i]&target).bit_count(),literals(primes[i]),i))
        assert masks[i]&target
        selected.append(i)
        target &= ~masks[i]
    # Delete any redundant selected prime in reverse selection order.
    def union(ids):
        z=0
        for i in ids: z|=masks[i]
        return z
    full=union(selected)
    for i in selected[::-1]:
        rest=[j for j in selected if j!=i]
        if union(rest)==full: selected=rest
    return tuple(sorted(selected))

def exact_indices(primes,masks,target):
    essentials=essential_primes(masks,target)
    for i in essentials: target &= ~masks[i]
    options={}
    for x in range(target.bit_length()):
        bit=1<<x
        if target & bit: options[bit]=tuple(i for i,m in enumerate(masks) if m&bit)
    @functools.lru_cache(None)
    def solve(u):
        if not u: return (0,0,())
        active=[bit for bit in options if u&bit]
        bit=min(active,key=lambda b:(len(options[b]),b))
        best=None
        for i in options[bit]:
            t,l,chosen=solve(u&~masks[i])
            candidate=(t+1,l+literals(primes[i]),tuple(sorted(chosen+(i,))))
            if best is None or candidate<best: best=candidate
        return best
    t,l,remaining=solve(target)
    return tuple(sorted(tuple(essentials)+remaining))

def canonical(on,n):
    return [minterm(x,n) for x in on]

def qmc(on,n,exact):
    primes=prime_implicants(on,n)
    masks=create_chart(primes,on)
    target=sum(1<<x for x in on)
    indices=(exact_indices if exact else greedy_indices)(primes,masks,target)
    return [primes[i] for i in indices]

def minimize(on,n,method):
    if method=="Canonical SOP": return canonical(on,n)
    return qmc(on,n,method=="QM exact")

def metrics(cubes):
    t=len(cubes); l=sum(map(literals,cubes))
    # Constants (empty SOP -> 0, all-free cube -> 1) use wires/ties.
    if not t or any(literals(c)==0 for c in cubes): return t,l,0
    inversions=len({i for c in cubes for i,v in enumerate(c) if v=="0"})
    and_gates=sum(literals(c)-1 for c in cubes)
    or_gates=t-1
    return t,l,and_gates+or_gates+inversions

def exhaustive_small():
    # Independent universe: enumerate ALL valid cubes, not generated primes.
    n=3
    universe=list(itertools.product("01-",repeat=n))
    masks=[truth_mask([c],n) for c in universe]
    for target in range(1<<(1<<n)):
        on=[x for x in range(1<<n) if target>>x&1]
        allowed=[i for i,m in enumerate(masks) if m and not (m&~target)]
        @functools.lru_cache(None)
        def oracle(u):
            if not u:return (0,0)
            bit=u&-u
            return min((t+1,l+literals(universe[i])) for i in allowed if masks[i]&bit
                       for t,l in [oracle(u&~masks[i])])
        sol=qmc(on,n,True)
        assert truth_mask(sol,n)==target
        assert metrics(sol)[:2]==oracle(target)
    return 256

def structured_cases():
    for n in N_VALUES:
        # Odd parity, any change of one bit switches output.
        yield n,"parity",[x for x in range(1<<n) if x.bit_count()%2]
        # OR of x1*x2 and complement(x1)*x3, ignoring extra variables.
        yield n,"two_cubes",[x for x in range(1<<n) if (x>>(n-1)&1 and x>>(n-2)&1) or (not(x>>(n-1)&1) and x>>(n-3)&1)]
        # Three-input majority, ignoring extra variables.
        yield n,"majority",[x for x in range(1<<n) if (x>>(n-3)).bit_count()>=2]

def experiment(out):
    out.mkdir(parents=True,exist_ok=True)
    verified=exhaustive_small()
    instances=[]
    for n in N_VALUES:
        for di,density in enumerate(DENSITIES):
            k=int(density*(1<<n))
            for trial in range(TRIALS):
                seed=BASE_SEED+n*10000+di*1000+trial
                on=sorted(random.Random(seed).sample(range(1<<n),k))
                instances.append((n,"random",density,trial,seed,on))
    for n,family,on in structured_cases():
        instances.append((n,family,len(on)/(1<<n),0,"",on))
    raw=[]
    for idx,(n,family,density,trial,seed,on) in enumerate(instances):
        target=sum(1<<x for x in on)
        pc=len(prime_implicants(on,n))
        results={}
        shift=idx%3
        for method in METHODS[shift:]+METHODS[:shift]:
            warm=minimize(on,n,method)
            ts=[]
            for _ in range(REPEATS):
                start=time.perf_counter_ns()
                result=minimize(on,n,method)
                ts.append((time.perf_counter_ns()-start)/1e6)
                assert warm==result
            assert truth_mask(result,n)==target
            t,l,g=metrics(result)
            results[method]=(t,l,g)
            raw.append(dict(n=n,family=family,density=density,trial=trial,seed=seed,on_count=len(on),
                on_set=" ".join(map(str,on)),prime_count=pc,method=method,terms=t,literals=l,gates=g,
                median_ms=statistics.median(ts),equivalence=True,cubes=" ".join("".join(c) for c in result)))
        assert results["QM exact"][:2]<=results["QM greedy"][:2]<=results["Canonical SOP"][:2]
    with (out/"trials.csv").open("w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(raw[0]));w.writeheader();w.writerows(raw)
    summaries=[]
    for n in N_VALUES:
      for density in DENSITIES:
        group=[r for r in raw if r['family']=="random" and r['n']==n and r['density']==density]
        baseline=[r for r in group if r['method']==METHODS[0]]
        base_g=statistics.mean(r['gates'] for r in baseline)
        for method in METHODS:
            rows=[r for r in group if r['method']==method]
            vals={key:statistics.mean(r[key] for r in rows) for key in ('terms','literals','gates','prime_count')}
            summaries.append(dict(n=n,density=density,method=method,trials=len(rows),**{f"mean_{k}":v for k,v in vals.items()},
                median_ms=statistics.median(r['median_ms'] for r in rows),
                gate_reduction_pct=100*(base_g-vals['gates'])/base_g,
                mean_term_reduction_pct=100*(statistics.mean(x['terms'] for x in baseline)-vals['terms'])/statistics.mean(x['terms'] for x in baseline)))
    with (out/"summary.csv").open("w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(summaries[0]));w.writeheader();w.writerows(summaries)
    cpu=platform.processor() or platform.machine()
    try: cpu=next(line.split(":",1)[1].strip() for line in Path("/proc/cpuinfo").read_text().splitlines() if line.startswith("model name"))
    except (OSError,StopIteration): pass
    memory="not recorded"
    try: memory=next(line.split(":",1)[1].strip() for line in Path("/proc/meminfo").read_text().splitlines() if line.startswith("MemTotal"))
    except (OSError,StopIteration): pass
    example_on=[0,1,2,5,6,7,8,9,10,14]
    primes=prime_implicants(example_on,4)
    meta=dict(python=platform.python_version(),os=platform.platform(),cpu=cpu,logical_cpus=os.cpu_count(),memory=memory,random_instances=240,structured_instances=12,exhaustive_3var_cases=verified,
              example=dict(on=example_on,primes=["".join(p) for p in primes],solutions={m:["".join(c) for c in minimize(example_on,4,m)] for m in METHODS}))
    (out/"environment.json").write_text(json.dumps(meta,indent=2))
    print("Verified",len(raw),"method-instance outputs; exhaustive 3-variable oracle:",verified)
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,default=Path("results"))
    experiment(p.parse_args().out)
