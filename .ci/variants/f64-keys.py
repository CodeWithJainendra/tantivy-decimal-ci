p='src/aggregation/metric/decimal_sum.rs'; s=open(p).read(); i=s.index('        // A small negative mean can round'); j=s.index('impl PartialOrd for DecimalSum')
s=s[:i]+'        let f = |s: &Self| s.magnitude.iter().fold(0f64, |a, &l| a * 1e19 + l as f64) * if s.negative { -1.0 } else { 1.0 };\n        f(self).total_cmp(&f(other))\n    }\n}\n\n'+s[j:]
open(p,'w').write(s)
