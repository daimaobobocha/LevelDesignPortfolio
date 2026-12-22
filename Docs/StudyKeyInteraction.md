# 白板钥匙交互修正

`Tools/DoorPrompt/fix_study_key.py` 只处理两关的书房钥匙 `BP_Key_C_2` 与两条装饰胶条。胶条使用 `NoCollision`（单独改 Visibility 响应会被原碰撞预设覆盖）。钥匙的原射线检测、1.5 米距离和 KeyIndex 解锁逻辑保留。

此钥匙的 `KeyPromptText` 实例颜色为深色 `(12,12,12)`，世界位置为钥匙网格位置向白板正面偏移 13 cm、向上偏移 29 cm，文字大小为 3.6，分两行显示 `Storage Room Key` 和 `Press E`。其他拾取物的提示样式不受影响。Graybox 的这把钥匙和胶条同步到现有密码白板上，未替换关卡材质。

`Tools/DoorPrompt/test_study_key.py` 在两关分别运行临时 PIE，检查两条胶条覆盖处的瞄准、提示颜色和位置、距离限制、白板背面遮挡、实际 E 拾取和对应门解锁。报告与截图均在系统临时目录。
