import sys
def sub(p,a,b,n=1):
    s=open(p).read(); assert s.count(a)==n,(p,a,s.count(a)); open(p,'w').write(s.replace(a,b))
A='src/aggregation/'
sub(A+'bucket/histogram/decimal_histogram.rs','            grid: Some(Grid::new(self, scale)?),','            grid: Grid::new(self, scale).ok(),')
