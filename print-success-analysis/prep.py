import pandas as pd, numpy as np
import os
DATA=os.environ.get('DATA_DIR','data')
ASSET=os.path.join(DATA,'base_asset.csv'); PRINT=os.path.join(DATA,'base_print.csv')
def load():
    a=pd.read_csv(ASSET); p=pd.read_csv(PRINT)
    for c in ['start_timestamp','end_timestamp']:
        p[c]=pd.to_datetime(p[c].str.replace(' UTC',''),format='mixed')
    p['dur_h']=(p.end_timestamp-p.start_timestamp).dt.total_seconds()/3600
    p['outcome']=p.print_run_success.fillna('UNKNOWN')
    p['known']=p.outcome!='UNKNOWN'
    p['succ']=np.where(p.known,(p.outcome=='SUCCESS').astype(float),np.nan)
    p=p.sort_values(['asset_id','start_timestamp']).reset_index(drop=True)
    g=p.groupby('asset_id')
    p['prev_mat']=g.material_code.shift()
    p['mat_switch']=(p.prev_mat.notna())&(p.prev_mat!=p.material_code)
    p['prev_outcome']=g.outcome.shift()
    p['gap_h']=(p.start_timestamp-g.end_timestamp.shift()).dt.total_seconds()/3600
    p['seq']=g.cumcount()+1
    p['n_prints_asset']=g.asset_id.transform('size')
    p['week']=p.start_timestamp.dt.to_period('W-SUN').dt.start_time.dt.date
    p['matched']=p.asset_id.isin(a.asset_id)
    m=p.merge(a,on='asset_id',how='left')
    return a,p,m
