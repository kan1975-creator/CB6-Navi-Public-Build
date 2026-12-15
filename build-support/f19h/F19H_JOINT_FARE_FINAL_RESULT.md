# F19H Joint料金判定不整合：実証・修正記録（2026-12-15）

- 基準製品：F19G Run 49488473129 / Artifact 16855990594 / 保存Commit 17a9b1238b2162e950dd1b297e6d9f61954a1295。
- F14保存zip 16752542197（既存ローカル原本）SHA-256 0c677b225b9e8b3ffb0e8db2248c6a7a1277cb02ba27a19c7591f6e285f7ba8b。
- index_graph.cpp 修正前 SHA-256 aba87a1c9139c0015ac94901908aa1f37b5e5ffd5e003c5fa29eaff5372648fd、修正後 a28a9a39b50a3e9f11ffc807289b2631829fcbcc4bce449a7e9c731ae50a516d。
- F10料金ヘッダー無変更 SHA-256 1cab0f39f2fedc6c5cd495688a447874d5cf5b949565ccd170529bd7b40f70c0。
- 保存済み Artifact 16484332471 f05f.tsv は地図版261101の5 Feature（3529, 3554, 3737, 3749, 3752）の motorway と hwtag-toll 属性、接続Joint ID、区間向きを保持。
- 接続Joint 950（3752:6 の終端、3749:0 の始端）を使用。F14の実 C++ メソッド本文を抽出し、保存属性を与えた最小テストダブルで新規検証。実際の道路から得た36方向キーについて、従来Joint候補拒否・修正後候補採用を両探索向きで再現。正式有料、無料特例無効、Motorway回避、Joint内部の未認定Tollが拒否される新規ケースも確認。実MWM経路探索や実機の試験ではない。
- 共通修正は GetSegmentCandidateForRoadPoint の候補追加と ReconstructJointSegment 全構成方向の Cb6SuitableForOptions 統一だけ。判定キー追加なし、探索方式変更なし。F19Gの警告修正・3経路実装は変更なし。
- 重要：F19Gの SetupAlgorithmMode は無料高速モード1をNoLeapsに固定。実ログ16:54:36からの無料候補探索もNoLeaps、16:54:59のJointsはMotorway回避ありの一般道路探索。したがってJointの不整合は実在するバグだが、留萌手前での退出の直接原因ではない。今回の修正で実機現象が解消したとは判定しない。
- 利用可能な空間候補CSVの実データは462+564=1026であり、以前の1044との差18件あり。正式F10 795方向キーと旧42方向キーへの完全一致0。56隣接候補は今回の1026件に含まれる。原属性第2値は1026件すべて0、原本全線の照合なしに正式無料認定しない。回収済みだが現Work環境にない大規模geometry/roads原本16312997258/16309474451は再取得禁止を維持したため全線連続性は未確定。
- 旧F19H Run 49498247177 は成功、Artifact 16859631756 の9,161,569 bytes とSHA-256 bb98aecd47b2e0c91e6e260a46870f2655955f751ebd458b18e9c9d9cc38153cをダウンロード実測一致。旧探索差分は今回使わない。統合Run 49499033063 はIC表示patchの16行目 corrupt patch でFAIL。探索変更禁止のため再実行なし。
- 共通修正Commit 734ef0f175ce38068c07ecf1d4855f338af1741b、ARM64 Workflow Commit c5f538f07b008ef248a330d1c5d378adde890450、Run 49505909515 / Job 152407893753。公開repo標準ubuntu-latest、変更翻訳単位だけ、既存F14 source artifactを再利用。

## Final ARM64 verification

- Run 49505909515 / Job 152407893753: completed, success (all steps PASS).
- Artifact 16862301600, 266206 bytes, downloaded SHA-256 `ca40c63462890e30fc9d34be7c8a286a6b170ca2fae2f6945da2a2eefcb6e03d` matches Actions metadata.
- `F19H_index_graph_arm64.o`: 1681624 bytes, SHA-256 `f3574b0e350209303ec43db49f624682a269bf4504875572bca12270863cf3cb`; ELF64 AArch64 REL, all three required symbols verified.
- Artifact source and patch byte-identical to the locally reviewed source and registered patch. Patch SHA-256 `536e8dc9792da3fa5841d586908d6b4435dd7fef3c86ecc310fe8fa3fbc63883`.
- Regression code commit `a84d77a0efc09265e2ba0cbab7ee8f17d74ef460`.
- ARM64 archive and source-level regression evidence additionally persisted in user's private saved-file storage; previous successful artifact persisted to private Drive with matching SHA-256. No public expansion of private files.
- PASS is limited to the Joint fare defect and changed translation unit. Device route root cause and full E62 fare-boundary continuity remain unproven. No exploratory changes, APK generation, map fetching, index regeneration, paid runner or repeat of prior tests.
