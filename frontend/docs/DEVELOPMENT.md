# 厨房决策助手 - 前端开发指南

本项目前端采用 `uni-app` + `Vue 3 (Composition API)` + `Vite` 架构，支持一套代码编译至多端（H5, Android, iOS, 微信小程序）。

## 1. 技术选型
- **核心框架**: Vue 3 + uni-app
- **构建工具**: Vite
- **UI 框架**: uv-ui
- **状态管理**: Pinia + pinia-plugin-persistedstate
- **网络请求**: luch-request
- **样式语言**: SCSS (利用 `uni.scss` 统一主题)

## 2. 目录规范
```text
frontend/
├── src/
│   ├── api/            # 接口请求集中管理
│   ├── components/     # 业务相关的复用组件
│   ├── pages/          # 所有页面目录
│   ├── static/         # 静态资源 (图片、icon)
│   ├── store/          # Pinia 状态库
│   ├── utils/          # 工具函数，如 request.js
│   ├── App.vue         # 根组件
│   ├── main.js         # 入口文件
│   ├── manifest.json   # 应用配置
│   ├── pages.json      # 路由配置
│   └── uni.scss        # 全局样式变量
├── docs/               # 前端相关文档
├── Dockerfile          # 容器化构建配置
├── package.json        # 依赖与命令
└── vite.config.js      # Vite 配置
```

## 3. 本地启动方式

**方法一：单体启动（仅前端环境）**
1. 安装依赖:
   ```bash
   npm install
   ```
2. 本地开发 (H5):
   ```bash
   npm run dev
   ```
   默认启动在 `http://localhost:8081`，并且已在 `vite.config.js` 配置代理转发 API 到 `http://localhost:8080`。

**方法二：前后端一键联调**
在项目根目录运行（需要 Docker 环境）：
```bash
docker compose up -d --build
```
即可同时启动 MySQL、后端 FastAPI、前端 H5 页面。
