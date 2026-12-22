# Wrong: refuses a fraction longer than 38 digits before trimming its trailing zeros.
p='src/schema/decimal.rs'; s=open(p).read()
a="        let fraction = fraction.trim_end_matches('0');\n"
assert s.count(a)==1
s=s.replace(a,"        if fraction.len() > 38 {\n            return Err(DecimalError::Inexact);\n        }\n"+a)
open(p,'w').write(s)
