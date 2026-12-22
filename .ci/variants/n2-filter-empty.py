import sys
def sub(p,a,b,n=1):
    s=open(p).read(); assert s.count(a)==n,(p,a,s.count(a)); open(p,'w').write(s.replace(a,b))
A='src/aggregation/'
sub(A+'intermediate_agg_result.rs','                    *sub_aggregations = children(limit)?;\n                    if sub_aggregations','                    children(limit)?;\n                    if sub_aggregations')
