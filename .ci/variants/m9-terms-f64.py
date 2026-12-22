for p,subs in [('src/aggregation/bucket/term_agg/mod.rs',[('term_req.exact_metric_order',1)]),('src/aggregation/intermediate_agg_result.rs',[('orders_by_decimal_stats(sub_aggregation_req, agg_name)',2)])]:
    s=open(p).read()
    for a,n in subs:
        assert s.count(a)==n,(p,a,s.count(a)); s=s.replace(a,'false')
    open(p,'w').write(s)
