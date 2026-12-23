- Bundle v28i supersedes v28d-v28h. Hashes: description a8197e0e, Dockerfile 36835dcd, test.patch efc31951, solution.patch 0a22c302, task.json adef5546. Gold tree: /Users/shivam/olympus-work/tasks/tantivy-decimal/gold28 at 92318e8 (base 8909d72). Description unchanged since v28.
- This is a re-check after the last local NO-GOs. Re-run each earlier blocker on this bundle and show it FIXED or still open:
  - TQ SHIAA-150 (v1/tqsim/shiaa150/REPORT.md): A1, A2, B1-B6, nightly rustfmt. The test change is the TQ candidate edges-final4.rs (function renamed to empty_index_checks_range_bounds) plus nightly rustfmt of the test files. The empty-index interval/offset/missing checks are now "error or empty result".
  - SolQ SHIAA-151 (v1/solqsim/JUDGE.md): B1 speed and B2 array decimal values.
- Solution changes since v28d (only three files): IntermediateKey::Decimal and TermOrderKey::Decimal hold Box<Decimal> (both 24 B again, pinned by unit test decimal_keys_keep_ordinary_keys_small); CompositeIntermediateKey is unchanged from v28d (boxing it measured slower on string composite size 100); segment_writer validates every element of an array decimal value (FAST|STORED array now indexes; an INDEXED decimal field refuses an array value like base refuses one for an INDEXED u64 field, "Expected a U64", checked on base).
- Lead's speed data (H200 /dev/shm/tantivy-v28, harness v1/solqsim/repro/solq_perf4.rs + v1/solq-v28/repro/solq_perf.rs, alternating rounds): perf6.out (base / v28d / this tree, 6 rounds): seg4_terms_u64_1000 v28d 1.23-1.30 -> 0.99-1.06; all other 13 cases within +-5% of base. perf7.out (composite string size 100, 8 rounds, paired median): v28d 1.02, this tree 1.03; the two halves alone 1.05 and 1.07, i.e. layout noise, not additive. Verify on your own measurement if you doubt it.
- Lead's H200 checks on this hash: m4/ (17 wrong variants; m2-hist-empty passing is expected since that check was relaxed), lib suite, clippy, gate/out/ (offline Docker, root x3 and uid 1000).
- Scope. Solution Quality: re-run the two prior blockers, review the three changed files (intermediate_agg_result.rs, term_agg/mod.rs, segment_writer.rs; `git -C gold28 diff aaf86ab 92318e8 -- src`), and take your own speed measurement of terms and composite; everything else is byte-identical to v28d, which your SHIAA-151 round already covered (v1/solqsim). Test Quality: full method (the tests changed), using the lead's data above instead of rebuilding what is already measured. VT/VS/VF: full method.
- H200 /dev/shm now has about 12 GB free; several checkers run at once, so keep CARGO_BUILD_JOBS at 4.

## Round v28j (this run supersedes v28i)

Hashes: description a8197e0e, Dockerfile 36835dcd, test.patch d0164964, solution.patch 302fd34d, task.json adef5546.

Changes since v28i, all in response to the previous CI round:
- Solution Quality (v28i NO-GO): `CompositeBucketCollector` had grown from 8 to 12 bytes through `last_doc`, slowing plain
  composite requests (+2-3 %, +8-9 % at size 1000 in one layout). v28j restores `{count, bucket_id}` (8 B, pinned by
  unit test `composite_buckets_stay_small` in composite/collector.rs). The once-per-document de-duplication for
  decimal sources now lives in `SegmentCompositeCollector::last_doc_by_bucket: Vec<DocId>` indexed by bucket id,
  passed as `Option<&mut Vec<DocId>>` only when a source is decimal, and counted in memory consumption.
  Re-check: plain composite (string/u64, sizes 10/100/1000) and terms with avg/max sub-aggregations against base.
- Test Quality (v28i NO-GO): B1 negative `s.avg` ordering cell added (reports.rs, asc/desc, single/split/distributed);
  A1 `missing:"junk"` on an index with no segment may now be rejected or accepted lazily (edges.rs); B2 a literal
  `-1.10` followed by 60 zeros parses at scale 2 (main.rs). test.sh digests updated.
- New wrong variants in $W/variants: m10-neg-avg, m11-long-zeros, m12-composite-nodedup. CI: all 20 wrong/good
  variants behave as expected (17 wrong caught; good and m2-hist-empty pass), Docker sol/nosol uid 0/1000 green,
  lib suite + clippy + nightly fmt green.
- Scope: Solution Quality may limit itself to the composite change plus its own perf re-measurement and a re-check of
  the v28i findings; Test Quality runs its full procedure.

## Round v28k (supersedes v28j; tests identical to v28j)

solution.patch da1c0e6e (other four files as v28j). The composite de-duplication is now chosen once per `collect`
call through a `SeenDocs` type parameter of `CompositeKeyVisitor`: requests with no decimal source use
`CountEveryOccurrence` (always true, inlined), so their per-key path has no extra branch or argument; decimal
requests use the side vector of v28j. H200 perf (GitHub SolQ harness, layouts A/B, 8 alternating rounds vs base):
composite size 10/100/1000 and string+u64 within 0.98-1.05; v28i was 1.09-1.11 on sizes 10/100.

## Round v28l (supersedes v28k; tests identical)

solution.patch changes only in src/indexer/segment_writer.rs: `validate_decimal_values` now skips a null value
(alone or as an array element), as base does for a u64 FAST/STORED field. A Paperclip Solution Quality round had
found `OwnedValue::Null` refused at commit on FAST/STORED decimal fields. INDEXED decimal fields still refuse null and
arrays exactly as base's INDEXED u64 field does ("Expected a U64"). H200: 50/50 task tests, 9/9 numeric_fields,
lib 1363 pass / 8 ignored. Composite perf unchanged from v28k (control 0.99-1.02; v28k 1.02-1.05).
Scope for Solution Quality: the v28k composite change and its perf against base, the null change, and the earlier
findings listed above.

## Round v28m (supersedes v28l; this is the bundle to review)

Hashes: description a8197e0e, Dockerfile 36835dcd, test.patch df48c3e1 (144334 B), solution.patch ee72ded0, task.json adef5546.

- Solution: v28l plus one change in src/indexer/segment_writer.rs. A Paperclip Test Quality round found that a
  correct-scale array on an INDEXED decimal field passed the preflight, was refused by the inverted index after an
  earlier field had recorded its fieldnorm, and the next document on a SingleSegmentIndexWriter panicked ("Cannot
  register a given fieldnorm twice"). The preflight now refuses such an array with the inverted index's own message
  ("Expected a Decimal for field ..."), before any writer sees the document; the next document indexes normally.
  Base's INDEXED u64 field refuses the same array with "Expected a U64".
- Tests: a Paperclip Test Quality round on v28i found coverage gaps (cursor and range-bound syntax such as
  `decimal:+2` / `.5`, `Searcher::space_usage()` with a decimal fast field, decimal_range bucket bounds as strings at
  the field scale, a typed array with one wrong-scale element, scale-38 composite cursors, merged `_key` pruning,
  multi_terms cut, parent-made buckets, repeated values in another composite source, scale above 38, equal bands).
  Its candidate edits of edges.rs, main.rs and facets.rs are applied on top of the v28j cells, formatted with
  nightly rustfmt; test.sh digests updated. H200: gold 50/50 three times, lib 1363 pass, cargo +nightly fmt --all
  clean, clippy clean.
- Full Test Quality procedure; Solution Quality scope: composite (v28k), null (v28l), indexed arrays (v28m), perf.

## Round v28n (supersedes v28m; this is the bundle to review)

Changes since v28m, from the v28m CI round:
- Solution (SolQ B1): `validate_decimal_values` also refuses `null` (alone or inside an array) on an INDEXED decimal
  field with "Expected a Decimal for field ...", before any writer; the next document on a SingleSegmentIndexWriter
  indexes normally (checked for INDEXED|FAST|STORED and INDEXED|STORED). On FAST/STORED-only fields null is still
  accepted and adds nothing, as base's u64 field.
- Tests (TQ F1, F2): QueryParser rejects `price:+4`, `post:.5`, `price:1.`, `price: IN [+1 2]`, `column:[.5 TO *]`,
  `post:[0 TO 1.]`; a decimal_range band `{"from":"2.50","to":"10"}` counts 2. test.sh digests updated.
- Left as residual risk from the v28m round: TQ F3/F4 relaxations (skeptics split, low risk); SolQ P1 terms by avg
  with a max beside it at +4-5 % in one build (layout-dependent, other terms rows flat, control 1.00).
- Scope: Test Quality full; Solution Quality limited to the segment_writer change and a re-check of its v28m items.

## Round v28o (supersedes v28n; this is the bundle to review)

- solution.patch is byte-identical to v28n (c1d899ea). Solution Quality returned GO on v28n.
- test.patch 66aa25cc: the Test Quality v28n candidate edit (`candidate-tests.diff`) applied unchanged, covering F1 (one document in two overlapping parents with range/histogram/composite children), F2 (histogram mid-chain under range with stats), F3 (empty-band stats on a field of another scale), F5 (FilterCollector and Option on an empty index), F6 (refused document on SingleSegmentIndexWriter), F7 (schema JSON with scale 39). test.sh digests for edges.rs and main.rs updated.
- Gold 50/50 three times on x86_64; nightly fmt clean.
- F4 was dropped on purpose (base ignores mismatched cursor types). The two optional Direction A soft spots (main.rs empty-index TermQuery, duplicate ip_addr check) are left unchanged.
- Please re-check that the six gaps are closed and look for anything outside the five angles of the last round.

## Round v28p (supersedes v28o; this is the bundle to review)

- solution.patch still byte-identical to v28n (c1d899ea); Solution Quality GO on it.
- The Test Quality v28o candidate edit applied unchanged (edges.rs, main.rs, reports.rs; test.sh digests updated). It covers S-A1 (decode-time refusal accepted), A1 (ip_addr pin removed), B1-1, S-B1, EMPTYCHILD, R2-1, LZ, B2-1, EMPTY-ORDER, COERCE, B2-2. TIE left out on purpose (base behaviour, skeptics split).
- Gold 50/50 three times on x86_64, nightly fmt clean, all test.sh digests verified.
- Please confirm the twelve v28o items are closed, re-check the new assertions for fairness against the description, and rank anything new by paid risk. Rounds have been finding only low or low-medium items in rarely used APIs; say plainly whether a paid run would likely fail on what remains.

## Round v28q (supersedes v28p)

- Test Quality v28p candidate edit applied unchanged (COERCE cell removed, trailing-zero literals in every entry point, empty-price ordering in both directions). solution.patch unchanged (c1d899ea).

## Round v28r (supersedes v28q)

- Two base-mode cells added to tests/numeric_fields_2d442d.rs: top_hits on a u64 field ranks the missing document first in both directions; merging a desc-sorted u64 index keeps descending order with missing values last. Both pass on base and gold. Solution unchanged.

## Round v28s (supersedes v28r)

- tests/numeric_fields_2d442d.rs (base mode) now has 18 cells: existing terms/multi_terms/nested ordering by avg/stats/sum/max in both directions, histogram/range/composite buckets and paging, top_hits order, erased sorts, numeric and JSON queries, fast values after merge, asc/desc sorted-index merges. Unmerged, merged and distributed results compared. All pass on base and gold. Solution unchanged.

## Round v28t (supersedes v28s)

- Base-mode cell: top_hits docvalue_fields for string, i64, f64, date, bool and ip fast fields. Solution unchanged.
