# CB6 F19N / F19N2
Base 85a953bc458207ccb1d33b8e324a84f133f24e0a. Apply F19N.patch a8192be52fa723d0948b2def32dcbf9c8164d330 then F19N2.patch 7ef7044afeb6b4d170f4d3aa7f01b64538a564b1 after F19M.
Run 49951938349 (6645c6d8d1d0a2cfe976bac10083bc6203846e35) success, ARM64 17070386208, host 17070812563.
Run 49953999961 (20706edaaecf301c9ca8d8be10e18acdd7aa84bb) success, ARM64 17070073554, host 17071950373.
ARM64 archive SHA256 67ffa55d41380bbf2b254f9ed9e7de9811d5d3cd7730748fb6d661b298e7c092. AArch64 REL index_router only, object SHA256 7f0afe6c156c0170a608c92ecffe8fe138afee0d1a39daa1cc62995e7cf4a3c0. Host archive SHA256 610710d2d54decd11e9ee287ebb8f924a84b5e42625e0f9df8f24d3b6f02fde1.

## 実装と制約
認定区間を通る本線の候補を接続先ごとの所要時間で順位付け。一般道接続を探索単位で最大8192区間再利用。初期の時間見積もりはネイティブ探索の推定値と直行ETAを使う。詳細評価では通行履歴・料金検査を維持。入口退出ペアのA*は最大12回。単点は8件以内。候補フェーズの期限は15秒のままで個別A*の厳密な打ち切りではない。
初版の長距離4件で処理時間が増加。F19N2は採用可能経路が存在しペア結合も完了した場合に限り、後半の単点候補を、経由直線距離の合計が採用経路長の2倍以下の範囲に絞った。経験的な絞り込みであり全候補の最適性は保証しない。

## 測定
保存済み4地域MWM 261101。新規6ケース、ホスト診断プロセス1コア固定、各1回。wall_sは起動、地図登録、診断出力を含む。実車・実機の測定ではない。旧版はF19M。短距離2件はF19Nの結果を継承。F19N2は遅くなった長距離4件のみ測定。各主経路の実道路方向列・距離・ETAは旧版と一致、逆方向重複0件。長距離で5組試行、4組結合、最終採用は履歴検査・全行程評価後。候補の全組合せを検証したものではない。

CB6_F19N2_EVIDENCE.zip 27203351 bytes SHA256 596729ecbfa353f275964f7b94e7be1cfd9c43f43e6d97cb79ab7ef4a49bf26e

```csv
case,source,status,wall_s,cpu_s,peak_KiB,metres,eta_s,primary_reverse,directed_path_equal,junctions,pair_detail
west,M,0,4.474,4.468,192576,34807.5324787,2261.06462229,0,True,7,
west,N,0,5.246,5.057,164524,34807.5324787,2261.06462229,0,True,7,F19N pairs attempts calls hits complete 242 5 12 2 4
west,N2,0,1.299,1.234,75016,34807.5324787,2261.06462229,0,True,7,F19N pairs attempts calls hits complete 242 5 12 2 4
east,M,0,2.455,2.452,185056,34884.9908738,2248.64512388,0,True,3,
east,N,0,2.842,2.836,167908,34884.9908738,2248.64512388,0,True,3,F19N pairs attempts calls hits complete 234 5 12 1 4
east,N2,0,0.762,0.761,73352,34884.9908738,2248.64512388,0,True,3,F19N pairs attempts calls hits complete 234 5 12 1 4
local,M,0,0.801,0.8,97100,3464.21364228,386.061624641,0,True,,
local,N,0,0.359,0.357,49208,3464.21364228,386.061624641,0,True,,F19N pairs attempts calls hits complete 4 4 10 2 4
north,M,0,8.211,8.185,207620,54832.8672269,3561.60466776,0,True,7,
north,N,0,8.803,8.789,187808,54832.8672269,3561.60466776,0,True,7,F19N pairs attempts calls hits complete 242 5 12 1 4
north,N2,0,1.746,1.737,79752,54832.8672269,3561.60466776,0,True,7,F19N pairs attempts calls hits complete 242 5 12 1 4
south,M,0,5.73,5.725,203788,50505.6677719,3221.35135406,0,True,1,
south,N,0,6.697,6.686,166432,50505.6677719,3221.35135406,0,True,1,F19N pairs attempts calls hits complete 242 5 12 2 4
south,N2,0,1.471,1.471,79632,50505.6677719,3221.35135406,0,True,1,F19N pairs attempts calls hits complete 242 5 12 2 4
city,M,0,19.221,19.207,247036,3100.81621225,604.319835439,0,True,,
city,N,0,0.162,0.155,47616,3100.81621225,604.319835439,0,True,,F19N pairs attempts calls hits complete 0 0 0 0 0
```
