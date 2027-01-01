# 两层全屏地图原型

## 直接使用

打开 `LVL_LevelBuild`，点击 Play，在开始菜单中点击“开始游戏”，然后按 **M**。

- 打开地图时暂停游戏，显示鼠标。
- 默认显示玩家所在楼层；点击 **1F / 2F** 查看另一层。
- 绿色菱形和 `YOU` 是玩家位置。查看另一楼层时隐藏玩家标记。
- 再按 **M** 或点击 **M CLOSE**，关闭地图并继续游戏。按 **Esc** 或反引号会切到暂停菜单，保持暂停；再按 Esc / 反引号继续游戏。
- 若游戏已被其他菜单暂停，M 不会再打开地图。
- 从车旁开始时只显示院外（OUTSIDE）。前院（FRONT YARD）、沿墙连接铁皮洞与木围栏缺口的侧通道（SIDE PASSAGE）、后院（BACK YARD）和室内房间分别探索后才显示。室外区域归入 1F。死亡重试时，探索进度恢复到触发记录点的时刻。
- 开局可从车旁向公路走约 3 米。碰到边界并继续向外走时，`UHouseInteractionSubsystem` 显示一排半透明叉号。退开后保持 3 秒，再用 2 秒淡出。淡出不影响碰撞。向房子一侧绕过木路障（X < 6110）后屏障解除，回到开局记录点时恢复。
- 门口的短色条表示**从该房间一侧能否开启**：绿色可开，红色不可开。单侧门可能一边绿、一边红；尚未探索的另一边不显示标记。颜色不代表门当前打开还是关闭。

正式与灰盒关卡均已放置 `Full Map - M key`，不需要手动接线、改玩家父类或添加组件。其他关卡如果需要此功能，应单独布置一个 `BP_FullMapInput`，并提供该关卡对应的底图和坐标参数。

## 蓝图资产

全部运行时资产位于 `Content/UI/Map`：

| 资产 | 用途 |
| --- | --- |
| `BP_FullMapInput` | 独立 Actor；BeginPlay 启用玩家输入，M 调用 ToggleMap |
| `WBP_FullMap` | UMG 界面、楼层切换、坐标换算、关闭和恢复输入 |
| `T_MapFloor1` | 一楼墙体截面底图 |
| `T_MapFloor2` | 二楼墙体截面底图 |
| `BP_MapRoom` | 记录房间是否被探索，检查玩家脚底是否进入该房间的区域 |
| `BP_MapDoorSide` | 只读关联原有门和房间，判断从房间这一侧能否开门 |
| `T_MapRoom101` 等 | 按真实房间边界裁切的透明底图，未探索时隐藏整块 |

地图显示与探索记录由原有蓝图负责。隐藏门由共享的 UHiddenDoorSubsystem 单独控制。

## 隐藏入口与封闭空间

106 室保持独立探索。楼梯后方的 BP_Door1 保留实体碰撞，进入范围不会启用原来的 E 键或显示提示。未来拾取线索时，通过 Get World Subsystem 获取 HiddenDoorSubsystem 并调用 CollectHiddenDoorClue。此后玩家在触发区内按 E 可打开通道。重载关卡时重置。地图始终按连续墙面绘制，两侧都不显示门标记。109 是封闭空腔，地图面板始终透明。

## 修改房间名字

当前版本显示英文房间用途名称，带文字描边；名称随所属房间探索后显示，未探索区域不提前显示名称。封闭空腔 109 仍保持隐藏。

名称配置在 `Tools/MapAuthoring/room_names.json`。修改后在 UE Python 命令行运行 `Tools/MapAuthoring/apply_room_names.py`，只更新共享 `WBP_FullMap` 的文字和探索布局元数据，不重建底图或改变探索逻辑；两个关卡共用该界面。`build_exploration_layout.py` 也读取此配置，重建时不再恢复 ROOM 编号。

一楼：101 KITCHEN、102 STORAGE、103 LIVING ROOM、104 HALLWAY、105 BATHROOM、107 LAUNDRY ROOM、108 GARAGE；106 使用通用名称 BACK ROOM，110 为 STAIRS。

窄走廊标签顺着通道竖排，小房间使用较小字号，防止房间面板裁掉文字。重新生成地图后再次执行 `apply_room_names.py`，恢复这些标签排版。

二楼：201 STUDY、202 BEDROOM 1、205 BEDROOM 2、208 BEDROOM 3，203/206 为 BATHROOM，204/210/211 为 HALLWAY，209 为 BALCONY。207 暂按第三间卧室的附属分区同名标为 BEDROOM 3；仅共享名称，不合并探索区域。

打开 `WBP_FullMap` → Designer → Hierarchy，找到 `Floor1Layer` / `Floor2Layer` 下的 `RoomPanel_101` 等房间面板，其中 `RoomName_101` 等是房间文字。修改 Text 和位置，然后 Compile / Save。
这些文字是可编辑的 UMG TextBlock，没有烘焙进图片。狭小房间可以使用短名字或换行，并调整字号。

## 坐标与楼层

两层共享俯视投影：世界 +X 向左，+Y 向上。它对应 UE 俯视相机朝下（Pitch=-90、Yaw=90）的画面，保留原地图上下方向，修正左右镜像。房间图片、标签位置、门侧标记与玩家使用同一方向；文字本身不翻转。

- `MapMaxX = 2250`
- `MapMaxY = 1800`
- `MapScale = 0.24`，用于 696 × 780 的地图容器
- `UpperFloorStartZ = 490`
- 图像范围 X = [-650, 2250]，Y = [-1450, 1800]

UMG 坐标：`U = (MapMaxX - WorldX) × MapScale`，`V = (MapMaxY - WorldY) × MapScale`。旧版 `MapMinX` 变量保留兼容，但玩家位置计算已不再使用它。

以上是室内底图坐标。`Source/RE01/OutdoorMap.cpp` 在打开地图时将一楼底图与玩家标记一起向右移 240 个布局单位，室外沿 X 分段缩放，让较长的车道也能显示。两个关卡共用区域边界，车的位置依据各关开局记录点计算。移动围栏、车道或房屋外墙时需同步检查 `DiscoverGrounds` 和 `FGroundPlan`。

玩家脚底高度 = Actor Z − 胶囊体半高。脚底达到 490 时显示二楼；否则显示一楼。
当前位置在每次打开地图时刷新，游戏暂停期间无需持续 Tick。楼梯中途按上述高度阈值归层；这是两层原型，不是房间体积判定。

## 底图范围与限制

两层使用正式关卡的 UE 正交深度图和 BSP 切面（Z=395、695），共用同一投影。灰盒和正式关卡使用相同的地图 UI，场景本身保留各自材质。
墙体是静态底图：移动墙体或改变布局后需要更新图片和探索区域。家具来自俯视深度图，不追踪移动的敌人。门的可开启状态会在每次打开地图时从实际门实例读取。

## 更新带阴影的底图

使用 UE 编辑器加载 LVL_LevelBuild，启用 PythonScriptPlugin 并用 -ExecutePythonScript 运行 Tools/MapAuthoring/capture_relief.py。脚本在系统临时目录输出深度图与墙体数据。房间边界变化时先按下文重建探索遮罩。运行 `python Tools/MapAuthoring/render_relief.py <外部捕获目录>`，再执行 MapBlueprintAuthoring 的 -FixProjection 将透明图块和样式写入现有 UMG。只运行旧版平面图生成工具会覆盖阴影图。

## 房间探索与门状态

主关卡已布置 21 个 `BP_MapRoom` 房间/走廊/楼梯/阳台区域，以及 50 个 `BP_MapDoorSide`，关联现有 26 扇门。无需手动配置这些现有实例。

`BP_MapRoom` 每 0.1 秒检查一次玩家脚底是否位于自己的区域中，探索后保持 `bDiscovered=true`。地图打开时再次检查当前位置。区域采用多个 Box 范围的并集，长廊和 L 形房间不会简单使用一个大包围盒穿墙发现相邻房间。房间按脚底 Z 区分两层。

`WBP_FullMap.RefreshExploration` 按房间的 `DisplayIndex` 显示对应面板，未进入房间的墙体、名称和门标记全部隐藏。进度存在关卡中的房间 Actor 上，重新创建地图 Widget 不会丢失进度。

门状态不修改现有门蓝图：

- 普通门读取当前关卡已有交互区域确定哪一侧可接近开门。当前 `BP_Door2` 的触发范围只在一侧，因此房间内侧标红。
- `BP_Door_WithKey` 读取原有 `Unlocked?`，未解锁红色，解锁后绿色。
- `BP_Door_OneSide` 的允许侧由原有 `colide4` 位置确定。允许侧绿色，另一侧在原有 `othersideopened?` 为 false 时红色，变为 true 后绿色。
- 原有单侧门的实际行为是**碰到允许侧的 colide4 就解除单侧限制**，不需要等按 E；地图同步这个既有规则。
- 只在已探索房间一侧绘制门标记；解锁门本身不会提前显示门后的房间。

区域和关联数据位于 `Tools/MapAuthoring/Generated/Exploration/exploration_layout.json`。如果移动门、调整门的触发范围，或者改变门的开锁规则，需要更新对应地图配置；并非自动支持任意新增门蓝图。`bAllowedFromRoom` 可在门标记 Actor 实例上调整，`RegionCenters / RegionExtents` 可在房间 Actor 上调整（世界坐标，Extents 为半尺寸）。

## 离线生成工具

`Plugins/MapBlueprintAuthoring` 是用于导出 BSP、生成蓝图节点及 UMG 的编辑器工具，默认禁用，项目 `.uproject` 未启用它。正常运行或打包地图不需要这个插件。

`Tools/MapAuthoring/render_floorplans.py` 使用 Pillow 和 Shapely 生成底图，读取 `Saved/MapAuthoring/brush_geometry.json`，输出 `Tools/MapAuthoring/Generated`。
需要更新几何时，可编译编辑器工具并运行 `-EnablePlugins=MapBlueprintAuthoring -run=MapBlueprintAuthoring` 导出，再运行 Python 生成图片，最后使用 `-Generate` 重建地图资产。

探索版继续运行 `-InspectDoors` 导出门状态连线及实例，再运行 `Tools/MapAuthoring/build_exploration_layout.py` 分割房间，最后运行 `-Explore` 生成探索逻辑和关联实例。正常游戏不需要运行这些工具。

更新现有地图时，重建探索遮罩后需要运行上文的 `render_relief.py`，最后用编辑器命令行 `-EnablePlugins=MapBlueprintAuthoring -run=MapBlueprintAuthoring -FixProjection`。这个命令更新地图纹理、UMG 元素位置和透明度、文字描边及 `RefreshMap` 的 X 投影，保留探索图表、门状态图表及关卡实例。

**重建会覆盖地图工具创建的蓝图和房间标签。** 在 Designer 中手工改过的名字、布局或节点请先备份；也可仅重新导入两张纹理。首次修改前的关卡副本保存在 `Saved/MapAuthoring/Backup/LVL_LevelBuild.before_map.umap`，Saved 目录不纳入版本控制。

## 已验证

2026-11-21 镜像修复后重新验证：默认禁用编辑器生成插件的项目编译成功，`WBP_FullMap` 编译 0 errors / 0 warnings。三个独立后台 PIE 会话合计 128 项通过（77 项方向及位置、29 项探索及门状态、22 项地图开关及暂停）。方向参考使用 UE 自身旋转 API 构造的俯视相机基向量，避免仅用同一套错误投影互相校验。

- `Tools/MapAuthoring/test_map_projection_pie.py` 验证两层地图手性、21 个房间的玩家/标签/图片对齐、50 个门标记所处门侧、文字与容器正向缩放。结果：`Saved/MapAuthoring/projection_pie_results.json`。
- 核对修复前后 550 个 Content 文件的 SHA256：仅 `WBP_FullMap` 和 23 张地图纹理变化。主关卡、玩家、敌人、门、探索 Actor 和输入蓝图均未改动；21 个房间区域及门侧可开规则保持一致。
- 本轮采用后台 NullRHI PIE 验证逻辑和实际 UMG 位置，并查看了生成底图；未重新执行可见窗口下的手动按键测试。下列按键/鼠标检查是此前版本的验证记录。

- UE 5.6.1 Development Editor 编译成功，禁用生成插件时项目也编译成功。
- 两个地图蓝图最终编译均为 0 errors / 0 warnings。
- 在实际主关卡 PIE 中执行 `Tools/MapAuthoring/test_map_pie.py`，22 项检查通过：暂停/恢复的真实游戏时间、两层自动判断、位置投影、跨层隐藏标记、反复开关、鼠标显示和其他暂停保护。
- 实际按键检查：M 打开、M 关闭、点击二楼后 M 仍能关闭、Esc 返回游戏；鼠标点击关闭按钮也恢复游戏。
- 实际鼠标检查：切换一楼/二楼，二楼底图显示正常，玩家位于一楼时二楼不显示标记。
- 结果保存在 `Saved/MapAuthoring/map_pie_results.json`；生成日志为 `Saved/Logs/MapGenerate.log`。
- 探索版在重新载入主关卡的后台 PIE 中完成 29 项检查：初始所有房间及门隐藏、地图关闭时自动探索、仅显示进入过的房间、跨层与反复开关保留进度、普通门可达侧判断、单侧门真实 `colide4` 重叠解锁、钥匙门错误/正确 KeyIndex 的原生蓝图事件、解锁不提前探索门后房间、关闭后恢复游戏。
- 探索版结果：`Saved/MapAuthoring/exploration_pie_results.json`；日志：`Saved/Logs/MapExplorationTest.log`。没有发现蓝图运行时错误。
- 离线核对 21 个房间的标签点都只落入自己的探索区域，50 个门侧标记都关联同楼层房间。

测试只移动 PIE 临时玩家，不保存测试位移。没有测试打包后的独立发行版或多人游戏。

## 门信息与楼层解锁

`MapKnowledge.inl` / `-MapKnowledge` 在现有蓝图上追加规则，不重建地图底图或房间文字。
- 房间未探索时不显示该房间；邻近已探索房间的门可以显示两侧标记，未知侧为灰色。
- 进入房间只显示灰色门标记，不透露通行状态；在交互范围内按 E 尝试后才确认该侧的红/绿状态。实际开门执行到门板取消碰撞后记录 `MapDoorOpened`，两侧都变绿，记录保持到本次游戏结束。
- 二楼按钮默认折叠；任一二楼地图房间被探索后显示，下楼后仍保留。
- 移除 Description、Legend、MapNotes 的说明文字。
- `Tools/DoorPrompt/hide_entrance_inside_prompt.py` 只隐藏两个关卡中 `BP_Door2_C_1` 朝室内的 TextRender（Hidden In Game），保留室外提示和原开门行为。
- `Tools/MapAuthoring/test_map_knowledge.py` 在临时 PIE 中检查这些规则，报告和预览写入系统临时目录。

入户门特例：两个关卡的 `BP_Door2_C_1` 所属地图侧启用 `bOneUseEntrance`。其开门记录用于确认门状态，但不会再覆盖成绿色；室内侧沿用不可通行的红色。普通门仍保持开门后两侧变绿。此改动只调整地图判定，不改门本身的开关逻辑。
