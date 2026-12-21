# PVC 赛道工作室 · GateCar V2 插件

把 [wwumingxu/PVC-Simulator](https://github.com/wwumingxu/PVC-Simulator) 的 **PVC 元件赛道拼装台、米制几何校验、设施布置与三维自由预览**，适配为 [qq735/gatecar-simulator](https://github.com/qq735/gatecar-simulator) 的独立 V2 插件。不是重新发布完整模拟器。原作者 wwumingxu；本仓库由 chenlz125 做插件适配与维护。

顶部 **「PVC 赛道工作室」与「场地工作室」同级**，在 GateCar 内打开，无需外部编辑器或另一套服务器。不修改宿主源码。

拼装、预览、取像、自动保存和试跑都在 **APP 内** 完成；运行时不打开外部浏览器、不连接外部网页/CDN、不启动独立模拟器。Three.js 和车模随插件打包，JSON/PNG 只是可选的导入导出文件。

1.0.2 修复“点击试跑看起来没有反应”：应用完成后同时同步主仿真工作区的地图和三维画面。升级后无需重新打开整个 APP 页面。

![与场地工作室同级的入口](docs/pvc-navigation.png)

## 用来做什么

- 拼装直道、左右弯、左右环岛、八字环岛、十字路口和十字圆环。保留上游吸附、对齐、伸缩、旋转、多选、组合复制粘贴及撤销重做。
- 在道路上放置坡道、红砖和发车斑马线；检查接头、路线闭合及设施位置。路宽 45 cm，最多 200 个道路元件、800 段图元、中心线总长 300 m。
- 在 GateCar 文档存储中自动保存工程，重新打开或刷新可恢复。支持工程 JSON 导入导出、赛道 JSON 和 PNG 下载。打开未闭合草稿也可预览和导出 PNG。
- 在三维场景中点击放车，使用 WASD/方向键移动；实时查看 GateCar 原生 **80×60 平面灰度相机**，调整高度、俯角和水平视场。没有 WebGL 时保留二维俯视与相机。
- 将已闭合赛道应用到三轮差速或四轮舵机的原生仿真，使用原生运行、相机及回放流程。已应用赛道保留最近 12 份供预览库再次打开。

![拼装界面](docs/pvc-editor.png)
![三维预览与原生相机](docs/pvc-preview.png)

## 来源、许可与适配范围

固定来源提交：[PVC-Simulator@f64e8b778b77660ec1f86355d3745e199632908a](https://github.com/wwumingxu/PVC-Simulator/tree/f64e8b778b77660ec1f86355d3745e199632908a)。优先直接复用已有代码：

| 上游内容 | 本插件中的处理 |
| --- | --- |
| `gatecar-map-editor/pieces.js`、`feature-ui.js` | 原样复制，保留元件模型、编辑规则和设施面板 |
| 上游 `pieces.test.js` | 复制 47 项测试，只调整 require 路径 |
| 编辑器 HTML/CSS、`workshop.js`、自由预览与 Three.js 场景 | 保留编辑交互与绘制；替换独立服务器地址、返回跳转、存储、相机接口并补充资源释放 |
| `editor_course.py` 中 7 个校验/采样函数 | 原样提取到 `pvc_vendor/geometry.py`，独立验证图元、闭合、发车点与设施 |
| `editor_fixtures.py`、`ramp_profile.py`、`track_bricks.py`、`terrain_camera.py` | 复制并改为包内相对导入；用于设施校验、坡道轮廓及依赖，不替换宿主物理引擎 |
| `pvc-scene.js`、`track-png.js`、`course-labels.js`、Three.js、车模 | 复用场景、俯视 PNG、赛道名称与 MIT 资源 |
| V2 清单、入口、存储/相机/应用桥、生命周期、验证与文档 | 本次新增适配；主导航装载方式参考 chenlz125/gatecar-thread-the-needle 的 V2 编辑器 |

逐文件源路径、来源 SHA-256 和修改状态见 [SOURCES.json](docs/SOURCES.json)。版权和第三方说明见 [LICENSE](LICENSE)、[NOTICE.md](NOTICE.md)、[上游完整声明](docs/PVC-UPSTREAM-NOTICE.md)。本插件整体及 GateCar V2 适配代码采用 [GNU GPL 第 3 版](LICENSE)（`GPL-3.0-only`）。[上游原始许可](docs/PVC-UPSTREAM-LICENSE.txt) 及 Three.js 的许可继续适用于各自的代码。

**不包含 USTB 控制器。** 上游随附的北科大算法源自 [BiliLBD/USTB_Swan](https://github.com/BiliLBD/USTB_Swan)，其算法及预编译文件有独立授权范围，本插件没有复制或下载该控制器，也不沿用其名称宣称视觉效果。

**能力边界：** 坡道保留参数和真实轮廓三维展示；当前 GateCar 宿主取像与动力学按平面处理，不模拟上坡俯仰、重力或悬架。应用赛道会暂停并复位，切换为 **理想演示**，清除当前用户控制器选择；演示使用路线真值，不是视觉循迹。需要视觉试跑时，在宿主中另选已有控制器或导入自己的代码。预览不会启动仿真，也不会控制实车。车模只用于示意，不能作为标定依据。

## 安装和使用

需要 GateCar **1.4.3 或更新版本且具备 V2 服务和默认工作台**。已验证宿主固定提交 `d323eddf6a9e6dd02d5456fbca95a3cd8801b42f`。依赖宿主现有 NumPy、Shapely、SciPy；插件无需额外 pip 安装、编译器或启动命令。

1. 下载本仓库 ZIP，或在 GateCar 插件市场检查本仓库 GitHub 地址。
2. 安装后启用 **PVC 赛道工作室**。场地工作室是可并存的另一插件，不是本插件依赖。
3. 点顶部入口，选择「新建 → 基础椭圆」或其他样例，也可打开原 PVC 工程 JSON。
4. 修改元件；用「赛道库 · 自由预览」观察图像。闭合检查通过后点「去仿真试跑」。
5. 返回宿主运行区，选择理想演示或自己的控制器后启动。切换车型后可重新从编辑器应用赛道。

草稿保存在 `storage.documents` 的 `pvc-workshop-draft`，试跑库在 `pvc-workshop-courses`。多窗口冲突保留独立副本并提示下载，避免覆盖其他窗口。工程及包含副本的草稿文档上限 2 MB；建议在复杂修改前下载工程备份。预览至多 16 个，闲置 5 分钟后回收；关闭预览立即释放当前会话。

## V2 契约

- 清单：`gatecar.plugin.v2`；入口 `setup(ctx)`；提供 `ui.editor.pvc-workshop@1.0.0`。
- 显式注入 `transport.http`、`storage.documents`、`simulation.session`、`application.workbench`，均 `>=1.0.0`。
- 界面是 `gatecar.ui.v1` 的 `editor`，ES module 导出 `mount(ctx)`，全部资源由带代际的 UI 资产表发布。变更请求携带 `_ui.service/generation`，由宿主拒绝失效代际。
- 路由、模块命名空间、导航按钮、对话框、监听器、预览定时器、WebGL、纹理及 ResizeObserver 都按生命周期撤销。没有独立服务器、后台线程、全局 sys.path 修改或宿主文件覆盖。已接受的请求可能在停用时完成。
- 这是可信本机代码插件；同源 iframe 用于布局，不是安全沙箱。几何适配使用当前宿主原生引擎加载的 `track.Track` 校验与相机实现，兼容打包版 APP 的模块名称，升级宿主后需复测。

### 从 1.0.0 升级

1.0.0 在部分打包版 APP 中会因 `No module named 'threewheel.track'` 启用失败。1.0.1 已修复；请在 APP 的社区源刷新后安装/更新至 1.0.1，再启用。无需安装 Python 包或修改 APP 文件。工程存储键不变。

## 复现验证

```powershell
$env:PVC_HOST_ROOT='C:\path\to\unmodified-gatecar-simulator'
$env:PVC_SCENE_PLUGIN_ROOT='C:\path\to\gatecar-thread-the-needle' # 可选，用来验证同级入口
$env:PVC_EVIDENCE_DIR='build/evidence'
python -m pip install -r "$env:PVC_HOST_ROOT/requirements-dev.txt"
python -m playwright install chromium --only-shell
node --test tests/pieces.test.cjs
python -m pytest tests -q
```

Windows 的冻结 EXE 检查（需要 PyInstaller 6.22.3）：

```powershell
python -m pip install pyinstaller==6.22.3
python tools/build_frozen_probe.py --host "$env:PVC_HOST_ROOT"
$env:PVC_PLUGIN_ROOT=(Get-Location).Path
& ./build/frozen/dist/pvc-frozen-probe/pvc-frozen-probe.exe
```

该 EXE 使用真实宿主 Application 和插件安装/启用流程，在不提供 `threewheel.track` 的情况下调用相机取像；这是可复现的冻结进程验证，不等同于在用户现有 EXE 中操作。

浏览器验收真实安装 ZIP，操作几何修改/撤销、工程与 PNG 下载、相机位置变更、应用、恢复和停用。双车型集成测试从独立宿主启动，校验试跑、坏地图保留原场景、停用/重新启用和旧代际拒绝。隔离进程回归测试会禁用 `threewheel.track` 别名，实际安装/启用/停用插件，重现打包版模块命名限制。CI 在 Windows、Ubuntu 上复现，不将本机运行视作跨平台测试结果。

`tests/test_scene_refresh.py` 先等待旧场地在主工作区完整载入，再通过两个工作室应用场地，核对标题、米制长度、地图 SHA-256 和三维渲染器的道路多边形；双车型均覆盖。
