# 项目 → 校验 → 原生场景 → 小样

1. 对照样例中非零原点的房间区分全局房间范围和室内局部尺寸，不能重复加房间偏移。按 items 逐件建台账：唯一 id、样例支持的 kind、平面 box、高度区间 z、正面 front、来源 basis。例桌面高度 750，吊架底 1420，两者之间净空 670；不是把 1420 当架子高度。试配按样例用 proposal，不能冒充采购型号。props 先核承托面局部坐标与可用深度，不把桌上物另作落地件。
2. 分平面与立面复算。检查门扇扫掠、抽屉、拉椅、走道 clear、窗扇与柜体；平面相交时核 z 是否重合。核灯与柜顶、吊顶、风口，材质核色样、纹理走向和真实尺度。不要用改小家具、删除净空或改掉洞口掩盖校验失败。列出程序未覆盖的现场条件。
3. 依次调用下列参数，每次解析 result 内 JSON，按 report 路径读取完整报告并核 status、issues、errors 和 input_sha256；同版各阶段输入哈希应一致，再决定是否继续。project 替换成会话内真实相对路径，不传命令行、脚本、绝对路径或已有输出目录。
   - {"action":"check","project":"方案/room01.json","output":"check01"}
   - {"action":"build","project":"方案/room01.json","output":"build01"}
   - {"action":"preview","project":"方案/room01.json","output":"preview01"}
4. check 报错按房间、构件和字段回查图纸；改副本后换 check02，警告逐条注明依据与影响。build 需要可用的本机 3ds Max Batch；SAKURA_MAX_PYTHON 和 SAKURA_MAX_BATCH 由宿主环境指定，不写进项目。缺程序、授权、超时、非 JSON 或失败状态时保留错误和目录，停止下游，不把旧图挪过来。重试另用新目录。
5. build 后核返回的原生文件和回读记录，逐项对照项目范围、房间与主要构件、可用相机和材质；区分生成记录和重开证据，报告没有给出的指标写未验证。preview 打开实际小样，核视角覆盖后加载 sakura-max-review；不可只读文件大小。
