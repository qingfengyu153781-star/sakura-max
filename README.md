# Sakura Max · 室内场景制作插件

将毫米制房间、门窗和家具数据生成可编辑的 **3ds Max** 场景。可通过 DSH 的 `sakura_max` 工具或独立命令行运行。生成后会在第二个 Max 进程中重开解压副本，检查模型和贴图，再使用 Corona 渲染。

[下载发行包](https://github.com/qingfengyu153781-star/sakura-max/releases/latest) · [晴川示例输入](examples/detail.json) · [配套 Sakura CAD](https://github.com/qingfengyu153781-star/sakura-cad-public) · [MIT](LICENSE)

## 晴川小居 · Qingchuan Residence

以下是同一份双房间样例的两张 Corona 实渲预览（880 × 495）。测试生成 13 件参数化家具、4 个相机，重开读取 10 张贴图。样例尺寸与软装为试配，不是实测项目。

### 01　书房 · Study

![晴川小居书房：靠墙书桌、吊架与阅读区](gallery/qingchuan-study.png)

### 02　卧室 · Bedroom

![晴川小居卧室：双人床、床头灯、长凳与窗帘](gallery/qingchuan-suite.png)

## 快速试用

解压发行 ZIP 后在 package 目录，或在本仓库根目录执行：

    python engine/run.py check out-check --project examples/detail.json
    python engine/run.py preview out-preview --project examples/detail.json

输入为结构化 JSON，**不是直接导入任意 DWG**。源码与自制内容按 MIT 发布；木材及灰泥衍生自 [Wood049](https://ambientcg.com/view?id=Wood049) 和 [Plaster001](https://ambientcg.com/view?id=Plaster001)，原始素材为 CC0。3ds Max、Corona 和 DSH 均未随包分发，需自行取得相应使用许可。

## 环境要求

Windows，Node 20+，系统 Python 3.11+；建模另需 3ds Max 2026.2 与 Corona（中文版 CR灯光）。不修改当前打开的 Max，调用独立 3dsmaxbatch。SAKURA_MAX_BATCH 可指定其绝对路径，SAKURA_MAX_PYTHON 可指定 Python。工具本身不用 pip。默认路径 C:/Program Files/Autodesk/3ds Max 2026/3dsmaxbatch.exe。

## 使用
桌面 profile 安装本地 tgz：dsh plugin --profile desktop add ./local-sakura-max-0.1.0.tgz --ignore-scripts 。确认 desktop 的 package.json 中 dsh.profile.bundles 包含 @local/sakura-max，仅一项。重新启动 DSH 桌面程序后，在新会话找 sakura_max。卸载时先移除该 bundles 条目，再 dsh plugin --profile desktop remove @local/sakura-max。不要覆盖整个 profile。

把以下文字给模型：
> 先 sakura_max help，加载 sakura-max-intake、sakura-max-build、sakura-max-review。将用户图纸整理为毫米项目，确认标高与开口配对，不拿样例充当用户户型。每个动作使用新输出目录，遇 blocked 先查看报告定位修改。先做小样看图，按同版 JSON 出图并核验。

    {"action":"init","output":"start01"}
    {"action":"check","project":"start01/project.json","output":"check01"}
    {"action":"build","project":"start01/project.json","output":"model01"}
    {"action":"preview","project":"start01/project.json","output":"preview01"}
    {"action":"publish","project":"start01/project.json","output":"issue01"}

命令行替代：python -B -X utf8 engine/run.py preview preview01 --project examples/detail.json 。init 不传 --project。node smoke.mjs 和 python -B test_preflight.py 为离线测试。完整报告 report.json；build 后 scene/interior.max 及同目录贴图，interior.zip 含场景、实际引用资源、项目、建模日志摘要与指纹；reopen 是从 ZIP 解压后第二个 Max 进程打开的副本，recheck.json 为其检查记录。preview/publish 在输出根另生成每房一幅 880×495 / 1920×1080 PNG，不在模型 ZIP 内。自动相机每房两台，若首台遮挡，可在 Max 切换第二台。失败查看 failure.txt 及对应 .log，切勿仅凭文件存在交付。

## 输入边界
接受旧 Sakura CAD 的结构化项目 JSON，不直接解析任意 DWG。version=1, units=mm，title，wall_mm，rooms 为 1–8 个正交单层矩形，box=[西,南,东,北] 全局净面，height 净高。共墙需整面等高、间隔一墙厚。各房间灯位 lights=[[x,y,直径]]、items.box、clear.box 均从该房西南角计，z=[底,顶]；front 为家具正面方向 N/S/E/W。opening 在 openings 中，u 为朝墙从左到右的距离区间，z 为窗台与洞顶，kind=window/swing/slide/passage。共享门双写相同 pair，平开门两侧 hinge 左右相反、swing 内外相反。物件 basis=proposal 或 measured，摆件位置为相对家具西南角。具体字段见 examples/detail.json。家具 bed/nightstand/chair/desk/wardrobe/shelf/bench/sofa/tea/dining/base/mirror/stool/plant/screen/island；道具 lamp/cup/vase。非标准构造、曲墙、错层、实物选型、复杂吊顶及外景需人工深化。程序生成家具，不是原厂或 02 库模型；材质与灯光是试配。预检是包络与数据检查，不保证逐三角面无穿插、材质逼真或任意视角合适。review 表示等待目视。多房高清渲染可能超时；按独立项目拆分或在建模后手动出图。木材、灰泥源自 ambientCG Wood049、Plaster001（CC0，派生色调和粗糙度）；织物由自有程序生成。
