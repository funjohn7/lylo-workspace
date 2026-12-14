# Lylo Work to Home

[打开独立网站 / Open the standalone website](http://127.0.0.1:8767/)

## 启动 / Run

从当前目录运行 `npm ci` 和 `npm run build` 来构建 Three.js 场景。运行 `../lylo-autoentry/.venv/bin/python run.py` 启动独立站。服务监听本机 8767 并使用自己的数据库。

Build the Three.js scene with `npm ci` and `npm run build`. From this directory, run `../lylo-autoentry/.venv/bin/python run.py` to start the standalone site on loopback port 8767 with its own database.

本机的 `sg.lylo.work-home` LaunchAgent 从 `~/Library/Application Support/Lylo Work to Home` 运行。macOS 限制后台服务直接读取 Documents，因此这里使用代码副本，数据库仍在 `~/.lylo-work-home`。修改源码后，从仓库的 `work-home-dispatch` 目录同步并重启服务。

```sh
runtime="$HOME/Library/Application Support/Lylo Work to Home"
rsync -a --include='/*.py' --include='/static/***' --exclude='*' ./ "$runtime/work-home-dispatch/"
rsync -a --exclude='__pycache__' ../lylo-autoentry/autoentry "$runtime/lylo-autoentry/"
launchctl kickstart -k "gui/$(id -u)/sg.lylo.work-home"
```

## 数据和授权 / Data and authorization

页面打开后自动读取新加坡时间的当前一小时时段。后端使用专用 Chrome 已授权会话，无头读取 Morpheus 的 Work to Home 行程接口响应和司机通讯录。确认草稿后，工作台可唤起本机 WhatsApp App 并传入收件号码和草稿。页面保留全量司机名单，勾选范围可包含无行程司机。批量规划只处理当期有行程的人。

The first page load reads the current one-hour window in Singapore time. The backend uses authorized Chrome profiles in headless mode. It reads the Work to Home trip API response and driver roster, and hands confirmed drafts to the native WhatsApp app for manual sending. The roster supports selecting all drivers. Planning processes those with trips in the loaded window.

会话过期或首次使用时，在终端运行 `../lylo-autoentry/.venv/bin/python run.py --authorize morpheus`。完成登录或扫码后按 Enter。专用 Chrome 配置同一时刻由一个任务使用。若与另一个本地任务冲突，先完成该任务。

If a session expires, run `../lylo-autoentry/.venv/bin/python run.py --authorize morpheus`. Sign in or scan the QR code and press Enter. Only one task can own an authorization profile at a time.

## Google Maps 路线截图 / Route snapshots

规划生成路线后，后台自动排队用无头 Chrome 打开该段的 Google Maps 导航链接，截取地图及 Google 署名，随后在站内显示。可直接复制截图，或在剪贴板不可用时下载 PNG。截图失败可以重试，也可以打开 Google Maps 导航链接。截图依赖 Google Maps 网页及网络可用性。

Planning queues the public Google Maps directions pages for all generated segments in headless Chrome and captures the map region with attribution. Copy the image or download a PNG if clipboard access is unavailable. Capture can be retried or the route opened directly in Google Maps.

Routes API remains optional for optimizing stop order by road duration. The screenshot feature does not use an API key.

### 司机 Excel / Driver workbook

上传 `.xlsx`，上限 10 MB。司机电话列为 `Number`，标头需在各司机表的前 25 行。匹配优先使用 `Driver ID`、`Driver Code` 或 `Driver Username`；未提供 ID 时使用名单中的唯一 `Driver Name` 或 `Name`。导入会保存具有 `Number` 列的工作表的完整行字段，网页可分页查看。最新导入是当前号码来源，历史导入仍保存在数据库。同一司机有不同号码、号码无效或身份匹配不明确时，工作台提示核对。

Upload an `.xlsx` workbook up to 10 MB. The phone header must be `Number` within the first 25 rows of each driver sheet. Match using the driver ID, code, or username if present, or a unique driver name. All columns on sheets with a `Number` header are retained and can be viewed. The latest upload is active and older snapshots remain in the database. Conflicting or invalid matches require review.

### 在线导入、资料维护和地图设置

- 顶部「从 Excel 链接导入」接受能直接下载的 SharePoint、OneDrive .xlsx 链接及可导出的 Google Sheets 链接。受登录保护的工作簿可在浏览器中下载后上传。导入不会写入原工作簿。
- 「司机资料表」可查看本机保存的字段，也可新增司机或编辑已录入司机的 ID、姓名和 Number。
- WhatsApp 的「确认草稿」与「发送 WhatsApp」分别提交。点击工作台的「发送 WhatsApp」会唤起 Mac 上的 WhatsApp App，并传入对应号码和确认过的消息。首次使用时在 App 内关联设备，完成后回到工作台重新打开草稿。请在 WhatsApp 窗口核对并点击发送。修改草稿后重新确认。收件号码默认来自已匹配的司机资料表，也可以在草稿中修改。确认草稿时会将更正的收件号码同步保存到司机资料库。也可单独点击「保存号码」，历史路线同样支持更新号码。发送失败可重新确认后重试。结果待核对时先查看 WhatsApp 聊天记录。
- 「地图设置」保留可选的 Google Routes 密钥，用于按道路时间优化停靠顺序。

### 新增下车点 / Add drop-off

「新增下车点」默认预留 10 分钟预计延误，可按情况调整。系统会重新比较插入位置和候选司机，有可衔接的方案时由 Ops 确认应用。普通规划按排班检查接车冲突。

读取目标时段后，选择「新增下车点」。输入六位新加坡邮编，或额外指定该新增乘客需要搭乘的接车时刻。可以先勾选司机缩小范围。系统比较未出发班次的插入位置，保留原有停靠顺序，优先减少预计绕行，并检查已读取的下一批接车时间。确认推荐后，工作台会更新司机的路线、导航链接和截图。该操作不写入 Morpheus。道路时间使用配置的 Google Routes API，或 Google Maps 当前显示的预计驾驶时间。
