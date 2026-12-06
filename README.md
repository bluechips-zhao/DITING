# 谛听 DITING

LLM 驱动的自主渗透测试工作台 · Go + Next.js + PostgreSQL

[下载 2.9.0](https://github.com/bluechips-zhao/DITING/releases/tag/v2.9.0) · [安装与部署](docs/INSTALLATION.md) · [文档导航](docs/README.md) · [版本说明](docs/RELEASE_NOTES.md)

面向获得授权的安全评估，提供任务规划、多代理执行、资产管理、流量证据、人工审批和报告追溯。基于 [ARTEX](https://github.com/Autumn-27/ARTEX) 改造，界面参考 Amicro，支持深浅主题与移动端。

**首次安装业务为空白。** 不预置模型、API Key、管理员密码或演示数据库。截图中的模拟记录仅展示界面，不会导入应用。

## 选择下载

| 使用方式 | 下载与说明 |
| --- | --- |
| Windows amd64 | [Windows 安装包](https://github.com/bluechips-zhao/DITING/releases/download/v2.9.0/DITING-2.9.0-windows-amd64.zip)，另需自己的 PostgreSQL |
| Docker 应用与数据库 | [部署包](https://github.com/bluechips-zhao/DITING/releases/download/v2.9.0/DITING-2.9.0-docker-deployment.zip) + [应用镜像](https://github.com/bluechips-zhao/DITING/releases/download/v2.9.0/DITING-2.9.0-linux-amd64-image.tar) + [PostgreSQL 共享镜像](https://github.com/bluechips-zhao/DITING/releases/download/v2.7.0/PostgreSQL-16.15-linux-amd64-image.tar)；[操作步骤](docs/INSTALLATION.md#docker) |
| 源码构建 | 发行页底部的 **Source code** 或 Git 标签；[构建说明](docs/DEVELOPMENT.md) |

下载后按 [SHA256SUMS](https://github.com/bluechips-zhao/DITING/releases/download/v2.9.0/SHA256SUMS) 校验发行附件。历史版本保留；2.5、2.7、2.8 与 2.9 使用同一 PostgreSQL 16.15 镜像，下载入口已统一。

## 快速开始

1. 解压 Windows 包，准备自己的 PostgreSQL，运行 `start.bat`。
2. 打开 [本地工作台](http://127.0.0.1:8787)，按向导配置数据库并初始化登录密码。
3. 在页面保存自己的模型配置，再创建获得授权的评估任务。

Docker 部署、端口设置和启动排障见[安装说明](docs/INSTALLATION.md)。升级前制作[完整加密备份](docs/DATA_AND_BACKUP.md)，数据库迁移后回退需要恢复备份，不能只替换旧二进制。不要上传配置、密钥、数据库、日志或抓包。

## 主要功能

- **任务与代理**：目标、模板、范围约束、多代理协作、预算和人工审批。
- **资产与证据**：企业/任务资产、流量录制、请求响应绑定、发现关系及完整导出。
- **报告与追溯**：企业跨任务汇总、技术明细/管理摘要、脱敏历史和来源版本。
- **复测与变化**：复测开始快照对比、资产字段变化；不补造过去历史。
- **工作台与交互**：中性色布局、深浅主题、键盘导航、总览摘要、长会话和大型资产图改进。
- **配置与恢复**：LLM、MCP、技能、通知、凭据加密及备份恢复。
- **发行与诊断**：构建版本统一校验、发行摘要门禁、只读部署诊断；原生运行证据绑定程序及 ZIP 摘要。

## 界面预览

以下截图仅含展示用模拟记录，安装时不导入。

| 工作台 | 资产覆盖图 |
| --- | --- |
| ![工作台，使用模拟记录](screenshots/workspace-2.8.jpg) | ![资产覆盖图，使用模拟记录](screenshots/coverage-2.8.jpg) |

<details>
<summary>登录页与手机界面</summary>

| 登录页 | 手机工作台 |
| --- | --- |
| ![正式程序登录页](screenshots/login.jpg) | ![手机资产页，使用模拟记录](screenshots/assets-mobile-2.8.jpg) |

</details>

## 支持范围与来源

当前正式版为 **2.9.0**。Windows 程序保留已验收的 2.9 原字节（`artex.exe` SHA256 `c7e21c65d65aa9a59d123becea17981bab73bd03f5e98f90465d612a29f6f670`），已在 Windows 11 amd64 + PostgreSQL 16.15 完成首次安装、空业务、鉴权、2.8 升级、报告/资产历史、重启及数据库转储恢复验收。Linux amd64 镜像在本机 Docker Desktop 由完整 Dockerfile 构建，验证空卷、鉴权、非 root/回环端口、报告脱敏/资产历史及重建保留，镜像各层解码摘要及 blob 逐层核验通过。独立 Linux 原生安装包、macOS 和其他架构未实际验收，只提供交叉编译候选，不列为正式支持；真实模型与靶场验收已取消，不计为通过。详细范围见[版本说明](docs/RELEASE_NOTES.md)与[平台支持](docs/PLATFORM_SUPPORT.md)。

遵守 [AGPL-3.0](LICENSE)，保留 ARTEX 来源及版权；字体和模板许可见[第三方说明](THIRD_PARTY_NOTICES.md)。
