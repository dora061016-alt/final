# 怎麼把程式上傳到 GitHub

給第一次用 GitHub 的組員。照著做一次，之後每天只要做「第 6 步」。

> 專案網址：https://github.com/dora061016-alt/final
> 有問題就在群組問，**不確定的時候先不要按，問了再按**。

---

## 第 1 步：接受邀請

到 email 找 GitHub 寄來的邀請信，按 **View invitation → Accept invitation**。
找不到信的話，登入 GitHub 後直接打開專案網址，上方會出現接受邀請的按鈕。

---

## 第 2 步：安裝 Git

**Windows**
1. 到 https://git-scm.com/download/win 下載安裝，選項全部用預設，一直按 Next
2. 裝完後**關掉 VS Code 再重新打開**

**Mac**
1. 打開「終端機」(Terminal)，輸入 `git --version` 按 Enter
2. 如果跳出視窗要你安裝「命令列開發者工具」，按**安裝**
3. 有裝 Xcode 的話通常已經有 Git 了，會直接顯示版本號

---

## 第 3 步：告訴 Git 你是誰（只做一次）

在 VS Code 的終端機（Windows 按 `` Ctrl + ` ``，Mac 按 `` Cmd + ` ``）輸入，一次一行：

```
git config --global user.name "你的名字"
git config --global user.email "你註冊GitHub的email"
```

引號要保留。打完沒有任何訊息是正常的。

---

## 第 4 步：把專案下載到電腦（Clone，只做一次）

1. 在 VS Code 按 `Ctrl + Shift + P`（Mac：`Cmd + Shift + P`）
2. 輸入 `Git: Clone`（中文介面是「Git: 複製」），按 Enter
3. 貼上這個網址，按 Enter：
   ```
   https://github.com/dora061016-alt/final.git
   ```
4. 選一個地方放（例如桌面）。**不要放在其他專案資料夾裡面**
5. 第一次會要你登入 GitHub，照畫面按允許
6. 下載完右下角問要不要開啟，按**開啟**

打開後左邊應該看得到 `ai/`、`backend/`、`ios/`、`contract/` 這幾個資料夾。

> ⚠️ 不要在 GitHub 網頁上另外開新專案，也不要直接在網頁上拖檔案上傳，大家都用這一個專案。

---

## 第 5 步：把你的程式放進去

**只放進自己負責的資料夾。**

| 誰 | 放到哪個資料夾 | 放什麼 |
|---|---|---|
| **黃子瑄** | `backend/` | FastAPI 後端、貼文匯入、資料庫、帳號、路線 API |
| **趙悅廷** | `ios/` | Xcode 專案：App 畫面、Share Extension、地圖與路線畫面 |
| 趙孔瑞屏 | `ai/` | AI 分類、更正介面（已經放好了） |

```
final/
├── ai/          ← 趙孔瑞屏（已完成，不用動）
├── backend/     ← 黃子瑄 放這裡
├── ios/         ← 趙悅廷 放這裡
└── contract/    ← 共用的 JSON 格式，要改先在群組講
```

### 黃子瑄 → `backend/`
把 FastAPI 的程式複製進 `backend/` 資料夾。
怎麼呼叫 AI 分類的程式，看 `backend/README.md`。

### 趙悅廷 → `ios/`
Xcode 只能在 Mac 上用，所以 Xcode 專案要在黃子瑄的 Mac 上建立或打開。
`ios/` 裡已經有兩個寫好的畫面（`SavedPlacesMapView.swift`、`PlaceCorrectionView.swift`），
加進 Xcode 專案的方法看 `ios/README.md`。

新建 Xcode 專案時：
1. 存檔位置選 `final/ios/` 這個資料夾
2. ⚠️ 畫面下方有一個 **「Create Git repository on my Mac」**，**一定要取消勾選**
   （專案已經有 Git 了，再勾會變成「專案裡又有一個專案」，上傳會出問題）

已經建好的 Xcode 專案：把整個專案資料夾（含 `.xcodeproj` 的那層）複製進 `ios/`。
如果裡面有一個隱藏的 `.git` 資料夾，要先刪掉（Mac 在 Finder 按 `Cmd + Shift + .` 可以看到隱藏檔）。

---

## 第 6 步：上傳（Commit → Push）⭐ 之後每次都做這步

1. 點 VS Code **最左邊第 3 個圖示**「原始檔控制」（三個圓點用線連起來，或按 `Ctrl + Shift + G`）
2. **檢查檔案清單**：
   - ✅ 應該只有你自己資料夾裡的檔案
   - ❌ 看到 `.env`、金鑰、密碼、`.p12`、`.mobileprovision` → **停下來，在群組問**
   - ❌ 看到別人資料夾的檔案被改 → 先問一下是不是你不小心改到
3. 在最上面的**訊息框**寫這次做了什麼，例如：`新增貼文匯入 API`
4. 按藍色的 **✓ 認可**（Commit）
   - 如果跳出「沒有暫存的變更，是否要全部認可」→ 按**是**
5. 按鈕變成 **「同步變更」**，再按一次 → 上傳完成

到 GitHub 專案網頁重新整理，就能看到你的檔案了。

---

## 每天的習慣

| 時機 | 做什麼 | 怎麼做 |
|---|---|---|
| **開始寫之前** | 下載別人的最新程式（Pull） | 原始檔控制 → 按「同步變更」，或 `...` → 提取 |
| **寫完一個段落** | 存一個版本（Commit） | 第 6 步的 3、4 |
| **想給大家看** | 上傳（Push） | 第 6 步的 5 |

**小段小段上傳**比一次上傳一大堆好，出問題比較好找。

---

## 常見問題

**按同步時出現「rejected」或「先提取」**
→ 別人比你先上傳了。按 `...` → **提取**（Pull），再按一次同步。

**出現「合併衝突」（Merge Conflict）**
→ 你跟別人改到同一個檔案的同一段。**不要亂按**，截圖到群組，大家一起處理。
（只改自己的資料夾，基本上就不會遇到）

**`git` 不是內部或外部命令 / command not found**
→ Git 沒裝好，或裝完沒重開 VS Code。回到第 2 步。

**要求輸入帳號密碼，密碼一直錯**
→ GitHub 不能用登入密碼。在 VS Code 跳出「使用 GitHub 登入」時，選用瀏覽器登入就好。

**不小心上傳了金鑰**
→ **馬上在群組說**，並到金鑰的網站把那把金鑰作廢、重新產生一把。刪掉檔案再上傳是不夠的，舊版本還看得到。
