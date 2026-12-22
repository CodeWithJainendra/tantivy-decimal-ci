import sys
def sub(p,a,b,n=1):
    s=open(p).read(); assert s.count(a)==n,(p,a,s.count(a)); open(p,'w').write(s.replace(a,b))
A='src/aggregation/'
sub(A+'segment_agg_result.rs','    pub fn total_cmp(&self, other: &Self) -> Ordering {','''    pub fn lossy(self) -> Self {
        match self {
            Self::Decimal(sum) => Self::Float(sum.at_scale(0).parse().unwrap()),
            other => other,
        }
    }

    pub fn total_cmp(&self, other: &Self) -> Ordering {''')
sub(A+'segment_agg_result.rs','(Self::Decimal(left), Self::Decimal(right)) => left.cmp(right),','''(Self::Decimal(left), Self::Decimal(right)) => {
                let narrow = |sum: &DecimalSum| sum.at_scale(0).parse::<i128>().unwrap_or(i128::MAX);
                narrow(left).cmp(&narrow(right))
            }''')
