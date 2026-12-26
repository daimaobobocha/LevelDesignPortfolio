# 客厅密码箱

- `/Game/LVL_LevelBuild` 和 `/Game/LVL_LevelBuild_Graybox` 的客厅东侧柜台上各放置一个 `Code Safe - Living Room`，位置 `(1890, 410, 305)`，朝向西侧过道。两个关卡保留原有材质与其他 Actor 的位置。
- 距离箱子约 2 米内、准心对准箱子时显示 `press F`。按 F 打开密码界面并暂停游戏。
- 密码暂为 `0000`。键盘数字、小键盘数字或屏幕按钮均可输入；Enter 或 Unlock 提交，Backspace 或 Delete 按钮退一位，键盘 Delete 或 Clear 按钮清空输入。
- 错误密码保持上锁并提示重试；Esc、F、反引号或 Back 按钮关闭界面并恢复游戏。
- 正确密码打开箱门，关闭界面并恢复操作；本次游戏内保持打开。箱内放置车库钥匙，准心对准、1.5 米内按 E 拾取；开箱不会自动获得钥匙。未接入跨游戏存档。
- 车库钥匙仍为原 Actor `BP_Key_C_1`、`KeyIndex=2`，附着在保险箱上，金属钥匙网格位于箱内底板上方 `(1890, 410, 309.8)`。`bRequiresSafeUnlock=true`，`RequiredSafe` 指向该关卡的保险箱；保险箱未解锁或引用无效时，钥匙不显示拾取提示，也不能通过 E 提前拾取。其他钥匙默认不要求保险箱。
- 原车库钥匙柜面位置放置红色手提工具箱 `/Game/Props/Toolbox/BP_Toolbox`，两个关卡均为 `(1720, 1350, 300.1)`。工具箱带提手、锁扣、金属铰链和橡胶脚，目前为装饰道具。
- 二楼放钥匙的书房使用带脚轮的落地大白板：两个关卡均在 `(730, 1280, 500)` 放置 `Rolling Study Whiteboard - Handwritten 0000`，Yaw 为 200°（相对墙面斜放 20°），停放在钥匙桌旁。共享资源 `/Game/Gameplay/StudyWhiteboard/BP_StudyWhiteboard`，约 1.84 米宽、2.1 米高，四个脚轮、金属支架、笔托、板擦，贴有八张错落的纸张和便签。
- 白板右下方空白处的 `0000` 是独立的不规则 marker 笔画网格，纸张与笔迹合并为 `SM_WhiteboardNotesAndInkV2`，由 `NotesAndMarkerInk` 组件显示。原 `PasswordText` 组件已隐藏，仅保留旧文字记录。以后改密码需同步更新笔迹网格，不能只改隐藏的 TextRender。
- 这是带轮子的白板道具外观，未增加玩家推拉或物理推动玩法。白板本体和支架有碰撞；摆放脚轮接地并为桌边通道留出空间。
- 两个关卡的原白板旁新增 `Rolling Study Whiteboard - Paper Collection`，位置 `(550, 1400, 500)`，Yaw 270°，沿北墙与原白板形成转角摆放。使用独立蓝图 `/Game/Gameplay/StudyWhiteboard/BP_StudyPaperBoard`，保留四个脚轮，板面有 15 张文稿、草图和便签；`SM_WhiteboardFullPaper` 不含重复的密码提示。
- 书房单向门 `BP_Door_OneSide_C_7` 的 `Cube` 门板已恢复原来的 `M_PrototypeGrid`。需要伪装成墙面的门是一楼楼梯附近的 `BP_Door1_C_1`：正式关卡取相邻一楼墙面的 `M_AgedPlaster`，Graybox 保留与自身墙面一致的 `M_PrototypeGrid`。仅调整实例门板材质，保留门把手、位置、碰撞及交互逻辑。

## 编辑

运行逻辑全部位于现有项目内新增的 Blueprint / UMG 资源：

- `/Game/Gameplay/CodeSafe/BP_CodeSafe`：模型组件、交互射线、F 输入、开关界面、开锁。
- `/Game/UI/CodeSafe/WBP_CodeSafe`：四位字符串输入、数字按钮、错误提示与密码判断。
- 在 `BP_CodeSafe` 的 Class Defaults 中修改 `CorrectCode` 字符串即可统一调整两个关卡的密码。保持四位数字，包括开头的零。
- 编辑器插件中的 `GenerateCodeSafe.inl` 仅用于自动制作蓝图，不是运行时游戏逻辑；未修改玩家父类、敌人或门。

## 验证与工具

- `RE01Editor Win64 Development` 编译，以及新增两个蓝图编译。
- `Tools/DeathCheckpoint/place_code_safe.py` 在两个关卡独立放置并检查密码箱，生成 `Saved/CodeSafe/placement.json`。
- `Tools/DeathCheckpoint/test_code_safe.py` 在两个关卡各运行一次离屏 PIE，使用实际玩家输入栈触发 F，调用编译后的 UMG 键盘事件及按钮委托验证界面。
- 覆盖距离与瞄准限制、四位长度、错误密码、前导零、小键盘、删除与清空、取消后重开、0000 开门、暂停和光标恢复、打开后不重复弹窗以及恢复 W 移动。
- 测试把玩家移动到客厅检查，不代表重新测试从出生点到车库的完整流程，也不代表打包版本测试。
- 白板已在两个关卡进行 PIE 远近视角检查；确认文字内容、朝向与组件位置，截图见 `Saved/StudyWhiteboard/check_*.json` 中记录的仓库外路径。白板放置记录为 `Saved/StudyWhiteboard/placement.json`；未移动现有钥匙、桌子或其他 Actor。
- 新纸张白板由 `prepare_study_companion.py` 备份关卡并复制原白板，然后编辑器 commandlet `-StudyCompanion` 生成纸张网格，`place_study_companion.py` 在两个关卡独立放置并设置门材质。`check_study_companion.py` 验证 PIE 中两块白板、门材质、单向门两侧 E 输入、门口到桌边通行以及实际钥匙拾取；报告为 `Saved/StudyWhiteboard/companion_check_*.json`，截图保存在仓库外临时目录。钥匙使用用户各关卡已保存的位置，未重新摆放。
- 结果：`Saved/CodeSafe/test_LVL_LevelBuild.json` 与 `test_LVL_LevelBuild_Graybox.json`。游戏截图保存在系统临时目录 `RE01_CodeSafe_*`，报告记录对应路径。
- 车库钥匙与工具箱的新放置脚本：`place_safe_garage_key.py`。最新流程验证：`test_safe_garage_key.py`，覆盖保险箱未解锁/密码错误时 E 不拾取、0000 开箱、E 实际拾取后只解锁车库、从保险箱正常步行到车库并开门进入。测试先把玩家放到道具附近，不代表从出生点全程重测。报告为 `Saved/CodeSafe/garage_key_test_*.json`，截图在报告所列仓库外临时目录。
