p='src/aggregation/intermediate_agg_result.rs'; s=open(p).read(); a='                    data.missing_at(field_scale)?;\n'; assert s.count(a)==1; open(p,'w').write(s.replace(a,''))
p='src/aggregation/agg_data.rs'; s=open(p).read(); a='missing: stats_req.missing_at(scale)?,'; assert s.count(a)==1; open(p,'w').write(s.replace(a,'missing: stats_req.missing_at(scale).ok().flatten(),'))
