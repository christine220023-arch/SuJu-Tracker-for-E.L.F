# Super Junior 2026 自动更新追踪仪表盘（GitHub Pages + GitHub Actions）

这是一个零服务器成本、每日自动更新的 **Super Junior 9 位现役成员动态追踪仪表盘**（宝蓝色应援主题，**艺声 / Yesung** 置顶重点专题）。

通过 **GitHub Actions** 每天自动运行 Python 标准库脚本抓取公开 **Google News RSS** 与已核实的 **官方 YouTube 频道 RSS**，自动更新 `data/updates.json` 并发布到 **GitHub Pages**。

---

## 目录结构

```text
sj-2026-tracker/
├── index.html                          # 响应式宝蓝色前端页面（自动拉取 ./data/updates.json）
├── data/
│   └── updates.json                    # 预置 2026-12-22 快照 + 每日自动更新的数据文件
├── scripts/
│   └── fetch_updates.py                # 纯 Python 标准库 RSS 抓取脚本（无需 pip install）
├── .github/
│   └── workflows/
│       └── daily-update.yml            # GitHub Actions 定时任务（每天北京时间 08:00 自动运行）
└── README.md                           # 本部署说明
```

---

## 新手零基础部署步骤（约 5 分钟）

### 第一步：创建 GitHub 仓库
1. 登录 [GitHub](https://github.com/)，点击右上角 **`+` → `New repository`**。
2. 填写仓库名，例如 `sj-2026-tracker`。
3. 选择 **`Public`**（公开仓库可免费使用 GitHub Pages 和无限免费分钟数的 GitHub Actions）。
4. 点击 **`Create repository`**。

### 第二步：上传项目全部文件
请务必保持上面的文件夹层级结构不变，尤其是 `.github/workflows/daily-update.yml`：
- 方法 A（网页端）：在仓库页面点击 **`uploading an existing file`**，把解压后的所有文件/文件夹拖入并点击 **`Commit changes`**。
  > 提示：如果网页拖拽漏掉了以 `.` 开头的隐藏文件夹 `.github`，请点击 **`Add file` → `Create new file`**，在文件名框直接输入 `.github/workflows/daily-update.yml`，把该文件内容粘贴进去并提交。
- 方法 B（命令行 Git）：
  ```bash
  git init
  git add .
  git commit -m "init: Super Junior 2026 auto-updating dashboard"
  git branch -M main
  git remote add origin https://github.com/你的用户名/sj-2026-tracker.git
  git push -u origin main
  ```

### 第三步：开启 GitHub Actions 写入权限（关键！）
1. 进入你的仓库，点击顶部 **`Settings`**。
2. 左侧菜单点击 **`Actions` → `General`**。
3. 拉到页面最底部的 **`Workflow permissions`**。
4. 勾选 **`Read and write permissions`**，然后点击 **`Save`**。

### 第四步：开启 GitHub Pages
1. 在 **`Settings`** 左侧菜单点击 **`Pages`**。
2. 在 **`Build and deployment` → `Source`** 选择 **`Deploy from a branch`**。
3. **`Branch`** 选择 **`main`**，目录选择 **`/ (root)`**，点击 **`Save`**。
4. 等待约 1 分钟刷新页面，顶部会出现你的专属在线网址：`https://你的用户名.github.io/sj-2026-tracker/`。

### 第五步：手动测试首次自动更新
1. 点击仓库顶部的 **`Actions`** 标签页。
2. 左侧选择 **`Daily Super Junior Updates`**。
3. 点击右侧 **`Run workflow` → `Run workflow`**。
4. 等待绿色对勾出现后，打开你的 GitHub Pages 网址，就能看到最新抓取的新闻与 YouTube 动态及右上角/顶部的最新更新时间！

---

## 诚实说明与限制

- **Instagram / X (Twitter) 限制**：由于 Instagram 与 X 官方封锁了免费无授权的自动抓取，且不提供免费 RSS，本脚本**不会**强行爬虫（避免封号或频繁失效）。页面中已完整保留所有 9 位成员与团体的官方直达链接，方便你一键查看最新帖文。
- **已接入的自动数据源**：
  - Google News RSS（韩语 / 英语 / 汉语关键词，重点增强艺声抓取）
  - 5 个已核实 `channel_id` 的官方 YouTube 频道 RSS：
    - `YESUNG Official` (`UCIyf-61zXjAW0inVbWZzCYw`)
    - `예세이 Yessay` (`UC-A42LutO5qF-fuKopOGx7g`)
    - `SUPER JUNIOR Official` (`UCFipx49muiJ8-d2YsnLlNVw`)
    - `트기트기 이특 LEETEUK` (`UCTphzdoK4JCjmkWBFEoIeeA`)
    - `SUPER JUNIOR-D&E` (`UCGZqzaAnwEVYAMyQod7I2sA`)
- **个人备忘录与收藏**：保存在你当前浏览器的 `localStorage` 中，**不会**上传到 GitHub 或任何服务器，保护隐私且刷新不丢失。
