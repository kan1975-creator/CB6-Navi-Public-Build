# F20 index recovery
Fixed spec 5b8aaf4788a6d4025eec820f0ea951265db18f4f; baseline 676ce5b08226ff9910e1998ae4d0734cfe897332; audit 24fd17f5eb0c791bf28fe0f8a61fe5d3304e2a2e inherited.
Recovered original artifacts:
- 16312997258 geometry SHA256 5f7415505ef87c8a4c30593fae75c0b0ac81e72caf35a82974db782849e18999 (matches historical original).
- 16309474451 directed index and connections SHA256 e83ef55c0a9e8f3e8aa94f5b6fed71b6b1440312d68b78e819976ca0fc1cc84e.
- 16311325939 tariff SHA256 fca69c4597c1cd50fd18b371b965ef136d755a46b55e695bddec0827d2450b89.
- 16646336782 F07D SHA256 bd33ba2955e9ddee4e7c7424d04910e4fc546c44160362d5d70fc62752e030e7.
Read actual gzip tariff rows (ordinary,unknown,paid,free):
East 1697925,2897,2327,622; North 2581080,5829,2798,248; Sapporo 2459041,2659,9262,0; West 1446091,1997,6769,237. Total 8184137,13382,21156,1107 = 8219782. maps.json version 261101. Free rows have numeric rule IDs, not independently verified official membership. F07D.patch explicitly contains empty official key array, adds region identity, not actual certified keys. Therefore recovered complete road index is not complete official fare classification. F07R artifact 16648938173 and later F10 official 756 free/39 paid must be reconciled with saved R4 and official boundary SQLite before enabling. Do not classify unknown as free. No index regeneration, MWM download, APK, prior PASS retest, or product code modification. Next: recover saved F07R and latest official SQLite, audit conflict precedence, implement direct Joints constraint with fail-closed unknown, validate coverage and independent final path.
