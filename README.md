# 北海道必買必吃

收錄北海道全境及札幌的伴手禮、超商美食、藥妝小物、IP 商品、餐廳、咖啡甜點與在地酒類。舊旅遊資料保留於 archive/travel.json，不計入首頁或每日更新。沿用 item_name 表示推薦名稱，buy_location 表示所在地或通路。地區篩選根據推薦名稱、地點和介紹文字判斷，地圖連結提供關鍵字搜尋，請核對分店與營業時間。

純 HTML、CSS、JavaScript 與本機 SVG 插圖。訪客不用登入或輸入金鑰。公開儲存庫可使用 GitHub Pages 與標準 GitHub Actions runner 免費額度。API 帳號資格與配額由 Google 決定。

預設使用 Yahoo! JAPAN 公開搜尋結果，不需要搜尋金鑰。僅需設定 GEMINI_API_KEY。使用免費額度的專案，請自行確認 Google AI Studio 的帳務設定，程式無法判定金鑰是否綁定付費。公開搜尋頁可能改版、限流或缺少摘要，請遵守服務條款。搜尋不到可用貼文時保留原檔並回報失敗。

> **選用 Google 搜尋時**，在 Settings → Secrets and variables → Actions → Variables 設定 `SEARCH_PROVIDER` 為 `google`，另填兩個 GOOGLE 開頭的 Secrets。刪除此變數可恢復預設。 [Google Custom Search JSON API](https://developers.google.com/custom-search/v1/overview) 已停止接受新客戶，既有客戶預計須於 2027 年 1 月 1 日前遷移。若專案無法啟用此 API，請沿用預設搜尋來源。請先確認配額，若只用免費方案請勿啟用付費用量。

## 第一次發布

1. 確認預設分支為 `main`。在 GitHub 儲存庫的 **Settings → Pages → Build and deployment → Source** 選 **GitHub Actions**。若首次 push 時 Pages 還沒開啟，可到 **Actions → Hokkaido Daily** 找首次 push 的執行紀錄，選 **Re-run all jobs**。push 只部署靜態檔案，不需金鑰。成功後從 Settings → Pages 取得網站網址。
2. 在 **Settings → Secrets and variables → Actions → Secrets → New repository secret** 依搜尋來源新增必要金鑰。請勿把值貼進程式、前端、Issue 或提交紀錄。

   | Repository Secret | 填入內容 |
   | --- | --- |
   | `GOOGLE_API_KEY` | 已啟用 Custom Search JSON API 的 [Google Cloud 專案](https://console.cloud.google.com/apis/credentials) 金鑰，建議限制只能使用此 API |
   | `GOOGLE_CSE_ID` | [Programmable Search Engine](https://programmablesearchengine.google.com/controlpanel/all) 的 Search engine ID（cx）。搜尋範圍涵蓋 threads.net、instagram.com 與子網域 |
   | `GEMINI_API_KEY` | [Google AI Studio](https://aistudio.google.com/apikey) 的 Gemini API 金鑰 |

3. 確認 **Settings → Actions → General** 允許工作流程及官方 Actions，分支規則允許內建 GITHUB_TOKEN 寫入 main。只有 collect 工作要求 contents: write。若受組織規則限制，請管理員確認權限。
4. **Actions → Hokkaido Daily → Run workflow → main → Run workflow**。查看 collect 步驟輸出的掃描、採納與累計篇數，再確認 deploy 成功。若模型回傳 404，可在同一設定的 **Variables** 新增非機密變數 `GEMINI_MODEL`，填入帳號支援結構化 JSON 的模型代號（預設 `gemini-3.1-flash-lite`）。403 請確認 API 資格、金鑰限制，429 請確認可用額度。
5. 每日 UTC `0 1 * * *`（台灣 09:00）排程，GitHub 可能延遲。公開庫長期無活動時排程可能被停用，可從 Actions 重新啟用。排程與手動執行會提交兩份 JSON，並在同一流程部署最新 main。

## 資料規則

- `scripts/fetch_and_merge.py` 的 GROUPS 可擴充。預設按台灣日期輪替，每組選一個詞，每組查 Instagram 及一個 Threads 網域（.com 或 .net），31 組每日 62 次，搜尋結果不限制發文日期。Google 模式使用 31 組關鍵字 × 2 網站，每次正常執行 62 次搜尋，各取近一個月最多 10 筆。手動重跑與重試也使用配額。只有公開索引的標題與摘要，無法保證涵蓋完整貼文、私人內容或已移到 threads.com 的貼文。
- 以平台和貼文代碼去重，移除追蹤參數。每批最多 35 篇交給 Gemini，僅接受有效編號與合規欄位，連結取自搜尋結果。AI 仍可能誤判，請點推薦數核對原文。插圖為示意。
- 首次取得有效推薦才移除六筆 `sample: true` 展示資料，示意數字不計入真實累計，範例收藏不會轉移。正式推薦依 NFKC、大小寫及移除空白標點後的名稱合併，保留首次日期、ID 和歷史連結。重見同篇會更新最近日期但不增加篇數。不同語言或別名可能分開計算。
- meta 的 total_posts 是所有正式推薦引用的唯一貼文數，同一篇推薦多件只算一次。scanned_this_run 是本輪清洗前的去重篇數。日期採台灣時間。API 失敗時不提交資料。願望清單只存在目前瀏覽器，匯出包含全部收藏。
- 本機使用 Python 3.11+，無需安裝套件。在專案根目錄執行 `python3 -m http.server 8000 --bind 127.0.0.1`，以 HTTP 開啟首頁。執行 `python3 -B -m unittest discover -s scripts` 可離線測試兩輪合併。

## 貼文圖片

每日更新推薦後會刷新公開貼文的預覽連結。手動執行 Hokkaido Daily 時可勾選「僅更新貼文預覽圖片」，不需重新搜尋或呼叫 Gemini。每輪最多檢查 100 篇，超過時按日期輪替。只把可讀的公開預覽網址寫入 data/previews.json，不將原圖存入 Git。載入圖片時瀏覽器會連線至外部圖片服務。

同一篇可能推薦多個地點或商品，封面不一定拍到該項目。點圖可查看原文。多個可用來源可左右滑動或按箭頭切換。預覽可能過期、受登入限制或因平台政策而無法顯示。若品牌允許外部展示，將 data/brands.json 以商品 ID 或完整商品名稱為鍵，值填入含 url（HTTPS 圖片）及 source（HTTPS 品牌商品頁）的物件。沒有可用圖片時顯示手繪示意圖。

### 地方限定品搜尋

每天固定搜尋「北海道神宮 梅酒」，另外輪替日文品名、神社授與品、境內點心、在地酒和其他限定商品。手動執行時勾選「僅增量搜尋地方限定品、神社商品與酒類」可單獨更新這六組，若同時勾選僅更新圖片則跳過搜尋。商品仍需有貼文佐證，僅有景點名稱不會產生推薦。網站搜尋框支援以空格分隔多個詞，例如「神宮 梅酒」。

另有七組以品名、品牌、地標為主的搜尋，可勾選「僅以品名、店名與地標搜尋」單獨執行。LOCAL 可新增中日文關鍵字與地區線索。只比對原文標題和摘要，品牌發源地不代表分店位置。同時勾選兩種增量搜尋時優先執行地標搜尋。

### 同系列口味與重複檢查

排程每次重建所有歷史與新資料的名稱索引。相同系列的口味和規格存於 `variants`，別名存於 `aliases`，合併前的收藏 ID 存於 `previous_ids`。同系列的同篇貼文只計一次。不同商品可以共用來源。新別名可在 scripts/fetch_and_merge.py 的 SERIES 登記，需依店家或地點區分的菜名使用 CONTEXT。

提交和發布前執行 `python3 -B scripts/check_catalog.py`。重複識別碼、系列衝突、資料筆數與來源不符會中止流程。名稱相似但缺少確切對照的組合會在 Actions 顯示警告，保留原卡片供核對。
