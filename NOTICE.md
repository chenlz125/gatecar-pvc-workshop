# 来源与版权说明

本插件由 chenlz125 把 wwumingxu 的 PVC-Simulator 中的 **元件赛道编辑器、几何/设施校验和自由预览** 插件化，以供 qq735/gatecar-simulator 的 V2 宿主安装使用。不是 PVC-Simulator、GateCar 或北科大团队的官方版本，也不主张上游代码的原创权。

- 上游项目：https://github.com/wwumingxu/PVC-Simulator
- 固定来源提交：f64e8b778b77660ec1f86355d3745e199632908a
- 上游贡献者：wwumingxu / PVC-Simulator contributors；原始许可全文见 [PVC-UPSTREAM-LICENSE.txt](docs/PVC-UPSTREAM-LICENSE.txt)。
- 上游自身基于 GateCar Simulator（qq735）：https://github.com/qq735/gatecar-simulator ，上游标注基线 529b5838c090be5f1e2f42dffe08c4943353f14d。GateCar contributors 的 MIT 版权声明继续保留。
- 当前适配/验证宿主：qq735/gatecar-simulator@d323eddf6a9e6dd02d5456fbca95a3cd8801b42f。
- 主导航的 V2 编辑器挂载方式参考 chenlz125/gatecar-thread-the-needle@eb19268a9b3350a07e45bdf60de9be883d9c1cb5，该提交的许可见[原始声明](https://github.com/chenlz125/gatecar-thread-the-needle/blob/eb19268a9b3350a07e45bdf60de9be883d9c1cb5/LICENSE)。
- Three.js / GLTFLoader / OrbitControls / BufferGeometryUtils：MIT，版权声明见 ui/vendor/LICENSE_three.txt；资源随上游复制。车模沿用上游所述 GateCar V11 MIT 资源，仅作布局示意。

完整上游声明见 docs/PVC-UPSTREAM-NOTICE.md；逐文件复制与改动记录见 docs/SOURCES.json。

本次新增：V2 清单与装载入口、宿主服务适配、代际请求、原生平面相机、几何转换、草稿存储、主导航、资源清理及测试文档。Copyright (c) 2026 chenlz125 (GateCar V2 plugin adaptation)

本插件整体及上述新增适配代码采用 [GPL-3.0-only](LICENSE)。分发时请一并保留本文件、上游许可及相关第三方声明。

**没有分发北科大 USTB 控制器及预编译二进制。** PVC-Simulator 的该部分来自 BiliLBD/USTB_Swan@a7719e643c5a7d207ba0f3e41ccc433411461d2a，授权及署名须遵循原作者规定；本插件不把上游特定授权解释成自己的再分发许可。上游声明提及该部分不代表本包包含它。

坡道仅保留编辑参数与三维轮廓。GateCar 原生平面模型不提供本插件的坡道动力学；相机面板没有 USTB 调试结果。适配不含独立模拟器服务、整套宿主或替换物理引擎。
