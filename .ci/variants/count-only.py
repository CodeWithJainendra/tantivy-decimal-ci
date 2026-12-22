p='src/aggregation/metric/decimal_stats.rs'; s=open(p).read(); a='"count" => return Ok(Some(MetricSortKey::Float(self.count as f64))),'; assert s.count(a)==2
open(p,'w').write(s.replace(a,a+'\n            _ if property != "count" => return Err(unknown_property(property)),'))
