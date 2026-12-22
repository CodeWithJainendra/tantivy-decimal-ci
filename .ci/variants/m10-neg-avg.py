p='src/aggregation/metric/decimal_sum.rs'; s=open(p).read()
a='(true, true) => magnitude().reverse(),'
assert s.count(a)==1; open(p,'w').write(s.replace(a,'(true, true) => magnitude(),'))
