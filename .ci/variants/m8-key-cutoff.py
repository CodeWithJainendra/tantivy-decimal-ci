p='src/aggregation/bucket/term_agg/mod.rs'; s=open(p).read()
a='''                // time.
                if TermMap::SORTED_BY_KEY {'''
assert s.count(a)==1
s=s.replace(a,'''                // time.
                if term_req.decimal_scale.is_some() {
                    entries.sort_unstable_by_key(|b| std::cmp::Reverse(b.1.count));
                } else if TermMap::SORTED_BY_KEY {''')
open(p,'w').write(s)
