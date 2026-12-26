# 阴影与抗锯齿优化

对 `/Game/LVL_LevelBuild` 和 `/Game/LVL_LevelBuild_Graybox` 做了相同的灯光调整，保留各自材质和现有玩法。两个关卡各检查书房、客厅密码箱、主楼梯、车库、二楼卧室、阳台、蜡烛房、卫生间和黑暗走廊，共 18 个固定视角。

## 实际修改

- 每个关卡的 59 个点光源改为符合灯具大小的 Source Radius：蜡烛 1.5 cm、台灯 5 cm、壁灯 8 cm、条灯 12 cm、顶灯 16 cm、书房顶灯 20 cm。保持原有颜色、阴影开关及亮灭状态。
- 书房 `BP_Light2_C_9` 移到桌子上方，Actor 位置 `(510,1210,800)`、Z 缩放 `1/3`，同步缩短灯具，使实际发光点为 `(510,1210,750)`；强度从 50000 调至 32000。地板的大块桌子投影明显缩小。
- 两盏范围过大的灯收紧照射范围：`BP_Light_C_10` 从约 3189 cm 改为 1200 cm，`BP_Light2_C_4` 从 2000 cm 改为 1350 cm。
- `DefaultEngine.ini` 明确使用现有 TSR（方法 4）；VSM 每像素灯数限制从 16 提高到 32。
- `DefaultScalability.ini` 优化当前使用的中档：VSM 物理页数 512→2048，本地光源 LOD 偏移 1→0，每条阴影射线采样数 2→4；启用 TSR 抗闪烁、重投影并提高历史更新质量。保留原有 71% 渲染比例；未强制全部 Epic，也未开启 Lumen 或光追。

Source Radius 对软阴影的作用参考 [Epic 阴影说明](https://dev.epicgames.com/documentation/unreal-engine/shadowing-in-unreal-engine)；TSR 抗闪烁参考 [Epic TSR 文档](https://dev.epicgames.com/documentation/unreal-engine/temporal-super-resolution-in-unreal-engine)。具体参数按本机 UE 5.6 的 `BaseScalability.ini` 核对。

## 验证与范围

- `Tools/DeathCheckpoint/tune_lighting.py` 保存两个地图后重新加载，确认全部灯光属性确实写入磁盘、两图最终值一致；除书房灯具外，其他 Actor 的变换和数量未改变。
- `Tools/DeathCheckpoint/check_lighting.py` 在两个地图分别运行离屏 PIE，捕获同位置前后画面；最终两图均通过，暗走廊手电开启，其他采样房间手电关闭。
- 优化后两次最终检查日志均无 `One Pass Projection max lights overflow` 或阴影页池溢出。既有的几何矩阵警告仍存在，未在此轮改动其来源几何。
- 报告在 `Saved/LightingAudit/changes.json`、`before_*.json`、`after_*.json`；截图保存在报告列出的系统临时目录，运行截图的日志位于仓库外 `LightingAudit` 目录。
- 这是固定视角画质验证，不是全流程通关、打包版本或独立 GPU 性能基准。软阴影及更大缓存会增加部分 GPU/显存开销，尚未量化；楼梯和木板自身的阶梯轮廓仍是几何形状。
- 首轮基线未拾取手电，黑暗走廊全黑；最终复查先通过实际视线/距离校验调用拾取，再检查手电照明。蜡烛房前后也有拾取物是否已拿走的差别，不将这部分照明变化归因于阴影优化。

关卡原文件备份位于 `Saved/LightingAudit/BeforeLighting_*`。以后修改灯具应继续同步两个地图。

## 客厅白光重做（当前设置）

两个关卡均在保留原有灯具、布局和材质的基础上调整客厅照明，不修改全局曝光或开启全局照明。

- 原先挑廊底面的白色光斑来自近距离点光源的反平方衰减。客厅顶灯、吧台白灯和四盏补光统一改为中性白色，关闭反平方衰减，Falloff Exponent 设为 2，使范围内亮度更均匀、边缘平缓衰减。
- 顶灯 `BP_Light2_C_4` 强度设为 2.5、范围 1700 cm。吧台两组灯每组总强度为 1.0，平均分配给该组现有灯光组件，范围均为 800 cm。这里是关闭物理衰减后的 Unitless 值，不能与旧强度数值直接比较。
- 白光均为 Source Radius 35 cm、Soft Source Radius 55 cm、Specular Scale 0；保留原有阴影开关与亮灭状态。黄色台灯、壁灯保持上一轮设置，保留家具和墙面的原有材质。
- 四盏补光保留在 `Lighting/LivingRoom` 文件夹，补足沙发背面、墙边和挑廊下方。

| 灯光标签后缀 | 位置（cm） | 强度（Unitless） | 范围（cm） |
| --- | --- | --- | --- |
| Sofa West | 850, 250, 405 | 0.5 | 800 |
| Sofa East | 1660, 250, 405 | 0.5 | 800 |
| Cabinet | 1750, 710, 390 | 0.5 | 800 |
| Under Gallery | 1350, 1210, 380 | 0.5 | 800 |

使用 `Tools/DeathCheckpoint/rebuild_living_white_light.py` 应用当前白光设置，运行前先保存并关闭编辑器。脚本备份两张地图，保存后重新加载核对参数、原有 Actor 变换、网格和材质，以及未涉及灯光的属性。备份和记录位于仓库外 `%TEMP%/RE01_LivingWhiteLight_Save_*`。

离屏 PIE 使用挑廊底面近景、客厅总览、沙发背面、吧台、保险箱墙面和楼梯六个固定视角比较。截图和捕获日志位于仓库外 `%TEMP%/RE01_LivingWhiteLight/`。旧的反平方补光方案记录保留在 `%TEMP%/RE01_LivingRoomLighting/`，不再代表当前设置。

## 保持照明布局的性能调整（当前中档配置）

本轮仅修改 `Config/DefaultScalability.ini` 的 `[ShadowQuality@1]`，由两个关卡共同使用：

- `r.Shadow.Virtual.ResolutionLodBiasLocal`：0 → 0.5，小幅降低局部光源虚拟阴影分辨率。
- `r.Shadow.Virtual.SMRT.SamplesPerRayLocal`：4 → 2，减少软阴影采样。
- 保留 2048 阴影页池、4 条阴影射线、移动光源 LOD 偏移、TSR 设置和用户渲染比例。更高及更低画质档位不变。

本轮未修改灯光强度、颜色、照射范围、位置、阴影开关或地图资产；保留原来的材质差异及用户已修改的主关卡。远灯裁剪试验未采用：较激进的设置会让远处壁灯提前消失，保守设置收益不足。没有保存试验中的灯光组件改动。

### 性能验证方式

`Tools/DeathCheckpoint/benchmark_light_performance.py` 启动临时 PIE，从磁盘读取最终配置并断言生效，然后在同一进程、同一视角依次运行旧 / 新 / 新 / 旧设置。每段预热后采集 180 帧，汇总脚本去除首尾行后每组得到 324 个有效 GPU 样本，使用中位数。结束后还原进程启动设置，不保存地图。

测试设备为 RX 9070 XT；中档阴影、100% 渲染比例、固定 1013×549 PIE 视口、关闭 VSync 和帧率限制。命令行虽然请求 1920×1080，但实际捕获视口为 1013×549，以下不是 1080p 或打包版帧率测试。每个关卡独立测量，未同时运行两个 GPU 测试。

| 关卡 | 视角 | 旧 GPU 耗时 ms | 新 GPU 耗时 ms | 减少 |
| --- | --- | ---: | ---: | ---: |
| LVL_LevelBuild | 客厅 | 7.493 | 6.997 | 6.6% |
| LVL_LevelBuild | 二楼书房 | 5.901 | 5.716 | 3.1% |
| LVL_LevelBuild | 楼梯 | 5.761 | 5.274 | 8.4% |
| LVL_LevelBuild_Graybox | 客厅 | 8.535 | 8.091 | 5.2% |
| LVL_LevelBuild_Graybox | 二楼书房 | 6.888 | 6.707 | 2.6% |
| LVL_LevelBuild_Graybox | 楼梯 | 5.834 | 5.359 | 8.1% |

主关卡完整 CSV、截图和启动配置记录：`D:/UE_PerfReports/20261224_211126/`。主关卡截图检查保留了远处壁灯、整体亮度及白板/楼梯的主要阴影轮廓；软阴影细节会略有变化。显存没有稳定下降，不宣称省显存；未测量整机功耗。固定视角收益不等同于全流程或其他显卡上的收益。

灰盒关卡对应结果：`D:/UE_PerfReports/20261224_211254/`。两个关卡均验证从磁盘读取的中档配置为 LOD 0.5、采样 2，完成全部 12 段采样并正常退出；六个视角的前后截图检查通过，保留各自美术表现。最终两张地图文件的 SHA256 与最终验证前相同，本轮没有保存或替换地图。

测试仍会出现项目已有的不可逆变换矩阵警告，部分采样阶段出现非 Nanite 阴影任务队列溢出提示。本轮没有改动其来源几何，也没有以隐藏日志作为修复。

重新打开编辑器即可读取共享配置，无需编译 C++ 或手动修改两个地图。已存在于 Downloads 的打包程序不会自动更新，需重新打包才会包含本轮配置。
