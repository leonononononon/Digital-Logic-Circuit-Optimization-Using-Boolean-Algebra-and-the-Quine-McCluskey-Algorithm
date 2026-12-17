# 離散數學期末專題：數位電路邏輯最佳化

**Digital Logic Circuit Optimization Using Boolean Algebra and the Quine–McCluskey Algorithm**

## 1. 專題核心

同一個真值表可以寫出不同的布林函數，但等價功能的電路所需邏輯閘數目可能差很多。本專題將布林化簡轉成「集合覆蓋問題」，比較未化簡的 Canonical SOP、QM 精確法及 QM 貪婪法。

## 2. 離散數學觀念

- **布林函數（Boolean function）**：$f: \\{0,1\\}^n \\rightarrow \\{0,1\\}$，$n$ 個輸入有 $2^n$ 種組合。
- **ON-set**：輸出為 1 的 minterm 編號集合。
- **SOP（Sum of Products）**：由 AND 形成 product term，再以 OR 把所有 term 合起來。
- **Cube**：用 `0` 表示變數反相、`1` 表示原變數、`-` 表示此變數可忽略。
- **Prime implicant**：再去掉任何一個 literal 都會覆蓋 OFF-set 的 implicant。
- **Essential prime implicant**：某一個 ON minterm 只能被這個 prime 覆蓋，故必須選擇。
- **Set cover（集合覆蓋）**：從 primes 中找一組能覆蓋全部 ON-set 的最小集合。

**最佳化目標：** 先最小化 product term 數；若相同，再最小化 literal 數。此目標不直接保證最少 gate、面積、延遲或功耗。

## 3. 三種方法

| 方法 | 說明 |
| --- | --- |
| Canonical SOP | 每個 ON minterm 都獨立轉換成完整 product term。 |
| QM exact | 先反覆合併兩個只差一位的 cubes，建立 prime chart；用動態規劃精確找出成本最小覆蓋。 |
| QM greedy | 同樣產生 primes，但每一步挑能覆蓋最多尚未覆蓋 minterms 的 prime；相同時偏好較少 literals 及較早排序，最後移除多餘 prime。 |

本專題用透明的 greedy set-cover 方法取代 Espresso 的實際比較，並在文獻回顧說明 Espresso。

## 4. 理解範例

給定布林函數：

```text
f(A,B,C) = Σm(1,3,6,7)
         = A'B'C + A'BC + ABC' + ABC
         = A'C(B'+B) + AB(C'+C)
         = A'C + AB
```

在兩輸入 AND/OR、共享 NOT 的模型裡：

| 邏輯閘 | 化簡前 | 化簡後 |
| --- | ---: | ---: |
| AND | 8 | 2 |
| OR | 3 | 1 |
| NOT | 3 | 1 |
| **總計** | **14** | **4** |

報告第三章另有反例 `Σm(0,1,2,5,6,7)`：精確法得到 3 個 terms，貪婪法得到 4 個 terms，可用來解說為什麼貪婪法不一定保證最佳解。

## 5. 如何執行

### 執行環境與必要套件

- Python 3.10 或更新版本。
- 不需要額外套件，無須執行 `pip install`。

### 安裝與執行步驟

1. 下載專題 ZIP 檔並解壓縮。若從 GitHub 下載，可使用 **Code → Download ZIP**。
2. 打開終端機（Windows 可使用 PowerShell），進入解壓縮後包含 `logic_minimization.py` 的資料夾。
3. 執行以下指令：

   ```bash
   python logic_minimization.py --out rerun_results
   ```

   macOS/Linux 可改用：

   ```bash
   python3 logic_minimization.py --out rerun_results
   ```

4. 查看 `rerun_results` 資料夾中的重新執行結果。

### 實驗內容

程式會測試所有 256 種三變數布林函數的最佳性，再執行 240 組隨機與 12 組結構化案例。每個案例比較三種方法，共 756 份實驗輸出。程式逐一驗證所有真值表。

## 6. 附錄數據檔與實驗重現

| 檔案 | 內容 |
| --- | --- |
| `results/trials.csv` | 756 筆實驗紀錄（ON-set、化簡後 cubes、terms、literals、gates、runtime 等）。 |
| `results/summary.csv` | 240 組隨機函數的平均成本與時間中位數，依 n、ON-set 密度及演算法分組。 |
| `results/environment.json` | 執行環境及範例。 |

固定 seed 可重現資料與解；不同電腦的執行時間會不同。

## 7. 實驗結果

當 $n=6$、ON-set 密度為 75% 時，以 20 組案例的平均估計 gates 計算：

| 方法 | 平均估計 gates | 執行時間中位數（ms） |
| --- | ---: | ---: |
| Canonical SOP | 293.00 | — |
| QM exact | 49.15 | 4.110 |
| QM greedy | 51.15 | 1.815 |

> 表中的「—」表示原始說明未提供該數值。

- 精確法相較 Canonical SOP 的估計 gates 減少 83.23%。
- 貪婪法的執行時間中位數約 1.815 ms，精確法約 4.110 ms。
- 240 組隨機案例中，精確法在 term/literal 目標上有 26 組嚴格優於貪婪法，214 組同成本。
- 奇偶函數（parity）的 ON minterms 沒有相鄰者，因此固定 SOP 模型下不能合併；函數的結構性同樣重要。

## 8. 研究限制與繳交注意事項

- 邏輯閘數是固定模型下的程式估計，並非實際硬體量測，也不代表實際晶片功耗、面積或延遲。
- 測試限於 3–6 個輸入的單輸出、沒有 don't-care 的函數。
- 本專題原始資料為自行設計的模擬案例。
- 正式繳交前請補上組員姓名、學號，並確認理解每種方法的原理與數據。

## 9. 專題成員

| 姓名 | 學號 |
| --- | --- |
| 待填寫 | 待填寫 |

