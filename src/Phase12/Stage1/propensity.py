"""Pre-date per-visit maximum probabilities. No exposure or match state inputs."""
from __future__ import annotations
import json
from datetime import date,datetime
from functools import lru_cache
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.special import expit,logit

ROOT=Path(__file__).resolve().parent
PC='Players Championship'

def as_date(value):
    if isinstance(value,datetime):
        if value.tzinfo is not None or value.time()!=datetime.min.time():
            raise ValueError('Use a calendar date without timezone or time')
        return value.date()
    if isinstance(value,date):return value
    return date.fromisoformat(value)

def cumulative(frame,keys):
    rows=frame.groupby([*keys,'day'],as_index=False)[['n','hits']].sum()
    if not keys: return {None:rows.to_numpy(dtype=np.int64,copy=True).T}
    return {k:g[['day','n','hits']].to_numpy(dtype=np.int64,copy=True).T for k,g in rows.groupby(keys if len(keys)>1 else keys[0])}

class PropensityEngine:
    """Load a versioned, local snapshot once. Forecast is deterministic and date-only."""
    def __init__(self,root=ROOT):
        root=Path(root)
        self.model=json.loads((root/'models/specifications.json').read_text())
        df=pd.read_parquet(root/'cache/daily.parquet')
        self.totals={}
        self.players={}
        for source,data in [('Expanded',df),('PC',df[df.competition==PC])]:
            self.totals[source]=cumulative(data,[])[None]
            rows=data.groupby(['player','day'],as_index=False)[['n','hits','matches','non180_points']].sum()
            self.players[source]={k:g[['day','n','hits','matches','non180_points']].to_numpy(dtype=np.int64,copy=True).T for k,g in rows.groupby('player')}
        self.context=cumulative(df,['competition'])
        self.own=cumulative(df,['player','competition'])
        for a in [*self.totals.values(),*self.context.values(),*self.own.values()]:
            a[1:]=a[1:].cumsum(axis=1)
        self._history=lru_cache(maxsize=8192)(self._history)

    @staticmethod
    def _counts(a,cut):
        if a is None:return 0,0
        j=a[0].searchsorted(cut)
        return tuple(map(int,a[1:,j-1])) if j else (0,0)

    def _history(self,player,year,cut,method):
        source='PC' if method=='PC180' else 'Expanded'
        total,hits=self._counts(self.totals[source],cut)
        if not total:raise ValueError('No earlier field data')
        a=self.players[source].get(player)
        if a is None:a=np.empty((5,0),dtype=np.int64)
        day,n,y,m,points=a[:,:a[0].searchsorted(cut)]
        count=int(n.sum())
        jan=[day.searchsorted(date(year-j,1,1).toordinal()) for j in (2,1,0)]
        prev=n[jan[0]:jan[1]].sum();last=n[jan[1]:jan[2]].sum()
        established=prev>0 and last>0 and prev+last>=500
        status='Established' if established else ('Sparse' if count else 'New')
        rate=None;ess=0.;volume=matches=0;recent=mean_gap=None
        if count:
            if method=='M25':age=(m.sum()-m.cumsum())/25
            elif method=='H3':age=(day[-1]-day)/540+(count-n.cumsum())/1312.5
            else:age=(day[-1]-day)/180
            w=np.exp2(-age);den=w@n
            rate=float((w@y)/den);ess=float(den**2/((w*w)@n))
            if m.sum()>=10:
                k=len(m)-1-m[::-1].cumsum().searchsorted(10)
                volume=int(n[k:].sum());matches=int(m[k:].sum())
                other=n-y
                if volume:recent=float(y[k:].sum()/volume)
                if other[:k].sum()>=100 and other[k:].sum()>0:
                    mean_gap=float(points[k:].sum()/other[k:].sum()-(w[:k]@points[:k])/(w[:k]@other[:k]))
        return dict(history_class=status,historical_visits=count,historical_matches=int(m.sum()),
                    historical_maxima=int(y.sum()),effective_visits=ess,individual_rate=rate,
                    recent_visits=volume,recent_matches=matches,recent_rate=recent,
                    non180_mean_deviation=mean_gap,field_rate=hits/total,source=source,
                    last_observation=date.fromordinal(int(day[-1])).isoformat() if len(day) else None)

    def forecast(self,player_id:str,forecast_date,competition:str|None,information_cutoff=None,specification='C')->dict:
        """Use dates strictly before information_cutoff (default forecast_date)."""
        if not isinstance(player_id,str) or not player_id.strip():raise ValueError('Canonical player ID required')
        if competition is not None and not isinstance(competition,str):raise TypeError('Expected a competition name')
        target=as_date(forecast_date)
        cutoff=target if information_cutoff is None else as_date(information_cutoff)
        if cutoff>target:raise ValueError('Cutoff cannot exceed forecast date')
        if cutoff<date.fromisoformat(self.model['available_from']):raise ValueError('Cutoff predates fitted model availability')
        key=self.model['aliases'].get(specification,specification)
        if key not in self.model['specs']:raise ValueError('Unknown specification')
        spec=self.model['specs'][key];cut=cutoff.toordinal()
        h=self._history(player_id,target.year,cut,spec['history'])
        est=h['history_class']=='Established'
        prior=h['field_rate'];origin='field';peers=None
        if spec['prior']=='P1':
            n,y=self._counts(self.context.get(competition),cut)
            u,v=self._counts(self.own.get((player_id,competition)),cut)
            peers=n-u
            if peers>=500:prior=(y-v)/peers;origin='competition'
            else:origin='field fallback'
        strength=0 if est else spec['strength']
        weight=strength/(h['effective_visits']+strength)
        raw=(1-weight)*(h['individual_rate'] or 0.)+weight*prior
        intercept,slope=spec['established' if est else 'sparse']
        offset=intercept+slope*logit(min(.9999,max(.0001,raw)))
        base=float(expit(offset))
        first=spec.get('maximum',0)*((h['recent_rate']-base)/.03 if h['recent_rate'] is not None else 0.)
        second=spec.get('mean',0)*(h['non180_mean_deviation'] or 0.)/5
        mid=float(expit(offset+first));prob=float(expit(offset+first+second))
        return dict(**h,player_id=player_id,forecast_date=target.isoformat(),competition=competition,
                    information_cutoff=cutoff.isoformat(),specification=specification,model_version=self.model['version'],
                    population_prior=prior,prior_source=origin,peer_visits=peers,prior_strength=strength,prior_weight=weight,
                    uncalibrated_history=raw,historical_probability=base,recent_adjustment=mid-base,
                    complementary_adjustment=prob-mid,recent_log_odds=first,complementary_log_odds=second,
                    probability=prob)
