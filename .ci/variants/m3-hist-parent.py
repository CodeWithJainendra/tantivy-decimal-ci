import sys
def sub(p,a,b,n=1):
    s=open(p).read(); assert s.count(a)==n,(p,a,s.count(a)); open(p,'w').write(s.replace(a,b))
A='src/aggregation/'
sub(A+'bucket/histogram/decimal_histogram.rs','        let buckets = &mut self.parents[parent as usize];','        let _ = parent;\n        let buckets = &mut self.parents[0];')
