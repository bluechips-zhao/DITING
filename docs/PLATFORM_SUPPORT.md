# 平台支持与发行证据

2.9 已完成 Windows 和 Docker Desktop Linux amd64 的本地运行验收，并已于 2026-12-06 经用户明确授权发布到 GitHub。下列范围以逐版本实际记录为准；编译成功不代表登录、数据库迁移、工具依赖或升级恢复已经通过。

| 环境 | 当前已确认的证据 | 2.9 状态 |
| --- | --- | --- |
| Windows amd64 + PostgreSQL 16 | 2.9 Windows 11 amd64 / PostgreSQL 16.15：首次安装、空业务与鉴权、2.8 升级、报告/资产历史、重启及数据库转储恢复通过 | 已通过本版本地验收 |
| Windows Docker Desktop / Linux amd64 容器 + PostgreSQL 16 | 2.9 完整 Dockerfile 镜像：空卷、鉴权、非 root/回环端口、报告/资产历史与重建保留通过；14 个应用层及 11 个数据库层校验通过 | 已通过本版本地验收 |
| 独立 Linux amd64 宿主机 | 暂无本版宿主运行记录；容器记录不能替代 | 候选构建与 CI 原生验收入口已提供，未执行远端 CI |
| Linux arm64 | 暂无原生运行记录 | 交叉编译候选，不列为正式运行支持 |
| macOS amd64 / arm64 | 暂无原生运行记录 | 交叉编译候选，不列为正式运行支持 |

当前 Dockerfile 的运行目标是 Linux amd64。其他容器架构不能只靠修改标签宣称可用。WSL、Docker/Podman 容器中的证据会单独标记，不能作为独立 Linux 宿主通过的证明。

## 构建与版本

源码构建需要 Go（最低版本见 go.mod）、Node.js 22/npm、Python 3 和 Git；Bash 重新导出界面时还需要 rsync。ZIP 使用 Python 标准库生成，跨 Windows 构建时也保留 Unix 入口可执行权限。Windows 使用 build.bat 或 scripts/package-release.ps1。运行预编译应用无需 Go 或前端构建工具；按选用的 Agent 工具另行准备 Node、Python、ripgrep、nmap 等依赖。

`python scripts/release-metadata.py` 在构建前统一校验前端、锁文件、Dockerfile、Compose 和环境模板版本。显式传入旧标签会失败，不再用 Git describe 代替界面版本。

`./build.sh --release` 生成五个平台的交叉编译候选，保留已有输出，不执行远端发布。`--target OS/ARCH` 可选择单个目标。编译后仍需本平台实际运行验证。

## 原生运行记录

源码仓库中的 `scripts/ci-native-acceptance.py` 接收一个 ZIP、显式 PostgreSQL bin 目录、版本和新的 receipt 路径。它只创建自己的临时数据库集群，用包内程序验证首次初始化、空业务、鉴权及数据库/模型配置向导，完成后停止自己的实例；不使用已有服务、个人配置或供应商连接。示例：

```text
python scripts/ci-native-acceptance.py --package dist/artex-X.Y.Z-windows-amd64.zip --pg-bin <PostgreSQL-bin> --version X.Y.Z --receipt receipts/windows-amd64.json
```

CI 验收记录绑定程序及 ZIP 的 SHA256，记录操作系统、架构、PostgreSQL 版本和运行环境，不包含路径、DSN、口令和日志。检查失败不生成通过记录。手工指定新库时，也可使用 runtime-acceptance.py；必须提供两个全新的回环数据库，分别采用 diting_fresh_ 和 diting_setup_ 前缀。该入口只绑定程序，不单独作为正式 ZIP 的通过证据；发行门禁必须取得 ci-native-acceptance.py 生成的完整归档摘要记录。

调试失败时，可显式提供 --failure-dir 指向新的私有目录以保留失败日志；该目录不属于发行产物，禁止上传。临时实例的 HTTP 请求直连回环地址，避免使用宿主代理。失败路径也会停止自己创建的数据库集群。

`scripts/release-gate.py` 校验目录内每个原生 ZIP 与相应的 OS-ARCH.json 记录，拒绝旧版本、错平台、不同二进制或归档、仅容器/WSL 记录以及私有运行文件。全部通过后才生成 RELEASE_MANIFEST.json 和 SHA256SUMS。门禁自身不发布远端。

## GitHub 工作流

release 工作流默认只生成候选附件和通过原生验收的附件。所有作业固定到同一个源码提交；五个交叉编译目标中，仅 Windows amd64 与 Linux amd64 配有原生运行作业。macOS/arm64 候选不会进入正式发行附件。

只有单独选择 publish、指定匹配的已有注释标签、全部原生检查和门禁通过后，发布作业才获得 contents:write 并发布。发布前再次核对标签和下载后的摘要。开启该选项仍须事先取得用户对该版本的发布授权。2.9 的发布未使用云端工作流，附件全部来自本地归档的已验收产物。

Windows 作业使用 GitHub Windows 2025 镜像提供的 PGBIN，Linux 使用 pg_config 定位工具；工具不可用时失败，不降级成已验证。[官方 Windows runner 清单](https://github.com/actions/runner-images/blob/main/images/windows/Windows2025-Readme.md)会变化，以每次实际作业为准。运行记录不能证明所有宿主发行版或所有 PostgreSQL 主版本都可用。

## 部署诊断

Python 3 可用时运行：

```text
python scripts/doctor.py --mode native --binary ./artex
python scripts/doctor.py --mode docker --compose-file docker-compose.yml --env-file .env --image diting:X.Y.Z-local
```

Windows 的 binary 参数换成 artex.exe。诊断只检查所选程序可执行性、工具存在性、Docker 引擎/Compose 和显式选择的本地镜像；不会启动、拉取或重建容器。Compose 检查使用 config --quiet，报告省略配置内容和原始错误输出。工具缺少属于可选能力缺少，不妨碍核心登录与配置。

只有显式提供 --database-host 和 --database-port 时才检查该端点的 TCP 可达性；它不读取数据库配置或执行 SQL，不能代替数据库向导的认证检查。诊断报告不作为正式平台验收记录。

Docker Desktop 启动失败时先检查自身状态与诊断，保留原数据。不要把恢复出厂设置或删除卷作为常规更新步骤。应用升级与备份恢复操作见同目录 DOCKER_BACKUP.md。

本次容器构建曾因 Playwright 旧构建缓存层的 gzip 数据损坏而无法解包；独立导出解码确认后，仅重建 runtime 阶段解决，未清空业务卷或重置 Docker。最终镜像重新逐层校验。Windows 临时验收最初一次并行失败未留下详细日志，原因未确认；后续独立重复验收和升级检查通过，失败状态仍保留，工具现支持显式保留私有失败日志。
