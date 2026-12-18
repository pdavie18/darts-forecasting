"""Marginal match count forecasts. No opponent joint law."""
import json,sys,math
from pathlib import Path
from datetime import date
import numpy as np,pandas as pd
from scipy.stats import poisson,nbinom
from scipy.special import logit
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent/'Stage1'))
from propensity import PropensityEngine,as_date
def race(bo):
    if type(bo) is not int or not 1<=bo<=99 or bo%2==0:raise ValueError('Requires odd best-of between 1 and 99')
    k=(bo+1)//2
    return 2*k*(1-math.comb(2*k,k)/4**k)
def nominal(legs,sets):
    return race(legs)*(race(sets) if sets else 1.)
def code(legs,sets):return f'{legs}/{sets}'
def base_exposure(model,legs,sets):
    family=model['sets' if sets else 'legs']
    ratio=model['schedules'].get(code(legs,sets),family['ratio'])
    length=nominal(legs,sets)*ratio
    return length*family['visits'],length*family['outside']
def design(vpl,own,opp):
    return np.stack([np.ones_like(vpl),(vpl-3.3)/.25,(own-95)/10,(opp-95)/10,abs(own-opp)/10],axis=-1)
def expected(model,legs,sets,features,exposure):
    x0,out=base_exposure(model,legs,sets)
    co=model['beta'][exposure]
    return float(x0*np.exp(features[:len(co)]@co)),out
def b0(co,raw,legs):
    if legs not in (11,13,15):raise ValueError('B0 supports BO11/13/15 leg play only')
    return np.exp(co['constant']+co['lograte']*logit(np.clip(raw,.0001,.9999))+co['semi']*(legs==13)+co['final']*(legs==15))
def law(mu,alpha=0.):
    return poisson(mu) if not alpha else nbinom(1/alpha,1/(1+alpha*mu))
def distribution(mu,alpha,thresholds,tolerance):
    rv=law(mu,alpha)
    end=max(int(rv.isf(tolerance)),max(thresholds))
    return dict(pmf=rv.pmf(np.arange(end+1)).tolist(),tail_above=end,tail_mass=float(rv.sf(end)),
                thresholds={str(k):{'over':float(rv.sf(k-1)),'under':float(rv.cdf(k-1))} for k in thresholds})
class MatchEngine:
    def __init__(self,root=ROOT):
        self.root=Path(root)
        self.model=json.loads((self.root/'models/count.json').read_text())
        self.prop=PropensityEngine(self.root)
        h=pd.read_parquet(self.root/'cache/exposure_history.parquet')
        def arr(g):
            a=g.sort_values('day')[['day','n','legs','pts']].to_numpy(dtype=float,copy=True).T
            a[1:]=a[1:].cumsum(axis=1)
            return a
        self.stats={k:arr(g) for k,g in h.groupby('player')}
        self.field=arr(h.groupby('day',as_index=False)[['n','legs','pts']].sum())
    def strength(self,player,cutoff):
        def get(a):
            if a is None:return (0,0,0)
            j=a[0].searchsorted(as_date(cutoff).toordinal())
            return a[1:,j-1] if j else (0,0,0)
        n,l,p=get(self.stats.get(player));N,L,P=get(self.field)
        return (n+50*N/L)/(l+50),(p+300*P/N)/(n+300)
    def forecast(self,players,forecast_date,competition,rules,information_cutoff=None,throw_first=None,
                 propensity='D',exposure=None,distribution_name=None,thresholds=None):
        """rules: format='legs' or 'sets', best_of_legs, best_of_sets for sets, optional decider."""
        if len(players)!=2 or players[0]==players[1] or (throw_first is not None and throw_first not in players):raise ValueError('Need two distinct IDs and a valid optional starter')
        if rules.get('format') not in ('legs','sets') or set(rules)-{'format','best_of_legs','best_of_sets','decider'}:raise ValueError('Unsupported rules')
        legs=rules['best_of_legs'];sets=rules.get('best_of_sets',0)
        if type(sets)!=int or (rules['format']=='sets')!=bool(sets):raise ValueError('Specify sets only for set play')
        nominal(legs,sets)
        model=self.model;cut=forecast_date if information_cutoff is None else information_cutoff
        exposure=model['selected'] if exposure is None else exposure
        dist=distribution_name or model['distribution']
        if dist not in model['laws'] or exposure not in model['beta']:raise ValueError('Unknown or unfitted model')
        ts=thresholds if thresholds is not None else model['thresholds']
        if not ts or any(type(k)!=int or not 1<=k<=200 for k in ts):raise ValueError('Thresholds must be integers from 1 to 200')
        v=[self.prop.forecast(pid,forecast_date,competition,cut,propensity) for pid in players]
        s=[self.strength(pid,cut) for pid in players]
        result=dict(version=model['version'],forecast_date=as_date(forecast_date).isoformat(),information_cutoff=as_date(cut).isoformat(),
                    competition=competition,rules=rules,throw_first=throw_first,starter_used=False,decider_policy='pooled historical extensions',
                    unseen_schedule=code(legs,sets) not in model['schedules'],exposure=exposure,distribution=dist,propensity=propensity,players=[])
        for j,r in enumerate(v):
            mean,out=expected(model,legs,sets,design(*s[j],s[1-j][1]),exposure)
            mu=r['probability']*mean+out
            result['players'].append(dict(player_id=players[j],probability=r['probability'],history_class=r['history_class'],
                expected_visits=mean,expected_outside=out,expected_count=mu,**distribution(mu,model['laws'][dist],ts,model['tolerance'])))
        return result

    def forecast_b0(self,players,forecast_date,competition,best_of_legs,information_cutoff=None,thresholds=None):
        """Frozen 2025 direct B0 formula, transported only to nominal BO11/13/15 leg play."""
        if len(players)!=2 or players[0]==players[1]:raise ValueError('Two distinct player IDs required')
        coef=json.loads((self.root/'models/B0.json').read_text())['2025']
        out=[]
        for pid in players:
            a=self.prop.forecast(pid,forecast_date,competition,information_cutoff,'PC180')
            mu=float(b0(coef,a['uncalibrated_history'],best_of_legs))
            out.append(dict(player_id=pid,raw_rate=a['uncalibrated_history'],expected_visits=None,expected_outside=None,
                            expected_count=mu,**distribution(mu,0,thresholds or self.model['thresholds'],self.model['tolerance'])))
        return dict(version='B0-2025',players=out,forecast_date=a['forecast_date'],information_cutoff=a['information_cutoff'])
