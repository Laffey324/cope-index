"""Optional replication from the two EIA Excel workbooks."""
from pathlib import Path
import sys
import pandas as pd
import requests
from research import eia_sheet
from hedge import changes

if __name__=='__main__':
    series={}
    for col,key in [('Exposure','RBRTE'),('Hedge','RCLC1')]:
        if len(sys.argv)>1:
            raw=(Path(sys.argv[1])/(key+'.xls')).read_bytes()
        else:
            r=requests.get('https://www.eia.gov/dnav/pet/hist_xls/'+key+'d.xls',timeout=25)
            r.raise_for_status()
            raw=r.content
        series[col]=eia_sheet(raw,key)
    a=changes(pd.DataFrame(series).loc['2021':'2023'])
    if len(a)<600 or a.index.max()<pd.Timestamp('2023-12-27'):
        raise ValueError('Incomplete sample')
    a.to_csv('brent_wti_changes.csv',index_label='Date',float_format='%.2f')
