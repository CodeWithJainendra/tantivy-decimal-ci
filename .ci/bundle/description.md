If I store prices as floats, then 2 prices differing by only 1 cent may be considered equal. I would like this difference to be preserved through delete, merge and re-open operations, and when querying a distributed set of indexes.

I would like to be able to specify that a field has type Type::Decimal, via add_decimal_field(name, scale:u8, flags). I would write with add_decimal, read with as_decimal and query with from_field_decimal. When sorting an index on such a field, I would only want the first price in any document to count. A missing price would count as less than any price, including negative prices.

schema::Decimal::parse("1.200", 2) would return Ok(value), which would display as 1.20 and have unscaled() == 120i128. "1.201" would return Err. All literals, including cursors, intervals and offsets, are permitted to have additional zeroes after the decimal point and are never rounded, i.e. match `-?[0-9]+(\.[0-9]+)?`, up to 38 digits unscaled and with scales from 0 to 38 inclusive. Normalize negative zero. JSON decimals, aggregation parameters included, are strings displayed at scale.

I would expect an error if a typed value of inappropriate scale was supplied, with no part of the corresponding document written by FastFieldsWriter. Equality, IN and range (indexed and fast) queries would all be supported, with appropriate validation of upper and lower bounds and cursor values even on an empty index.

I want all prices including duplicates returned in original order via top_hits docvalue_fields and fast_fields().decimal(name) (Result<Column<i128>>). SortByErasedType and top_hits would use the first value, with missing values last regardless of direction.

I would expect to page over composite terms using cursors of the form `decimal:1.20` (exactly `null:` for missing_bucket). A document will appear at most once in each bucket (terms in numeric _key order, composite, decimal_range and decimal_histogram).

Overlapping and empty named ranges should be preserved in the order specified in the request. Each would have a unique non-empty string key with optional strictly increasing bounds [from,to).

I would expect histogram keys to be floored values at positive intervals from a signed offset, even if greater than 38 digits. Gaps would be filled up to the bucket limits (offset and min_doc_count default to 0).

I would expect decimal_stats to behave as stats at any level of nesting with an exact sum over all values and only the final mean rounded half-even at the scale of the field.
