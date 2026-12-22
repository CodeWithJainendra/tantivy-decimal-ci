p='src/aggregation/intermediate_agg_result.rs'; s=open(p).read(); a='            return stats.sort_key(agg_property);'; assert s.count(a)==1
open(p,'w').write(s.replace(a,'            return if agg_property == "count" { stats.sort_key(agg_property) } else { Ok(None) };'))
