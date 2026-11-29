# 頂点保持と外乱耐性の要求改定案

改定要求は `cube.change-request.hold-disturbance@hold-disturbance-draft-20261129-2`。製造版Referenceの試験で用いた外乱への耐性を、`R-HOLD` の必須検証条件として審査する。起点は11月15日に承認した `requirements-review-20261115-3`。改定案は人の承認待ちである。

## 要求案

Cubeは、各試験で定める開始事象から3 s以上、外部支持なしで対象頂点の倒立を維持しなければならない。外乱なし試験と、`confirm-a`、`confirm-b` の外乱試験をそれぞれ実施する。外乱試験も手動解放から終了まで対象頂点で支持を維持する。Cubeの閉ループ時定数を約1 sと見込み、約3時定数に当たる3 sで整定を確認する。

- 外乱なしでは、解放から3 sを評価する。
- 外乱ありのシミュレーションは両条件とも0.00〜6.00 sとする。外乱を3.00 sちょうどに入力し、3.00〜6.00 sを評価する。時刻は15 ms周期の制御サンプルに一致する。
- `confirm-a` は0.18 s間、世界座標で `[+0.025, −0.035, 0]` N·mのトルクを加える。
- `confirm-b` は0.21 s間、世界座標で `[−0.035, +0.025, 0]` N·mのトルクを加える。

`R-TILT`、`R-RMS`、`R-DRIFT` には各試験の評価区間を使用する。`R-YAW` の監視と `R-REPEAT` の反復計画もこの区間を参照する。数値限界は現行値を引き継ぐ。実機検証の前に、トルクを加える治具、座標軸、開始時刻・トルクの許容差、測定不確かさを定める。

## 改定案を試す

One Pieceの正本ストアには改定要求を記録する。実行用の草案は下記の手順で別のストアに展開する。Engineering Agentsで実行する場合は、参照元に [証拠を復元したストア](../../projects/balancing-cube/README.md#restore-and-inspect) を使う。

```sh
PYTHONPATH=src python projects/balancing-cube/propose_hold_disturbance.py \
  --source-store /path/to/restored-store --preview-store /path/to/new-preview-store
```

審査対象のスナップショット版は `hold-disturbance-draft-20261129-2`。合否記録は版を明記し、既存の試験記録と紐付けを分ける。実機での適合は実機試験で確認する。
