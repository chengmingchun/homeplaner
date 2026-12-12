# 2-21101 · 三维户型

[打开当前三维模型](https://chengmingchun.github.io/homeplaner/)。首页默认载入新版，手机和电脑均可在页头切换，效果图随版本更新。

- 手机单指旋转、双指缩放和平移。电脑拖动旋转、滚轮缩放、右键平移。
- 下拉切换全屋、俯视和局部视角。默认使用完整墙高，可切换低墙查看，也可独立开合厨房、电竞间和八百库移门。“隐藏灯具”只隐藏灯具本体，不会改变环境亮度。八百库剖视已移去入口，只展示柜内。
- [装修效果图](https://chengmingchun.github.io/homeplaner/renders.html)提供 5 组同机位对比，两版各有 28 个全屋相册视角。

- [装修台账](https://chengmingchun.github.io/homeplaner/budget.html)支持编辑开支、记录已付款、调整控制目标、浏览器保存及 CSV 导出。
- [可审计预算主账](ledger/README.md)存储结构化预算、品牌报价证据索引及修改规则。网页首次无本地数据时会加载 GitHub 公共快照；网页修改**不会自动提交 GitHub**，需导出后同步。

## 卧室

[主卧床侧隔断](https://chengmingchun.github.io/homeplaner/?layout=west&view=bedside)放在北侧床头柜与梳妆台之间。木框和竖纹玻璃高约 1.5 米，自墙边伸出约 74 厘米，尺寸和固定方式待现场复核。西北次卧用鼠尾草绿、低床头和罗马帘，东南次卧用海蓝软包、胡桃木与床头吊灯。[查看两版卧室效果图](https://chengmingchun.github.io/homeplaner/renders.html#private)。

## 当前模型

网页模型、Blender 文件和效果图位于 [models/island-layout](models/island-layout/)。厨房保留北窗，U 型柜按洗切、烹饪和收纳分区，冰箱柜接到门边，浅柜连到墙端咖啡台。电竞间沿西墙设置一字桌、双屏和主机屏，北窗边放土豆沙发。主卫的浴缸和淋浴位共用玻璃湿区，马桶靠北墙朝南，浅洗手台沿东墙靠门布置。马桶排水位置待复尺。次卫外置台盆下方保留扫地机器人位。玄关保留浅木开放格，餐岛由备餐岛和低台组成。

- [新版 · 主卧电视墙](https://chengmingchun.github.io/homeplaner/?layout=west&view=media)采用齐平暗门，向主卧内开。沙发转向西侧，贵妃位仍靠南。主卫东侧的餐边柜改作餐具抽屉和酒柜。[八百库](https://chengmingchun.github.io/homeplaner/?layout=west&view=storage)居中下洗上烘，两旁保留可调层板。入口向外错位再往北平移，保留原墙洞，按从过道装取衣物考虑。模型中的叠放件仅示意，须复核实际型号配套件、进排水、防水、通风、电源、开门和检修空间。
- [旧版 · 次卧电视墙](https://chengmingchun.github.io/homeplaner/?layout=classic&view=media)保留东侧一体电视柜与弧角玄关，餐边柜下并排放洗烘，中间为窄抽屉，八百库专用收纳。
- 两版均做[三面收纳](https://chengmingchun.github.io/homeplaner/renders.html?pair=store#compare)。左墙放洗护用品，右墙收毛巾和备用布草，各有上柜、腰部取物格和浅抽屉。侧柜按约 268 毫米深预排。三维页面的“八百库剖视”可分别查看左右柜，家政移门向外错位后平移收起。
- 餐岛、餐椅与吊灯一起向北移约 340 毫米，餐椅收进桌下。酒具格加玻璃门，衣柜上方封到顶，床和沙发下采用内缩封底。以上尺寸为模型建议，需现场复尺。
- Blender 4.5 在项目根目录运行 `blender -b -P models/island-layout/build_layout.py -- --west` 生成新版源文件、原始 GLB 和效果图。新版文件名包含 `west`，旧版构建省略 `--west`。网页使用的 `west-layout.glb` 由 `west-layout-raw.glb` 经 glTF Transform 的 `dedup` 和 `prune` 依次处理得到。发布时仅跟踪优化后的 GLB。

厨房冰箱位按 COLMO CRBUS521-C3 十字四门机身（宽 833、深 595、高 1910 毫米）预演。燃气热水器以一侧石材挡片遮挡视线，机身朝厨房开放，型号参照 COLMO JSQ30-CSE316-HS1。具体烟道、给排气和安装点位待燃气公司及厂家现场核验。洗烘尺寸按机位包络预留。

西北次卧门保留门洞并试排东侧合页内开。次卫外洗手台与主卧梳妆台使用右侧木饰面镜柜，打开后镜面转向侧面。

模型按原图两段总尺寸校准。主卧南窗沿用原图开口，窗台与窗扇分格为示意。北侧分隔和主卫东墙均为拟调整方案。原墙性质、防水、机位给排水与通风、门扇开向及局部净尺寸待现场复核。

原户型资料及早期方案仅留作建模来源和项目记录。GitHub Pages 发布当前三维模型、效果图和装修台账，旧页面地址会打开首页。
