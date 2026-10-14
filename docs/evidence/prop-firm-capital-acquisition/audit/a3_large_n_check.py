"""A3 follow-up: engine (unmodified pcae) vs independent simulator at 100,000 paths, fresh seeds. Run from the parent dir."""
import random
import sys

sys.path.insert(0,'.'); sys.path.insert(0,'audit')
from indep_sim import Leg, Trades, ftmo, run_path
from indep_sim import summarise as S
from pcae import experiments as X
from pcae.engine import simulate, summarise
from pcae.products import all_products

prods={p.id:p for p in all_products()[0]}
tm=X.synthetic_models()['Z0c_zero_alpha_wide_cost']
for pid,(k,s) in (('FTMO-1STEP-GBP-10K',('one_step',10)),('FTMO-INSTANT-GBP-4K',('instant',4))):
    p=prods[pid]
    for seed in (11,12):
        r=summarise(simulate(X.scenario(p,tm,X.k_risk(p,8),n=100000,max_purchases=1,budget_gbp=5000,seed=seed)))
        print('ENGINE',pid,seed,round(r['net']['mean'],1),round(r['net']['se'],1),round(r['p_first_payout']['p'],4),round(r['p_eval_pass_per_attempt'] or 0,4) if 'p_eval_pass_per_attempt' in r else '')
    rows=[run_path([Leg(ftmo(k,s),5000,max_purchases=1)],Trades('binary',p=0.5,cost=0.025),random.Random(5_000_000+i)) for i in range(100000)]
    z=S(rows); print('INDEP',pid,round(z['net_mean'],1),round(z['net_se'],1),round(z['p_first_payout'],4))
