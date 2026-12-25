import sys, re, math, sqlite3, numpy as np, pandas as pd
g={}; exec(open('run.py').read().replace('print(f"\\n## {name}\\n{pd.read_sql(sql, db).to_string(index=False)}")','pass'),g); db=g['db']
q=lambda s:pd.read_sql(s,db)
print(q("""select count(*) n, sum(created_at like '%Z') utc, sum(city not in ('Mumbai','Bengaluru','Gurugram','Hyderabad')) badcity,
 sum(upper(is_test)='TRUE') test, sum(status='REFUNDED') refund_rows, sum(status='CANCELLED') cancelled from base""").T)
print(q("select status,count(*) from dedup group by 1"), q("select count(distinct order_id) from base"))
print('UTC rows whose night/day label flips', q("""select sum((cast(substr(created_at,12,2) as int)<4) <> (cast(substr(ts_ist,12,2) as int)<4)) from base where created_at like '%Z'"""))
f=q("select * from f"); e=q("select customer_id,experiment_group g from experiment"); c=pd.read_csv(f'{d}/customers.csv')
f['ts']=pd.to_datetime(f.ts_ist); f['week']=(f.ts-pd.Timestamp('2026-08-03')).dt.days//7+1
f['night']=f.period=='night'; f['margin']=f.net_rev-f.var_cost
key=f.city+f.week.astype(str)
nn=f[f.night].groupby(key[f.night]).size()
f['store_cost']=np.where(f.night&(f.since_launch==1), 4*7*2300/key.map(nn), 0)
f['band']=pd.cut(f.ts.dt.hour,[-1,3,11,17,23],labels=['00-04','04-12','12-18','18-24'])
p=f[f.since_launch==1]
for by in ['band','city']:
    x=p.groupby([by,'night'] if by=='city' else by,observed=True)[['gmv','discount','fee','net_rev','var_cost','store_cost']].mean(); x['cm']=x.net_rev-x.var_cost-x.store_cost; print(x.round(2))
x=p[p.night].groupby([p.ts.dt.hour,'city'])[['margin','store_cost']].mean(); print((x.margin-x.store_cost).unstack().round(1))
def test(a,b):
    d=a.mean()-b.mean(); se=math.sqrt(a.var()/len(a)+b.var()/len(b)); return f"free {a.mean():.4f} control {b.mean():.4f} diff {d:.4f} CI [{d-1.96*se:.4f},{d+1.96*se:.4f}] p={math.erfc(abs(d/se)/math.sqrt(2)):.2g}"
u=e.set_index('customer_id')
def add(name,s): u[name]=s.reindex(u.index).fillna(0)
for pre,m in [('pre',f.since_launch==0),('post',f.since_launch==1)]:
    for nm,mm in [('night',f.night),('day',~f.night),('all',f.night|True)]:
        t=f[m&mm].groupby('customer_id'); add(f'{pre}_{nm}_n',t.size()); add(f'{pre}_{nm}_gmv',t.gmv.sum()); add(f'{pre}_{nm}_m',t.margin.sum())
u['conv']=(u.post_night_n>0).astype(float)
u=u.join(c.set_index('customer_id'))
F,C=u[u.g=='free_delivery'],u[u.g=='control']; n=len(u)
z=(len(F)-n/2)/math.sqrt(n/4); print('SRM p',math.erfc(abs(z)/math.sqrt(2)))
print(pd.crosstab(u.city,u.g,normalize='columns').round(4))
for col in ['pre_all_n','pre_all_gmv','pre_all_m']: print(col,test(F[col],C[col]))
print('signup',test(*(pd.to_datetime(x.signup_date).map(pd.Timestamp.toordinal) for x in (F,C))))
for col in ['conv','post_night_n','post_day_n','post_all_n','post_night_m','post_all_m']: print(col,test(F[col],C[col]))
for nm in ['all_n','all_m','day_n']: print('DiD',nm,test(F['post_'+nm]-F['pre_'+nm],C['post_'+nm]-C['pre_'+nm]))
def ratio(x):
    r=x.post_night_gmv.sum()/x.post_night_n.sum(); res=x.post_night_gmv-r*x.post_night_n
    return r,res.var()/len(x)/x.post_night_n.mean()**2
(a,va),(b,vb)=ratio(F),ratio(C); d=a-b; se=math.sqrt(va+vb); print('night AOV',a,b,d,d-1.96*se,d+1.96*se,math.erfc(abs(d/se)/math.sqrt(2)))
w=p[p.night].merge(e,on='customer_id').groupby(['week','g']).size().unstack()/e.g.value_counts()
w['lift%']=(w.free_delivery/w.control-1)*100; print(w.round(4))
# bonus
u['night_user']=u.conv
print(u.groupby('night_user')[['pre_day_n','post_day_n']].mean())
wk=p[p.night].groupby(['city','week']).size().unstack(); print(wk, wk.iloc[:,-4:].mean(axis=1).round())
# dashboard data
out=f.merge(e,on='customer_id',how='left')
out['date']=out.ts.dt.date; out['hour']=out.ts.dt.hour
out[['customer_id','store_id','city','date','week','hour','g','gmv','refund','margin','store_cost','on_time']].round(2).to_csv('dashboard_data.csv.gz',index=False)
