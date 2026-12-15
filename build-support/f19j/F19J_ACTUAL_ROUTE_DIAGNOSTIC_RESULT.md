# CB6 Navi F19J 実経路診断 2026-12-16 JST
## 継承と結果
Run 49630741670 / Job 152850824056 / Commit 892f0682e5599f721703d03f553a62505d361078: Step 7,8および全Job SUCCESS。Artifact 16924111306 (25,374,811 bytes), SHA256 a1e2a1db097aef7403c6791fa9729e94e8f4f9a8a201222337f46f21aedaefbe 一致。実行ファイル SHA256 7154249689cae6b2160044127b784cd7e701d7dfcdffe1706369200a7164e61b。
固定CoMaps 7113ccb5f086183f8884b2aa4e58c987466b6704 / 地図261101。旧展開パス不在のため以前保存済みのGitHub Artifact 16598466539,16618870555,16747667702,16919383011,16855990594から同じ地図4地域及び実行必須資材4点を復元。配信元から新規MWM取得なし、APK生成なし、索引再生成なし、先行PASS再試験なし。既存ARM64 PASSは継承、製品未変更。
## 実診断
始終点のみ、市街地: (43.0597,141.3507) → (43.0637,141.3520) policy2。
道西: (43.9220,141.7250) → (43.9425,141.6500) policy2,1,0。同一座標を異なるモードだけで比較。全4実行の終了コード0、valid=1。
- 市街地 707.251593m, 149.432841s, 平均17.038462km/h。実道路22区間すべてが単一MWMで方向付き速度ログに一致。実道路距離694.336969m、道路ETA速度28–45km/h、走行時間推定69.688616s、区間残差79.744225s。7区間に正の追加時間（8.025,10.000,10.034,10.088,24.357,10.000,7.240秒）。全22区間の速度補正前後一致。仮想端点等は別扱いし、実区間判定に含めない。
- 道西一般道路 policy2: 9642.336501m, 965.564801s。速度一致124/205実区間でのみ加算時間推定84.017542s。他81区間は候補ログ上限のため確定不可。
- 道西無料高速 policy1: 26976.622022m, 2026.947635s, certified=1。複数MWM探索のため地域キー欠落の速度ログを最終経路と結合しない。road_optionsの生値は保存したがランプ・正式IC名称・料金境界は確定不能。
- 道西推奨 policy0: 一般道路と同一距離・ETAを採用。無料高速26.977km・別候補27.442kmを保持。実ログの候補探索は798対象、7 features試行、1 accepted。全IC組合せの大域最適を実証していない。
## 判定
F19J内部ログ上限は機能した（各実行のstderr約95–99KB）。市街地の低平均速度に追加時間が大きく寄与。CB6独自速度低下の実証なし。個々の交通灯・右左折・対向車線横断・交差点の残差分解は速度レコードの識別子不足により未確定。10秒残差を信号と断定しない。実道路時間と現実走行観測値の比較もないため誤評価や過大加算とはまだ判定しない。無料高速の大回りは実測されたが、他の利用可能な全IC組合せの比較未完了につき製品の最適IC欠陥とは断定しない。根拠なき全道速度修正・ARM64再ビルドは禁止のため実施しない。
## ファイル
各runのroute_summary.tsv, route_segments.tsv, interval_analysis.tsv, stdout.log, stderr.log, timing.txt, exit_code。diagnostic_summary.json と analyze_final_path.py。候補ログは集計対象にせず、単一MWMかつユニークな速度ログのみ照合。

## 実採用経路の生TSV


### urban_policy2

```tsv
route	status	valid	policy	mask	certified	metres	seconds	segments
primary	0	1	2	0	0	707.251593097	149.432840657	26
```

### west_policy2

```tsv
route	status	valid	policy	mask	certified	metres	seconds	segments
primary	0	1	2	0	0	9642.33650124	965.564801364	209
```

### west_policy1

```tsv
route	status	valid	policy	mask	certified	metres	seconds	segments
primary	0	1	1	0	1	26976.6220217	2026.9476349	363
```

### west_policy0

```tsv
route	status	valid	policy	mask	certified	metres	seconds	segments
primary	0	1	0	0	0	9642.33650124	965.564801364	209
alternative0	0	1	1	2	1	26976.6220217	2026.9476349	363
alternative1	0	1	3	8	1	27442.2859436	2053.43118005	371
```

## 市街地最終採用区間照合

```tsv
route	ordinal	region	feature	segment	forward	road_options	interval_metres	interval_seconds	speed_match	highway	city	explicit	default	original_weight	original_eta	corrected_weight	corrected_eta	implied_running_seconds	remaining_seconds
primary	3	Japan_Hokkaido Region_Sapporo	42837	11	1	64	39.6009465913	5.09155027603	unique_single_graph	8	1	0	40	28	28	28	28	5.091550276024286	5.714539952350606e-12
primary	4	Japan_Hokkaido Region_Sapporo	145030	7	1	64	7.78657923001	0.96262655316	unique_single_graph	1	1	0	32	22.4	29.12	22.4	29.12	0.9626265531605769	-5.768718835952313e-13
primary	5	Japan_Hokkaido Region_Sapporo	145030	8	1	64	106.619503561	13.1809825831	unique_single_graph	1	1	0	32	22.4	29.12	22.4	29.12	13.18098258309066	9.340084261566517e-12
primary	6	Japan_Hokkaido Region_Sapporo	145030	9	1	64	9.11293615121	1.12659924945	unique_single_graph	1	1	0	32	22.4	29.12	22.4	29.12	1.1265992494627748	-1.2774892255151826e-11
primary	7	Japan_Hokkaido Region_Sapporo	922	3	1	64	46.7705765866	11.766792826	unique_single_graph	65	1	0	50	45	45	45	45	3.7416461269280004	8.025146699072
primary	8	Japan_Hokkaido Region_Sapporo	922	4	1	64	19.3380658894	1.54704527115	unique_single_graph	65	1	0	50	45	45	45	45	1.5470452711520002	-2.000177801164682e-12
primary	9	Japan_Hokkaido Region_Sapporo	922	5	1	64	21.0534792679	11.6842783414	unique_single_graph	65	1	0	50	45	45	45	45	1.684278341432	9.999999999968
primary	10	Japan_Hokkaido Region_Sapporo	922	6	1	64	46.9846995141	3.75877596113	unique_single_graph	65	1	0	50	45	45	45	45	3.7587759611280003	1.999733711954832e-12
primary	11	Japan_Hokkaido Region_Sapporo	922	7	1	64	13.0925307548	1.04740246038	unique_single_graph	65	1	0	50	45	45	45	45	1.0474024603840002	-4.000133557724439e-12
primary	12	Japan_Hokkaido Region_Sapporo	929	0	1	64	14.1308613301	11.1640763218	unique_single_graph	65	1	0	50	45	45	45	45	1.130468906408	10.033607415392
primary	13	Japan_Hokkaido Region_Sapporo	929	1	1	64	99.3925181405	7.95140145124	unique_single_graph	65	1	0	50	45	45	45	45	7.951401451240001	-8.881784197001252e-16
primary	14	Japan_Hokkaido Region_Sapporo	929	2	1	64	19.1234203272	1.52987362607	unique_single_graph	65	1	0	50	45	45	45	45	1.5298736261760004	-1.0600031963292622e-10
primary	15	Japan_Hokkaido Region_Sapporo	4844	0	1	64	19.5113545398	11.8220364231	unique_single_graph	26	1	0	45	42.75	40.5	42.75	40.5	1.7343426257599999	10.08769379734
primary	16	Japan_Hokkaido Region_Sapporo	4844	1	1	64	99.430511851	8.83826772015	unique_single_graph	26	1	0	45	42.75	40.5	42.75	40.5	8.83826772008889	6.111022798904742e-11
primary	17	Japan_Hokkaido Region_Sapporo	4844	2	1	64	7.10212493941	0.63129999449	unique_single_graph	26	1	0	45	42.75	40.5	42.75	40.5	0.6312999946142223	-1.2422229911379645e-10
primary	18	Japan_Hokkaido Region_Sapporo	4844	3	1	64	3.55105974015	0.315649754742	unique_single_graph	26	1	0	45	42.75	40.5	42.75	40.5	0.31564975468	6.200001623213325e-11
primary	19	Japan_Hokkaido Region_Sapporo	43007	3	1	64	5.77555741007	25.1000288061	unique_single_graph	8	1	0	40	28	28	28	28	0.742571667009	24.357457139091
primary	20	Japan_Hokkaido Region_Sapporo	43007	4	1	64	4.66329547483	0.599566561049	unique_single_graph	8	1	0	40	28	28	28	28	0.5995665610495714	-5.714317907745681e-13
primary	21	Japan_Hokkaido Region_Sapporo	43007	5	1	64	10.185046057	11.3095059216	unique_single_graph	8	1	0	40	28	28	28	28	1.3095059216142855	9.999999999985715
primary	22	Japan_Hokkaido Region_Sapporo	43007	6	1	64	53.5207018191	6.88123309102	unique_single_graph	8	1	0	40	28	28	28	28	6.881233091027142	-7.141842672808707e-12
primary	23	Japan_Hokkaido Region_Sapporo	145099	2	0	0	8.89836958605	8.34039317909	unique_single_graph	1	1	0	32	22.4	29.12	22.4	29.12	1.100073163110577	7.240320015979424
primary	24	Japan_Hokkaido Region_Sapporo	145099	1	0	0	38.6928302118	4.78345428443	unique_single_graph	1	1	0	32	22.4	29.12	22.4	29.12	4.783454284425825	4.175326751010289e-12
```

## ZIP SHA256

```
dd738274a109157506441f2ff8aaba8ff546bed64c6afc6cfc9a8756fe3a745c  CB6_F19J_DIAGNOSTIC_RESULT.zip
380d1740b3559a8b488acf7d21d869a98ef6b650613b2983aeb4035ef5060264  CB6_F19J_EXECUTION_CHECKPOINT.zip
```
