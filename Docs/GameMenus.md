# 开始与暂停菜单

打开 `LVL_LevelBuild` 后点击 Play，首先显示开始菜单。点击“开始游戏”或按 Enter / 空格进入游戏；开始前世界处于暂停状态。

- 游戏中按 Esc 或反引号（`，数字 1 左边的键）打开暂停菜单。
- 暂停后点击“继续游戏”，或按 Esc / 反引号 / Enter / 空格恢复。
- 两个菜单都有“退出游戏”。在 PIE 中退出当前测试，在独立游戏中退出程序。
- M 仍然打开/关闭地图。在地图中按 Esc 或反引号，会关闭地图并进入暂停菜单，世界保持暂停。
- 开始/暂停菜单显示时，M 不会另开地图。开始界面的 Esc / 反引号不会绕过“开始游戏”。按住键产生的重复事件不会反复切换菜单。

主关卡已放置菜单控制 Actor `GameMenus`。玩家、父类、敌人、门和既有 HUD 保持原样。菜单使用现有主关卡作为背景，不需要切换到单独菜单关卡。

## 编辑

- `Content/UI/Menu/WBP_GameMenu`：UMG 布局，中文按钮，开始/暂停两种文字状态，继续、退出及键盘事件。
- `Content/UI/Menu/BP_MenuInput`：BeginPlay 打开开始菜单；监听 Escape/Tilde；创建暂停菜单。
- `Content/UI/Map/WBP_FullMap`：新增 `PauseFromMap`，键盘事件分别处理 M 和 Esc/Tilde，保留地图投影与探索逻辑。

## 门提示

门提示现在由门蓝图自己拥有的 `DoorPromptText` TextRender 组件实现，组件文字为 `press e to open`，位置在门上方。`BP_Door`、`BP_Door1`、`BP_Door2`、`BP_Door_OneSide` 和 `BP_Door_WithKey` 都已加入该组件。提示显示/隐藏接在门原有的玩家 ActorBeginOverlap/ActorEndOverlap 链上，所以它与真正启用 E 开门的碰撞范围一致；原有开门、钥匙门和单侧门逻辑保持不变。

门提示的 PIE 检查脚本为 `Tools/DoorPrompt/test_door_text_render_pie.py`，结果写入 `Saved/DoorPrompt/door_text_render_pie_results.json`。

受限门按 E 的临时反馈：`BP_Door_OneSide` 在原有 `othersideopened?` 为 false 时显示 `Cannot open from this side`（字号 5）；`BP_Door_WithKey` 在 `Unlocked?` 为 false 时显示 `Key required`。正反两面同步替换，使用 Retriggerable Delay 在最后一次按键 1.5 秒后恢复 `press e to open` 和字号 8。成功开门立即恢复普通提示，离开范围仍按原逻辑隐藏。单侧门的禁止侧现在也启用输入，但 E 的开门路径由原有许可变量保护。运行时均为原生蓝图节点。

两关卡共用以上资产，已分别在 `LVL_LevelBuild`、`LVL_LevelBuild_Graybox` 的临时 PIE 中验证禁止侧/允许侧、无钥匙/错误钥匙/正确钥匙、重复按键重新计时、超时恢复及离开隐藏。测试调用已编译的 E 按键绑定；未进行物理键盘手动测试。脚本：`Tools/DoorPrompt/test_denied_feedback.py`，结果：`Saved/DoorPrompt/feedback_LVL_LevelBuild.json` 和 `feedback_LVL_LevelBuild_Graybox.json`。

双面位置修正：`DoorPromptText` 位于门局部 `(7,-70,135)`、Yaw=0；其子组件 `DoorPromptTextBack` 位于门局部 `(-7,-70,135)`、Yaw=180。两面都居中在把手上方，WorldSize=8，使用 `M_DoorPromptText` 无光照白色文字材质。背面继承正面的显隐。已检查关卡中门实例的组件位置、朝向和字号，并在临时 PIE 中验证靠近两侧及离开显隐。实际游戏渲染截图位于 `Saved/DoorPrompt/DoorFront.png` 和 `DoorBack.png`。

菜单运行时完全由原生蓝图节点实现，父类是 UserWidget / Actor。离线生成插件仍默认禁用，不需要运行时 C++ 菜单类。

## 项目快捷键

`Config/DefaultInput.ini` 将控制台从 Tilde 移到 F10，让反引号留给暂停。

`Config/DefaultEditorSettings.ini` 使用 UE 的 ProjectDefinedChords 将本项目的“停止 PIE”设为 Shift+Esc，避免 Esc 暂停被编辑器拦截。编辑器工具栏 Stop 按钮照常可用。该配置随项目保存，不改引擎安装目录或用户全局快捷键文件；用户自定义的同名快捷键可能优先于项目默认值。

## 重建与验证

编辑器生成代码：`Plugins/MapBlueprintAuthoring/Source/MapBlueprintAuthoring/GenerateGameMenus.inl`。
编译编辑器工具后，使用 `-EnablePlugins=MapBlueprintAuthoring -run=MapBlueprintAuthoring -Menus` 重建。重建会覆盖工具创建的两个菜单蓝图，并替换地图的 `OnKeyDown` / `PauseFromMap`，请先备份手工修改。完整重建地图后，应再执行一次 `-Menus` 恢复菜单快捷键集成。

后台测试脚本为 `Tools/MenuAuthoring/test_menus_pie.py`；结果写入 `Saved/MenuAuthoring/menu_pie_results.json`。只操作临时 PIE 实例，不保存测试位移或游戏进度。

修改前备份目录记录在 `Saved/MenuAuthoring/backup_path.txt`。

2026-11-22 验证结果：

- 开始菜单、暂停、继续、与地图互斥、暂停时游戏时间冻结和退出 PIE，共 32 项通过。
- 离屏 PIE 使用已编译蓝图的真实 `OnKeyDown` 事件测试 Esc、Tilde、Enter、SpaceBar、M 及重复按键，共 23 项通过，其中包含开始/暂停两张真实 UMG 图片的渲染检查。读取 UE 当前活动快捷键，确认停止 PIE 为 `Shift+Escape`；实际控制台绑定为 F10。
- 原有地图 29 项探索/门状态、22 项开关/暂停和 77 项方向/位置检查重新通过，共 128 项。总计 183 项通过，日志未出现蓝图运行时错误。
- 截图：`Saved/MenuAuthoring/StartMenu.png`、`PauseMenu.png`；按键结果：`Saved/MenuAuthoring/menu_key_results.json`。中文可读，按钮未截断。窗口检查被桌面上的全屏程序遮挡，所以本轮没有执行物理键盘/鼠标手动测试，采用离屏渲染及 UE 事件测试。
- 新增开始/暂停菜单蓝图，并在五种现有门蓝图中加入 TextRender 与提示显隐节点；修改主关卡以放置菜单 Actor，未改动敌人、门的原有开门规则或 UI 的其他资产。

`MenuValidationLibrary` 只属于默认禁用的编辑器测试插件，用于注入 UE 控件事件、读取按键配置和导出 UMG 图像。游戏蓝图不引用该测试类。正常项目编译及运行不需要启用生成/测试插件。未验证打包发行版或多人游戏。
