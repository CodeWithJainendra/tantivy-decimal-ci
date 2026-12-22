import sys
def sub(p,a,b,n=1):
    s=open(p).read(); assert s.count(a)==n,(p,a,s.count(a)); open(p,'w').write(s.replace(a,b))
A='src/aggregation/'
sub(A+'bucket/composite/collector.rs','self.req_data.decimal_scales.iter().any(Option::is_some) {','self.req_data.decimal_scales.len() == 1 && self.req_data.decimal_scales[0].is_some() {')
