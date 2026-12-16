# Kimble 作者代码和研究资料

[专题导读](KIMBLE_LAB.md) · [逐篇阅读](KIMBLE_READING_INDEX.md) · [计算流程图](KIMBLE_VISUAL_GUIDE.md) · [257 条出版记录](KIMBLE_BIBLIOGRAPHY.md) · [原始目录与获取记录](../references/kimble/README.md)

本页记录截至 2026-12-04 已定位的作者代码、补充材料、数据存档及教学资料。官方出版记录已保存本地快照；学位论文不在收录范围内；论文 PDF 已建立本地阅读缓存，逐条状态见[全文清单](../references/kimble/FULLTEXT_STATUS.md)；GitHub 仅同步笔记、目录与来源信息，不分发 PDF 缓存。电影和外部仓库仍用持久链接。阅读范围和未取得的运行条件随资源说明保留。

![需要核对一篇论文时，从哪类资源开始？ 出版材料，原文、附录、勘误与相关作品分别登记 → 核对原文主张，回到具体版本及图表的适用条件。另一路从配套资源，辨认作者代码、实验视频和实际数据 → 判断可复用范围，查版本、输入和公开内容，再决定能重算哪一步。](assets/guide-kimble-resources.svg)

## 作者轨迹代码

| 项目 | 内容 |
| --- | --- |
| 仓库 | [lucasp0927/trajectory_julia](https://github.com/lucasp0927/trajectory_julia) |
| 固定版本 | [d4a5ab0fb0f53424f381d9dbc285c67dffcafbe2](https://github.com/lucasp0927/trajectory_julia/tree/d4a5ab0fb0f53424f381d9dbc285c67dffcafbe2) |
| 作者身份来源 | Peng 2019，[DOI 10.7907/KDQ6-3S79](https://doi.org/10.7907/KDQ6-3S79)，§5.1，印刷页 85 明确给出仓库地址；仅用于作者身份出处，不作为收录条目 |
| 相关论文 | [2019 Clocked atom delivery to a photonic crystal waveguide](https://doi.org/10.1073/pnas.1817249115)；尚未确认仓库包含期刊每张图的完整生成配置 |
| 已读范围 | 仓库根目录、`trajectory.jl` 和 `test3D.yml` |
| 当前状态 | 静态阅读，未安装旧环境、未执行求解器；不是本地复现结果 |

计算从 HDF5 中的场和势开始，组织光场、材料与束缚势，按热分布抽样位置和速度，推进二维或三维原子经典运动，再计算与轨迹相关的透射、反射光谱。模型包含光偶极力和 Casimir–Polder 表面作用；内部态、几何与表面势的处理有论文中的近似，不能只凭求解器能跑就推断已覆盖全部实验物理。

所读根目录包含 `Fields/`、`TrajSolver/`、`TrajAnalyzer/`、`config/`、`tools/`、`gnuplot/`，以及解析、文件读写和任务管理脚本。

[`test3D.yml`](https://github.com/lucasp0927/trajectory_julia/blob/d4a5ab0fb0f53424f381d9dbc285c67dffcafbe2/test3D.yml) 含作者机器的绝对路径，引用 `testU_3D.h5`、`test_init.h5`、`testU.h5` 等输入。根目录可见的 `testU2.h5` 不能证明这些输入都齐全或可互换。所查看根目录未见 README、LICENSE、Project.toml 或 Manifest.toml；这里只描述已看目录，不推断仓库所有子目录都没有许可文件。公开可读不等于已获再分发许可，因此本轮保留出处与提交，不将未知许可的代码复制进第三方实现目录。

## 公开数据存档

目前取得的三个 CaltechDATA 记录都各含一份电影，许可字段为 CC0。下面保留文件身份，便于与论文和将来下载的文件对应；本轮阅读了记录说明，没有逐帧观看视频或重算轨迹。完整元数据在 [data-records.json](../references/kimble/data-records.json)。

| 记录 | 版本及文件 | 内容与用途 |
| --- | --- | --- |
| [Movie1: Red Lattice Delivery of Atoms with No Stark GMs](https://data.caltech.edu/records/xf66y-g7473)，[DOI 10.22002/D1.1099](https://doi.org/10.22002/D1.1099) | 2018-10-16；1.0；[p0.mp4](https://data.caltech.edu/records/xf66y-g7473/files/p0.mp4?download=1)，19,043,365 bytes | 红失谐晶格输运、不加 Stark 导模的轨迹演示，关联 2019 时钟化输运 |
| [Movie2: Red Lattice Delivery of Atoms with Blue Detuned TM Stark GM](https://data.caltech.edu/records/tp1m0-kzm70)，[DOI 10.22002/D1.1098](https://doi.org/10.22002/D1.1098) | 2018-10-16；1.0；[p9.mp4](https://data.caltech.edu/records/tp1m0-kzm70/files/p9.mp4?download=1)，16,373,810 bytes | 加入蓝失谐 TM Stark 导模的对照轨迹演示 |
| [Reduced volume and reflection for bright optical tweezers with radial Laguerre-Gauss beams](https://data.caltech.edu/records/sxdax-eee33)，[DOI 10.22002/D1.1446](https://doi.org/10.22002/D1.1446) | 2020-06-25；1.0；[Tweezer_APCW.mov](https://data.caltech.edu/records/sxdax-eee33/files/Tweezer_APCW.mov?download=1)，3,869,436 bytes | 高斯与相干 LG 叠加光镊输运的并排演示；旧记录地址 `/records/1446` 已解析到此记录 |

文件的官方 MD5 分别为 `b36afa42d3a07f679eb3b73636785f2d`、`a84093166e3f4e76c3c9416da623c763`、`4be16f5c25b01423408be8a07b7c3b79`，来自记录元数据，不是本次下载电影后计算的值。

2020 LG 光镊论文的数据声明称数值结果存入 CaltechDATA；已取得元数据的 D1.1446 记录只列 `Tweezer_APCW.mov`。正式补充另指向下面两项电影，但本轮未确认完整作者代码、数值场或绘图数组的公开文件。论文、补充与电影入口不能替代可逐点分析的轨迹数据集。

2026-11-19 通读正式版 SI：§4 确认 [D1.1343](https://doi.org/10.22002/D1.1343) 为四部一维电影，§5 确认 [D1.1346](https://doi.org/10.22002/D1.1346) 为三维电影；这些示例采用近轴场，三维运动以 xz 投影显示。本次未下载或观看电影，尚未取得后两项存档的文件清单，也未核实它们与 D1.1446 的关系，因此不增加已确认电影或数组数据卡的数量。

## 正文和补充材料

文件是否取得以[全文清单](../references/kimble/FULLTEXT_STATUS.md)为准；下表与逐篇笔记另记实际阅读范围。[1995 条件相移](kimble/conditional-phase-shifts-1995.md)已读正式版四页，预印本尚未逐式比较。12 月 4 日取得 [2009 Neoclassical Light 的 IOP 正式全文](https://iopscience.iop.org/article/10.1088/1742-6596/196/1/012015/pdf)，9 页 PDF 含 1 页封面与 8 页正文；已通读全文，含两幅图。见[2009 非经典光讲稿](kimble/neoclassical-light-2009.md)。

| 论文 | 已定位资源 | 阅读范围 |
| --- | --- | --- |
| 1977 Photon Antibunching in Resonance Fluorescence | [Caltech 正式版扫描 PDF](https://authors.library.caltech.edu/records/ym6p1-qry54/files/KIMprl77.pdf) | 通读 pp. 691–695 的正文、公式、Figs. 1–3 与脚注；[笔记](kimble/antibunching-1977.md)区分经典判据、原始符合和背景修正。作者代码、点击流或符合数组未确认 |
| 1986 Generation of squeezed states | [Caltech 正式版 PDF](https://authors.library.caltech.edu/records/hqdv9-6nc92/files/WULprl86.pdf?download=1) | 通读扫描版 pp. 2520–2523 正文、公式与图注；[笔记](kimble/squeezing-1986.md)区分直接观测和损耗推断。作者分析代码、原始光电流未确认 |
| 1992 Realization of the EPR paradox | [Caltech 正式版 PDF](https://authors.library.caltech.edu/records/x6hzp-11v78/files/OUZprl92.pdf?download=1) | 通读扫描版 pp. 3663–3666 正文、公式与图注；[笔记](kimble/epr-1992.md)保留推断方差分母、增益与漂移条件。作者代码、原始光电流未确认；不与同年 Applied Physics B 长文合并 |
| 1998 Teleportation of Continuous Quantum Variables | [作者保存的 PRL 正式版](https://www-users.york.ac.uk/~sb54/papers/bk98.pdf)、[作者说明](https://www-users.york.ac.uk/~sb54/abstracts/bk98.html)、[Caltech 记录](https://authors.library.caltech.edu/records/tc4c5-dgn21) | 通读四页、Eqs. 1–13、Figs. 1–2 与图注；[笔记](kimble/teleportation-theory-1998.md)说明高斯通道、探测效率约定与猫态理论示例。2026-12-13 确认 Caltech 馆藏 BRAprl98.pdf 与 York 副本字节相同。[独立仿真和原图对照](../directions/control/BRAUNSTEIN_KIMBLE_COMPARISON.md)使用此版本，作者代码及作图数组未确认 |
| 2002 QND 干涉仪 | [gr-qc/0008026v2](https://arxiv.org/abs/gr-qc/0008026v2)、[33 页 PDF](https://arxiv.org/pdf/gr-qc/0008026v2)、[Caltech 记录](https://authors.library.caltech.edu/records/e57k4-bb344) | 通读正文 §§I–VIII、附录 A–C、公式与图注；[笔记](kimble/qnd-interferometers-2002.md)分开 SI/VO/SV、损耗、功率和频率优化。正式版 `KIMprd02.pdf` 已取得、尚未逐页阅读或比较，Eq. 121 数值不一致待核；arXiv 有 TeX 入口，作者程序与原数组未确认 |
| 2003 Generation of nonclassical photon pairs | [quant-ph/0305162v1](https://arxiv.org/abs/quant-ph/0305162v1)、[Caltech 记录](https://authors.library.caltech.edu/records/yght9-6zs63) | 通读正文、公式与 Figs. 1–3 图注；[笔记](kimble/photon-pairs-2003.md)保留门控归一化、经典不等式和出口成对概率。正文所引补充未取得，作者代码及原始点击流未确认 |
| 2003 Experimental realization of a one-atom laser | [quant-ph/0309199v1](https://arxiv.org/abs/quant-ph/0309199v1)、[补充 PDF](https://authors.library.caltech.edu/records/zgdqv-64d40/files/nature01974-s1.pdf)、[Caltech 记录](https://authors.library.caltech.edu/records/zgdqv-64d40) | 通读 5 页主文含 Methods 与 Figs. 1–4，6 页补充 §§I–III、Eqs. 1–2 与 Figs. A–C；[笔记](kimble/one-atom-laser-2003.md)区分四能级机制模型与实验参数。未逐页比较 Nature 主文及另一份 PS；作者完整程序、原始点击流未确认 |
| 2004 Comparison of theory and experiment for a one-atom laser | [quant-ph/0309133v2](https://arxiv.org/abs/quant-ph/0309133v2)、[Caltech 记录](https://authors.library.caltech.edu/records/bdsa7-fyz36) | 通读 v2 全部 19 页、§§I–VI、Eqs. 1–17 与 Figs. 1–14；[笔记](kimble/one-atom-laser-theory-2004.md)区分四态机制、多能级近似比较与短腔极限。保留 arXiv 修订日期、PDF 首页日期及记号冲突；未与 Caltech 接受稿、PRA 排版稿逐页比较。Tan 工具箱是引用线索，完整作者程序与原数组未取得 |
| 2005 Photon blockade | [洪堡大学收录的 Nature 正式版](https://www.physik.hu-berlin.de/de/nano/lehre/quantenoptik08/KimbleNature2005/%40%40download/file/KimbleNature2008.pdf)、[Nature 原图](https://www.nature.com/articles/nature03804/figures/3)、[Caltech 补充材料](https://authors.library.caltech.edu/api/records/ev7p1-k4c06/files/nature03804-s1.pdf/content) | 正文与 Methods 选读，三幅原图及图注、四页独立补充已读。主文 PDF 未存入本地，存留筛选阈值的比较符号待核。见[实验笔记](kimble/blockade-experiment-2005.md) |
| 2005 Measurement-induced entanglement | [quant-ph/0510055v1](https://arxiv.org/abs/quant-ph/0510055v1)、[Caltech 记录](https://authors.library.caltech.edu/records/xh74r-sv010) | 通读正文、附录 A/B、公式和图注；[笔记](kimble/remote-entanglement-2005.md)区分未修正和损耗修正的纠缠下界。独立出版补充 `nature04353-s1.pdf` 已取得、未读，未与预印本附录比较；作者代码及逐事件数据未确认 |
| 2008 Mapping photonic entanglement | [arXiv:0712.3571v2](https://arxiv.org/abs/0712.3571v2)、[Caltech 记录](https://authors.library.caltech.edu/records/x4mzq-qk860) | 通读全部 7 页、附录 I–III、Eqs. 1–2、Figs. 1–3 与 Table I；[笔记](kimble/entanglement-memory-2008.md)分开存取效率、纠缠转移比与可见度。正式版未逐页比较；按题名与 arXiv 编号检索，尚未确认作者完整程序、原始波形或事件数据 |
| 2009 Verifying multipartite mode entanglement | [arXiv:0903.0851v1](https://arxiv.org/abs/0903.0851v1)、[Caltech 记录](https://authors.library.caltech.edu/records/nn44k-rjp22) | 通读全部 11 页、§§I–V、Eqs. 1–45、Figs. 1–12；[笔记](kimble/w-state-verification-2009.md)连接光子数权重、低阶混合界和非理想测量修正。未与 NJP 正式版逐页比较，作者程序及原图数组未确认 |
| 2009 One photon shared among four optical modes | [共同作者网站正式版 PDF](https://pages.uoregon.edu/svanenk/papers/4photons.pdf)、[Caltech 记录](https://authors.library.caltech.edu/records/fr6eb-ta892) | 通读 Science 主文 pp. 764–768、Eqs. 1–2、行内公式和 Figs. 1–4；[笔记](kimble/four-optical-modes-2009.md)连接 W 态理论与四存储器实验。SOM 的 Methods、Figs. S1–S5、Table S1 未取得；作者程序与原始数据未确认。外部 PDF 不改写 Caltech 文件清单；0903.0851 是独立理论稿 |
| 2010 Entanglement of spin waves | [arXiv:1007.1664v1](https://arxiv.org/abs/1007.1664v1)、[Caltech 记录](https://authors.library.caltech.edu/records/1n2as-xw772) | 通读全部 9 页、Appendix、Eqs. 1–3、Figs. 1–4；[笔记](kimble/four-memories-2010.md)区分四方见证、保真度转移比与读取效率。独立 `nature09568-s1.pdf` 已取得、尚未阅读或比较；电影未观看，正式版未逐页比较；作者完整代码及逐事件数据未确认 |
| 2011 Strong interactions near a dielectric boundary | [arXiv:1011.0740v1 主文](https://arxiv.org/pdf/1011.0740v1)、[预印本 SI](https://arxiv.org/src/1011.0740v1/anc/Supplemental.pdf)、[正式 SI](https://authors.library.caltech.edu/api/records/aa705-2qy38/files/nphys1837-s1.pdf/content)、[Caltech 记录](https://authors.library.caltech.edu/records/aa705-2qy38) | 通读 8 页主文含 Appendix、公式、Figs. 1–5；6 页预印本 SI §§I–III、Eqs. 1–4、Figs. S1–S4。[笔记](kimble/dielectric-boundary-2011.md)区分触发选择、运动平均、强耦合与仿真捕获。正式 SI 已取得，尚未阅读或比较；完整作者程序和原数组未确认 |
| 2012 Compensated nanofiber trap 与 corrections | [主文 v1](https://arxiv.org/pdf/1203.5108v1)、[勘误](https://arxiv.org/pdf/1212.4941)、[实验记录](https://authors.library.caltech.edu/records/xc4s7-ean20)、[勘误记录](https://authors.library.caltech.edu/records/aqvss-z1f64) | 通读 7 页主文含附录 A–C、Figs. 1–8 与 8 页勘误 §§I–IV、公式、表和更正图。[笔记](kimble/nanofiber-trap-2012.md)区分实测光谱、饱和拟合和更正阱势。勘误页边 v1 为 2012-12-20，首页署期 2018-09-20；Caltech 正式版与独立补充已取得、未比较，README 仍缺；完整作者程序及原数组未确认 |
| 2015 Quantum many-body models | [arXiv:1312.2435v3](https://arxiv.org/abs/1312.2435v3)、[Caltech 记录](https://authors.library.caltech.edu/records/2nbq4-0kp40) | 通读主文含 Methods，SI I–III 选读；[笔记](kimble/many-body-2015.md)区分解析作用核与 FDTD 对照。正文明确使用 MPB/FDTD，完整作者工程和原数组未确认 |
| 2016 Quantum spin dynamics | [arXiv:1603.05860v1](https://arxiv.org/abs/1603.05860v1)、[Caltech 正式版与 SI 入口](https://authors.library.caltech.edu/records/vf0cr-gnn84) | 通读所取得 PDF 主文 pp. 1–11，附录 A/B/D/E/F 选读；[笔记](kimble/spin-design-2016.md)保留页面 2016 与 PDF 首页 2022 的日期差异。完整作者代码、边带求解配置和原表未确认 |
| 2016 Universal quantum computation in waveguide QED | [Caltech 正式版 PDF](https://authors.library.caltech.edu/api/records/49jmw-9tc04/files/njp_18_4_043041.pdf/content)、[预印本入口](https://arxiv.org/abs/1512.04803) | 正式版正文 §§1–7、Appendix、公式、Table 1 与 Figs. 1–6 已通读；[笔记](kimble/waveguide-dfs-2016.md)保留受控门时长、Eq. 24 与图注差异。v1 未比较；作者代码、原数组和完整扫描设置未确认 |
| 2018 Colloquium: Quantum matter built from nanoscopic lattices of atoms and photons | [正式版 PDF](https://authors.library.caltech.edu/api/records/qhx1s-y8193/files/RevModPhys.90.031002.pdf/content)、[Caltech 记录](https://authors.library.caltech.edu/records/qhx1s-y8193)、[共同作者页](https://ultracold.physics.purdue.edu/publications/1808_RMP.html) | 正式版共 30 页，正文 pp. 1–26、公式和 Figs. 1–15 已通读；参考文献查相关条目。[笔记](kimble/nanoscopic-review-2018.md)连接耗散、手性与带隙三路线。首页发表日为 2018-08-01，书目保留卷期月份；接受稿未比较，完整作者工程、公开原数组与独立补充未确认 |
| 2019 Optical waveguiding by atomic entanglement | [正式版](https://authors.library.caltech.edu/api/records/jd2vg-e0825/files/25503.full.pdf/content)、[出版补充](https://authors.library.caltech.edu/api/records/jd2vg-e0825/files/pnas.1911467116.sapp.pdf/content)、[arXiv:1906.02204](https://arxiv.org/abs/1906.02204) | 正式版 9 页与 SI 4 页已通读；[笔记](kimble/entangled-waveguiding-2019.md)区分四类态、色散匹配、态选取与轴向无序。没有实测数据，Methods 说明数值结果可向作者索取；作者代码和公开数组未确认，预印本未逐页比较 |
| 2019 Clocked atom delivery | [arXiv:1810.07757v1](https://arxiv.org/abs/1810.07757v1)、[PMC 正文](https://pmc.ncbi.nlm.nih.gov/articles/PMC6329977/)、[PNAS 补充入口](https://www.pnas.org/lookup/suppl/doi:10.1073/pnas.1817249115/-/DCSupplemental)、[Caltech 动画页](https://media.library.caltech.edu/coda/burgers_red_lattice.html)、上列两份电影 | 选读 v1 §II–VII、Figs. 3–7；SI 未通读。[笔记](kimble/delivery-2019.md)区分光谱测量、轨迹模型、输入与内部功率 |
| 2020 The Integration of Photonic Crystal Waveguides with Atom Arrays in Optical Tweezers | [正式版](https://authors.library.caltech.edu/records/skm7t-gwp41/files/qute.202000008.pdf?download=1)、[磁场补充](https://authors.library.caltech.edu/records/skm7t-gwp41/files/qute202000008-sup-0001-suppmat.pdf?download=1)、[arXiv:2003.01236v1](https://arxiv.org/abs/2003.01236v1) | 正式版 11 页与补充 1 页已通读；[笔记](kimble/tweezer-integration-2020.md)分开 FDTD 耦合、实测条件往返存活、反射阱模拟与导模交接方案。预印本未逐页比较，完整作者程序与原数组未确认；正文未见独立数据声明 |
| 2020 Reduced volume and reflection | [arXiv:2001.11498v3](https://arxiv.org/abs/2001.11498v3)、[PMC 正文](https://pmc.ncbi.nlm.nih.gov/articles/PMC7584898/)、[正式版 PDF](https://authors.library.caltech.edu/records/zk072-cgw23/files/26109.full.pdf?download=1)、[正式版补充 PDF](https://authors.library.caltech.edu/records/zk072-cgw23/files/pnas.2014017117.sapp.pdf?download=1) | 正式版全部 9 页、正文、公式、Figs. 1–11 与出版 SI 全部 12 页、§§1–6、Figs. S1–S8 已通读；[笔记](kimble/lg-tweezers-2020.md)补齐孔径截断、自旋光移及光场实测范围，保留 Fig. 11 面板歧义。此前 v3 选读未作逐字版本比较；完整作者代码与数组未确认 |
| 2019 Two-Dimensional Photonic Crystals | [正式版 PDF](https://authors.library.caltech.edu/records/ymgk2-0p350/files/12743.full.pdf?download=1)、[arXiv:1812.08936v1](https://arxiv.org/abs/1812.08936v1) | 正式版 9 页正文、公式、Figs. 1–6 与 Methods 已通读；[笔记](kimble/two-dimensional-2019.md)分开器件 T/R 实测和原子功能预测。未确认独立补充、完整作者工程和原数组；预印本未逐页比较 |
| 2020 Advanced apparatus for the integration of nanophotonics and cold atoms | [正式版 PDF](https://authors.library.caltech.edu/records/xp9pz-9g610/files/optica-7-1-1.pdf?download=1)、[arXiv:1912.02198v1](https://arxiv.org/abs/1912.02198v1) | 正式版 2 页、Figs. 1–2 与图注已通读；[笔记](kimble/apparatus-2020.md)区分装载、条件存活与光学耦合，并与同平台 AQT 文比较。标题和首作者按正式版订正，原始快照保留；未确认独立补充、作者程序和原数组 |
| 2020 Coupling of Light and Mechanics | [正式版 PDF](https://authors.library.caltech.edu/records/rs55z-as568/files/29422.full.pdf?download=1)、[出版 SI](https://authors.library.caltech.edu/records/rs55z-as568/files/pnas.2014851117.sapp.pdf?download=1)、[arXiv:2007.12900v1](https://arxiv.org/abs/2007.12900v1) | 正式版 9 页、Figs. 1–8 与 SI 12 页、Figs. S1–S8 已通读；[笔记](kimble/optomechanics-2020.md)分开热振动实测、单声子耦合预测和 SQL 条件。完整作者模型、时间序列和原数组未确认；预印本未逐页比较 |
| 其余作者记录 | [书目](KIMBLE_BIBLIOGRAPHY.md)中的 Caltech 记录和文件链接、[文件元数据清单](../references/kimble/author-files.json) | 文件名含预印本、正式版及补充等，不仅是 107 篇正文；版本按记录说明判断，不能仅看扩展名 |

41 篇原书目相关笔记实际使用的预印本、正式版与补充材料统一见[阅读索引](KIMBLE_READING_INDEX.md)及各篇笔记。Caltech 文件列表是已取得的元数据；从其他公开入口读到全文，不表示列表中的每个 Caltech 文件都已下载或逐项比较。

2020 LG 光镊正文讨论相干叠加径向 LG 的 p=0、2、4 模式，从近轴模型到有限 NA 的矢量 Debye 场，再利用 Gouy 相位差改变反射干涉。Fig. 1 的约 22 倍体积比和 Fig. 3 的约 14 倍体积比使用不同模型与条件；Figs. 4–7 继续说明入瞳截断、旁瓣和自旋光移的限制。SI S7 为 NA=0.2 的轴向光场测量，S8 为 NA=0.67 的单个 p=1 模式横向测量，不是高 NA 的 0+2+4 原子输运实验。FWHM 体积、光场拟合与指定表面阱捕获率分别解释。

论文和附属资源可能使用不同许可：该 PNAS 正文标注 CC BY-NC-ND 4.0，而对应 CaltechDATA 电影记录为 CC0；不能用电影许可覆盖论文、软件或其他数据。作者记录 API 的 rights 文字也保留在本地清单中，实际复用前应以具体文件的许可为准。

## 相关团队近期论文与配套材料

本节按六篇、八篇、三篇、两批两篇及本次一篇分批列出，共 22 篇相关团队论文，单列于原 Kimble 书目之外。稳定 ID 均以 `related-` 开头，来源和笔记登记在 `knowledge.json`；没有加入算法实现清单。可得情况更新于 **2026-11-20**：下表六篇中，光学厚度论文已取得有许可的部分作者代码与数据归档，其余五篇尚未确认公开完整作者代码或原始数据仓库；未找到不表示作者一定没有公开。

| 论文与笔记 | 已读版本与范围 | 正式版与补充 | 代码、数据及具体缺项 |
| --- | --- | --- | --- |
| [2025 NBI 原子阵列与波导](kimble/related-nbi-lattice-waveguide-2025.md) | [2511.18211v1 HTML](https://arxiv.org/html/2511.18211v1)：正文、完整 Methods、公式及图注已通读，Figs. 1–4 原图已查看 | 期刊版未确认；所查 v1 在 Methods 后直接进入致谢等内容，未见独立补充或代码数据声明 | 未确认公开作者仓库。可复用 [MPB](https://mpb.readthedocs.io/) 模式求解器；它不是完整作者代码。缺模式几何配置、加热脚本、占据与存活数组、各点重复数 |
| [2025 DFS 光子纠缠](kimble/related-photonic-dfs-2025.md) | [2410.03325v2 HTML](https://arxiv.org/html/2410.03325v2)：正文与补充 I–VI 已通读，Figs. 1–3 / S1 原图已查看；[v2 PDF](https://arxiv.org/pdf/2410.03325v2)两处公式疑点已定位 | [PRL 出版页](https://doi.org/10.1103/PhysRevLett.134.213603)确认 2025-05-28 发表；正式正文与正式 Supplemental 未取得，accepted 稿入口本次返回 404。不能确认正式版是否修订 v2 的 S18–S20 / S45–S46 疑点 | 未确认公开完整作者代码或原始数据仓库。缺运行工程与逐点参数扫描数据；不把已读预印本补充等同于正式补充 |
| [2026 半波导暗态](kimble/related-dark-states-2026.md) | [2609.03040v1 HTML](https://arxiv.org/html/2609.03040v1) 与 [PDF](https://arxiv.org/pdf/2609.03040v1)：正文 §§I–VI、附录 A–G 已通读，Figs. 1–8 原图已查看 | 期刊版未确认；此前 Appendix C 缓存截断已补齐，后续推导、制备与噪声附录均已整理 | 未确认公开完整作者代码或原始数据仓库。缺积分工程、逐点扫描数组及噪声样本；附录噪声图未见重复次数 |
| [2025 自由空间相分离](kimble/related-phase-separation-2025.md) | [2403.15237v1 HTML](https://arxiv.org/html/2403.15237v1)：正文、附录 A–B 已通读，Figs. 1–11 原图已查看；正式附录 A–C 已读，正式正文重点比较 | [PRX Quantum 正式 PDF](https://journals.aps.org/prxquantum/pdf/10.1103/PRXQuantum.6.020303)开放获取、CC BY 4.0；附录在同一文件内，C 为 v1 之后新增；所查正式页面未见独立 Supplemental | 未确认公开完整作者代码或原始数据仓库。缺 MB 数值工程、绘图逐点结果及实验比较的原始数组；正式正文尚未逐项对照 |
| [2026 光学厚度与发射率界](kimble/related-optical-depth-bounds-2026.md) | [2604.24680v2 HTML](https://arxiv.org/html/2604.24680v2)：正文、End Matter、SI I–VI 已通读；正式 Figs. 1–3 / S1–S7 已查看 | [Caltech 馆藏](https://authors.library.caltech.edu/records/hw1mq-6r640)正式主文 10 页、SI 19 页已取得；关键公式与图已读，未逐字版本对照 | [Zenodo 22258636](https://zenodo.org/records/22258636)，v1.0，CC BY 4.0；六份 notebook 覆盖 Fig. 2/3、S1–S4，另有 MATLAB 和 MAT/CSV。缺 S5–S7 及部分生成脚本；零填充、误差字段和输出路径问题见笔记，尚未运行 |
| [2026 集体自旋动力学](kimble/related-collective-spins-2026.md) | [2505.00588v2 HTML](https://arxiv.org/html/2505.00588v2) 与 [PDF](https://arxiv.org/pdf/2505.00588v2)：18 页正文与 SI I–V 已通读，Figs. 1–5 已查看 | [PRA 正式入口](https://doi.org/10.1103/zcjd-jlpj)确认正式发表；全文受限，accepted 稿标示 2027-06-04 开放，SI Eqs. 9/38/43 的 v2 疑点未能与正式版比较 | 未确认公开完整作者代码或数据。缺实际主方程/轨迹程序、逐点结果、轨迹条数、种子与部分容差；不能由降维公式直接宣称已复现 |

本轮读取了上述 CC BY 4.0 归档的说明、部分源码与数组结构，没有运行作者程序、复算结果或新增仿真。以上链接是持久阅读入口，本地临时 HTML 不作为唯一来源。

### 本次补录八篇的阅读与配套材料

截至 2026-11-20，此前补录八篇的正文及可取得的附录、补充均已通读并融入独立笔记；与首批六篇合计 14 篇，此后再扩展三篇、两批两篇，2026-11-30 加入网络随机性认证后共有 22 篇相关团队正文阅读笔记，原 Kimble 书目仍是 257 条。主要发现及团队、年份范围见[阅读索引](KIMBLE_READING_INDEX.md#补录八篇正文阅读与覆盖范围)。正式版本比较、未逐幅查看的原图，以及未取得的代码和数据继续单列；没有运行作者代码或新增仿真。

| 论文与笔记 | 正式版与实际阅读范围 | 仍缺的阅读或资料 |
| --- | --- | --- |
| [多体关联衰减普适标度](kimble/related-correlated-decay-scaling-2026.md) | [Nature Physics 22, 1691–1698 (2026)](https://doi.org/10.1038/s41567-026-03448-4)；[2406.00722v3](https://arxiv.org/html/2406.00722v3)，2025-05-21：正文与补充 A–C 已读，含界的证明、局域模式反例、无序与应用条件；另看 PDF 第 3 页 | v3 PDF Eq. 5 确实含平方写法，仍待与正式版比较；公开作者代码或数据入口未确认 |
| [介观阵列光力学自组织](kimble/related-optomechanical-organization-2025.md) | [Nature Physics 21, 1071–1077 (2025)](https://doi.org/10.1038/s41567-025-02916-7)；[2410.12754v2](https://arxiv.org/html/2410.12754v2)，2025-05-26：正文、Methods、Extended Data 图注及[正式 SI I–IV](https://static-content.springer.com/esm/art%3A10.1038%2Fs41567-025-02916-7/MediaObjects/41567_2025_2916_MOESM1_ESM.pdf)已读；SI 含封面与 S1–S8，共 9 页，查看 Fig. S1 | 正式正文未逐字比较。下列四份源数据表只确认入口、未读；原始时间序列与完整代码未取得，资料可向作者合理请求 |
| [集体增强基态冷却](kimble/related-collective-cooling-2025.md) | [PRA 112, 023714 (2025)](https://doi.org/10.1103/bhwv-ndtj)；[2405.18482v3](https://arxiv.org/html/2405.18482v3)，2025-08-29，标为发表版本：正文与附录 A–G 已读，PDF 第 9–10 页核清 Eqs. 34/38；补入消元条件、平行几何的加热例外和三维限制 | 未逐字比较出版社 PDF。QuantumOptics.jl 是工具，完整作者工程、逐实例优化配置与数据仓库未确认 |
| [超辐射衰减选择基态](kimble/related-decay-ground-selection-2025.md) | [PR Research 7, L022015 (2025)](https://doi.org/10.1103/PhysRevResearch.7.L022015)；[2407.04129v2](https://arxiv.org/html/2407.04129v2)，2025-03-13：正文与 SI I–VIII 已读，含有限规模、近简并慢收敛、速率简并和分子应用参数 | 未逐字比较正式版；完整 Monte Carlo 轨迹、种子、逐图预算及公开代码数据未确认 |
| [Dicke 极限之外的稳态自旋序](kimble/related-steady-spin-order-2026.md) | [2511.10638v3](https://arxiv.org/html/2511.10638v3)，2026-06-16：正文、Methods 与 SI I–IV 已读，含约化条件、TWA 限制和两时关联的线宽拟合；线宽优势尚未确立 | 期刊版、公开代码数据、完整逐图预算与轨迹配置未确认；旧题与现题归为同一成果 |
| [原子运动与极化子—极化激元](kimble/related-polaron-polaritons-2026.md) | [2601.21062v2](https://arxiv.org/html/2601.21062v2)，2026-06-05：正文 I–VIII 与附录 A–I 已读，含散射积分、单声子可信时间窗、拟合选取和原子镜近似 | 期刊版、公开作者代码与数据未确认；已读数值方法不等于取得完整配置与逐图数组 |
| [受动力学约束的腔 QED](kimble/related-constrained-cavity-2026.md) | [PRX Quantum 7, 020357](https://doi.org/10.1103/586v-sxqr)，2026-06-11；[MPG 正式 PDF](https://pure.mpg.de/rest/items/item_3728405_1/component/file_3739990/content)，20 页、CC BY 4.0：正文 I–VII 与唯一附录已读，查看第 5、17 页；补入近共振保留光子及有限阻塞的扇区变化 | 数据可向作者合理请求、当前未取得，公开代码未确认；有限链扫描、张量网络收敛配置与逐图数组待补 |
| [原子发射体阵列超透镜](kimble/related-atomic-metalens-2025.md) | [Nanophotonics 14(3), 375–395](https://doi.org/10.1515/nanoph-2024-0603)，2025-01-31 在线；[2410.22469v1](https://arxiv.org/html/2410.22469v1)，2024-10-29：正文、Methods 与附录 1–5 已读；此前查看过[正式 PDF](https://knowledge.uchicago.edu/record/14490/files/Metalens-formed-by-structured-arrays-of-atomic-emitters.pdf)的资料声明，本轮该链接返回 404 | v1 非均匀展宽分项不一致、正文 IV.2 不等号疑点和正式版逐字比较仍待补。两个公开作者仓库未运行、未固定提交，完整配置、逐图数据与许可未确认 |

自组织论文的公开源数据入口对应 [Fig. 1](https://static-content.springer.com/esm/art%3A10.1038%2Fs41567-025-02916-7/MediaObjects/41567_2025_2916_MOESM2_ESM.xlsx)、[Fig. 2](https://static-content.springer.com/esm/art%3A10.1038%2Fs41567-025-02916-7/MediaObjects/41567_2025_2916_MOESM3_ESM.xlsx)、[Fig. 3](https://static-content.springer.com/esm/art%3A10.1038%2Fs41567-025-02916-7/MediaObjects/41567_2025_2916_MOESM4_ESM.xlsx)、[Fig. 4](https://static-content.springer.com/esm/art%3A10.1038%2Fs41567-025-02916-7/MediaObjects/41567_2025_2916_MOESM5_ESM.xlsx)。四份表格尚未读取或重算，不能当作已取得完整原始时间序列。

本批实际查看了普适标度 PDF 第 3 页、冷却第 9–10 页、受约束腔 QED 第 5、17 页，以及自组织 SI Fig. S1；其余原图未逐幅查看。公式和图注的阅读不等于原图全部查看完成。“未确认公开入口”只说明已查材料的范围，不能解释为作者没有公开。正式发表年和 arXiv 首版年份分别保留，不重复计算同一成果。

### 超透镜论文的两个公开作者仓库

预印本引言和参考文献 50 直接链接作者 Francesco Andreoli 的两个仓库；README 也引用了本篇论文。2026-11-20 查看了公开 README、根目录和 GitHub 许可元数据：两者均可访问，但未见明确 LICENSE，API 的 license 字段为空，不能据此宣称已有开源许可。

| 作者仓库 | 已确认用途 | 本次范围与未确认项 |
| --- | --- | --- |
| [atoms_optical_response](https://github.com/frandreoli/atoms_optical_response) | Julia 稳态二能级发射体光学响应；可设置位置和光场，求偶极响应、空间场及透反射，包含超透镜几何 | 读 README 的模型、输入和目录说明；仓库有 `Data_Input`、`Metalens_Mathematica_Plots` 等入口，尚未检查内容是否覆盖全部论文图，未固定提交或运行 |
| [optimization_atoms_metalens](https://github.com/frandreoli/optimization_atoms_metalens) | 用全局算法优化超透镜效率；优化环带厚度、整体相位与缓冲比例，README 列出粒子群等算法 | 读 README 的优化变量、算法和预算选项；未核论文实际采用的参数、种子与预算，未运行或比较算法表现 |

[正式版 Data availability](https://onlinelibrary.wiley.com/doi/full/10.1515/nanoph-2024-0603)说明没有实验数据，数值模拟全部代码可向作者索取；预印本同时提供上述公开仓库。两项信息一并保留：公开入口已经确认，**完整论文配置、逐图数值及正式版与仓库的对应关系仍待补**。本次仅整理可复用入口，不新增仿真或复现结果。

### 本次扩展三篇的阅读与配套材料

三篇均有 2025–2026 年正式发表记录，分别连接光源与干涉测量、频率模式操作、固体中的集体光学。正式发表与本次实际阅读版本分别列出，不能将正文通读理解为所有附录和原图都已读完。

| 论文与笔记 | 正式版与实际阅读范围 | 配套资料与尚缺内容 |
| --- | --- | --- |
| [2026 Markov 光源干涉](kimble/related-markov-interferometry-2026.md) | [PRX Quantum 7, 033069](https://doi.org/10.1103/dmhd-pyct)，2026-09-29；[正式 PDF](https://harvest.aps.org/v2/journals/articles/10.1103/dmhd-pyct/fulltext)正文 I–VII、附录 A–G（第 17–48 页）已通读，查看 Fig. 2 与 F2 第 35–40 页张量图；对照 v2 相应结果与最优测量段落 | 正式版 G1 补充 null 测量的不可辨识限定，需收紧“最优读出”的措辞。VII 明确没有公开研究数据或软件；完整优化工程、迭代预算、网格与收敛标准未取得。参考文献未逐项追读 |
| [2025 参量频率分束器](kimble/related-frequency-beamsplitter-2025.md) | [PR Research 7, 023108](https://doi.org/10.1103/PhysRevResearch.7.023108)，2025-05-01；[正式 8 页正文](https://harvest.aps.org/v2/journals/articles/10.1103/PhysRevResearch.7.023108/fulltext)与 [arXiv v2 补充 1–4](https://arxiv.org/html/2405.02453v2)已通读，查看 Figs. 3–4 | [正式补充入口](https://link.aps.org/supplemental/10.1103/PhysRevResearch.7.023108)访问失败，新增 5.1 / 5.2 的证明与实现细节仍缺；通用性仅按正式正文记录，三模式实验解读不变。公开作者代码、原始探测时间戳和完整校准数组未确认；预印本损耗记号的排版歧义需对照 PDF / 正式补充 |
| [2025 莫尔激子集体光学](kimble/related-moire-excitons-2025.md) | [PRL 134, 176901](https://doi.org/10.1103/PhysRevLett.134.176901)，2025-04-30；[JQI 团队页](https://jqi.umd.edu/publications/collective-optical-properties-moire-excitons)提供[正式论文与 SI 合并稿](https://hub.jqi.umd.edu/sites/default/files/2025-08/PhysRevLett.134.176901%20%281%29-combined.pdf)，正文、End Matter、SI I–VI 已读，查看主图 2–4 与 SI 图 1–3 | 与 [v2](https://arxiv.org/html/2407.19611v2) 比较主文 Eqs. 1–6、Figs. 2–4、Table I、End Matter 与 SI 核心推导，未发现改变主要解读的差异；蜂窝亮双态特例两版均有。所查团队页未给代码或数据仓库，公开程序与逐图数组仍未确认 |

三篇可取得的配套阅读已整理完。笔记补入了时间离散误差与后选择条件、局部 Fisher 信息与实际估计的区别、频率操作的通用性范围，以及蜂窝亮双态可恢复的特例。频率分束器正式 SI 和上述代码、配置、数组缺口保留；没有运行作者程序或重算论文曲线。

### 本次扩展两篇的阅读与配套材料

两篇的材料查阅日期为 2026-11-20，本节于 2026-11-24 接入现有索引。均按预印本收录，所查记录尚未确认期刊版；没有运行作者程序、训练或重算论文数组。

| 论文与笔记 | 实际版本与阅读范围 | 代码、数据及尚缺内容 |
| --- | --- | --- |
| [2026 神经网络辐射动力学](kimble/related-neural-radiance-2026.md) | [2605.04640v1](https://arxiv.org/html/2605.04640v1)，2026-05-06；正文、End Matter .1–.2、Supplement S1–S3 与图注已读，查看 Figs. 1–3；其余原图未逐幅查看 | 已确认论文使用的 [jVMC 通用库](https://github.com/markusschmitt/vmc_jax)及 MIT 许可；方法说明 [SciPost Phys. Codebases 2](https://doi.org/10.21468/SciPostPhysCodeb.2)。这不是已确认的论文专用完整代码。固定提交、逐图网络与采样配置、完整结果数组未确认；S4 公式疑似排版缺项待核，不据此断言计算有误 |
| [2025 原子阵列 Laughlin 态](kimble/related-laughlin-arrays-2025.md) | [2504.17014v2](https://arxiv.org/html/2504.17014v2)，2025-09-26；I–VII、Data availability、Appendix A–D 与图注已读，查看 Figs. 3/9/12/14/17/18。v2 更新说明称结果不变，未逐段比较 v1；HTML 文首日期冲突按 arXiv 版本历史记录 | [Zenodo 作者代码与数据](https://zenodo.org/records/17209638)，[DOI 10.5281/zenodo.17209638](https://doi.org/10.5281/zenodo.17209638)，v1.1.0，2025-09-26；元数据标 CC BY 4.0。已下载 clean2.zip 并核对 MD5，只读目录、README 与部分入口。Fig. 17 图注 Vharm0=3，而包内计算、绘图与数据文件名为 Vquad0=10；待澄清，未重算 |

Laughlin 归档含 193 项，覆盖 Figure1–18（9/11 合并目录）及 `other_lattices`，入口包括 `NonHermitianAngularMomentumED.py`、`OrdinaryBosons.py`、`sympy_wavefunctions.py`。常用依赖为 NumPy、SciPy、Matplotlib、SymPy，其他晶格还需 pythtb；完整锁定环境未确认。部分 README 有复制错位，逐图说明以[笔记](kimble/related-laughlin-arrays-2025.md#复现路径)为准；方形和三角晶格未找到平带的负结果也保留。文件完整可下载不等于全部参数已对齐，更不等于已经复现。

### 固态公共库与 Λ 原子弛豫的配套材料

本批材料查阅日期为 2026-11-24，两篇均有 2025 年正式发表记录。正文阅读采用以下固定预印本；接受稿只比较实际取得的关键内容。未确认公开代码或数据不表示作者一定未公开。

| 论文与笔记 | 实际版本与比较范围 | 配套材料与仍缺内容 |
| --- | --- | --- |
| [2025 固态公共磁库](kimble/related-solid-bath-2025.md) | [2309.08991v5](https://arxiv.org/html/2309.08991v5)，2025-07-04；正文 §§I–VII、公式和图注已读，查看 Figs. 2–4。另与 [APS/CHORUS 接受稿](https://link.aps.org/accepted/10.1103/PhysRevB.111.064424) §IV Eqs. 41–46、Fig. 2、§V Fig. 3 和 §VI Fig. 4 及限制比较，关键结论一致；接受稿未全文通读 | 最终排版正文未取得，未确认独立 SI、作者程序或逐图数组。量子轨迹条数、随机种子和容差未给；Fig. 4d 的 10 次平均是位置实现数。非均匀展宽尚未显式计算 |
| [2025 Λ 原子关联弛豫](kimble/related-lambda-relaxation-2025.md) | [2411.06791v1](https://arxiv.org/html/2411.06791v1)，2024-11-11；正文 §§I–V、公式及图注已读，查看 Figs. 2/6/7。正式版 [PRA 111, 043702](https://doi.org/10.1103/PhysRevA.111.043702) 发表信息已确认，正式全文及公开接受稿未取得，不能作版本结论比较 | 所查版本无另列附录，未确认独立 SI、公开作者程序或原始数组；数值容差、探测噪声下总成功率待补。v1 §IV.2 的手性文字、式号及 Bell 相位疑点保留；未确认正式版是否修订 |

固态论文首版为 2023 年，Λ 论文首版为 2024 年；两篇按 2025 年期刊发表计入近期成果，不重复计算版本。未运行作者代码、仿真或数据重算。相关概念及适用条件已接入[研究图解](KIMBLE_VISUAL_GUIDE.md#本次扩展固态公共库与-λ-原子弛豫)。

### 网络随机性认证的配套材料

[2026 独立源网络随机性认证](kimble/related-network-randomness-2026.md)的资料查阅于 2026-11-30。正式正文的实验输入来自 2017 年既有数据；本次仅阅读，没有运行或重算。

| 资料 | 已取得与阅读范围 | 仍缺内容及影响 |
| --- | --- | --- |
| [正式版 Science Advances](https://pmc.ncbi.nlm.nih.gov/articles/PMC12829563/)，2026-01-23；[arXiv:2502.14658v1](https://arxiv.org/html/2502.14658v1)，2025-02-20 | 正式正文、Methods、公式、图注已读，查看 Figs. 2/5/6。与 v1 比较攻击者、主要数字、倾斜策略、采样条件和资料声明；所比较的主要数值一致 | 未逐字比较两版；正式版 Eqs. 17–18 明确公平采样，实验熵须按接受事件解释。倾斜策略在 v1 已存在 |
| 正式 Supplementary Materials | PMC 入口返回 HTML 验证页，Science 入口返回 403；同名缓存不是 PDF，不计为已取得 | 未读自测试证明、完整 SDP 层级与逐图配置、误差条构造，不能补成已完成的附录阅读 |
| [Zenodo 17407858](https://doi.org/10.5281/zenodo.17407858)，v1.0，2025-10-21 | 元数据已读，记录许可 CC BY 4.0。列出 `QuantumNPA-scalar_extension.zip`（40,990 字节）和 `Bilocality_randomness-main.zip`（634,155 字节） | 两包下载均返回 403。未固定可运行环境，未确认归档与当前 GitHub 分支一致；数据声明不足以证明所有原始数据齐全 |
| [Bilocality_randomness](https://github.com/GiorgioMinati/Bilocality_randomness) | 已读根目录与 MIT 许可；含 `exp_data/`、`bilocality_randomness.ipynb`、`probability_distr.ipynb`、`dist_builder.jl`，未见 README | 未读 `exp_data/` 内部与完整源码，未固定提交，未确认逐图数据覆盖 |
| [QuantumNPA / scalar_extension](https://github.com/GiorgioMinati/QuantumNPA/tree/scalar_extension) | 已读目录、MIT 许可与 README；基于 QuantumNPA.jl 增加 scalar extension，列出 Julia、JuMP、SCS 等依赖；可选 Mosek 另需许可 | 仅 README 和目录，不是完整源码阅读；软件默认值不能代替原文 SDP 配置 |

正式版由“向作者请求代码”改为公开 Zenodo 归档；应记录公开作者代码存在，同时保留未下载、未运行和未确认数据完整性的区别。GitHub MIT 与 Zenodo 记录的 CC BY 4.0 分开使用。机制与适用条件见[图解](KIMBLE_VISUAL_GUIDE.md#本次扩展网络随机性认证)。

## 教学、讲座与历史材料

| 资料 | 来源与用途 | 当前阅读范围 |
| --- | --- | --- |
| The Physics of LIGO，1994 | [Caltech 教学记录](https://authors.library.caltech.edu/records/2etmn-x0k94)，Thorne 组织的 18 次、每次约 1.5 小时课程；Kimble 是贡献者之一 | 读目录说明，没有把整套课程记为 Kimble 单独授课 |
| The quantum internet，Watson 讲座 | [Caltech 活动页](https://www.caltech.edu/campus-life-events/calendar/h-jeff-kimble-ithe-quantum-interneti) | 已定位入口，尚未观看 |
| KITP 量子信息讲座，2001 | [KITP 归档入口](https://online.itp.ucsb.edu/online/qinfo_c01/kimble/) | 已定位，不保证旧音视频格式在当前浏览器可直接播放 |
| QIS 讲义，2009 | [Caltech PDF](https://calyptus.caltech.edu/qis2009/documents/kimbleQIS0409.pdf) | 已定位，尚未逐页阅读 |
| 2019 讲座摘要 | [Colorado State 官方 PDF](https://www.physics.colostate.edu/wp-content/uploads/sites/14/2019/09/kimble-jeff-april-8-2019.pdf) | 用作讲座线索，不能替代研究正文 |
| Quantum internet 科普视频 | [PHD Comics / YouTube](https://www.youtube.com/watch?v=1zD1U1sIPQ4) | 已定位，尚未观看 |
| 实验室旧站 | [主页](https://www.its.caltech.edu/~qoptics/)、[研究](https://www.its.caltech.edu/~qoptics/research.html)、[论文](https://www.its.caltech.edu/~qoptics/publications.html)、[成员](https://www.its.caltech.edu/~qoptics/people.html) | 用于研究主题、作者关联和目录补漏；旧站条目截至其自身维护时期，不当作实时人员名单 |
| IQIM | [Kimble 页面](https://iqim.caltech.edu/profile/h-jeff-kimble/)、[相关新闻和视频](https://iqim.caltech.edu/tag/jeff-kimble) | 官方关联入口，视频尚未逐条检查 |
| Caltech 纪念与档案 | [1949–2024 生平纪念](https://www.caltech.edu/about/news/caltech-mourns-the-passing-of-jeff-kimble-1949-2024)、[档案馆人物入口](https://collections.archives.caltech.edu/agents/people/1641) | 档案馆返回 HTTP 403，未读内部清单，不能声称已收齐档案 |

## 下一批应补的资料

2020 光镊集成仍需补 Fig. 5 / Table 1 的器件几何、材料与 FDTD 配置，以及 Fig. 9 的场/势输入、初态分布、移动轮廓、轨迹数、数值容差、捕获判据和原数组。已取得的单页补充只讨论磁场，不能补足这些数值输入；2019 Julia 工程也不是本篇完整实现。

优先补 Peng 仓库所需的场文件、Julia 依赖版本和论文图对应配置，再寻找 2020 LG 光镊论文所称的数值存档。书目中的其他论文可从官方记录补取正文与 SI，逐篇检查代码或数据声明；本次 205 条 API 限流应作为获取缺口保留，避免反复并发重试。后续增加经过质量筛选的研究论文、个人仓库或第三方复现时，先确认作者关系和具体对应论文，分别标为作者实现、后续工作或学习工具。
