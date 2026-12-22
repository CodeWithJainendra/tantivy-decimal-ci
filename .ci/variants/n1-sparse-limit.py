import sys
def sub(p,a,b,n=1):
    s=open(p).read(); assert s.count(a)==n,(p,a,s.count(a)); open(p,'w').write(s.replace(a,b))
A='src/aggregation/'
sub(A+'bucket/histogram/decimal_histogram.rs','(Some((&first, _)), Some((&last, _))) if minimum == 0 =>','(Some((&first, _)), Some((&last, _))) =>')
