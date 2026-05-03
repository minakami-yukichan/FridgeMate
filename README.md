# 7506 智能食材菜谱推荐 App

基于家庭库存的智能菜品推荐课程项目（7506 GroupProject）**全栈仓库**：后端 **FastAPI + MySQL**、前端 **uni-app + Vue 3**、离线 **LLM 菜谱生成脚本**，以及 OpenAPI 契约与设计文档。

> 核心价值：**减少食材浪费 + 提升做饭决策效率**（推荐 → 烹饪 → 扣库存 → 再推荐）。

---

## 仓库结构（按目录）

| 路径 | 说明 |
| --- | --- |
| `backend/` | FastAPI 应用、ORM 模型、路由、`seed_data/recipes.json` 种子菜谱 |
| `frontend/` | uni-app 前端（H5 / 小程序 / App 等多端），Vite 开发服务器 |
| `recipe_generation/` | **离线**脚本：调用大模型生成与种子格式一致的 JSON（输出在 `out/`，已 gitignore） |
| `docs/` | 后端开发、数据库、客户端联调、里程碑等 Markdown |
| `API契约文档_MVP.yaml` | OpenAPI 3.0.3 契约，与 `/docs` 行为对齐联调 |
| `docker-compose.yml`（仓库根目录） | 仅包含 **MySQL 8** 与 **后端 app** 两个服务（**不含**前端容器；前端请本地 `npm run dev`） |

---

## 一、后端启动（推荐：Docker）

适用于本机已安装 **Docker** 与 **Docker Compose** 的情况。

### 1. 准备环境变量

```bash
cp backend/.env.example backend/.env
# 按需编辑 backend/.env：
# - DATABASE_URL 默认指向 compose 内 mysql 服务，一般不改即可
# - JWT_SECRET 生产勿用默认值
# - OPENAI_API_KEY 留空也可启动；对话推荐相关接口会返回业务错误码（见 DEVELOPMENT.md）
```

### 2. 启动数据库与 API

在**仓库根目录**执行：

```bash
docker compose up -d --build
```

- **MySQL**：映射端口 `3306`，库名 `recipe`，用户/密码与 `docker-compose.yml` 中一致（默认用户 `app` / 密码 `app`）。
- **FastAPI**：映射端口 `8080`；`./backend/app` 以卷挂载进容器，改 Python 代码后**重启 app 容器**生效。
- **数据持久化**：命名卷 `mysql_data`，删卷相当于清空本地库。

### 3. 验证

- 健康检查：`curl -s http://localhost:8080/health`
- Swagger UI：`http://localhost:8080/docs`

### 4. 后端本机直跑（可选，不经过 Docker 里的 app）

若希望在本机 Python 里调试 `uvicorn`：

1. 自备 MySQL 8，创建库与用户，使 `DATABASE_URL` 指向该实例（例如 `mysql+pymysql://...@127.0.0.1:3306/recipe?charset=utf8mb4`）。
2. 在 `backend/` 下安装依赖并启动：

```bash
cd backend
python3 -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8080
```

应用启动时会执行 `Base.metadata.create_all()`（**无 Alembic**，表结构随模型代码创建），并调用 `load_seed_data`（见下文「种子与手动加菜」）。

---

## 二、前端启动（H5 联调）

前端默认把浏览器请求 `/api` **代理到** `http://localhost:8080`，因此需**先**让后端在 8080 可用（上一节 Docker 或本机 uvicorn）。

```bash
cd frontend
npm install
npm run dev
```

- 开发服务器：**`http://localhost:8081`**（见 `frontend/vite.config.js`）。
- 联调时从 H5 页面发起的 `/api/...` 会转到后端 8080。

更细的目录与约定见 [`frontend/docs/DEVELOPMENT.md`](frontend/docs/DEVELOPMENT.md)。

---

## 三、离线菜谱生成（`recipe_generation/`）

用于批量生成符合种子加载器格式的 JSON，**不随 Docker 自动运行**。步骤摘要：

```bash
cd recipe_generation
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
# 配置 OPENAI 等：使用仓库内 backend/.env（勿提交密钥）
python generate_recipes.py --names dish_names.txt   # 或见该目录 README 其它模式
```

完整字段说明、输出路径、与 `recipes.json` 合并注意见 [`recipe_generation/README.md`](recipe_generation/README.md)。

---

## 四、手动增加菜谱：字段、规则与数据库

当前 MVP **没有**「管理员 HTTP 接口」往库里插菜谱；实际数据来源只有两类：

1. **启动时种子**：`backend/app/seed_data/recipes.json` + `load_seed_data()`  
2. **你直接在 MySQL 里 INSERT**（需同时维护 `recipes`、`recipe_ingredients`、`recipe_steps` 三张表）

### 4.1 种子 JSON（`recipes.json`）每条菜谱的字段

与 [`backend/app/seed_data/load.py`](backend/app/seed_data/load.py) 读取逻辑一致；写入时还需满足 [`backend/app/models.py`](backend/app/models.py) 列长度（超长会写库失败）。

| 字段 | 必填 | 说明与约束 |
| --- | --- | --- |
| `recipe_name` | 是 | 菜名，建议 ≤ **64** 字符（DB `VARCHAR(64)`） |
| `cuisine_type` | 是 | 如 `家常菜`、`川菜`，建议 ≤ **16** 字符 |
| `flavor_type` | 是 | 如 `清淡`、`微辣`，建议 ≤ **16** 字符 |
| `cooking_time` | 是 | 整数，**分钟** |
| `difficulty_level` | 是 | 建议 `简单` / `中等` / `困难`（与现有种子一致；DB `VARCHAR(8)`） |
| `ingredient_list` | 建议必填 | 数组；每项含 `name`（≤64）、`quantity`（正数）、`unit`（≤16）。**做菜扣库存**会按名称与单位做匹配，尽量与库存里的食材写法一致 |
| `cooking_steps` | 建议必填 | 数组；每项含整数 `step`（建议从 1 递增）、`description`（步骤正文） |
| `image_url` | 否 | 可 `null` 或省略 |
| `scene_tags` | 否 | 字符串数组，可省略 |
| `default_servings` | 否 | 整数，省略时加载器默认 **2** |
| `nutrition_info` | 否 | 任意 JSON 对象，可省略 |

**不要**在 JSON 里写 `recipe_id`：种子加载时为每条 `Recipe` 生成 **UUID**（`recipe_id`），再写入子表的外键。

**`cooking_steps` 格式**：必须为对象数组，形如 `[{"step": 1, "description": "..."}, ...]`，不要使用以步号为字符串键的 map（否则加载器无法识别）。

### 4.2 种子加载规则（非常重要）

[`load_seed_data`](backend/app/seed_data/load.py) 逻辑：

- 若数据库中**已存在任意一条** `recipes` 记录，则**整文件跳过**，不会增量合并。
- 仅在「菜谱表为空」时，才会把 `recipes.json` 全量导入。

因此：

- **首次启动空库**：自动灌入当前 `recipes.json`。  
- **你改动了 `recipes.json` 想重新灌库**：需要清空菜谱相关表（或换新库 / 删 Docker 卷）后**再启动**应用，否则不会重新加载。  
- **在已有数据上追加一道菜**：更实际的做法是 **SQL 插入** 或写一次性脚本，而不是只改 JSON 指望自动重载。

### 4.3 与数据库的对应关系（本地 MySQL）

ORM 表（启动 `create_all` 后存在）：

- **`recipes`**：主表，`recipe_id`（UUID 主键）、`recipe_name`、`cuisine_type`、`flavor_type`、`image_url`、`cooking_time`、`difficulty_level`、`scene_tags`（JSON）、`default_servings`、`nutrition_info`（JSON）。
- **`recipe_ingredients`**：多行，`recipe_id` 外键、`name`、`quantity`、`unit`。
- **`recipe_steps`**：多行，`recipe_id` 外键、`step`、`description`。

手动 SQL 插入时：先生成一条 `recipes` 的 `recipe_id`，再插入对应子表行，外键指向同一 `recipe_id`。注意字符串长度与 JSON 字段类型。

### 4.4 将 LLM 生成结果并入种子

审阅 `recipe_generation/out/*.json` 后，可**手动合并**进 `backend/app/seed_data/recipes.json`（JSON 数组追加元素）。若库中已有旧数据，仍需按上一节规则**清空菜谱表或重建库**后重启，才会重新执行全量种子。

---

## 文档索引

| 文档 | 适合谁看 | 内容 |
| --- | --- | --- |
| [API契约文档_MVP.yaml](API契约文档_MVP.yaml) | 前后端 | OpenAPI 契约、统一响应与错误码 |
| [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md) | 后端 | 技术栈、目录、鉴权、推荐与 LLM、种子说明 |
| [docs/DATABASE.md](docs/DATABASE.md) | 后端 | ER、表 DDL 思路、字段与索引 |
| [docs/CLIENT_INTEGRATION.md](docs/CLIENT_INTEGRATION.md) | 客户端 | BaseURL、鉴权、cURL 示例 |
| [docs/MILESTONES.md](docs/MILESTONES.md) | 全员 | 里程碑与任务拆分 |
| [7506智能食材菜谱推荐App.pdf](7506智能食材菜谱推荐App.pdf) | 全员 | 产品方案原稿 |
| [7506workflow.pdf](7506workflow.pdf) | 全员 | 业务闭环流程原稿 |

---

## 30 秒了解业务闭环

1. 用户录入家里有什么食材  
2. 用自然语言或入口要推荐  
3. 系统结合库存、偏好与对话给出可执行菜谱  
4. 做完菜后扣库存，形成闭环  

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
- [x] 菜谱详情：缺失食材一键加入购物清单  
- [x] 购物清单：已购买并快捷入库  

---

## 待解决的问题（后端优化方向）

- [ ] 做菜扣库存：单位不一致时无法正常扣减（需常见单位换算与食材名兜底）  
- [ ] 过期优先级：多笔同名库存扣减时优先消耗快过期批次  
