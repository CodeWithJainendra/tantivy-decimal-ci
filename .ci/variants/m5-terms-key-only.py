import sys
def sub(p,a,b,n=1):
    s=open(p).read(); assert s.count(a)==n,(p,a,s.count(a)); open(p,'w').write(s.replace(a,b))
A='src/aggregation/'
sub(A+'agg_data.rs','                    if missing.is_some() {\n                        return Err(crate::TantivyError::InvalidArgument(\n                            "decimal terms do','                    if missing.is_some() || req_internal.order.target != OrderTarget::Key {\n                        return Err(crate::TantivyError::InvalidArgument(\n                            "decimal terms do')
