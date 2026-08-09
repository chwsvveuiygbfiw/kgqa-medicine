# 基于医药知识图谱的智能问答系统

这是对 [YeYzheng/KGQA-Based-On-medicine](https://github.com/YeYzheng/KGQA-Based-On-medicine) 的本地复现与增强版本：

- 解析自然语言问句，转换为 SPARQL 查询，请求 Apache Jena Fuseki 中的医药知识图谱（TDB）
- 支持疾病症状、疾病用药、疾病病因、疾病预防/治疗/概述/并发症、药品功效/批准文号、症状概述/预防/病因、症状归属疾病等问答
- 模板无法理解的问题会先做知识图谱模糊检索兜底，例如“我牙疼怎么办”“最近一直咳嗽是怎么回事”
- 可选接入 OpenAI 兼容的大语言模型接口（如 DeepSeek、通义、OpenAI），用知识图谱资料生成更自然的回答
- 提供知识图谱可视化页面，输入疾病、药品或症状即可查看关联关系
- 已适配 Windows + Python 3.8，路径自动定位，不再需要修改源码中的硬编码路径

## 项目结构

```text
KGQA-Based-On-medicine/
├─ data/tdb_drug_new/          # 医药知识图谱 TDB 数据（52.8 万条三元组）
├─ apache_configuration/       # Fuseki 配置文件
├─ fuseki_run/                 # Fuseki 运行时目录
├─ kgqa/KB_query/              # 自然语言 -> SPARQL 问答模块
├─ kgqa/template/              # 问答页与图谱页模板
├─ static/js/echarts.min.js    # 图谱可视化依赖（本地化）
├─ start_all.bat               # 一键启动 Fuseki + Web
├─ start_fuseki.bat            # 只启动 Fuseki
└─ start_web.bat               # 只启动 Web
```

## 环境要求

- Windows 10/11
- Python 3.8（本机已验证）
- Java 8 或 11（本机也可用 Android Studio / PyCharm 自带的 JBR 21 启动，脚本会自动探测）
- Apache Jena Fuseki 3.6.0（本机位于 `E:\BaiduNetdiskDownload\apache jena\apache jena\apache-jena-fuseki-3.6.0`）

## 第一次安装

1. 安装 Python 依赖：

```bat
python -m pip install -r requirements.txt
```

2. REfO 0.13 是纯 Python 包，但新版 pip/setuptools 无法自动构建，需要手动安装：

```bat
python -m pip download REfO==0.13 --no-deps --no-binary=:all: -d %TEMP%\refo
```

下载后解压，把其中的 `refo` 目录复制到 Python 的 `site-packages` 目录即可：

```bat
copy /y %TEMP%\refo\REfO-0.13\refo D:\py\Lib\site-packages\
```

3. 确认 `apache_configuration\fuseki_conf.ttl` 中的 TDB 路径指向本项目的 `data\tdb_drug_new`。

## 启动

直接双击 `start_all.bat`，会先后启动两个窗口：

- Fuseki 服务：http://localhost:3030/kgdrug
- Web 问答服务：http://127.0.0.1:8000

也可以分别运行 `start_fuseki.bat` 和 `start_web.bat`。

## 使用

打开 http://127.0.0.1:8000 即可问答。示例问题：

```text
喉部肿瘤有什么症状？
胃窦炎的病因是什么？
胃窦炎需要什么药治？
阿卡波糖片的功效是什么？
怎么治疗喉部肿瘤？
咳嗽可能是什么病？
肌肉疼痛怎么预防？
乌鸡白凤丸的批准文号是什么？
```

知识图谱可视化页面：http://127.0.0.1:8000/graph

## 命令行模式

```bat
cd kgqa\KB_query
python query_main.py
```

## 接入大语言模型（可选）

系统支持 OpenAI 兼容的 chat completions 接口。配置以下环境变量后重启服务即可：

```bat
set LLM_API_KEY=你的APIKey
set LLM_BASE_URL=https://api.deepseek.com/v1
set LLM_MODEL=deepseek-chat
```

例如 DeepSeek 使用 `https://api.deepseek.com/v1` 和 `deepseek-chat`；OpenAI 使用
`https://api.openai.com/v1` 和 `gpt-4o-mini`。不配置时，开放问题会走知识图谱本地检索，
仍能返回牙疼、咳嗽、胃窦炎等常见问题的相关疾病、治疗和预防信息。

也可以在项目根目录复制 `llm_config.example.json` 为 `llm_config.json` 并填写：

```json
{
  "enabled": true,
  "api_key": "你的APIKey",
  "base_url": "https://api.deepseek.com/v1",
  "model": "deepseek-chat"
}
```

配置文件优先级低于环境变量，修改后需要重启 `start_web.bat` 生效。

## 参考

- [基于 REfO 的 KBQA 实现及示例](http://www.openkg.cn/tool/refo-kbqa)
