p='src/aggregation/bucket/multi_terms/mod.rs'; s=open(p).read()
for a,n in [('req_data.exact_metric_order',1),('orders_by_decimal_stats(sub_aggregation_req, agg_name)',2)]:
    assert s.count(a)==n,(a,s.count(a)); s=s.replace(a,'false')
s=s.replace('    order_by_exact_metric, orders_by_decimal_stats,','    order_by_exact_metric,').replace(', orders_by_decimal_stats','')
open(p,'w').write(s)
