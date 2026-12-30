# 社区 v19 补丁纳入清单（8GB / 双启动构建）

本目录用于让 CI 在固定上游提交上可重复地纳入已经过审计、适用于 Xiaomi Pad 6S Pro
(`sheng`, 8GB, 16KiB pages) 的社区优化。基准为上游 v1.1.2 `d08f67e`，以及本分支的
`unixnu` RootLayout 双启动补丁。

| 文件 | 目标 | 作用 | 来源 |
| :--- | :--- | :--- | :--- |
| `NativeMetal-2ff51c4-to-v19.patch` | 独立 NativeMetal checkout（`2ff51c4`） | GPU IR3 内存级 LRU 缓存（512 项/16MiB）、VALU FMA、沙盒 fsync EPERM 恢复、图形常量分区修复 | `meqinxi-hub/mi6spro` v19 |
| `QcomIris-main-to-v19.patch` | `drivers/QcomIris` 子模块（`3944d59`） | 向 VideoToolbox 上报 HEVC Main/Main10 硬件解码能力（`dcap`） | `meqinxi-hub/mi6spro` v19 |
| `UniXNU-v19-scheduler-and-icon-cache.patch` | 独立 UniXNU checkout（`114d5fa7`） | 可选 daemon E-core 放置（启动参数 `sched-daemon-ecore=1`）、Metal 图标缓存语义哈希、NativeMetal 构建 `-dirty` 标识 | `meqinxi-hub/mi6spro` v19 |

直接提交到本仓库的 v19 通用调优（已应用，不再由脚本二次打补丁）：

- `package/CpuFreqSnapshot.h`: `AUTO` 关闭 3.19GHz turbo、温和触摸提频、L3 自适应、
  `sched_low_power=1`。
- `package/GpuDcvsPolicy.h`: 低功耗模式 GPU 上限 L5(475MHz) -> L7(615MHz)。
- `package/ThermalLevel.h`: CPU 82/88/93°C、GPU 78/84/90°C。
- `package/WifiProbe.cpp`: SM8550 PCIe GDSC/互联投票与休眠保留修复。

有意不纳入的 v19 项（详见 `dual-boot/assist/COMMUNITY-OPT-REPORT-20261231.md`）：

- 16GB/1TB 专用内存扩容、UEFI/bootstrap、充电与电池健康改动；
- 平板 UI/旋转/虚拟键盘等 1.5 万行功能代码，以及会更换 Data UUID 的 defconfig；
- Ath12kWifi 的整套 90KB AWDL/802.1X 行为变更（耦合高，非本次流畅度直接修复）；
- `dpu-layers=1`（v1.1.2 上已知会导致 `verify_swap failed`/登录卡死）；
- GopFramebuffer PR #27：其核心机制已由主线 `439baa2` 集成进 `9c23b508`，旧 PR 与后续
  PM/队列改动冲突，且 issue #366 在 v1.1.2 上仍复现。

启动参数不写进内核源码，而是在 CI 产物生成后由
`dual-boot/tools/prepare_ci_macos_images.py` 应用到新的普通镜像：
`dpu-ubwc=0`、`als=0`、`sched-daemon-ecore=1`。`dpu-layers` 保持默认四层，
不指定 `dpu-layers=1`。
