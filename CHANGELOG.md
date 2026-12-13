# dec_spa Changelog

## 2026-12-12 — Publish a single Windows launcher

- **Before** — Quick Start 依赖另一个启动脚本，GitHub 上还有独立的批处理和重启入口。
- **What changed** — `quick_start.ps1` 直接调用 `run.py`，通过 `-Lan` 支持局域网访问，其余 Windows 启动脚本保留在本机并停止跟踪。
- **Why it works** — 同一入口使用当前 Python 和项目工作目录，通过正式 launcher 维持原本的 8002 端口。
- **Code references** — `quick_start.ps1:2` 定义局域网参数，`quick_start.ps1:11` 调用 Python，`run.py:5` 定义 8002。

  ```powershell
  if ($Lan) {
      $launchArgs += '--lan'
  }
  & python $launcher @launchArgs
  ```

- **References** — `docs/dashboard.md:19` 说明本机启动、手机访问和重启。

## 2026-12-12 — Keep standalone pages on the local machine

- **Before** — `dec` 还跟踪单独的报表、服务设置、英中词汇表和旧签到页，这些页面没有被主 Dashboard 加载。
- **What changed** — 停止跟踪这七个页面和资源，并在本机保留原文件。
- **Why it works** — 主 Dashboard 的 Tracking Sheet、翻译和签到仍使用原来的链接、脚本和 API。
- **Code references** — `.gitignore` 末尾的页面排除规则，`static/index.html:106` 的 Tracking Sheet 入口和 `static/index.html:665` 的翻译脚本。

  ```gitignore
  /static/checkin.html
  /static/services.html
  /static/glossary_en_zh.html
  /static/glossary_ipa_words.json
  ```

## 2026-12-12 — Keep detailed diagnostics local

- **Before** — GitHub 的 `dec` 还包含独立语音测试页和两项详细诊断。
- **What changed** — 停止跟踪语音测试页、日历和 Square 连接诊断及其包标记，公开指南改用保留下来的状态检查。
- **Why it works** — Git 只排除本机辅助文件，Dashboard 可继续加载原有页面及 API，访客仍可确认运行与数据模式。
- **Code references** — `tools/diagnostics/dashboard_status.py:6` 继续使用正式端口，`static/voice_book.html:121` 仍调用预约接口，`.gitignore` 末尾记录本机文件规则。

  ```gitignore
  !/tools/diagnostics/dashboard_status.py
  /static/voice_test.html
  ```

- **References** — `tools/README.md:3` 和 `docs/square.md:5` 提供保留的状态与排查入口。

## 2026-12-12 — Publish the current 8002 Dashboard

- **Before** — GitHub 的 `dec` 同时包含当前 Dashboard、独立的 Square 同步、个人工具和一份已跟踪的运行数据库。
- **What changed** — 根目录 README 改为 Dashboard 快速开始，当前说明集中到 `docs/`，本机数据库、Square 同步和额外诊断停止跟踪，安装清单补上文件上传所需的 multipart 依赖。
- **Why it works** — 新 checkout 可以从空库使用 Mock 预约，现有本机数据库和独立工具继续保留原路径。
- **Code references** — `quick_start.ps1:1` 是本机入口，`requirements.txt:10` 声明运行依赖，`.gitignore` 的本机文件规则排除 SQLite 和独立工具。

  ```powershell
  & (Join-Path $PSScriptRoot 'start_server.ps1') -Local
  ```

  ```text
  python-multipart>=0.0.22
  /room_assignments.db
  /integrations/
  ```

- **References** — `README.md:5` 说明 Mock 演示，`docs/dashboard.md:19` 记录启动流程，`docs/square.md:1` 记录 Square 配置。

## 2026-12-12 — Separate the current Dashboard from older tools

- **Before** — 旧版 5001 的实现、重复指南和独立的 Square 预约同步脚本与 8002 的运行入口混在根目录。
- **What changed** — 将 5001 实现和九份旧指南移到本机归档，Square 同步代码和指南集中到 `integrations/square_booking_sync/`。
- **Why it works** — 8002 继续走原有 launcher，两个 Square 兼容入口转交给独立模块，归档由现有 ignore 规则保留在本机。
- **Code references** — `run.py:5` 和 `quick_start.ps1:1` 是保留的 Dashboard 入口，`main.py:2`、`polling_mode.py:2` 转交 Square 命令，`integrations/square_booking_sync/webhook.py:5` 和 `integrations/square_booking_sync/polling.py:10` 使用包内导入。

  ```python
  from integrations.square_booking_sync.webhook import main

  if __name__ == "__main__":
      main()
  ```

- **References** — `integrations/square_booking_sync/README.md:1` 记录独立运行方法，`docs/archive/README.md` 是本机归档索引。

## 2026-12-12 — Keep historical guides local

- **Before** — 历史指南随 `dec` 分支发布，部分公开文档链接到归档目录。
- **What changed** — 将 `docs/archive/` 保留在本机并从 Git 跟踪中移除，公开文档改为指向当前指南。
- **Why it works** — 精确的 ignore 规则保留本地归档，同时防止后续提交再次添加该目录。
- **References** — `.gitignore` 末尾的本地归档规则，`README_FASTAPI.md:19` 当前快速开始，`PROJECT_SUMMARY.md:26` 和 `readme_jaelyn.md:163` 更新后的指南引用。

## 2026-12-12 — Archive superseded Dashboard guides

- **Before** — 11 份旧指南与当前 Quick Start 同在根目录，仓库还保留了两个一次性脚本。
- **What changed** — 将 11 份旧指南移入 `docs/archive/` 并修正引用，删除独立的刷新代码片段与 Square 重构脚本。
- **Why it works** — 归档保留历史说明并指向当前入口，移除的脚本没有被 Dashboard 启动路径或测试引用。
- **Code references** — 删除前的 `add_auto_refresh.js:1` 是供复制的片段，`tools/refactor_square_range.py:1` 是一次性改写工具。

  ```javascript
  // Add this after the existing code in app.js

  let autoRefreshInterval = null;
  ```

  ```python
  p = Path(__file__).resolve().parent.parent / "app" / "square_service.py"
  text = p.read_text(encoding="utf-8")
  ```

- **References** — `docs/archive/README.md:1` 是归档索引，`README_FASTAPI.md:147` 链接到归档，`PROJECT_SUMMARY.md:26` 和 `readme_jaelyn.md:163` 更新了旧指南位置。

## 2026-12-12 — Lock Room toolbar label

- **Before** — 顶部选卡入口显示 `Lock`，旧的整天解锁入口显示锁图标。
- **What changed** — 两个入口分别显示 `Lock Room` 和 `Unlock Day`。
- **Why it works** — 文字直接区分单笔选卡锁房和解除旧的整天锁定。
- **Code references** — `static/index.html:102` 和 `static/i18n.js:399` 为按钮提供文字。

  ```javascript
  'room.lockModeStart': { en: 'Lock Room', zh: '锁房' },
  ```

## 2026-12-12 — Locked appointment badge

- **Before** — 卡片在房号旁显示开锁或闭锁图标。
- **What changed** — 只在锁住房间的卡片右上角显示 🔒，放在 `Paid` 左边。
- **Why it works** — 锁图标和付款标签共享右上角的位置，选卡模式仍用独立的复选框。
- **Code references** — `static/app.js:18191` 生成锁图标，`static/style.css:8421` 排列右上角状态。

  ```javascript
  const roomLockBadgeHtml = !displayedRoomLock ? '' : canToggleRoomLock
  ```

## 2026-12-12 — Save room locks in the background

- **Before** — 点 `Done` 后，选择模式仍留在屏幕上等服务器保存。
- **What changed** — 勾选时只更新复选框，点 `Done` 马上退出并在后台提交整批变更。
- **Why it works** — 待保存的卡单独标记，新一轮选择可立即开始，解锁后的重排等选卡结束再刷新。
- **Code references** — `static/app.js:7977` 延后必要的刷新，`static/app.js:8004` 在发送请求前退出选择模式。

  ```javascript
  roomLockSelection = null;
  const changes = [...selection.changes.values()];
  ```

## 2026-12-12 — Room lock checkboxes

- **Before** — 选择模式每点一张卡就发送锁房请求，保存后会重绘日历，也无法在该模式内取消锁定。
- **What changed** — 勾选表示锁定，取消勾选表示解锁，点 `Done` 一次保存，按 Esc 放弃尚未保存的勾选。
- **Why it works** — 勾选只更新本地复选框，保存时只发送变更，并把房间重排集中到批次完成后。
- **Code references** — `static/app.js:7975` 更新本地勾选，`static/app.js:7991` 提交一批变更，`app/main.py:2880` 保存锁定状态。

  ```javascript
  body: JSON.stringify({ date: selection.date, changes: [...selection.changes.values()] }),
  ```

## 2026-12-12 — Lock mode for multiple appointment cards

- **Before** — 每笔预约只能通过卡片上的锁按钮单独操作。
- **What changed** — 顶部 `Lock` 进入选择模式，可连续点多张预约卡，点 `Done` 或按 Esc 退出。
- **Why it works** — 每张卡独立立即标锁、独立保存，失败时只恢复那张卡。
- **Code references** — `static/app.js:7954` 渲染选择状态，`static/app.js:18365` 保存每一笔锁定。

  ```javascript
  pendingRoomLocks.set(bookingId, nextLocked);
  roomLockEl.textContent = nextLocked ? '🔒' : '🔓';
  ```

## 2026-12-12 — Instant room lock feedback

- **Before** — 房间锁图标等服务器保存或重排完成后才切换。
- **What changed** — 点击后立即切换图标，保存失败时恢复原状态并显示错误。
- **Why it works** — 日历在请求期间保留本地的目标状态，重绘时也能显示正确图标。
- **Code references** — `static/app.js:18039` 读取等待保存的状态；`static/app.js:18329` 在发送请求前更新图标。

  ```javascript
  pendingRoomLocks.set(bookingId, nextLocked);
  roomLockEl.textContent = nextLocked ? '🔒' : '🔓';
  ```

## 2026-12-12 — Single appointment room lock

- **Before** — 顶部锁定入口可以批量锁住当天未来的自动排房预约。
- **What changed** — 在预约卡上锁住或解锁该笔当前房间；旧的整天锁定只保留解除入口。
- **Why it works** — 单笔锁定只更新匹配预约和当前房间的记录，已开始的安排也会在重排时保留。
- **Code references** — `app/main.py:2880` 锁定单笔预约，`app/main.py:2181` 保留已开始预约，`static/app.js:18320` 保存卡片锁定状态。

  ```python
  if assignment.assigned_by != "manager":
      assignment.assigned_by = "manager"
      assignment.reason = None
      db.commit()
  ```

## 2026-12-12 — Separate automated tests and manual diagnostics

- **Before** — 根目录的 `test_*` 同时包含断言测试、Square 诊断和状态探测，旧脚本还可能按端口或进程名批量停服。
- **What changed** — 排房测试移到 `tests/`，手动工具移到 `tools/diagnostics/`，合并状态探测并移除宽泛停服脚本和写入固定凭据的脚本。
- **Why it works** — pytest 只收集自动化测试，手动诊断用独立命令运行，状态探测从正式 launcher 获取端口。
- **Code references** — `pytest.ini:1` 配置收集目录，`tests/test_room_assignment.py:18` 是迁移后的排房回归测试，`tools/diagnostics/dashboard_status.py:6` 实现统一状态命令，`tools/diagnostics/probe_legacy_room_system.py:75` 在临时数据库运行旧探测，`tools/diagnostics/square/check_pagination.py:64` 修正原脚本的语法错误。

  ```ini
  [pytest]
  testpaths = tests
  pythonpath = .
  ```

  ```python
  from run import PORT

  def main():
      url = f"http://127.0.0.1:{PORT}/api/status"
      try:
          with urlopen(url, timeout=5) as response:
              status = json.load(response)
  ```

- **References** — `README.md:13` Dashboard 入口，`README_FASTAPI.md:39` 测试和诊断步骤，`tools/README.md:1` 手动工具索引。

## 2026-12-12 — 可用房间摘要标题

- **Before** — 左侧可用房间摘要标题为 Next rooms。
- **What changed** — 标题改为 Next available，保留冒号。
- **Why it works** — 页面初始文案和语言切换使用相同标题。
- **Code references** — `static/index.html:187` 初始标题，`static/i18n.js:707` 双语标题，`static/index.html:686` 脚本版本。

  ```js
  'next.roomsTitle': { en: 'Next available:', zh: '下一可用时段：' },
  ```

## 2026-12-12 — Basic 和 Custom 套餐统一使用实际面护时长

- **Before** — 日历、房间占用和小费拆分分别以 60 或 90 分钟估算面护，Jena 的交接因此显示为 6:25PM。
- **What changed** — Basic Facial 使用 55 分钟，Custom Facial 使用 85 分钟，日历、排房与按时长分小费采用同一规则。
- **Why it works** — 组合预约用总时长减去面护时长得到按摩时长，人员占用复用日历的服务顺序和分段。
- **Code references** — `app/room_occupancy.py:29` 标准时长，`app/room_occupancy.py:220` 分房计算，`app/main.py:478` 后端小费拆分，`static/app.js:3452` 日历时长，`static/app.js:3717` Checkout 小费拆分，`static/app.js:3904` 人员占用时段，`tests/test_room_gap_assignment.py:179` 分房回归测试。

  ```python
  if "custom facial" in lower or "facial custom" in lower or "定制面部护理" in lower:
      return 85
  if "basic facial" in lower or "facial basic" in lower or "基础面部护理" in lower:
      return 55
  ```

## 2026-12-12 — 面护摘要显示套餐实际面护时间

- **Before** — 面护摘要显示整个套餐的时间，客户名后没有按摩师。
- **What changed** — 摘要按先面护或后面护显示实际面护时段，套餐行用 `w/ massage` 并在客户名后标出按摩师。
- **Why it works** — 摘要匹配当天预约并复用日历的面护服务段，单独面护保留原时段。
- **Code references** — `static/app.js:11318` 匹配预约和计算时段，`static/app.js:11355` 显示面护行，`static/i18n.js:734` 英文短标签，`static/index.html:687` 脚本版本。

  ```js
  const timing = packageFacialWindow(appointment);
  if (!timing) return frame;
  const segment = calendarPackageSegments(appointment, timing, 'pkg_facial')[0];
  ```

## 2026-12-12 — 指定按摩师列表按套餐服务段显示

- **Before** — 面护另有专人时，指定按摩师列表仍显示整个套餐的预约时段。
- **What changed** — 指定按摩师只显示自己负责的服务段，有同一人负责两段时继续显示整个时段。
- **Why it works** — 列表复用日历的套餐分段时间，星标和冲突判断也使用同一服务段。
- **Code references** — `static/app.js:11194` 选择服务时间，`static/app.js:11239` 列表数据，`static/app.js:11278` 按实际开始时间显示，`static/index.html:687` 脚本版本。

  ```js
  const service = requestedSpecialist ? 'facial' : 'massage';
  const segment = calendarPackageSegments(appointment, timing, 'pkg_' + service)[0];
  ```

## 2026-12-12 — 下一间可用房显示查找时长

- **Before** — Next rooms 只显示起始时间和房号，看不出可用窗口的时长。
- **What changed** — 双人房和单人房的结果都加上 `1h`。
- **Why it works** — 两项摘要目前都按连续 60 分钟的空房窗口计算，时长以界面的通用格式显示。
- **Code references** — `app/main.py:1479` 60 分钟查找，`static/app.js:9730` 时长格式，`static/app.js:9753` 摘要行，`static/index.html:687` 脚本版本。

  ```js
  const duration = formatDurationMinutes(60);
  ```

## 2026-12-12 — 加深面护卡片水印

- **Before** — 面护水印的不透明度为 22%。
- **What changed** — 将不透明度提高到 38%。
- **Why it works** — 图案在背景层更易辨认，文字仍绘制于水印上方。
- **Code references** — `static/style.css:7029` 水印样式，`static/index.html:9` 样式版本。

  ```css
  z-index: -1;
  color: #0d47a1;
  opacity: 0.38;
  ```

## 2026-12-12 — 统一所有面护预约的卡片水印

- **Before** — 套餐使用面护水印，单独面护仍用可能盖住文字的图标。
- **What changed** — 所有包含面护的日历卡片统一使用淡蓝色背景水印，删除旧图标的底部留白。
- **Why it works** — 卡片按本段实际服务判断水印，分房后的纯按摩段不带面护标记。
- **Code references** — `static/app.js:18250` 水印条件，`static/app.js:18358` 渲染层级，`static/style.css:7029` 水印样式，`static/index.html:9` 和 `static/index.html:687` 资源版本。

  ```js
  const hasFacialService = ['pkg_facial', 'couple_facial'].includes(serviceSlice)
      || (!['pkg_massage', 'couple_massage'].includes(serviceSlice) && (isFacial || isFacialWithMassage || isLuxury));
  ```

## 2026-12-12 — 套餐面护图标显示为卡片水印

- **Before** — 套餐的面护时间行里显示一个笑脸图标。
- **What changed** — 将图标移到套餐卡片的背景，分房时只显示在面护卡片上。
- **Why it works** — 水印复用已有的面护图标，绘制在文字下面，并让点击继续传到卡片控件。
- **Code references** — `static/app.js:3560` 套餐时间行，`static/app.js:18254` 水印显示条件，`static/app.js:18359` 水印位置，`static/style.css:7029` 水印层。

  ```js
  const packageFacialWatermarkHtml = packageLayoutHtml && packageSlice !== 'pkg_massage'
      ? `<div class="appointment-package-facial-watermark" aria-hidden="true">${CALENDAR_FACIAL_MASK_SVG}</div>`
      : '';
  ```

## 2026-12-12 — 紧凑小时格式与完整房号

- **Before** — 小时和分钟之间保留空格，窄卡片上的房号选择框可能收缩到文字被裁切。
- **What changed** — 时长使用 `1h3m`，房号保留自身宽度，并可在狭窄卡片中整体换行。
- **Why it works** — 共享时长格式省去空格，时间和房号各自成组，布局空间不足时按整组换行。
- **Code references** — `static/app.js:11688` 时长后备格式，`static/i18n.js:1179` 时长格式，`static/customers_hours_report.html:297` 报表格式，`static/app.js:18186` 信息分组，`static/style.css:7479` 与 `static/style.css:7574` 房号宽度。

  ```css
  .appointment-inline-meta-part {
      display: inline-flex;
      flex: 0 0 auto;
      align-items: baseline;
      gap: 2px;
  }
  ```

## 2026-12-12 — 全局紧凑时间与时长格式

- **Before** — 部分页面在时间与 AM/PM、数字与 min 之间额外加空格。
- **What changed** — 日历、前台面板、房间摘要和相关报表改用 `1:30PM`、`55min` 等紧凑格式。
- **Why it works** — 常用时钟与时长使用共享格式，时间栏去掉视觉间距，独立报表同步输出相同格式。
- **Code references** — `static/app.js:10243` 时间格式，`static/app.js:11681` 时长后备格式，`static/app.js:18187` 卡片，`static/i18n.js:1171` 时长格式，`static/style.css:6827` 时间栏，`static/customers_hours_report.html:294` 客户时长，`static/services.html:205` 服务时长。

  ```js
  const s = d.toLocaleTimeString('en-US', { hour: 'numeric', minute: '2-digit', hour12: true })
      .replace(/\s+(AM|PM)$/i, '$1');
  return keepWholeHourMinutes ? s : s.replace(/:00(?=[AP]M)/i, '');
  ```

## 2026-12-12 — 预约卡时间和房号固定同行

- **Before** — 窄预约卡的房号下拉框可能折到下一行。
- **What changed** — 时间、时长和房号改为不换行的紧凑排列。
- **Why it works** — 缩短分隔符间距，并允许房号选择框在窄卡内收缩。
- **Code references** — `static/app.js:18190` 信息顺序，`static/style.css:7469` 单行样式，`static/index.html:9` 与 `static/index.html:687` 资源版本。

  ```css
  .appointment-inline-meta {
      display: flex;
      flex-wrap: nowrap;
      align-items: baseline;
      gap: 2px;
  ```

## 2026-12-12 — 用笑脸标记套餐面护

- **Before** — 套餐面护时段只显示 F，包含面护的服务标题使用蓝色高亮。
- **What changed** — 面护时段增加 😊，基础面护和包含面护的 Deep Tissue Massage 使用普通服务文字。
- **Why it works** — 面护标识跟随对应时段，服务标题复用原有的通用样式。
- **Code references** — `static/app.js:3565` 面护图标，`static/app.js:18225` 服务类别样式，`static/style.css:7961` 通用服务文字。

  ```js
  const emoji = type === 'facial' ? ' <span aria-hidden="true">😊</span>' : '';
  ```

## 2026-12-12 — 隐藏日历卡片上的 OVR

- **Before** — 手动覆盖过房间的预约会在日历卡片上显示 OVR。
- **What changed** — 移除卡片标签，预约详情继续显示手动覆盖状态。
- **Why it works** — 手动覆盖记录与实时房间冲突提示由独立的逻辑管理。
- **Code references** — `static/app.js:18267` 卡片标签，`static/app.js:16939` 详情状态，`static/app.js:18363` 冲突提示。

  ```js
  const compactBadgesHtml = CALENDAR_CARD_MINIMAL
      ? `${bookedByUsPhoneHtml}${backWalkBadge}${badgeLineHtml}`
      : '';
  ```

## 2026-12-12 — 精简套餐、付款和左侧摘要显示

- **Before** — 套餐卡写出完整服务名，付款信息缺少统一的 Paid 标签，Facials 与 Next rooms 的标题在白框内，Checkout 页眉显示 Reviews。
- **What changed** — 套餐行改用 M/F，已付款预约的右上角显示 Paid，两个摘要标题移到白框外并加冒号，移除 Checkout 的 Reviews 按钮。
- **Why it works** — 套餐快捷面板沿用原来的操作，Paid 复用 Checkout 的付款状态，摘要标题与卡片数据各自渲染。
- **Code references** — `static/app.js:3560` 套餐摘要，`static/app.js:13951` 即时更新付款，`static/app.js:18078` 付款渲染，`static/style.css:8381` 右上角定位，`static/index.html:182` 摘要标题，`static/index.html:229` Checkout 控件，`static/i18n.js:707` 摘要标题翻译。

  ```js
  const paid = isCheckoutServicesPaid(dateStr, appointment.booking_id, appointment);
  ```

## 2026-12-12 — 面护套餐卡片与快捷设置

- **Before** — 面护交接时间、顺序按钮和人员选择叠在卡片的面护色带上。
- **What changed** — 卡片按顺序显示服务时间和房间，点服务摘要打开顺序、按摩房、面护房和面护师设置。
- **Why it works** — 快捷面板复用现有分房与顺序接口，每项单独保存，日历按服务时段更新各房间的卡片。
- **Code references** — `static/app.js:3533` 计算套餐时段，`static/app.js:3553` 生成摘要，`static/app.js:3582` 快捷设置，`static/app.js:18185` 卡片渲染，`static/app.js:18412` 点击入口，`static/style.css:7519` 浮层样式，`static/i18n.js:713` 双语标签。

  ```js
  const packageLayoutHtml = CALENDAR_CARD_MINIMAL && packageWindow
      ? calendarPackageLayoutHtml(packageAppointment, packageWindow, packageSlice, canEdit)
      : '';
  ```

## 2026-12-12 — Tracking Sheet 移到锁旁并移除顶部菜单

- **Before** — Pay Sheet 和其他链接一起收在顶部 ▼ 菜单里。
- **What changed** — 将 Pay Sheet 改名为 Tracking Sheet 并移到锁旁，移除整个顶部菜单。
- **Why it works** — Tracking Sheet 直接接收日历的选中日期，Day list 和 Undo room change 通过各自的独立按钮打开。
- **Code references** — `static/index.html:107` 顶部入口，`static/grid.html:6` 和 `static/grid.html:82` 页签与标题，`static/app.js:7712` 传入日期，`static/app.js:9173` 撤销入口，`static/style.css:2546` 手机精简工具栏。

  ```js
  window.open('/static/grid.html?date=' + encodeURIComponent(date), '_blank', 'noopener');
  ```

## 2026-12-12 — Quick room picker on calendar cards

- **Before** — 日历卡片的房号只显示当前房间，换房需要拖卡片或打开预约详情。
- **What changed** — 所有可编辑的日历预约卡都可点房号就地选房，分段卡只改对应的服务或房间段。
- **Why it works** — 快速选房和拖放共用保存入口，按预约类型交给已有的换房接口并刷新日历。
- **Code references** — `static/app.js:9553` 路由换房请求，`static/app.js:18163` 显示房号选择器，`static/app.js:18402` 保存并重新渲染。

  ```javascript
  const response = await saveCalendarRoomChoice(appointment.booking_id, date, quickRoom.value, appointment._roomViewSlice);
  ```

## 2026-12-12 — Facial + Massage room assignment

- **Before** — Facial 和 Massage 可以手动分房，自动排房只按整单选房。
- **What changed** — 单人 F+M 套餐可自动分房，详情提供 `Auto`、`Same room` 和指定 Facial 房间。
- **Why it works** — 系统分别计算两段的物理房间占用，只接受能改善整体评分并保留双人房容量的自动分房。
- **Code references** — `app/room_assigner.py:983` 比较分房方案，`app/room_occupancy.py:216` 计算两段占用，`static/app.js:3547` 使用后端分段时间。回归测试见 `tests/test_room_gap_assignment.py:137`。

  ```python
  segments = physical_busy_segments_ts({**booking, "auto_facial_room": room}, ov)
  if len(segments) != 2:
      continue
  ```

## 2026-12-12 — 日历预约卡显示完整房号标签

- **Before** — 紧凑预约卡只显示房号，例如 `02C`。
- **What changed** — 英文界面使用 `Rm 02C` 形式，中文界面沿用中文房号标签。
- **Why it works** — 卡片复用现有房间格式函数，未分配房间仍显示破折号。
- **Code references** — `static/app.js:11751` 房号格式，`static/app.js:18184` 卡片房号，`static/index.html:705` 脚本版本。

  ```html
  <span class="appointment-inline-room">${escapeHtml(roomCompact)}</span>
  ```

## 2026-12-12 — 预约卡采用指定按摩师的备注排除规则

- **Before** — 左侧指定名单会按备注排除预约，预约卡仍可能显示 Square 的原始按摩师。
- **What changed** — 预约卡和左侧名单一起使用现有的备注排除规则。
- **Why it works** — 符合规则时，预约卡在生成指定姓名标签前跳过显示。
- **Code references** — `static/app.js:10324` 与 `static/app.js:10381` 日历卡，`static/app.js:10557` 共用规则，`static/app.js:10659` 指定名单，`static/index.html:705` 脚本版本。

  ```js
  if (!appointment || appointmentNotesRuleOutTherapistRequest(appointment)) return '';
  ```

## 2026-12-12 — 预约卡将时间、时长和房号合成一行

- **Before** — 时间、时长和房号竖排在右侧，挤占项目文字和备注图标的宽度。
- **What changed** — 指定按摩师和客户名放在首位，下一行并排显示时间、时长和房号，项目与备注图标接在下方。
- **Why it works** — 紧凑卡片使用整张卡的宽度，预约高度仍由时长决定。
- **Code references** — `static/app.js:18178` 时间摘要，`static/app.js:18262` 卡片顺序，`static/style.css:7586` 单列卡片，`static/index.html:9` 与 `static/index.html:705` 资源版本。

  ```html
  <span class="appointment-inline-start">${escapeHtml(startShort.replace(/\s*(AM|PM)$/i, ' $1'))}</span> ·
  <span>${escapeHtml(durStr)}</span> · <span class="appointment-inline-room" title="${escapeHtml(roomCompact)}">${escapeHtml(roomNumForMark || roomCompact)}</span>
  ```

## 2026-12-12 — 移除双人预约卡的重复时长

- **Before** — 双人日历卡会在 Couples 下方和右上角各显示一次时长。
- **What changed** — 移除卡片服务标题里的重复时长，右上角继续显示时长。
- **Why it works** — 日历卡单独整理服务名称，Day list 继续使用原来的服务格式。
- **Code references** — `static/app.js:11714` 服务标题，`static/app.js:18227` 卡片调用，`static/app.js:18185` 右上角时长，`static/index.html:705` 脚本版本。

  ```js
  if (isCouple && !appointment._roomViewSlice) {
      serviceDisplayStr = calendarCoupleCardServiceHeadline(serviceDisplayStr);
  }
  ```

## 2026-12-12 — 移除日历预约卡上的 NEW 字样

- **Before** — 新预约同时使用浅黄色底和 NEW 字样。
- **What changed** — 移除卡片上的 NEW 字样，保留浅黄色底。
- **Why it works** — 新预约状态类仍应用到卡片，右上角省去独立文字标记。
- **Code references** — `static/app.js:17986` 新预约状态，`static/app.js:18163` 卡片右上角，`static/style.css:7292` 浅黄色底。

  ```js
  const newClass = isNew ? ' appointment-new' : '';
  ```

## 2026-12-12 — 统一预约卡片字号

- **Before** — 日历按每张预约卡片的剩余空间缩放整张卡片的文字，导致相同字段看起来大小不同。
- **What changed** — 移除逐张缩放，卡片使用统一字号并缩小内边距。
- **Why it works** — 文字大小由共享样式控制，卡片高度继续对应预约时间，指定按摩师仍在正文首位。
- **Code references** — `static/app.js:18027` 按预约时长计算卡片高度，`static/app.js:18244` 正文顺序，`static/app.js:18333` 卡片内容容器，`static/style.css:7129` 卡片内边距，`static/index.html:9` 和 `static/index.html:705` 资源版本。

  ```css
  .appointment-block.appointment-block-minimal {
      padding: 3px 5px;
  }
  .appointment-block-content {
      display: block;
      width: 100%;
      box-sizing: border-box;
  }
  ```

## 2026-12-12 — 优先显示日历卡片里的指定按摩师

- **Before** — 指定按摩师姓名排在右侧时间和房号下方，短卡片可能裁掉名字，有空余空间的长卡片会放大文字。
- **What changed** — 姓名移到卡片左上方并允许换行，长卡片文字使用基准字号。
- **Why it works** — 卡片高度继续对应预约时间，内容缩放会优先让指定按摩师行落在卡片内部。
- **Code references** — `static/app.js:4270` 卡片适配，`static/app.js:10482` 指定姓名行，`static/app.js:18302` 姓名位置，`static/style.css:7659` 换排行，`static/index.html:9` 和 `static/index.html:705` 资源版本。

  ```js
  const requests = inner.querySelector('.appointment-priority-requests');
  if (requests) {
      const requestBottom = requests.getBoundingClientRect().bottom - inner.getBoundingClientRect().top;
      if (requestBottom > availH) s = Math.min(s, availH / requestBottom);
  }
  ```

## 2026-12-12 — 识别不招人和不找人备注

- **Before** — `不招人` 和 `不找人` 备注仍可能通过姓名匹配或 Square 原始技师字段生成客户指定记录。
- **What changed** — 两个关键词都可单独触发客户指定名单的排除规则。
- **Why it works** — 备注姓名匹配和名单汇总共用同一个关键词检查，汇总在读取 Square 原始技师之前执行检查。
- **Code references** — `static/app.js:10610` 关键词定义，`static/app.js:10616` 备注匹配，`static/app.js:10709` 名单排除，`static/index.html:705` 脚本版本。

  ```js
  const NOTE_NO_THERAPIST_REQUEST = /不[招找]人/;
  if (NOTE_NO_THERAPIST_REQUEST.test(notes)
      || (/\brescheduled\b/i.test(notes) && /\btake[\s-]+turns\b/i.test(notes))) continue;
  ```

## 2026-12-12 — 客户指定名单排除改期后轮流安排

- **Before** — 备注规则已排除改期和轮流文字，名单仍可能从 Square 的原始技师字段加入 Ruby。
- **What changed** — 预约备注同时包含 `rescheduled` 和 `take turns` 时，Requested Therapist 汇总跳过该预约。
- **Why it works** — 汇总在读取 Square 原始技师和匹配备注姓名之前检查轮流安排。
- **Code references** — `static/app.js:10702` 预约备注检查，`static/index.html:705` 脚本版本。

  ```js
  const notes = normalizeNoteTextForTherapistMatch(
      [e.seller_note, e.customer_note, e.addon_note].filter(Boolean).join(' ')
  );
  // A rescheduled rotation is an assignment, even if Square still has the original name.
  if (/\brescheduled\b/i.test(notes) && /\btake[\s-]+turns\b/i.test(notes)) continue;
  ```

## 2026-12-12 — 移除四个 Dashboard 工具栏按钮

- **Before** — 顶部工具栏显示 Load、Refresh、Photo 和 ORI。
- **What changed** — 移除四个按钮，并停止渲染已移除开关所控制的 ORI 水印。
- **Why it works** — 首屏和日期切换仍自动加载，当天排班继续按原有的定时刷新更新。
- **Code references** — `static/index.html:103` 精简后的工具栏，`static/app.js:8077` 定时刷新，`static/index.html:9` 和 `static/index.html:705` 静态资源版本。

  ```js
  const AUTO_REFRESH_MS = 60 * 1000; // 60 seconds
  setInterval(() => {
      if (document.visibilityState !== 'visible') return;
  ```

## 2026-12-12 — Room overlap on appointment cards

- **Before** — 同一间房的预约时间重叠时，卡片并排显示，缺少房间冲突提示。
- **What changed** — 日历会给冲突双方加红框，并显示 `Room overlap` / `房间冲突`。
- **Why it works** — 日历共用房间占用逻辑检查同一物理房间的实际重叠，包含合并房，并略过正常衔接的预约。
- **Code references** — `static/app.js:1109` 找出冲突双方，`static/app.js:18439` 加上标签，`static/style.css:10326` 定义红框。

  ```javascript
  if (a.id !== b.id && Math.min(a.end, b.end) - b.start > CALENDAR_COLUMN_OVERLAP_MIN_MS) {
      conflicts.add(a.id);
      conflicts.add(b.id);
  }
  ```

## 2026-12-12 — 常驻前台面板与简化语言入口

- **Before** — Check-in 和 Checkout 依赖顶部开关，日历上方显示预计按摩师空档，顶部同时提供语言切换和文字翻译弹窗。
- **What changed** — 两个面板常驻工作区，移除面板开关、预计空档和独立文字翻译弹窗，EN / 中文按钮直接双向切换界面语言。
- **Why it works** — 面板随页面渲染，加载新日期时初始化时段，同日刷新继续使用现有编辑保护。
- **Code references** — `static/index.html:132` 语言入口，`static/index.html:215` 与 `static/index.html:242` 常驻面板，`static/style.css:2586` 左侧布局，`static/app.js:9035` 日期切换，`static/app.js:14466` 时段初始化，`static/i18n.js:23` 双向切换。

  ```js
  if (dayChanged) initializeCheckinCheckoutTimes();
  else updateCheckinCheckoutPanels();
  ```

## 2026-12-12 — 按摩师姓名与摘要标题同字号

- **Before** — 指定按摩师卡片使用 12px 姓名和姓名旁的彩色圆点。
- **What changed** — 姓名使用 15px 共享标题样式，并去掉彩色圆点。
- **Why it works** — 姓名和 Requested Therapist 标题直接复用同一套样式。
- **Code references** — `static/app.js:11493` 姓名标题，`static/style.css:2451` 共享字号，`static/index.html:9` 和 `static/index.html:738` 资源版本。

  ```js
  + '<strong class="dashboard-summary-title">' + firstName + '</strong>'
  ```

## 2026-12-12 — 放大左侧摘要标题

- **Before** — 左侧摘要标题与卡片文字同为 12px。
- **What changed** — Requested Therapist、Facials 和 Next rooms 的标题提高到 15px。
- **Why it works** — 共享标题样式建立视觉层级，按摩师姓名继续使用适合三列卡片的字号。
- **Code references** — `static/style.css:2451` 摘要标题，`static/style.css:2459` 按摩师姓名，`static/index.html:9` 样式版本。

  ```css
  .dashboard-summary-title {
      display: block;
      margin-bottom: 3px;
      color: #17212b;
      font-size: 15px;
      font-weight: 700;
  }
  ```

## 2026-12-12 — 统一左侧预约摘要卡片

- **Before** — 指定按摩师卡片使用整张彩色底和粗边框，面护项目有彩色标签，两种房间各占一张卡。
- **What changed** — 三个区域使用相同的白底、浅灰边框和标题样式，按摩师用彩色小圆点区分，两条房间信息合到 Next rooms 卡片。
- **Why it works** — 卡片复用同一套样式，预约时间加粗，星标和时间冲突继续作为状态提示。
- **Code references** — `static/style.css:2438` 共享样式，`static/index.html:212` 面护和房间卡片，`static/app.js:9947` 房间摘要，`static/app.js:10529` 按摩师色点，`static/app.js:11512` 按摩师卡片，`static/app.js:11561` 面护标题，`static/i18n.js:735` 房间短标签。

  ```css
  .dashboard-summary-card {
      box-sizing: border-box;
      min-width: 0;
      padding: 5px 7px;
      border: 1px solid #d6dce3;
      border-radius: 6px;
      background: #fff;
  ```

## 2026-12-12 — 房间可用时间并排放在面护右侧

- **Before** — 下一间双人房在面护下方，下一间单人房在页眉。
- **What changed** — 两条房间信息移到面护右侧，双人房在上、单人房在下。
- **Why it works** — 面护和房间各占一列，有数据的一列在另一列为空时使用可用宽度。
- **Code references** — `static/index.html:211` 双列结构，`static/style.css:2551` 摘要布局，`static/style.css:2779` 左栏显示条件，`static/i18n.js:745` 手机页眉标签。

  ```html
  <div class="dashboard-service-summaries">
      <div id="facialSummaryBar" class="facial-summary-bar facial-summary-box" style="display: none;"></div>
      <div class="dashboard-room-summaries">
  ```

## 2026-12-12 — 双人房可用时间移到面护下方

- **Before** — 下一间双人房和单人房的可用时间共用页眉摘要。
- **What changed** — 下一间双人房移到左侧 Facials 下方，页眉继续显示下一间单人房。
- **Why it works** — 两条信息使用同一套时间和房间格式，各自按数据是否存在决定显示。
- **Code references** — `static/index.html:213` 双人房位置，`static/app.js:9947` 分别渲染房间摘要，`static/style.css:2563` 摘要样式，`static/style.css:2762` 左侧栏显示条件。

  ```js
  const summaries = [
      { id: 'nextCoupleAvailable', availability: nextCouple, key: 'next.coupleLine', label: 'Next couple room' },
      { id: 'nextAvailable', availability: nextSingle, key: 'next.singleLine', label: 'Next Single Room' },
  ];
  ```

## 2026-12-12 — 面护摘要改为逐行显示

- **Before** — 面护摘要用预约数量开头，多个项目接在同一段文字里。
- **What changed** — 标题改为 Facials 😊，每笔预约独占一行，显示简写时段、项目和客户名字。
- **Why it works** — 每个时段渲染为独立行，基础或定制面护使用短标签，有按摩时加上 `w massage`。
- **Code references** — `static/app.js:11539` 摘要渲染，`static/style.css:2602` 标题与行布局，`static/i18n.js:738` 双语标签，`static/index.html:732` 脚本版本。

  ```js
  const title = escapeHtml(uiT('facial.today', 'Facials'));
  el.innerHTML = '<strong class="facial-summary-title">' + title
      + ' <span class="facial-summary-emoji" aria-hidden="true">😊</span></strong>' + parts.join('');
  ```

## 2026-12-12 — Back-to-back room moves

- **Before** — Gap-aware 每次只比较单笔换房，容量相同时没有比较可接 90 分钟单的开始时间。
- **What changed** — 全局自动排房会比较同房间相邻的两笔预约一起换房，容量相同时优先留更早的 90 分钟空档。
- **Why it works** — 联动评分能看出把 16:30 和 17:30 两笔一起移走，比只移其中一笔更能保留从 15:30 开始的连续容量。
- **Code references** — `app/room_assigner.py:850` 计算评分，`app/room_assigner.py:890` 生成候选组，`tests/test_room_gap_assignment.py:103` 验证联动及锁定限制。

  ```python
  if abs(item[1][1] - following[1][0]) <= _OCCUPANCY_MIN_OVERLAP_SEC:
      groups.append((item, following))
  ```

## 2026-12-12 — 排除改期与轮班备注中的指定按摩师推断

- **Before** — 备注里出现按摩师姓名时，改期或轮班的文字也可能被当作客户指定。
- **What changed** — 包含 `rescheduled` 或 `take turns` 的备注不再产生指定按摩师匹配。
- **Why it works** — 共享匹配函数在查找姓名前识别关键词，Square 明确记录的指定仍按预约字段读取。
- **Code references** — `static/app.js:10844` 备注匹配，`static/app.js:10948` Square 指定字段，`static/index.html:732` 脚本版本。

  ```js
  const normalizedText = normalizeNoteTextForTherapistMatch(text);
  if (/\b(?:rescheduled|take[\s-]+turns)\b/i.test(normalizedText)) return [];
  ```

## 2026-12-12 — 指定按摩师名单只显示一张 Ruby 卡片

- **Before** — Ruby 的多个姓名写法仍可能被识别为独立的名字，产生两张卡片。
- **What changed** — Requested Therapist 在显示和检查重叠时将 Ruby 的姓名写法统一为 Ruby。
- **Why it works** — 统一后的姓名进入原有分组和去重逻辑，保留不同预约并合并重复预约。
- **Code references** — `static/app.js:11455` Ruby 的显示名归一化，`static/index.html:732` 脚本版本。

  ```js
  const displayRequestName = (name) => therapistFirstNameOnly(name).toLowerCase() === 'ruby' ? 'Ruby' : name;
  const requestItems = summary.items.map((item) => ({
      ...item,
      requested_masseuse: displayRequestName(item.requested_masseuse),
  }));
  ```

## 2026-12-12 — 统一日历上的单人和双人预约颜色

- **Before** — 日历上的普通单人卡片为浅蓝色，普通双人卡片为粉色。
- **What changed** — 单人和双人卡片统一使用浅蓝底和蓝色边框，NEW 卡片继续使用浅黄色。
- **Why it works** — 两种预约共享同一条基础样式，NEW 的状态样式覆盖基础底色。
- **Code references** — `static/style.css:7675` 共享配色，`static/style.css:7723` NEW 配色，`static/index.html:9` 样式版本。

  ```css
  .appointment-block.single,
  .appointment-block.couple {
      background: #e7f3ff;
      border: 3px solid #0d47a1;
  }
  ```

## 2026-12-12 — 预约星标与面护摘要位置

- **Before** — 进行中星标显示在预约文字前，Facials today 显示在页眉。
- **What changed** — 星标移到预约末尾，面护摘要移到左侧指定按摩师名单和 Check-in 之间。
- **Why it works** — 星标跟随预约文字排版，左栏在面护摘要有内容时也会显示。
- **Code references** — `static/app.js:11502` 星标位置，`static/index.html:212` 面护摘要，`static/style.css:2555` 面护样式，`static/style.css:2762` 左栏显示条件，`static/i18n.js:743` 页眉标签。

  ```js
  return '<span class="' + lineClass + '" title="' + escapeHtml(title) + '"><span class="customer-request-line-text">' + inner + starHtml + '</span></span>';
  ```

## 2026-12-12 — 指定按摩师按预约量排序

- **Before** — 卡片按姓名排列，已结束和进行中的预约分别显示绿色和黄色底色。
- **What changed** — 卡片按预约数由多到少排入三列，移除两种底色并保留进行中星标。
- **Why it works** — 按去重后的预约数排序，同数时沿用姓名排序，星标继续使用预约时间范围判断。
- **Code references** — `static/app.js:11476` 排序，`static/app.js:11502` 星标，`static/style.css:2501` 星标样式，`static/index.html:9` 与 `static/index.html:732` 静态资源版本。

  ```js
  const byAppointmentCount = byTherapist.get(b).length - byTherapist.get(a).length;
  if (byAppointmentCount) return byAppointmentCount;
  ```

## 2026-12-12 — 合并指定按摩师简称和全名

- **Before** — 大小写变体可以合并，简称与全名仍可能显示为两张同名卡片。
- **What changed** — 将只有一个全名匹配的简称归到同一张卡片，并合并同一预约的重复条目。
- **Why it works** — 列表和重叠检查共用归一化姓名，遇到确实同名的不同按摩师则显示全名区分。
- **Code references** — `static/app.js:11455` 整理姓名，`static/app.js:11470` 分组与预约去重，`static/index.html:732` 脚本版本。

  ```js
  const key = canonicalRequestedMasseuseName(it.requested_masseuse, roster, dupCr);
  if (!byTherapist.has(key)) byTherapist.set(key, []);
  const group = byTherapist.get(key);
  if (!it.booking_id || !group.some((item) => item.booking_id === it.booking_id)) group.push(it);
  ```

## 2026-12-12 — 按摩师姓名与预约分行

- **Before** — 第一笔预约在空间足够时会与按摩师姓名并排。
- **What changed** — 按摩师姓名独占首行，预约依次显示在下方。
- **Why it works** — 卡片内部改为纵向排列，外层网格继续提供三列布局。
- **Code references** — `static/style.css:2460` 卡片纵向排列，`static/index.html:9` 样式版本。

  ```css
  .customer-requests-bar .customer-request-group {
      display: flex;
      flex-direction: column;
      gap: 1px;
  ```

## 2026-12-12 — 指定按摩师名单三列布局

- **Before** — 每张按摩师卡片的最小宽度为 190px，左侧栏经常只能放一到两张卡片。
- **What changed** — 名单改为三列紧凑卡片，360px 及以下的屏幕使用两列。
- **Why it works** — 网格平分可用宽度，卡片可换行并保持每个时段完整。
- **Code references** — `static/style.css:2446` 网格列数，`static/style.css:2460` 卡片缩排，`static/style.css:2558` 时段显示，`static/index.html:9` 样式版本。

  ```css
  .customer-requests-bar .customer-requests-groups {
      display: grid;
      grid-template-columns: repeat(3, minmax(0, 1fr));
      align-items: start;
      gap: 3px;
  ```

## 2026-12-12 — 完整展开指定按摩师名单并合并大小写

- **Before** — 左侧指定按摩师名单有高度上限，且大小写不同的同名按摩师会分开显示。
- **What changed** — 移除名单和左侧栏的独立滚动，将 `ruby` 与 `Ruby` 合并为同一组。
- **Why it works** — 名单随内容自然展开，分组用统一小写的姓名，显示名优先使用排班名单。
- **Code references** — `static/style.css:1074` 名单高度，`static/style.css:2780` 左侧布局，`static/app.js:11460` 分组，`static/app.js:11472` 显示姓名，`static/index.html:210` 名单区域。

  ```js
  const key = it.requested_masseuse.trim().toLowerCase();
  if (!byTherapist.has(key)) byTherapist.set(key, []);
  byTherapist.get(key).push(it);
  ```

## 2026-12-12 — 指定按摩师列表移到左侧

- **Before** — 客户指定按摩师名单显示在右侧预约日历上方。
- **What changed** — 名单移到左侧，在 Check-in 与 Checkout 上方显示。
- **Why it works** — 左侧栏按名单、Check-in、Checkout 的顺序排列，有可见名单或前台面板时显示。
- **Code references** — `static/index.html:209` 左侧栏和名单位置，`static/index.html:275` 右侧日历，`static/style.css:2792` 左侧栏显示条件，`static/index.html:9` 样式版本。

  ```html
  <aside class="dashboard-desk-panels">
      <section id="customerRequestsPanel" class="customer-requests-panel" aria-labelledby="customerRequestsTitle" tabindex="0" style="display: none;">
          <div id="customerRequestsBar" class="customer-requests-bar"></div>
      </section>
  ```

## 2026-12-12 — 客户指定按摩师简洁格式

- **Before** — 每条预约显示时间、服务、客户缩写和备注来源。
- **What changed** — 按按摩师分组，逐行显示简写时段与客户名字，双人预约显示 `couple`。
- **Why it works** — 使用预约类型判断双人预约，并在悬停提示里保留原时段的 AM/PM。
- **Code references** — `static/app.js:10942` 传递预约类型，`static/app.js:11479` 生成简写，`static/style.css:2457` 同行排列，`static/i18n.js:749` 双语标签，`static/index.html:9` 样式版本，`static/index.html:731` 脚本版本。

  ```js
  const fullRange = formatTimeRangeSmart(it.start_at, it.display_end_at || it.end_at);
  const range = fullRange.replace(/AM|PM/g, '');
  const customerLabel = String(it.type || '').toLowerCase() === 'couple'
      ? coupleLabel : it.customer.trim().split(/\s+/, 1)[0];
  ```

## 2026-12-12 — 紧凑前台面板与客户指定按摩师

- **Before** — 客户指定按摩师列表在页眉的可折叠区，前台面板间距较大，Check-in 卡片显示 Late 和 Early 勾选框。
- **What changed** — 有请求时在日历上方直接显示列表，压缩前台面板的标题、时间控制和卡片间距，并移除 Check-in 卡片上的两个勾选框。
- **Why it works** — 列表按可用宽度排列并独立滚动，前台面板共用紧凑样式，预约详情仍可编辑到店时间。
- **Code references** — `static/index.html:210` 列表位置，`static/app.js:11437` 根据请求显示列表，`static/app.js:13965` Check-in 卡片，`static/app.js:17415` 预约详情编辑，`static/style.css:1074` 列表滚动，`static/style.css:2449` 自动分列，`static/style.css:3423` 面板标题，`static/style.css:3631` 卡片密度，`static/i18n.js:743` 手机页眉标签。

  ```js
  el.style.display = 'block';
  updateTherapistRequestOverlapAlert(hasConflict, dateStr);
  if (panel) panel.style.display = '';
  ```

  ```css
  .customer-requests-panel {
      flex: 0 0 auto;
      max-height: 7rem;
      overflow-y: auto;
  ```

## 2026-12-12 — 隐藏 Check-in 候班名单

- **Before** — Check-in 标题下显示 Masseuse Pool 候选名单。
- **What changed** — 移除名单及其显示逻辑，保留 Check-in 的候选排序计算。
- **Why it works** — 分配流程直接使用候选排序，面板标题下直接显示时间控制。
- **Code references** — `static/index.html:260` 时间控制，`static/index.html:737` 脚本版本，`static/app.js:10327` 计算排序，`static/app.js:13949` 应用排序。

  ```js
  listEl._momCheckinAssignOrder = buildCheckinStaffAssignOrder(
      dateStr, timeStr, items, events, therapists, data?.therapist_order, massageAvailOrdered, dup, crItems, noteIdx
  );
  ```

## 2026-12-12 — 前台双人预约时长显示

- **Before** — Check-in 和 Checkout 的双人预约行会在服务名后额外显示整单时长。
- **What changed** — 两个面板都省略双人预约的独立时长字段，并保留服务名与单人预约时长。
- **Why it works** — 两个面板沿用各自现有的双人预约判定来控制时长字段的渲染。
- **Code references** — `static/app.js:14151` Check-in，`static/app.js:14721` Checkout，`static/index.html:740` 脚本版本。

  ```js
  ${couple ? '' : `<span class="checkin-checkout-row-length">${duration}</span>`}
  ```

## 2026-12-12 — Dashboard 预约日历与前台面板

- **Before** — 日历左侧逐行显示 Staff、Rooms Available 和 Appointments Available，Check-in 与 Checkout 浮在日历两侧。
- **What changed** — 移除三列，在日历上方显示连续的预计按摩师空档，并把桌面端的 Check-in 和 Checkout 上下停靠在左侧。
- **Why it works** — 每个空档合并相邻且空闲人员相同的 15 分钟时段，前台面板和右侧日历分别管理自己的滚动区域。
- **Code references** — `static/index.html:216` 布局与空档入口，`static/index.html:247` 左侧面板，`static/style.css:2846` 桌面布局与滚动，`static/style.css:6179` 日历列，`static/app.js:4170` 房间分组对齐，`static/app.js:9937` 显示日历，`static/app.js:14918` 窄屏拖动，`static/app.js:15306` 刷新区间，`static/app.js:16000` 合并时段，`static/app.js:16020` 根据名单和预约显示空档，`static/i18n.js:677` 中英文标签。

  ```html
  <section class="massage-openings" aria-labelledby="massageOpeningsTitle">
  <aside class="dashboard-desk-panels">
  ```

  ```css
  .dashboard-calendar-layout .calendar-scroll-viewport {
      overscroll-behavior: contain;
  }
  ```

  ```js
  const free = roster.filter((name) => !overlapping.some((visit) => visit.names.includes(name)));
  const previous = ranges.at(-1);
  if (previous?.end === start && previous.free.length === free.length &&
      previous.free.every((name, index) => name === free[index])) {
      previous.end = end;
  ```

## 2026-12-12 — Dashboard development entry points

- **Before** — Dashboard 启动、重启和诊断使用不同端口，Quick Start 会停止所有 Python 进程。
- **What changed** — Windows 启动脚本统一调用 `run.py`，重启按同一端口查找和验证本项目进程，README 补上 Mock 演示和测试命令。
- **Why it works** — 启动和健康检查从同一个 launcher 读取端口，进程归属检查把自动停止限定在本项目。
- **Code references** — `run.py:5` 统一端口，`start_server.ps1:6`、`start_server.bat:5`、`quick_start.ps1:1`、`run_fresh.py:2` 复用启动入口，`restart_server.ps1:29` 验证进程、`restart_server.ps1:79` 检查服务，`restart_server.py:8` 转交重启脚本。

  ```python
  PORT = 8002
  uvicorn.run("app.main:app", host="0.0.0.0" if args.lan else "127.0.0.1", port=PORT)
  ```

  ```powershell
  $port = & $python $launcher --print-port
  $owner.Refresh()
  if ($owner.HasExited -or $ownerId -notin @(Get-DashboardListener)) {
      throw "The listener changed while checking port $port. Retry the restart."
  }
  Stop-Process -InputObject $owner
  ```

- **References** — `README.md:13` 启动入口，`README_FASTAPI.md:19` Quick Start、`README_FASTAPI.md:31` Mock 演示、`README_FASTAPI.md:39` 自动化测试，`START_HERE.md:3` 和 `RESTART_INSTRUCTIONS.md:3` 指向新版流程。

## 2026-12-12 — Back-walking room restriction

- **Before** — 双人补排涉及两笔换房时，可能把需要 back-walking bar 的单人预约挪到 Rm5 或 Rm6。
- **What changed** — 补排为需要 bar 的单人预约只考虑 Rm1、Rm3、Rm4。
- **Why it works** — 先按设备要求筛房，有其他合规房时仍能完成联动补排。
- **Code references** — `app/room_assigner.py:1274` 筛选第二笔预约的候选房，`tests/test_room_gap_assignment.py:72` 覆盖无合规房和有合规房两种情况。

  ```python
  if booking_requires_back_walking_bar_room(e):
      r2_order = _single_room_order_deprioritize_room3_for_facial(e, self.SINGLE_ROOMS)
  ```

## 2026-12-12 — Room assignment algorithm docs

- **Before** — 排房规则和当天例子分散在代码和 chat 里。
- **What changed** — 新增 `algorithm.md`，汇总初排、补排、gap-aware 评分和 12 月 12 日的例子。
- **Why it works** — 规则、实际排程案例和代码入口放在同一处，方便以后核对排房结果。
- **References** — `algorithm.md:1`。

## 2026-12-12 — Gap-aware room assignment

- **Before** — 贪心算法（greedy first-fit）按开始时间逐笔排房，每笔选优先级最高的空房。
- **What changed** — 初排后，系统比较可移动预约的候选房间，选择能提高全天 60/90 分钟房间容量的换房方案，同时保留锁定安排和双人房容量。
- **Why it works** — 挪开夹在两段 30 分钟空档之间的 90 分钟预约，可以把原房连成 150 分钟，按房间时间能接一单 60 加一单 90。
- **Code references** — `app/room_assigner.py:827` 在初排和补排后调用优化，`app/room_assigner.py:850` 计算空档评分，`app/room_assigner.py:934` 决定是否采用候选换房。回归测试见 `tests/test_room_gap_assignment.py:11`（Rm1 空档与锁定）和 `tests/test_room_gap_assignment.py:62`（双人房容量）。

  ```python
  trial_score = self._room_gap_score(trial, window)
  if trial_score > best_score and self._keeps_couple_capacity(occupancy, trial, window):
      best_room, best_score, best_occupancy = room, trial_score, trial
  ```

## 2026-12-12

- **Before** — 协作约定只在原来的 chat 里。
- **What changed** — 在项目根目录新增 `AGENTS.md` 和 `CHANGELOG.md`。
- **Why it works** — 项目协作约定和历次改动都有固定位置，后续可以直接查阅。
- **References** — `AGENTS.md:11` 记录沟通和改动记录的约定，`CHANGELOG.md:1` 是项目改动记录的入口。
