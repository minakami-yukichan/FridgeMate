# 7506 智能食材菜谱推荐 App · 后端

基于库存食材的智能菜品推荐 App 课程项目（7506 GroupProject）的后端工程文档汇总。
后端技术栈：**Python 3.11 + FastAPI + MySQL 8 + OpenAI**，docker-compose 一键起。

> 客户端方向（Android / iOS 二选一）由客户端同学负责。
> 本仓库当前阶段只产出**设计文档与 API 契约**，后端代码后续在 `backend/` 目录实现。

---

## 文档索引

| 文档 | 适合谁看 | 内容 |
| --- | --- | --- |
| [API契约文档_MVP.yaml](API契约文档_MVP.yaml) | 前后端 | OpenAPI 3.0.3 契约（25+ 接口、统一响应、错误码） |
| [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md) | 后端 | 一站式开发指南：技术栈 / 目录 / 启动 / 鉴权 / 推荐算法 / LLM / 种子 |
| [docs/DATABASE.md](docs/DATABASE.md) | 后端 | ER 图、8 张表 DDL、字段映射、索引策略 |
| [docs/CLIENT_INTEGRATION.md](docs/CLIENT_INTEGRATION.md) | 客户端 | BaseURL、鉴权流程、错误码、分页、关键 cURL |
| [docs/MILESTONES.md](docs/MILESTONES.md) | 全员 | 5 个里程碑、任务拆分、约 5 人日 |
| [7506智能食材菜谱推荐App.pdf](7506智能食材菜谱推荐App.pdf) | 全员 | 产品方案原稿 |
| [7506workflow.pdf](7506workflow.pdf) | 全员 | 业务闭环流程原稿 |

---

## 30 秒了解项目

不是“菜谱查询工具”，而是**厨房决策助手**：

1. 用户录入家里有什么食材
2. 用自然语言或快捷入口要推荐
3. 系统结合库存 + 偏好 + 多轮对话给出可执行菜谱
4. 做完菜后自动扣库存，形成 `推荐 → 烹饪 → 更新 → 再推荐` 闭环

核心价值：**减少食材浪费 + 提升做饭决策效率**。

---

## 快速开始（设计阶段）

```bash
# 1. 看产品和契约
open 7506智能食材菜谱推荐App.pdf
open API契约文档_MVP.yaml

# 2. 看后端开发文档
open docs/DEVELOPMENT.md
open docs/DATABASE.md
open docs/MILESTONES.md

# 3. 客户端同学起步
open docs/CLIENT_INTEGRATION.md
```

后端代码实现完成后，本机启动方式：

```bash
cp backend/.env.example backend/.env   # 改 OPENAI_API_KEY
docker compose up -d                   # 起 mysql + app
open http://localhost:8080/docs        # FastAPI Swagger UI
```

---

## 当前进度

- [x] 产品方案对齐
- [x] API 契约（OpenAPI）定稿
- [x] 后端开发文档与里程碑
- [x] M1 基建 + 用户
- [x] M2 库存 + 菜谱 + 种子
- [x] M3 推荐 + 首页 + 历史
- [x] M4 LLM 对话
- [x] M5 购物清单 + 联调

### 前端进度

- [x] M1 基建与登录注册
- [x] M2 库存管理与首页聚合
- [x] M3 菜谱展示与做菜闭环
- [x] M4 LLM 对话与清单

- [x] 菜谱详情：缺失食材一键添加购物清单
- [x] 购物清单：食材已购买并快捷入库


## 待解决的问题（待后端优化）

- [ ] 做菜扣除：单位不一致时无法正常扣减库存（需支持 g/克 与 kg/千克 等常见单位智能换算与纯食材名兜底匹配）
- [ ] 过期优先级：多笔同名库存扣减时应优先消耗快过期的食材

