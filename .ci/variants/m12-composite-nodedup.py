# Wrong: counts a document once per occurrence even when a source is decimal.
p='src/aggregation/bucket/composite/collector.rs'; s=open(p).read()
a='has_decimal_source.then_some(&mut self.last_doc_by_bucket)'
assert s.count(a)==1; open(p,'w').write(s.replace(a,'None'))
